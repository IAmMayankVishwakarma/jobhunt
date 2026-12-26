import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import re
import tempfile
import unittest

from logging_config import configure_logging


class LoggingConfigTests(unittest.TestCase):

    def test_configure_logging_creates_rotating_log_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Nested directory should be created automatically.
            log_dir = Path(tmp) / "nested" / "logs"
            root_logger = configure_logging(
                log_dir=log_dir,
                max_bytes=512,
                backup_count=2,
                force=True,
            )

            try:
                self.assertTrue(log_dir.is_dir())

                rotating_handlers = [
                    handler for handler in root_logger.handlers
                    if isinstance(handler, RotatingFileHandler)
                ]
                self.assertEqual(len(rotating_handlers), 1)
                self.assertEqual(rotating_handlers[0].maxBytes, 512)
                self.assertEqual(rotating_handlers[0].backupCount, 2)

                console_handlers = [
                    handler for handler in root_logger.handlers
                    if type(handler) is logging.StreamHandler
                ]
                self.assertEqual(len(console_handlers), 1)

                # Calling configure again without force must not duplicate handlers.
                handler_count = len(root_logger.handlers)
                configure_logging(log_dir=log_dir, force=False)
                self.assertEqual(len(root_logger.handlers), handler_count)

                logger = logging.getLogger("jobhunt.test.logging")
                logger.info("logging configuration test message")

                for handler in root_logger.handlers:
                    handler.flush()

                log_path = log_dir / "jobhunt.log"
                self.assertTrue(log_path.exists())
                content = log_path.read_text(encoding="utf-8")
                self.assertIn("logging configuration test message", content)
                self.assertIn("| INFO | jobhunt.test.logging |", content)
                self.assertRegex(
                    content,
                    re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}"),
                )
            finally:
                for handler in [
                    item for item in root_logger.handlers
                    if getattr(item, "_jobhunt_handler", False)
                ]:
                    root_logger.removeHandler(handler)
                    handler.close()


if __name__ == "__main__":
    unittest.main()
