"""Benchmark the existing filters and portable runtime with simulated output only.

Run from the repository with the shared .venv. Each configuration gets a fresh
process so BLAS settings never change the desktop application's environment.
"""
import argparse
import collections
import gc
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / '06_ADAPTIVE_KALMAN_FILTER/src'),
                str(ROOT / '07_DESKTOP_APPLICATION/src')]


def summary(values, milliseconds=True):
    a = sorted(values)
    if not a:
        return {}
    return {**{name: round(a[min(len(a)-1, int((len(a)-1)*q))], 4)
               for name, q in [('median', .5), ('p95', .95), ('p99', .99), ('p99.9', .999)]},
            'max': round(a[-1], 4), 'count': len(a),
            **({'over_25ms': sum(x > 25 for x in a)} if milliseconds else {})}


def child(args):
    from tremorshield_desktop.runtime_factory import DesktopFilterPipeline, DEFAULT_FILTER_PARAMETERS
    from tremorshield_filter.filters.adaptive_kalman import AdaptiveKalmanFilter
    from tremorshield_filter.types import MouseSample
    from tremorshield_filter.windows_io import MouseIoRuntime, MouseIoEvent
    from tremorshield_filter.windows_io.motion_trace import MotionTrace
    from threadpoolctl import threadpool_info

    params = DEFAULT_FILTER_PARAMETERS
    durations, cpu, cycles, gc_pauses, slow = [], [], [], [], []
    gc_starts = {}
    def gc_probe(phase, info):
        key = threading.get_ident()
        if phase == 'start':
            gc_starts[key] = time.perf_counter_ns()
        else:
            start = gc_starts.pop(key, None)
            if start is not None:
                end = time.perf_counter_ns()
                gc_pauses.append((key, start, end))
    cycle_reader = None
    if args.probe and sys.platform == 'win32':
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.GetCurrentThread.restype = wintypes.HANDLE
        kernel.QueryThreadCycleTime.argtypes = [wintypes.HANDLE, ctypes.POINTER(ctypes.c_ulonglong)]
        kernel.QueryThreadCycleTime.restype = wintypes.BOOL
        handle = kernel.GetCurrentThread()
        counter = ctypes.c_ulonglong()
        def cycle_reader():
            if not kernel.QueryThreadCycleTime(handle, ctypes.byref(counter)):
                raise ctypes.WinError(ctypes.get_last_error())
            return counter.value
    if args.probe:
        gc.callbacks.append(gc_probe)

    class Source:
        def start(self, callback): self.callback = callback
        def stop(self): pass
    class Output:
        def __init__(self): self.done = threading.Event()
        def move_to(self, x, y): self.done.set()
        def button_event(self, kind): self.done.set()
    class MemoryTrace(MotionTrace):
        def dump(self): pass
    def measure(fn, sample):
        if args.probe:
            c = time.thread_time_ns()
            cyc = cycle_reader() if cycle_reader else None
        start = time.perf_counter_ns()
        result = fn(sample, params)
        end = time.perf_counter_ns()
        elapsed = (end-start)/1e6
        durations.append(elapsed)
        if args.probe:
            cpu_ms = (time.thread_time_ns()-c)/1e6
            cycle_delta = cycle_reader()-cyc if cycle_reader else None
            cpu.append(cpu_ms)
            if cycle_delta is not None: cycles.append(cycle_delta)
            if elapsed > 10:
                overlap = sum(max(0, min(end, b)-max(start, a)) for _, a, b in gc_pauses) / 1e6
                slow.append({'index': len(durations)-1, 'wall_ms': round(elapsed, 3),
                             'cpu_ms': cpu_ms, 'cycles': cycle_delta, 'gc_overlap_ms': round(overlap, 3)})
        return result
    class MeasuredPipeline:
        def __init__(self): self.inner = DesktopFilterPipeline('context_aware')
        def reset(self): self.inner.reset()
        def resynchronize_motion(self): self.inner.resynchronize_motion()
        def motion_debug_state(self): return self.inner.motion_debug_state()
        def update_timed(self, sample, parameters, timings):
            return measure(lambda s, p: self.inner.update_timed(s, p, timings), sample)
        def update_detailed(self, sample, parameters, timings, details):
            return measure(lambda s, p: self.inner.update_detailed(s, p, timings, details), sample)
        def update(self, sample, parameters):
            return measure(self.inner.update, sample)

    runtime = None
    error = []
    health_ticks = [0]
    controller = None
    bypass = None
    def run():
        nonlocal runtime, controller, bypass
        try:
            if args.scenario in ('isolated', 'pipeline'):
                obj = AdaptiveKalmanFilter() if args.scenario == 'isolated' else DesktopFilterPipeline('context_aware')
                for i in range(args.count):
                    measure(obj.update, MouseSample(100+i*.008, 500+(i%200)*.5, 300, i))
            else:
                from tremorshield_desktop.runtime_controller import RuntimeController
                source, output = Source(), Output()
                trace = MemoryTrace('unused') if args.trace else None
                runtime = MouseIoRuntime(source, output, MeasuredPipeline(), params, motion_trace=trace,
                                         max_sample_age_s=10)
                controller = RuntimeController(lambda: runtime)
                controller.activate()
                base = time.perf_counter()+.01
                for i in range(args.count):
                    output.done.clear()
                    source.callback(MouseIoEvent(base+i*.008, 500+int((i%200)*.5), 300, i+1, 'move'))
                    if not output.done.wait(5): raise RuntimeError('simulated output timed out')
                    if not runtime.enabled: break
        except Exception as exc:
            error.append(repr(exc))
        finally:
            if runtime: bypass = runtime.diagnostics().bypass_reason
            if controller: controller.close()
            if args.probe and gc_probe in gc.callbacks: gc.callbacks.remove(gc_probe)

    if args.desktop:
        from PySide6.QtCore import QCoreApplication, QTimer
        app = QCoreApplication([])
        worker = threading.Thread(target=run)
        timer = QTimer()
        def tick():
            health_ticks[0] += 1
            if controller: controller.refresh_health()
            if not worker.is_alive(): app.quit()
        timer.timeout.connect(tick)
        timer.start(50)
        worker.start()
        app.exec()
        worker.join()
    else:
        run()
    print(json.dumps({'scenario': args.scenario, 'trace': args.trace, 'desktop': args.desktop,
                      'probe': args.probe, 'blas': threadpool_info(), 'wall_ms': summary(durations),
                      'thread_cpu_ms': summary(cpu), 'thread_cycles': summary(cycles, False),
                      'gc_pauses_ms': summary([(b-a)/1e6 for _, a, b in gc_pauses]), 'slow_events': slow,
                      'health_ticks': health_ticks[0],
                      'bypass': bypass, 'errors': error}))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--count', type=int, default=10000)
    p.add_argument('--child', action='store_true')
    p.add_argument('--scenario', choices=['isolated', 'pipeline', 'runtime'], default='runtime')
    p.add_argument('--trace', action='store_true')
    p.add_argument('--desktop', action='store_true')
    p.add_argument('--probe', action='store_true')
    args = p.parse_args()
    if args.child:
        child(args)
        return
    cases = [('isolated', False, False, False, 1), ('pipeline', False, False, False, 1),
             ('runtime', False, False, False, 1), ('runtime', True, False, False, 1),
             ('runtime', False, True, False, 1), ('runtime', True, True, False, 1),
             ('runtime', False, True, True, 1), ('runtime', False, True, True, 4)]
    for scenario, trace, desktop, probe, threads in cases:
        env = dict(os.environ, OPENBLAS_NUM_THREADS=str(threads), OMP_NUM_THREADS=str(threads),
                   MKL_NUM_THREADS=str(threads))
        cmd = [sys.executable, '-B', __file__, '--child', '--count', str(args.count), '--scenario', scenario]
        for flag, value in [('--trace', trace), ('--desktop', desktop), ('--probe', probe)]:
            if value: cmd.append(flag)
        subprocess.run(cmd, env=env, check=True)


if __name__ == '__main__':
    main()
