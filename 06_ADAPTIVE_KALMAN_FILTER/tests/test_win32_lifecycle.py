"""Portable lifecycle tests for Win32 hook coordination and cleanup paths."""

from __future__ import annotations

import ctypes
from pathlib import Path
import sys
from threading import Event, Thread
import unittest
from unittest import mock

SRC = Path(__file__).resolve().parents[1] / "src"
WINDOWS_TESTS = Path(__file__).resolve().parents[1] / "tests_windows"
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(WINDOWS_TESTS))

from tremorshield_filter.windows_io import win32  # noqa: E402
from tremorshield_filter.windows_io.win32 import (  # noqa: E402
    HookLifecycleError,
    Win32MouseInputSource,
    _enter_per_monitor_v2,
    _uninstall_hooks,
)
from test_win32_native import _run_passive_hook_check  # noqa: E402


class _NativeFunction:
    def __init__(self, call):
        self.call = call
        self.argtypes = None
        self.restype = None

    def __call__(self, *args):
        return self.call(*args)


class _User32:
    def __init__(self, source):
        self.source = source
        self.PostThreadMessageW = _NativeFunction(self.post_quit)

    def post_quit(self, *_args):
        self.source._stop_requested.set()
        return 1


class HookLifecycleTests(unittest.TestCase):
    def make_source(self, *, timeout=0.3):
        with mock.patch.object(win32, "_require_windows"):
            source = Win32MouseInputSource(startup_timeout_s=timeout, hotkey_enabled=False)
        self.user32 = _User32(source)
        return source

    @staticmethod
    def install_fake_session(source, session):
        source._install_hooks_and_pump = lambda: session(source)

    def signal_queue_ready(self, source):
        source._thread_id = 123
        source._queue_ready.set()
        with source._state_changed:
            source._state_changed.notify_all()

    def ready_pump(self, source):
        self.signal_queue_ready(source)
        source._startup_succeeded = True
        source._ready.set()
        source._stop_requested.wait(1.0)

    def test_message_queue_readiness_precedes_successful_start(self):
        source = self.make_source()
        self.install_fake_session(source, self.ready_pump)
        with mock.patch.object(win32.ctypes, "WinDLL", return_value=self.user32, create=True):
            source.start(lambda _event: False)
            self.assertTrue(source._queue_ready.is_set())
            self.assertTrue(source._startup_succeeded)
            self.assertTrue(source._ready.is_set())
            source.stop()
            self.assertTrue(source._stopped.is_set())

    def test_stop_during_startup_waits_for_queue_then_cancels(self):
        source = self.make_source()
        entered, release_queue = Event(), Event()

        def blocked_during_setup(active_source):
            entered.set()
            release_queue.wait(1.0)
            self.signal_queue_ready(active_source)
            # stop() was requested while queue creation was pending; don't
            # install hooks or report a successful start.
            if not active_source._stop_requested.is_set():
                self.ready_pump(active_source)

        self.install_fake_session(source, blocked_during_setup)
        start_errors = []

        def start_source():
            try:
                source.start(lambda _event: False)
            except BaseException as exc:
                start_errors.append(exc)

        with mock.patch.object(win32.ctypes, "WinDLL", return_value=self.user32, create=True):
            starter = Thread(target=start_source)
            starter.start()
            self.assertTrue(entered.wait(0.5))
            releaser = Thread(target=lambda: (source._stop_requested.wait(0.5), release_queue.set()))
            releaser.start()
            source.stop()
            starter.join(0.5)
            releaser.join(0.5)
        self.assertFalse(starter.is_alive())
        self.assertTrue(start_errors)
        self.assertIsInstance(start_errors[0], RuntimeError)
        self.assertIsNone(source._thread)

    def test_startup_timeout_requests_cleanup_and_terminates_thread(self):
        source = self.make_source(timeout=0.03)
        entered = Event()

        def stalled_setup(active_source):
            entered.set()
            active_source._stop_requested.wait(1.0)

        self.install_fake_session(source, stalled_setup)
        with mock.patch.object(win32.ctypes, "WinDLL", return_value=self.user32, create=True):
            with self.assertRaisesRegex(TimeoutError, "hook installation/message-loop readiness"):
                source.start(lambda _event: False)
        self.assertTrue(entered.is_set())
        self.assertTrue(source._stopped.is_set())
        self.assertIsNone(source._thread)

    def test_repeated_stop_is_idempotent(self):
        source = self.make_source()
        self.install_fake_session(source, self.ready_pump)
        with mock.patch.object(win32.ctypes, "WinDLL", return_value=self.user32, create=True):
            source.start(lambda _event: False)
            source.stop()
            source.stop()
        self.assertTrue(source._stopped.is_set())
        self.assertIsNone(source._thread)

    def test_message_thread_failure_is_reported_after_successful_start(self):
        source = self.make_source()

        def failed_pump(active_source):
            self.signal_queue_ready(active_source)
            active_source._startup_succeeded = True
            active_source._ready.set()
            active_source._stop_requested.wait(1.0)
            raise OSError("mock message loop failed")

        self.install_fake_session(source, failed_pump)
        with mock.patch.object(win32.ctypes, "WinDLL", return_value=self.user32, create=True):
            source.start(lambda _event: False)
            with self.assertRaisesRegex(OSError, "mock message loop failed"):
                source.stop()
            with self.assertRaisesRegex(OSError, "mock message loop failed"):
                source.stop()
            with self.assertRaisesRegex(RuntimeError, "shutdown previously failed"):
                source.start(lambda _event: False)
        self.assertIsNone(source._thread)

    def test_partial_initialization_cleanup_failure_is_not_hidden(self):
        source = self.make_source()

        def partial_install(active_source):
            self.signal_queue_ready(active_source)
            raise HookLifecycleError(
                "keyboard install failed and mouse hook cleanup failed",
                (OSError("keyboard install failed"), OSError("mouse unhook failed")),
                cleanup_failed=True,
            )

        self.install_fake_session(source, partial_install)
        with mock.patch.object(win32.ctypes, "WinDLL", return_value=self.user32, create=True):
            with self.assertRaisesRegex(HookLifecycleError, "cleanup did not complete") as raised:
                source.start(lambda _event: False)
        self.assertIn("mouse unhook failed", str(raised.exception))
        self.assertIsNotNone(source._shutdown_error)
        with self.assertRaisesRegex(HookLifecycleError, "mouse unhook failed"):
            source.stop()

    def test_partial_install_failure_still_unhooks_mouse(self):
        calls = []

        class Api:
            def UnhookWindowsHookEx(self, handle):
                calls.append(handle)
                return 1

        # Keyboard hook installation failed after mouse installation; the
        # production finally path receives None and the acquired mouse handle.
        _uninstall_hooks(Api(), None, 42)
        self.assertEqual(calls, [42])

    def test_unhook_attempts_mouse_even_if_keyboard_unhook_raises(self):
        calls = []

        class Api:
            def UnhookWindowsHookEx(self, handle):
                calls.append(handle)
                if handle == 7:
                    raise OSError("keyboard unhook failure")
                return 1

        with self.assertRaisesRegex(RuntimeError, "could not be uninstalled"):
            _uninstall_hooks(Api(), 7, 42)
        self.assertEqual(calls, [7, 42])

    def test_mouse_unhook_failure_is_reported(self):
        calls = []

        class Api:
            def UnhookWindowsHookEx(self, handle):
                calls.append(handle)
                raise OSError(f"unhook {handle} failed")

        with self.assertRaises(HookLifecycleError) as raised:
            _uninstall_hooks(Api(), None, 42)
        self.assertTrue(raised.exception.cleanup_failed)
        self.assertEqual(calls, [42])

    def test_keyboard_and_mouse_unhook_failures_are_both_reported(self):
        calls = []

        class Api:
            def UnhookWindowsHookEx(self, handle):
                calls.append(handle)
                raise OSError(f"unhook {handle} failed")

        with self.assertRaises(HookLifecycleError) as raised:
            _uninstall_hooks(Api(), 7, 42)
        self.assertEqual(calls, [7, 42])
        self.assertEqual(len(raised.exception.errors), 2)
        self.assertIn("unhook 7 failed", str(raised.exception))
        self.assertIn("unhook 42 failed", str(raised.exception))

    def test_dpi_context_setup_fails_closed_when_missing_or_rejected(self):
        with self.assertRaisesRegex(OSError, "API is unavailable"):
            _enter_per_monitor_v2(None)

        setter = mock.Mock(return_value=None)
        with self.assertRaises(OSError):
            _enter_per_monitor_v2(setter)
        setter.assert_called_once()
        self.assertEqual(setter.call_args.args[0].value, ctypes.c_void_p(-4).value)

    def test_global_shortcut_parser_uses_explicit_on_off_chords_and_ignores_repeat(self):
        with mock.patch.object(win32, "_require_windows"):
            source = Win32MouseInputSource(mouse_hook_enabled=False, hotkey_enabled=True)

        self.assertIsNone(source.process_keyboard_event(win32.VK_S, key_up=False))
        self.assertIsNone(source.process_keyboard_event(win32.VK_S, key_up=True))
        self.assertIsNone(source.process_keyboard_event(win32.VK_LCONTROL, key_up=False))
        self.assertIsNone(source.process_keyboard_event(win32.VK_LMENU, key_up=False))
        self.assertEqual(source.process_keyboard_event(win32.VK_S, key_up=False), "activate")
        self.assertIsNone(source.process_keyboard_event(win32.VK_S, key_up=False))
        self.assertIsNone(source.process_keyboard_event(win32.VK_S, key_up=True))
        self.assertEqual(source.process_keyboard_event(win32.VK_S, key_up=False), "activate")

        self.assertEqual(source.process_keyboard_event(win32.VK_D, key_up=False), "deactivate")
        self.assertIsNone(source.process_keyboard_event(win32.VK_D, key_up=False))
        self.assertIsNone(source.process_keyboard_event(win32.VK_D, key_up=True))

    def test_global_shortcut_parser_accepts_modifiers_already_held_before_hook_start(self):
        with mock.patch.object(win32, "_require_windows"):
            source = Win32MouseInputSource(mouse_hook_enabled=False, hotkey_enabled=True)

        self.assertEqual(
            source.process_keyboard_event(
                win32.VK_S,
                key_up=False,
                control_down=True,
                alt_down=True,
            ),
            "activate",
        )

    def test_global_shortcut_parser_does_not_trigger_on_injected_keys_or_partial_chords(self):
        with mock.patch.object(win32, "_require_windows"):
            source = Win32MouseInputSource(mouse_hook_enabled=False, hotkey_enabled=True)

        self.assertIsNone(source.process_keyboard_event(win32.VK_CONTROL, key_up=False))
        self.assertIsNone(source.process_keyboard_event(win32.VK_S, key_up=False, injected=True))
        self.assertNotIn(win32.VK_S, source._held_keys)
        self.assertIsNone(source.process_keyboard_event(win32.VK_S, key_up=False))
        self.assertIsNone(source.process_keyboard_event(win32.VK_S, key_up=True))
        self.assertIsNone(source.process_keyboard_event(win32.VK_D, key_up=False))

    def test_passive_test_cleanup_runs_after_assertion_error(self):
        class FakeSource:
            stopped = False

            def start(self, callback):
                self.callback = callback

            def stop(self):
                self.stopped = True
                raise OSError("cleanup error must not hide assertion")

        source = FakeSource()
        with self.assertRaisesRegex(AssertionError, "original assertion"):
            _run_passive_hook_check(source, lambda: self.fail("original assertion"))
        self.assertTrue(source.stopped)
        self.assertFalse(source.callback(object()))


if __name__ == "__main__":
    unittest.main()
