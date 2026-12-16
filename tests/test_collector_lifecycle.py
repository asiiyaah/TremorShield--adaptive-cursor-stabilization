import asyncio
import hashlib
import importlib.util
import json
import os
import secrets
import sys
import tempfile
import unittest
import uuid
import zipfile
from pathlib import Path


BACKEND = Path(__file__).resolve().parents[1] / "01_DATA_COLLECTION" / "backend" / "main.py"


class MessageSocket:
    def __init__(self, module, messages=()):
        self.module = module
        self.messages = list(messages)
        self.sent = []
        self.close_code = None

    async def accept(self):
        pass

    async def send_json(self, message):
        self.sent.append(message)

    async def close(self, code=None):
        self.close_code = code

    async def receive_text(self):
        if self.messages:
            return self.messages.pop(0)
        raise self.module.WebSocketDisconnect(code=1000)


class BlockingSocket(MessageSocket):
    def __init__(self, module):
        super().__init__(module)
        self.waiting = asyncio.Event()
        self.release = asyncio.Event()

    async def receive_text(self):
        self.waiting.set()
        await self.release.wait()
        raise self.module.WebSocketDisconnect(code=1000)


class CollectorLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._old_data_dir = os.environ.get("TREMORSHIELD_DATA_DIR")
        cls._old_admin_token = os.environ.get("ADMIN_TOKEN")
        cls._data_temp = tempfile.TemporaryDirectory(prefix="tremorshield_collector_tests_")
        os.environ["TREMORSHIELD_DATA_DIR"] = cls._data_temp.name
        os.environ["ADMIN_TOKEN"] = "unit-test-admin-secret"
        name = "tremorshield_collector_test_module"
        spec = importlib.util.spec_from_file_location(name, BACKEND)
        cls.module = importlib.util.module_from_spec(spec)
        sys.modules[name] = cls.module
        spec.loader.exec_module(cls.module)

    @classmethod
    def tearDownClass(cls):
        cls._data_temp.cleanup()
        if cls._old_data_dir is None:
            os.environ.pop("TREMORSHIELD_DATA_DIR", None)
        else:
            os.environ["TREMORSHIELD_DATA_DIR"] = cls._old_data_dir
        if cls._old_admin_token is None:
            os.environ.pop("ADMIN_TOKEN", None)
        else:
            os.environ["ADMIN_TOKEN"] = cls._old_admin_token

    def setUp(self):
        self.module.SESSIONS.clear()
        self.temp = tempfile.TemporaryDirectory(prefix="tremorshield_session_test_")
        self.addCleanup(self.temp.cleanup)

    def make_session(self):
        session_id = uuid.uuid4().hex
        token = secrets.token_urlsafe(32)
        session = self.module.ServerSession(
            session_uuid=session_id,
            user_id="participant/with/path-text",
            session_id=1,
            out_dir=Path(self.temp.name) / f"session_{session_id}",
            session_token_sha256=hashlib.sha256(token.encode("utf-8")).hexdigest(),
        )
        self.module.SESSIONS[session_id] = session
        session.test_token = token
        return session

    @staticmethod
    def auth_message(session, token=None):
        return json.dumps({"type": "authenticate", "token": token or session.test_token})

    def test_server_storage_path_uses_opaque_uuid_not_user_id(self):
        response = self.module.start_session(
            self.module.StartSessionRequest(user_id="../../unsafe", session_id=1)
        )
        session = self.module.SESSIONS[response["session_uuid"]]
        self.assertEqual(session.out_dir.parent, self.module.DATA_DIR)
        self.assertNotIn("unsafe", str(session.out_dir))
        self.assertNotEqual(response["session_token"], session.session_token_sha256)
        self.assertEqual(
            hashlib.sha256(response["session_token"].encode("utf-8")).hexdigest(),
            session.session_token_sha256,
        )

    def test_finish_saves_and_zips_once_then_rejects_reconnect(self):
        session = self.make_session()
        events = {
            "type": "events", "task": "idle", "events": [{
                "t": 1.0, "x": 10.0, "y": 20.0, "event": "move",
                "screen_width": 800, "screen_height": 600, "trial_id": 1,
                "button": "none",
            }],
        }
        socket = MessageSocket(self.module, [self.auth_message(session), json.dumps(events), json.dumps({"type": "finish"})])
        asyncio.run(self.module.ws_endpoint(socket, session.session_uuid))
        self.assertTrue(session.finished)
        zip_path = session.out_dir.with_suffix(".zip")
        self.assertTrue(zip_path.is_file())
        with zipfile.ZipFile(zip_path) as archive:
            csv_names = archive.namelist()
        self.assertTrue(csv_names)
        reconnect = MessageSocket(self.module, [self.auth_message(session)])
        asyncio.run(self.module.ws_endpoint(reconnect, session.session_uuid))
        self.assertEqual(reconnect.sent[0]["message"], "session is already finished")
        self.assertEqual(reconnect.close_code, 1008)

    def test_only_one_websocket_can_write_to_a_session_at_once(self):
        session = self.make_session()
        first = MessageSocket(self.module, [self.auth_message(session)])
        first.waiting = asyncio.Event()
        first.release = asyncio.Event()
        async def receive_after_auth():
            if first.messages:
                return first.messages.pop(0)
            first.waiting.set()
            await first.release.wait()
            raise self.module.WebSocketDisconnect(code=1000)

        first.receive_text = receive_after_auth

        async def exercise():
            task = asyncio.create_task(self.module.ws_endpoint(first, session.session_uuid))
            await first.waiting.wait()
            second = MessageSocket(self.module, [self.auth_message(session)])
            await self.module.ws_endpoint(second, session.session_uuid)
            self.assertEqual(second.sent[0]["message"], "session already has an active connection")
            self.assertEqual(second.close_code, 1008)
            first.release.set()
            await task
            self.assertFalse(session.active_websocket)

        asyncio.run(exercise())

    def test_websocket_requires_separate_session_secret(self):
        session = self.make_session()
        socket = MessageSocket(self.module, [self.auth_message(session, "x" * 64)])
        asyncio.run(self.module.ws_endpoint(socket, session.session_uuid))
        self.assertEqual(socket.sent[0]["message"], "invalid session credentials")
        self.assertEqual(socket.close_code, 1008)
        self.assertFalse(session.active_websocket)

    def test_admin_auth_and_download_reject_path_traversal(self):
        with self.assertRaises(self.module.HTTPException) as bad_auth:
            self.module.list_sessions(token="wrong")
        self.assertEqual(bad_auth.exception.status_code, 403)
        with self.assertRaises(self.module.HTTPException) as traversal:
            self.module.download_session("..\\outside.zip", token="unit-test-admin-secret")
        self.assertEqual(traversal.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
