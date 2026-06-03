import logging
import unittest

from src.libs.logger.logger import get_logger, setup_logging


class TestLogger(unittest.TestCase):
    def test_get_logger_returns_named_logger(self) -> None:
        logger = get_logger("example")

        self.assertIs(logger, logging.getLogger("example"))

    def test_setup_logging_rejects_unsupported_format(self) -> None:
        with self.assertRaisesRegex(ValueError, "Only text logging is supported"):
            setup_logging(format_type="json")
