"""The one measure of the tests that time something (0.13.0): input eight times
as long may take at most 24 times as long. js/test/support.js has the same for
the port. Not a test file itself.

A limit in seconds says how fast the machine is, and fails on a busy one. A
ratio does not depend on the machine: work that grows with the length of its
input takes eight times as long, quadratic work 64 times. The pair is that far
apart because a long text may not fit in the cache of the processor where a
short one does. The time is that of the processor, where the clock for it is
fine enough, so that what else runs does not count. Both sizes are timed in
turn, and the shortest run of each counts: at least three runs, and more, up to
twelve, while the ratio is too large.

A short time says little: one interruption is as long. So where the ratio is too
large, that alone fails nothing (0.17.0). The same work is done over and over in
one measure, for both sizes as many times, until the shorter of the two takes
more than 20 ms, and the ratio of those is what counts. Quadratic work is 64
times as long there too.

The garbage collector is off meanwhile. It looks through all that the process
holds, the other tests' data too, and does so more often for a long text than for
a short one: with it a text twice as long took up to 4.4 times as long in
the whole suite, and without it 2.0 times.
"""

from __future__ import annotations

import gc
import sys
import time

#: Input eight times as long may take this many times as long.
LIMIT = 24
#: The shortest time that is compared, in seconds: below it the clock and the
#: work that does not depend on the length say more than the length.
FLOOR = 0.001
#: The shortest time whose ratio may fail a test, in seconds.
SURE = 0.02

#: The processor's clock of Windows moves in steps of 16 ms.
_clock = time.perf_counter if sys.platform == "win32" else time.process_time


def _time(run, given, times: int) -> float:
    start = _clock()
    for _ in range(times):
        run(given)
    return _clock() - start


def linear(make, run, size: int) -> None:
    """``run(make(2 * size))`` takes at most :data:`LIMIT` times as long as
    ``run(make(size // 4))``. ``make`` is not timed."""
    sizes = size // 4, 2 * size
    inputs = make(sizes[0]), make(sizes[1])
    best = [float("inf"), float("inf")]
    collects = gc.isenabled()
    gc.disable()
    try:
        for turn in range(1, 13):
            for n, given in enumerate(inputs):
                best[n] = min(best[n], _time(run, given, 1))
            if turn >= 3 and best[1] <= LIMIT * max(best[0], FLOOR):
                return
        times = 1
        while _time(run, inputs[0], times) <= SURE:
            times *= 2
        best = [float("inf"), float("inf")]
        for _ in range(3):
            for n, given in enumerate(inputs):
                best[n] = min(best[n], _time(run, given, times))
            if best[1] <= LIMIT * best[0]:
                return
    finally:
        if collects:
            gc.enable()
    raise AssertionError(f"{times} times, size {sizes[0]}: {best[0] * 1000:.1f} ms; size {sizes[1]}: {best[1] * 1000:.1f} ms")
