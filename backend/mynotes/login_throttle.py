# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import math
import time


class LoginThrottle:
    """Stops password guessing: after a few wrong passwords in a row, that address must wait."""

    def __init__(self, max_failures=5, lock_seconds=300, clock=time.monotonic):
        self.max_failures = max_failures
        self.lock_seconds = lock_seconds
        self.clock = clock
        self._entries = {}          # who -> [wrong passwords in a row, locked until]

    def wait_seconds(self, who):
        """0 when allowed, otherwise how many seconds are left."""
        entry = self._entries.get(who)
        if not entry:
            return 0
        return max(0, math.ceil(entry[1] - self.clock()))

    def fail(self, who):
        now = self.clock()
        if len(self._entries) > 1000:                         # forget old entries
            self._entries = {k: v for k, v in self._entries.items() if v[1] > now}
        count, locked_until = self._entries.get(who, [0, 0])
        count += 1
        if count >= self.max_failures:
            count, locked_until = 0, now + self.lock_seconds
        self._entries[who] = [count, locked_until]

    def success(self, who):
        self._entries.pop(who, None)
