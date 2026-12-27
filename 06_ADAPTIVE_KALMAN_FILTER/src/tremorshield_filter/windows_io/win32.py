"""Lazy Win32 low-level mouse/keyboard hook and SendInput adapters.

Importing this module is portable. Native APIs load only when an adapter is
constructed on Windows.
"""

from __future__ import annotations

import ctypes
import os
from collections import deque
from threading import Condition, Event, Lock, Thread
from time import perf_counter, perf_counter_ns
from typing import Callable, Optional

from ..types import FilterParameters, ValidationError
from .coordinates import VirtualDesktop, screen_to_virtual_absolute
from .display_geometry import DisplayGeometryUnavailable, DisplayTopologyCache
from .events import MouseIoEvent
from .runtime import INJECTION_TAG, MouseIoRuntime


WH_KEYBOARD_LL = 13
WH_MOUSE_LL = 14
WM_QUIT = 0x0012
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN, WM_LBUTTONUP = 0x0201, 0x0202
WM_RBUTTONDOWN, WM_RBUTTONUP = 0x0204, 0x0205
WM_MBUTTONDOWN, WM_MBUTTONUP = 0x0207, 0x0208
WM_XBUTTONDOWN, WM_XBUTTONUP = 0x020B, 0x020C
WM_KEYDOWN, WM_SYSKEYDOWN = 0x0100, 0x0104
WM_KEYUP, WM_SYSKEYUP = 0x0101, 0x0105
VK_CONTROL, VK_MENU = 0x11, 0x12
VK_S, VK_D = 0x53, 0x44
VK_LCONTROL, VK_RCONTROL = 0xA2, 0xA3
VK_LMENU, VK_RMENU = 0xA4, 0xA5
_CONTROL_KEYS = {VK_CONTROL, VK_LCONTROL, VK_RCONTROL}
_ALT_KEYS = {VK_MENU, VK_LMENU, VK_RMENU}
LLMHF_INJECTED, LLMHF_LOWER_IL_INJECTED = 0x01, 0x02
LLKHF_INJECTED = 0x10
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP = 0x0002, 0x0004
MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP = 0x0008, 0x0010
MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP = 0x0020, 0x0040
MOUSEEVENTF_XDOWN, MOUSEEVENTF_XUP = 0x0080, 0x0100
MOUSEEVENTF_ABSOLUTE, MOUSEEVENTF_VIRTUALDESK = 0x8000, 0x4000
INPUT_MOUSE = 0


class HookLifecycleError(RuntimeError):
    """One or more hook lifecycle operations failed."""

    def __init__(self, message: str, errors: tuple[BaseException, ...], *, cleanup_failed: bool = False):
        self.errors = errors
        self.cleanup_failed = cleanup_failed
        details = "; ".join(f"{type(error).__name__}: {error}" for error in errors)
        super().__init__(f"{message}: {details}")
        if errors:
            self.__cause__ = errors[0]


class Win32MouseInputSource:
    """WH_MOUSE_LL capture plus optional non-consuming global key chords.

    The callback only snapshots the native event, timestamps it, invokes the
    runtime's enqueue-only callback and returns the hook decision. Unsupported
    wheel/X-button events pass through. DPI awareness is set per hook thread to
    PER_MONITOR_AWARE_V2 when Windows provides the API.
    """

    def __init__(
        self,
        *,
        startup_timeout_s: float = 3.0,
        hotkey_enabled: bool = False,
        mouse_hook_enabled: bool = True,
        shortcut_callback: Optional[Callable[[str], None]] = None,
        display_cache=None,
    ) -> None:
        _require_windows()
        if startup_timeout_s <= 0:
            raise ValidationError("startup_timeout_s must be positive.")
        self.startup_timeout_s = startup_timeout_s
        self.hotkey_enabled = bool(hotkey_enabled)
        if not isinstance(mouse_hook_enabled, bool):
            raise ValidationError("mouse_hook_enabled must be bool.")
        if not mouse_hook_enabled and not self.hotkey_enabled:
            raise ValidationError("At least one Windows hook must be enabled.")
        if shortcut_callback is not None and not callable(shortcut_callback):
            raise ValidationError("shortcut_callback must be callable or None.")
        self.mouse_hook_enabled = mouse_hook_enabled
        self.shortcut_callback = shortcut_callback
        self._callback: Optional[Callable[[MouseIoEvent], bool]] = None
        self._thread: Optional[Thread] = None
        self._ready = Event()
        self._queue_ready = Event()
        self._stopped = Event()
        self._stop_requested = Event()
        self._state_changed = Condition()
        self._stop_lock = Lock()
        self._timing_lock = Lock()
        self._callback_ns = deque(maxlen=2048)
        self._startup_error: Optional[BaseException] = None
        self._thread_error: Optional[BaseException] = None
        self._shutdown_error: Optional[BaseException] = None
        self._startup_succeeded = False
        self._thread_id: Optional[int] = None
        self._sequence = 0
        self._pressed: set[str] = set()
        self._held_keys: set[int] = set()
        self.dpi_awareness_applied: Optional[bool] = None
        self.display_cache = display_cache

    def position_in_desktop(self, x: int, y: int) -> bool:
        """Check the immutable monitor snapshot without native calls on the hook."""
        topology = self.display_cache.snapshot if self.display_cache else None
        return topology is not None and topology.contains(x, y)

    @property
    def desktop_bounds(self):
        return self.display_cache.snapshot if self.display_cache else None

    @property
    def native_callback_durations_ns(self) -> tuple[int, ...]:
        with self._timing_lock:
            return tuple(self._callback_ns)

    @property
    def input_alive(self) -> bool:
        """Whether the native hook message thread is still running."""
        return bool(self._startup_succeeded and self._thread and self._thread.is_alive())

    def start(self, callback: Callable[[MouseIoEvent], bool]) -> None:
        if self._thread and self._thread.is_alive():
            if self._stop_requested.is_set():
                raise RuntimeError("The previous Windows hook thread is still shutting down.")
            return
        if self._shutdown_error is not None:
            raise RuntimeError(
                "Windows hook shutdown previously failed; refusing unsafe reinitialization."
            ) from self._shutdown_error
        if not callable(callback):
            raise ValidationError("callback must be callable.")
        self._callback = callback
        self._ready.clear()
        self._queue_ready.clear()
        self._stopped.clear()
        self._stop_requested.clear()
        self._startup_error = None
        self._thread_error = None
        self._shutdown_error = None
        self._startup_succeeded = False
        self._thread = Thread(target=self._message_thread, name="TremorShieldWin32Hooks", daemon=True)
        self._thread.start()
        if not self._ready.wait(self.startup_timeout_s):
            try:
                self.stop()
            except Exception as cleanup_error:
                raise TimeoutError(
                    "Timed out during hook startup; cleanup also failed: "
                    f"{cleanup_error}"
                ) from cleanup_error
            raise TimeoutError("Timed out during hook installation/message-loop readiness.")
        if self._startup_error is not None:
            error = self._startup_error
            try:
                self.stop()
            except Exception as cleanup_error:
                raise HookLifecycleError(
                    "Windows hook startup failed and cleanup did not complete",
                    (error, cleanup_error),
                ) from error
            raise OSError("Unable to install Windows low-level mouse/keyboard hooks.") from error
        if not self._startup_succeeded:
            self.stop()
            raise RuntimeError("Windows hook startup was cancelled before readiness.")

    def stop(self) -> None:
        with self._stop_lock:
            thread = self._thread
            if thread is None:
                if self._shutdown_error is not None:
                    raise self._shutdown_error
                return
            self._stop_requested.set()
            deadline = perf_counter() + self.startup_timeout_s + 2.0
            # During startup, wait for either a real message queue or thread
            # termination. The condition is notified by both transitions.
            with self._state_changed:
                while not self._queue_ready.is_set() and not self._stopped.is_set():
                    remaining = deadline - perf_counter()
                    if remaining <= 0:
                        break
                    self._state_changed.wait(remaining)
            post_error = None
            if self._queue_ready.is_set() and thread.is_alive() and self._thread_id is not None:
                user32 = ctypes.WinDLL("user32", use_last_error=True)
                user32.PostThreadMessageW.argtypes = (ctypes.c_uint32, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t)
                user32.PostThreadMessageW.restype = ctypes.c_int
                if not user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0) and self._thread.is_alive():
                    post_error = ctypes.WinError(ctypes.get_last_error())
            thread.join(timeout=max(0.0, deadline - perf_counter()))
            if thread.is_alive():
                stage = "message queue initialization" if not self._queue_ready.is_set() else "hook thread termination"
                error = TimeoutError(f"Timed out waiting for {stage} during Windows hook shutdown.")
                self._shutdown_error = error
                raise error from post_error
            self._thread = None
            self._thread_id = None
            if post_error is not None:
                errors = [post_error]
                if self._thread_error is not None:
                    errors.insert(0, self._thread_error)
                self._shutdown_error = HookLifecycleError("Windows hook shutdown failed", tuple(errors))
                raise self._shutdown_error
            # Startup failures are reported by start(); shutdown errors after a
            # successful start must be reported to the runtime caller.
            if (
                not self._startup_succeeded
                and isinstance(self._thread_error, HookLifecycleError)
                and self._thread_error.cleanup_failed
            ):
                self._shutdown_error = self._thread_error
                raise self._shutdown_error
            if self._startup_succeeded and self._thread_error is not None:
                self._shutdown_error = self._thread_error
                raise self._shutdown_error

    def _message_thread(self) -> None:
        try:
            self._install_hooks_and_pump()
        except BaseException as exc:
            self._thread_error = exc
            self._startup_error = exc
        finally:
            self._stopped.set()
            self._ready.set()
            with self._state_changed:
                self._state_changed.notify_all()

    def _install_hooks_and_pump(self) -> None:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._thread_id = int(kernel32.GetCurrentThreadId())
        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

        class MSG(ctypes.Structure):
            _fields_ = [
                ("hwnd", ctypes.c_void_p), ("message", ctypes.c_uint),
                ("wParam", ctypes.c_size_t), ("lParam", ctypes.c_ssize_t),
                ("time", ctypes.c_uint32), ("pt", POINT), ("lPrivate", ctypes.c_uint32),
            ]

        user32.PeekMessageW.argtypes = (ctypes.POINTER(MSG), ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint)
        user32.PeekMessageW.restype = ctypes.c_int
        user32.GetMessageW.argtypes = (ctypes.POINTER(MSG), ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint)
        user32.GetMessageW.restype = ctypes.c_int
        user32.TranslateMessage.argtypes = (ctypes.POINTER(MSG),)
        user32.DispatchMessageW.argtypes = (ctypes.POINTER(MSG),)
        message = MSG()
        # Force creation of the thread's queue before anyone can post WM_QUIT.
        user32.PeekMessageW(ctypes.byref(message), None, 0, 0, 0)
        self._queue_ready.set()
        with self._state_changed:
            self._state_changed.notify_all()
        if self._stop_requested.is_set():
            return
        if self.mouse_hook_enabled:
            awareness = getattr(user32, "SetThreadDpiAwarenessContext", None)
            if awareness is None:
                self.dpi_awareness_applied = False
                raise OSError("Per-monitor DPI awareness API is unavailable; refusing ambiguous coordinates.")
            awareness.argtypes = (ctypes.c_void_p,)
            awareness.restype = ctypes.c_void_p
            try:
                _enter_per_monitor_v2(awareness)
            except OSError:
                self.dpi_awareness_applied = False
                raise
            self.dpi_awareness_applied = True

        class MSLLHOOKSTRUCT(ctypes.Structure):
            _fields_ = [
                ("pt", POINT), ("mouseData", ctypes.c_uint32), ("flags", ctypes.c_uint32),
                ("time", ctypes.c_uint32), ("dwExtraInfo", ctypes.c_size_t),
            ]

        class KBDLLHOOKSTRUCT(ctypes.Structure):
            _fields_ = [
                ("vkCode", ctypes.c_uint32), ("scanCode", ctypes.c_uint32),
                ("flags", ctypes.c_uint32), ("time", ctypes.c_uint32),
                ("dwExtraInfo", ctypes.c_size_t),
            ]

        HOOKPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, ctypes.c_size_t, ctypes.c_void_p)
        user32.SetWindowsHookExW.argtypes = (ctypes.c_int, HOOKPROC, ctypes.c_void_p, ctypes.c_uint32)
        user32.SetWindowsHookExW.restype = ctypes.c_void_p
        user32.CallNextHookEx.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_size_t, ctypes.c_void_p)
        user32.CallNextHookEx.restype = ctypes.c_ssize_t
        user32.UnhookWindowsHookEx.argtypes = (ctypes.c_void_p,)
        user32.UnhookWindowsHookEx.restype = ctypes.c_int
        kernel32.GetModuleHandleW.argtypes = (ctypes.c_wchar_p,)
        kernel32.GetModuleHandleW.restype = ctypes.c_void_p

        def mouse_callback(code, wparam, lparam):
            started_ns = perf_counter_ns()
            try:
                if code < 0:
                    return user32.CallNextHookEx(None, code, wparam, lparam)
                native = ctypes.cast(lparam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
                if native.flags & (LLMHF_INJECTED | LLMHF_LOWER_IL_INJECTED):
                    event = self._event_from_native(wparam, native, injected=True)
                    if event is not None and self._callback:
                        self._callback(event)
                    return user32.CallNextHookEx(None, code, wparam, lparam)
                event = self._event_from_native(wparam, native, injected=False)
                if event is None or self._callback is None:
                    return user32.CallNextHookEx(None, code, wparam, lparam)
                consumed = self._callback(event)
                return 1 if consumed else user32.CallNextHookEx(None, code, wparam, lparam)
            finally:
                with self._timing_lock:
                    self._callback_ns.append(perf_counter_ns() - started_ns)

        def keyboard_callback(code, wparam, lparam):
            if code >= 0 and self.hotkey_enabled and wparam in (
                WM_KEYDOWN, WM_SYSKEYDOWN, WM_KEYUP, WM_SYSKEYUP,
            ):
                native = ctypes.cast(lparam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                try:
                    vk_code = int(native.vkCode)
                    key_up = wparam in (WM_KEYUP, WM_SYSKEYUP) or bool(native.flags & 0x80)
                    injected = bool(native.flags & LLKHF_INJECTED)
                    is_chord_key = not key_up and not injected and vk_code in (VK_S, VK_D)
                    action = self.process_keyboard_event(
                        vk_code,
                        key_up=key_up,
                        injected=injected,
                        control_down=any(
                            user32.GetAsyncKeyState(key) & 0x8000
                            for key in (VK_CONTROL, VK_LCONTROL, VK_RCONTROL)
                        ) if is_chord_key else False,
                        alt_down=any(
                            user32.GetAsyncKeyState(key) & 0x8000
                            for key in (VK_MENU, VK_LMENU, VK_RMENU)
                        ) if is_chord_key else False,
                    )
                except Exception:
                    # A diagnostic/input-state problem must never block typing.
                    return user32.CallNextHookEx(None, code, wparam, lparam)
                if action is not None:
                    if self.shortcut_callback is not None:
                        try:
                            self.shortcut_callback(action)
                        except Exception:
                            # Never let client code interrupt the global hook chain.
                            pass
            return user32.CallNextHookEx(None, code, wparam, lparam)

        mouse_proc, keyboard_proc = HOOKPROC(mouse_callback), HOOKPROC(keyboard_callback)
        module = kernel32.GetModuleHandleW(None)
        mouse_hook = None
        keyboard_hook = None
        primary_error = None
        try:
            if self.mouse_hook_enabled:
                mouse_hook = user32.SetWindowsHookExW(WH_MOUSE_LL, mouse_proc, module, 0)
                if not mouse_hook:
                    raise ctypes.WinError(ctypes.get_last_error())
            if self.hotkey_enabled:
                keyboard_hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, keyboard_proc, module, 0)
                if not keyboard_hook:
                    raise ctypes.WinError(ctypes.get_last_error())
            if self._stop_requested.is_set():
                return
            # Installation plus queue creation means stop() can always post.
            # Readiness is not signaled until both hooks are safely owned here.
            self._startup_succeeded = True
            self._ready.set()
            while True:
                message_status = user32.GetMessageW(ctypes.byref(message), None, 0, 0)
                if message_status == 0:
                    break
                if message_status < 0:
                    raise ctypes.WinError(ctypes.get_last_error())
                user32.TranslateMessage(ctypes.byref(message))
                user32.DispatchMessageW(ctypes.byref(message))
        except BaseException as exc:
            primary_error = exc
        finally:
            try:
                _uninstall_hooks(user32, keyboard_hook, mouse_hook)
            except BaseException as cleanup_error:
                errors = (primary_error, cleanup_error) if primary_error is not None else (cleanup_error,)
                raise HookLifecycleError(
                    "Windows hook message thread failed during cleanup",
                    errors,
                    cleanup_failed=True,
                ) from primary_error
        if primary_error is not None:
            raise primary_error

    def process_keyboard_event(
        self,
        vk_code: int,
        *,
        key_up: bool,
        injected: bool = False,
        control_down: bool = False,
        alt_down: bool = False,
    ) -> Optional[str]:
        """Return a global action only for the first down edge of its chord."""
        if injected:
            return None
        vk_code = int(vk_code)
        if key_up:
            self._held_keys.discard(vk_code)
            return None
        if vk_code in self._held_keys:
            return None  # Ignore auto-repeat until a matching key-up arrives.
        self._held_keys.add(vk_code)
        if not control_down and not any(key in self._held_keys for key in _CONTROL_KEYS):
            return None
        if not alt_down and not any(key in self._held_keys for key in _ALT_KEYS):
            return None
        return {VK_S: "activate", VK_D: "deactivate"}.get(vk_code)

    def _event_from_native(self, message: int, native, *, injected: bool) -> Optional[MouseIoEvent]:
        mapping = {
            WM_MOUSEMOVE: "move",
            WM_LBUTTONDOWN: "left_down", WM_LBUTTONUP: "left_up",
            WM_RBUTTONDOWN: "right_down", WM_RBUTTONUP: "right_up",
            WM_MBUTTONDOWN: "middle_down", WM_MBUTTONUP: "middle_up",
        }
        kind = mapping.get(message)
        if kind is None:
            return None  # wheel and X buttons remain native/pass-through
        button = {
            "left_down": ("left", True), "left_up": ("left", False),
            "right_down": ("right", True), "right_up": ("right", False),
            "middle_down": ("middle", True), "middle_up": ("middle", False),
        }.get(kind)
        if not injected and button:
            name, down = button
            if down:
                self._pressed.add(name)
            else:
                self._pressed.discard(name)
        self._sequence += 1
        return MouseIoEvent(
            timestamp_s=perf_counter(),
            x_px=int(native.pt.x),
            y_px=int(native.pt.y),
            sequence=self._sequence,
            kind=kind,
            buttons=frozenset(self._pressed),
            injected=injected,
            extra_info=int(native.dwExtraInfo),
        )


class Win32GlobalKeyboardShortcutSource:
    """Own one global keyboard hook without starting mouse capture/output."""

    def __init__(self, callback: Callable[[str], None], *, startup_timeout_s: float = 3.0) -> None:
        if not callable(callback):
            raise ValidationError("callback must be callable.")
        self._source = Win32MouseInputSource(
            startup_timeout_s=startup_timeout_s,
            hotkey_enabled=True,
            mouse_hook_enabled=False,
            shortcut_callback=callback,
        )

    def start(self) -> None:
        self._source.start(lambda _event: False)

    def stop(self) -> None:
        self._source.stop()


class Win32CursorOutput:
    """SendInput writer targeting signed virtual-screen physical pixels."""

    def __init__(self, display_cache=None) -> None:
        _require_windows()
        self.display_cache = display_cache
        class MOUSEINPUT(ctypes.Structure):
            _fields_ = [
                ("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", ctypes.c_uint32),
                ("dwFlags", ctypes.c_uint32), ("time", ctypes.c_uint32), ("dwExtraInfo", ctypes.c_size_t),
            ]
        class INPUT_UNION(ctypes.Union):
            _fields_ = [("mi", MOUSEINPUT), ("padding", ctypes.c_byte * ctypes.sizeof(MOUSEINPUT))]
        class INPUT(ctypes.Structure):
            _anonymous_ = ("payload",)
            _fields_ = [("type", ctypes.c_uint32), ("payload", INPUT_UNION)]
        self._INPUT = INPUT
        self._user32 = ctypes.WinDLL("user32", use_last_error=True)
        self._user32.SendInput.argtypes = (ctypes.c_uint, ctypes.POINTER(INPUT), ctypes.c_int)
        self._user32.SendInput.restype = ctypes.c_uint
        self._user32.GetSystemMetrics.argtypes = (ctypes.c_int,)
        self._user32.GetSystemMetrics.restype = ctypes.c_int
        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
        self._point_type = POINT
        self._user32.MonitorFromPoint.argtypes = [POINT, ctypes.c_uint32]
        self._user32.MonitorFromPoint.restype = ctypes.c_void_p
        self._set_thread_dpi = getattr(self._user32, "SetThreadDpiAwarenessContext", None)
        if self._set_thread_dpi is None:
            raise OSError("Per-monitor DPI awareness API is unavailable; refusing ambiguous output coordinates.")
        if self._set_thread_dpi is not None:
            self._set_thread_dpi.argtypes = (ctypes.c_void_p,)
            self._set_thread_dpi.restype = ctypes.c_void_p

    def move_to(self, x_px: int, y_px: int) -> None:
        self._move_to(x_px, y_px)

    def move_filtered_to(self, x_px: int, y_px: int, raw_x: int, raw_y: int) -> None:
        self._move_to(x_px, y_px, raw=(raw_x, raw_y))

    def move_filtered_timed(self, x_px, y_px, raw_x, raw_y, timings):
        self._move_to(x_px, y_px, raw=(raw_x, raw_y), timings=timings)

    def _move_to(self, x_px: int, y_px: int, raw=None, timings=None) -> None:
        started = perf_counter_ns() if timings is not None else None
        previous = _enter_per_monitor_v2(self._set_thread_dpi)
        try:
            topology = self.display_cache.snapshot if self.display_cache else None
            if topology is None:
                raise DisplayGeometryUnavailable("Display geometry is unavailable.")
            desktop = self._virtual_desktop()
            if desktop != topology.virtual:
                self.display_cache.invalidate()
                raise DisplayGeometryUnavailable("Virtual desktop changed before output.")
            if raw is not None and (not topology.contains(*raw) or not self._user32.MonitorFromPoint(
                    self._point_type(*raw), 0)):
                self.display_cache.invalidate()
                raise DisplayGeometryUnavailable("Raw position no longer belongs to an active monitor.")
            topology.require_point(x_px, y_px)
            # Cheap live check also catches monitor rearrangements with the same
            # virtual rectangle between background topology refreshes.
            if not self._user32.MonitorFromPoint(self._point_type(x_px, y_px), 0):
                self.display_cache.invalidate()
                raise DisplayGeometryUnavailable("Monitor layout changed before output.")
            x_abs, y_abs = screen_to_virtual_absolute(x_px, y_px, desktop)
            if timings is not None:
                timings["coordinate_validation_ms"] = (perf_counter_ns() - started) / 1e6
                started = perf_counter_ns()
            self._send(x_abs, y_abs, MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK)
            if timings is not None:
                timings["send_input_ms"] = (perf_counter_ns() - started) / 1e6
        finally:
            if previous:
                self._set_thread_dpi(previous)

    def button_event(self, kind: str) -> None:
        mapping = {
            "left_down": MOUSEEVENTF_LEFTDOWN, "left_up": MOUSEEVENTF_LEFTUP,
            "right_down": MOUSEEVENTF_RIGHTDOWN, "right_up": MOUSEEVENTF_RIGHTUP,
            "middle_down": MOUSEEVENTF_MIDDLEDOWN, "middle_up": MOUSEEVENTF_MIDDLEUP,
            "x1_down": MOUSEEVENTF_XDOWN, "x1_up": MOUSEEVENTF_XUP,
            "x2_down": MOUSEEVENTF_XDOWN, "x2_up": MOUSEEVENTF_XUP,
        }
        if kind not in mapping:
            raise ValidationError(f"Unsupported button event: {kind!r}.")
        data = 1 if kind.startswith("x1_") else 2 if kind.startswith("x2_") else 0
        self._send(0, 0, mapping[kind], data)

    def _virtual_desktop(self) -> VirtualDesktop:
        # SM_X/Y/CX/CYVIRTUALSCREEN. Signed origin preserves left/above displays.
        left = self._user32.GetSystemMetrics(76)
        top = self._user32.GetSystemMetrics(77)
        width = self._user32.GetSystemMetrics(78)
        height = self._user32.GetSystemMetrics(79)
        return VirtualDesktop(left, top, width, height)

    def _send(self, x: int, y: int, flags: int, data: int = 0) -> None:
        event = self._INPUT()
        event.type = INPUT_MOUSE
        event.mi.dx = x
        event.mi.dy = y
        event.mi.mouseData = data
        event.mi.dwFlags = flags
        event.mi.time = 0
        event.mi.dwExtraInfo = INJECTION_TAG
        sent = self._user32.SendInput(1, ctypes.byref(event), ctypes.sizeof(self._INPUT))
        if sent != 1:
            raise ctypes.WinError(ctypes.get_last_error())


class _DisplayAwareMouseSource(Win32MouseInputSource):
    def start(self, callback):
        self.display_cache.start()
        try:
            super().start(callback)
        except BaseException:
            self.display_cache.stop()
            raise

    def stop(self):
        try:
            super().stop()
        finally:
            self.display_cache.stop()


def create_win32_runtime(pipeline, parameters: FilterParameters, **runtime_options) -> MouseIoRuntime:
    """Assemble the optional native capture/output around the existing pipeline."""
    cache = DisplayTopologyCache()
    return MouseIoRuntime(
        _DisplayAwareMouseSource(hotkey_enabled=runtime_options.pop("hotkey_enabled", False), display_cache=cache),
        Win32CursorOutput(cache),
        pipeline,
        parameters,
        **runtime_options,
    )


def _require_windows() -> None:
    if os.name != "nt":
        raise OSError("Win32 mouse adapters are available only on Windows.")


def _enter_per_monitor_v2(setter):
    """Set the calling thread to PMv2 and return its prior context handle."""
    if setter is None:
        raise OSError("Per-monitor DPI awareness API is unavailable; refusing ambiguous coordinates.")
    previous = setter(ctypes.c_void_p(-4))  # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2
    if not previous:
        win_error = getattr(ctypes, "WinError", None)
        if callable(win_error):
            raise win_error(ctypes.get_last_error())
        raise OSError("Unable to establish per-monitor-v2 DPI awareness for this thread.")
    return previous


def _uninstall_hooks(user32, keyboard_hook, mouse_hook) -> None:
    """Attempt both unhooks and surface API failures to the lifecycle owner."""
    failures = []
    if keyboard_hook:
        try:
            if not user32.UnhookWindowsHookEx(keyboard_hook):
                failures.append(ctypes.WinError(ctypes.get_last_error()))
        except BaseException as exc:
            failures.append(exc)
    if mouse_hook:
        try:
            if not user32.UnhookWindowsHookEx(mouse_hook):
                failures.append(ctypes.WinError(ctypes.get_last_error()))
        except BaseException as exc:
            failures.append(exc)
    if failures:
        raise HookLifecycleError(
            "One or more Windows hooks could not be uninstalled",
            tuple(failures),
            cleanup_failed=True,
        )
