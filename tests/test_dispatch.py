import threading

from flashpic.dispatch import UiDispatcher


class FakeRoot:
    def __init__(self):
        self.jobs = {}

    def after(self, delay, callback, *args):
        job = len(self.jobs) + 1
        self.jobs[job] = (delay, callback, args)
        return job

    def after_cancel(self, job):
        self.jobs.pop(job, None)

    def run_next(self):
        job = next(iter(self.jobs))
        _delay, callback, args = self.jobs.pop(job)
        callback(*args)


def test_post_from_worker_does_not_call_tk_directly():
    root = FakeRoot()
    dispatcher = UiDispatcher(root)
    called = []
    worker = threading.Thread(target=lambda: dispatcher.post(called.append, "ok"))
    worker.start()
    worker.join()

    assert not root.jobs
    dispatcher.start()
    root.run_next()

    assert called == ["ok"]
    assert len(root.jobs) == 1


def test_stop_cancels_pending_poll():
    root = FakeRoot()
    dispatcher = UiDispatcher(root)
    dispatcher.start()
    dispatcher.stop()

    assert not root.jobs
