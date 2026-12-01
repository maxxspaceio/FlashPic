import queue


class UiDispatcher:
    def __init__(self, root, interval_ms=50):
        self.root = root
        self.interval_ms = interval_ms
        self._callbacks = queue.SimpleQueue()
        self._job = None
        self._closed = False

    def start(self):
        if self._job is None and not self._closed:
            self._job = self.root.after(self.interval_ms, self._drain)

    def post(self, callback, *args, **kwargs):
        self._callbacks.put((callback, args, kwargs))

    def stop(self):
        self._closed = True
        if self._job is not None:
            self.root.after_cancel(self._job)
            self._job = None

    def _drain(self):
        self._job = None
        if self._closed:
            return
        while True:
            try:
                callback, args, kwargs = self._callbacks.get_nowait()
            except queue.Empty:
                break
            try:
                callback(*args, **kwargs)
            except Exception as exc:
                reporter = getattr(self.root, "report_callback_exception", None)
                if reporter is not None:
                    reporter(exc, getattr(callback, "__name__", repr(callback)))
        if not self._closed:
            self._job = self.root.after(self.interval_ms, self._drain)
