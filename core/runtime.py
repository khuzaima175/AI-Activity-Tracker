"""Private diagnostics for windowless startup and capture failures."""
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import sys
import threading


class LoggedStream:
    def __init__(self, logger, console=None):
        self.logger = logger
        self.console = console
        self.local = threading.local()

    def write(self, value):
        if self.console:
            self.console.write(value)
        pending = getattr(self.local, 'pending', '') + value
        lines = pending.split('\n')
        self.local.pending = lines.pop()
        for line in lines:
            if line.strip():
                self.logger.info(line.rstrip())
        return len(value)

    def flush(self):
        if self.console:
            self.console.flush()

    def isatty(self):
        return bool(self.console and self.console.isatty())

    @property
    def encoding(self):
        return getattr(self.console, 'encoding', 'utf-8')

    def reconfigure(self, **kwargs):
        if self.console and hasattr(self.console, 'reconfigure'):
            self.console.reconfigure(**kwargs)


class _SafeRotatingFileHandler(RotatingFileHandler):
    """RotatingFileHandler that ignores Windows file-lock errors during rollover."""

    def doRollover(self):
        try:
            super().doRollover()
        except OSError:
            pass


def configure_runtime_logging(root):
    folder = Path(root) / 'data'
    folder.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger('tracker.runtime')
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if not logger.handlers:
        handler = _SafeRotatingFileHandler(folder / 'runtime.log', maxBytes=2_000_000,
                                           backupCount=3, encoding='utf-8')
        handler.setFormatter(logging.Formatter('%(asctime)s [%(threadName)s] %(message)s'))
        logger.addHandler(handler)
    sys.stdout = LoggedStream(logger, sys.stdout)
    sys.stderr = LoggedStream(logger, sys.stderr)
    return logger
