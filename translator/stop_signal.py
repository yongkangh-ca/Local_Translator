"""Tells the worker threads that nobody wants their translation any more.

A thread that waits for the engine cannot look at a normal flag. So it leaves an action here
that wakes it up: hanging up its connection.
"""

import threading
from contextlib import contextmanager


class StopSignal:
    def __init__(self):
        self._is_stopped = False
        self._wake_up_actions = []
        self._lock = threading.Lock()

    def is_stopped(self):
        return self._is_stopped

    def stop(self):
        with self._lock:
            self._is_stopped = True
            for wake_up in self._wake_up_actions:
                wake_up()

    @contextmanager
    def waking_up_with(self, wake_up):
        """Inside this "with" block, stop() calls wake_up."""
        with self._lock:
            self._wake_up_actions.append(wake_up)
        try:
            yield
        finally:
            with self._lock:
                self._wake_up_actions.remove(wake_up)
