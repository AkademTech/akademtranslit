"""The one measure of the tests that time something (0.13.0): input twice as
long may take at most three times as long. js/test/support.js has the same for
the port. Not a test file itself.

A limit in seconds says how fast the machine is, and fails on a busy one. A
ratio does not depend on the machine: work that grows with the length of its
input takes twice as long, quadratic work four times. The time is that of the
processor, where the clock for it is fine enough, so that what else runs does
not count. Both sizes are timed in turn, and the shortest run of each counts:
at least three runs, and more, up to twelve, while the ratio is too large.
"""

from __future__ import annotations

import sys
import time

#: Input twice as long may take this many times as long.
LIMIT = 3.0
#: The shortest time that is compared, in seconds: below it the clock and the
#: work that does not depend on the length say more than the length.
FLOOR = 0.001

#: The processor's clock of Windows moves in steps of 16 ms.
_clock = time.perf_counter if sys.platform == "win32" else time.process_time


def linear(make, run, size: int) -> None:
    """``run(make(2 * size))`` takes at most three times as long as
    ``run(make(size))``. ``make`` is not timed."""
    inputs = make(size), make(2 * size)
    best = [float("inf"), float("inf")]
    for turn in range(1, 13):
        for n, given in enumerate(inputs):
            start = _clock()
            run(given)
            best[n] = min(best[n], _clock() - start)
        if turn >= 3 and best[1] <= LIMIT * max(best[0], FLOOR):
            return
    raise AssertionError(f"size {size}: {best[0] * 1000:.1f} ms; size {2 * size}: {best[1] * 1000:.1f} ms")
