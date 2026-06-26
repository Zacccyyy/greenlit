import threading
import time


class TimedEventManager:
    """Schedule callbacks that fire after a delay, independent of the game loop."""

    def __init__(self):
        self._timers: dict = {}
        self._lock = threading.Lock()

    def schedule(self, event_id: str, delay: float, callback, *args):
        with self._lock:
            self._cancel(event_id)
            t = threading.Timer(delay, self._fire, args=(event_id, callback, args))
            t.daemon = True
            t.start()
            self._timers[event_id] = t

    def cancel(self, event_id: str):
        with self._lock:
            self._cancel(event_id)

    def cancel_all(self):
        with self._lock:
            for t in list(self._timers.values()):
                t.cancel()
            self._timers.clear()

    def _cancel(self, event_id: str):
        t = self._timers.pop(event_id, None)
        if t:
            t.cancel()

    def _fire(self, event_id: str, callback, args):
        with self._lock:
            self._timers.pop(event_id, None)
        # Push to the display queue; the event runs at the next get_input() call
        # so it never interleaves with active typewrite or display output.
        try:
            from engine.display import push_pending_event
            push_pending_event(lambda c=callback, a=args: c(*a))
        except ImportError:
            callback(*args)
