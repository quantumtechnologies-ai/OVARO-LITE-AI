import time

class SessionManager:
    def __init__(self, timeout=300, clock=time.monotonic):
        self.timeout = timeout
        self.clock = clock
        self.active = False
        self.last_activity = None

    def wake(self):
        self.active = True
        self.last_activity = self.clock()

    def touch(self):
        if self.active:
            self.last_activity = self.clock()

    def check_timeout(self):
        if not self.active:
            return False

        if self.clock() - self.last_activity >= self.timeout:
            self.sleep()
            return True

        return False

    def sleep(self):
        self.active = False
        self.last_activity = None
