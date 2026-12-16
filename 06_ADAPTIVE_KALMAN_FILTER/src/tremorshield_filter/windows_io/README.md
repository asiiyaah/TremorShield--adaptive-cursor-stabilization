# Phase 06 Windows I/O prototype

Status: prototype code and portable mock tests implemented; **native interactive Windows behavior is NOT VERIFIED**. The normal package and portable tests do not install hooks or move the cursor. No desktop UI, installer, ML inference or production deployment is included.

## API selection

The native adapter uses only Python `ctypes` and Windows APIs:

- `SetWindowsHookExW(WH_MOUSE_LL)` captures mouse moves and left/right/middle button transitions. An optional low-level keyboard hook reports non-consuming key chords to its owner. Wheel and X-button events pass through unchanged.
- `SendInput` injects filtered virtual-desktop movement and replayed button transitions. `dwExtraInfo` carries a TremorShield tag; low-level injected flags and the tag both prevent feedback into the processing queue.
- `GetSystemMetrics(SM_X/Y/CX/CYVIRTUALSCREEN)` obtains the signed virtual-screen rectangle. Coordinates are not clamped to the primary display.
- `SetThreadDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2)` is required on both the hook and output worker threads. The adapter refuses to start if this API/context is unavailable. PMv2 is documented from Windows 10 version 1703; this repository currently states a conservative 1803+ target floor, pending a release compatibility decision. This does not prove DPI behavior on every hardware/remote-desktop topology.

`WH_MOUSE_LL` is installed with a null target thread ID, so the hook observes ordinary desktop mouse input across foreground application changes; the runtime has no foreground-window or application-specific filtering. The dashboard controls this global mouse path and is not its boundary. Keyboard shortcuts pass key events onward and do not alter normal typing. The desktop application owns one keyboard hook for Ctrl+Alt+S (ON) and Ctrl+Alt+D (OFF); it does not register an emergency-bypass shortcut. This is the implementation scope, not a claim of native verification on every Windows configuration. Secure desktops (including UAC prompts and the lock screen), other sessions, integrity-level boundaries, remote desktop, and application-specific input restrictions may prevent hooks or injected output from working as expected. Use the visible emergency bypass if input behavior is uncertain.

No external Windows package is added. `win32.py` is imported/constructed explicitly; importing `tremorshield_filter` or `windows_io` on non-Windows systems does not load Windows DLLs.

## Coordinates

The native hook's signed `MSLLHOOKSTRUCT.pt` coordinates are treated as per-monitor-aware physical screen pixels. The hook and output worker request `DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2` using `SetThreadDpiAwarenessContext`; startup refuses to proceed when the API/context is unavailable. `Win32CursorOutput` queries the current virtual-screen bounding rectangle with `GetSystemMetrics(SM_X/Y/CX/CYVIRTUALSCREEN)` on every movement output, rather than storing the current laptop/display dimensions. The rectangle spans displays left of/above the primary display (negative origins) and may include empty gaps between monitors. `SendInput` receives absolute virtual-desktop coordinates:

```text
round_half_up((screen_coordinate - virtual_origin) * 65535 / (extent - 1))
```

Values outside the virtual rectangle raise an error and cause runtime bypass; they are not clamped. Browser `clientX/clientY` are never converted implicitly. The current adapter does not enumerate individual monitor rectangles, query which monitor is primary, query each monitor's scale factor, or subscribe to display-change notifications. Its transform only needs the overall virtual rectangle. Windows provides [EnumDisplayMonitors](https://learn.microsoft.com/en-us/windows/desktop/api/winuser/nf-winuser-enumdisplaymonitors) and [GetMonitorInfo](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getmonitorinfo) for per-monitor bounds/primary metadata; [GetSystemMetrics virtual-screen values](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getsystemmetrics) are the current bounding-rectangle source. Metrics refresh on each output movement, but a topology change between input capture and output can still make an in-range coordinate refer to a different layout. Mixed-DPI, rotation, hot-plug, RDP and unusual monitor arrangements have not been verified natively; per-monitor-v2 awareness is a requested thread mode, not evidence that every driver/Windows topology yields the assumed physical coordinates.

The portable tests use synthetic virtual rectangles for single-size, negative-origin, left/above/right/stacked-style layout bounds and mock `GetSystemMetrics` changing between calls. These exercise transform arithmetic and refresh behavior, not real monitor enumeration or DPI scaling.

The current desktop runtime uses a `ContextAwareAdaptiveFilter`, but its provider is an empty scripted provider. When no valid context arrives, the policy falls back to motion-feature analysis. There is no live ML context prediction or Windows UI Automation semantic provider wired into the mouse worker. Adding UI Automation would require a separately bounded asynchronous provider; neither hook callback nor worker may wait on app UI or inference. Available input-only signals cannot reliably determine whether motion is navigation, precision selection, or dragging in every third-party application.

## Lifecycle and controlled activation

```python
from tremorshield_filter import ContextAwareAdaptiveFilter, ParameterPolicy, ScriptedContextProvider
from tremorshield_filter.experiments import default_stage2_parameters
from tremorshield_filter.windows_io.win32 import create_win32_runtime

pipeline = ContextAwareAdaptiveFilter(ScriptedContextProvider(), ParameterPolicy())
runtime = create_win32_runtime(pipeline, default_stage2_parameters())
runtime.start()       # hooks install, filter remains disabled
runtime.enable()      # explicitly intercept mouse move and L/R/M transitions
runtime.disable()     # immediate bypass; future native events pass through
# The desktop application owns the global ON/OFF keyboard shortcut hook.
runtime.stop()        # fail open, unregister hooks, drain worker
```

The service has no UI; callers must explicitly enable only in a controlled test. `enable()` is rejected before successful startup, resets a stateful pipeline, and requires any bypass queue/worker activity to drain first. Hook/output initialization failure leaves interception disabled. Emergency bypass is serialized against the short output call so no filtered output can occur after bypass returns; it does not wait for filter computation to finish. Shutdown first bypasses, unhooks input, then drains intercepted entries using the latest known raw coordinate and reconciles button state. A worker shutdown timeout is reported in `shutdown_clean`/the return value.

The hook thread explicitly creates its Windows message queue with `PeekMessageW` and signals queue readiness before startup can complete. Startup success is signaled only after hook installation; stop requested during startup waits for queue readiness or thread termination, then posts `WM_QUIT`. Startup/shutdown timeouts identify the stage. The hook handles are always uninstalled in `finally`, both handles are attempted even if one unhook fails, and a successful stop joins the hook thread. Portable mocked lifecycle tests exercise these synchronization and cleanup branches; they do not prove Windows API behavior.

## Queue, transitions and fail-open behavior

The queue has a fixed capacity (default 512 events). Adjacent move events coalesce to the latest position; button events are separators and are not silently removed. At capacity, adjacent movement runs may be compacted. If the new event still cannot fit, the callback returns “not consumed,” allowing Windows to process that event, increments overflow diagnostics, and disables filtering. Input timestamps and sequence numbers must increase strictly; out-of-order input fails open and latches bypass. An out-of-order movement is consumed and dropped so its stale coordinates cannot rewind the cursor; an out-of-order button transition passes through to preserve button state, while its coordinates do not replace the last ordered position. A second sequence check protects the worker boundary. Samples are checked for age both before and after filter computation. On bypass, queued moves use the latest ordered native position, never older queued coordinates. Queued button transitions reconcile to the latest observed button state rather than replaying a stale click. This preserves final up/down state where output succeeds but can cancel a click; rejected/cancelled transitions and movement coalescing are counted and must be reviewed in diagnostics.

Stale queue age, filter update time above configured limits, processing errors, and output errors enter bypass. A stale queued event never writes its old position: recovery uses the latest observed raw coordinate. An output API exception latches `output_faulted`, disables filtering, records the error, attempts one raw-coordinate restoration, and attempts to release buttons that may have been synthetically held. Diagnostics separately count successful/failed raw restoration, output failures, dropped queued records, cancelled transitions, and uncertain button state. A failed raw call is never reported as restored. After output failure the worker discards the remaining intercepted queue without further output attempts; future native input passes through the still-installed hook. Reactivation requires `enable(acknowledge_output_recovery=True)` after the backlog drains; if synthetic button state remains uncertain, the current runtime refuses reactivation. A raw restore or button release may itself fail, so the current swallowed input event and mouse-button state cannot be guaranteed recoverable. Injected events pass through without entering the worker queue.

## Diagnostics and verification status

`MouseIoRuntime.diagnostics()` reports hook callback duration (native total when using Win32 source; callback handler duration for mocks), queue wait, filter processing, input-to-output latency, current/maximum depth, capacity, overflow, coalesced/rejected movement, rejected/cancelled transitions, stale and out-of-order events, processing delays, out-of-bounds filtered-prediction fallbacks, output fault/error, raw-restoration success/failure, records dropped after output fault, uncertain button state, worker state and shutdown status.

If a filtered prediction falls outside the current virtual desktop while the captured raw cursor position remains valid, the worker sends that latest raw position through the same output bounds validation for that sample. This is not coordinate clamping. Such samples are counted as `coordinate_fallback_count`; if the raw position also fails validation or native output fails, the existing output-fault latch, pass-through behavior, and explicit recovery requirement still apply.

One mock-path timing run on Windows 10.0.22631.0 / CPython 3.11 used 120 events at 200 Hz, the actual `ContextAwareAdaptiveFilter`, and mocked source/output. All 120 outputs completed: callback mean/max `39.65/193.6 µs`, queue wait mean `0.1114 ms`, filter mean `2.0239 ms`, input-to-output mean/max `2.2007/13.8473 ms`, maximum queue depth 1, zero overflow/coalesced/stale/delay events. These timings exclude native hook dispatch and `SendInput`; they are one local mock run and not a Windows hardware latency claim.

`tests/test_windows_io_core.py` covers portable runtime and coordinate behavior; `tests/test_system_adaptability.py` exercises adaptive filtering with synthetic 60, 125, 500 Hz and irregular sampling; `tests/test_win32_lifecycle.py` exercises mocked hook lifecycle coordination, cleanup and fail-closed DPI setup. New runtime mocks cover partial/rejected output, explicit fault recovery, stale samples, out-of-order sequence and stale movement dropping, bypass during a blocked filter, transition reconciliation, and shutdown during failure recovery. `tests_windows/test_win32_native.py` is a passive install/uninstall smoke test and remains opt-in. The full portable suite passed 96 tests with CPython 3.12.14. Native hook/output tests were not run. All output-failure paths here use mocks; hook callback semantics, actual DPI virtualization, `SendInput` delivery, hotkey response and hardware latency remain **NOT VERIFIED**. Raw restoration after a native output failure is best-effort, not guaranteed.
