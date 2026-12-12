"""One background job, no queue of stale camera frames or speech messages."""
from threading import Lock, Thread


class BackgroundJob:
    def __init__(self):
        self._lock = Lock()
        self._thread = None
        self._result = None
        self._error = None
        self._ready = False

    def submit(self, function, *args):
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return False
            self._ready = False
            self._thread = Thread(target=self._run, args=(function, args), daemon=True)
            self._thread.start()
            return True

    def _run(self, function, args):
        try:
            result, error = function(*args), None
        except Exception as exc:
            result, error = None, exc
        with self._lock:
            self._result, self._error, self._ready = result, error, True

    def poll(self):
        with self._lock:
            if not self._ready:
                return False, None, None
            self._ready = False
            return True, self._result, self._error
