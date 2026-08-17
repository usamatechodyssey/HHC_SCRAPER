# 📂 logger_config.py
# Centralized Logging Infrastructure — HHC_SCRAPER Enterprise Edition
#
# Provides a single, thread-safe entry point for all logging in the project.
# Replaces scattered print() statements with proper Python logging that
# writes simultaneously to the console (for live progress) and to rotating
# log files on disk (so long/overnight scrapes can be fully debugged after
# the fact, without losing history to terminal scrollback).
#
# Also provides isolated, per-category audit-trail loggers for AI API key
# usage tracking (see get_category_api_logger) and a dedicated logger for
# the end-of-run telemetry summary (see get_summary_logger).
#
# Usage
# -----
#   # Once, as early as possible in the application entry point (main.py):
#       from logger_config import setup_logging
#       setup_logging()
#
#   # In every other module:
#       from logger_config import get_logger
#       logger = get_logger(__name__)
#       logger.info("Something happened")
#       logger.warning("Something looks off")
#       logger.exception("Something failed")   # logs full traceback
#
#   # For per-category AI key usage audit trails (scraper_utils.py):
#       from logger_config import get_category_api_logger
#       cat_logger = get_category_api_logger("Groceries")
#       cat_logger.info("Key #1 (Gemini) exhausted after 42 requests")
#
#   # For the final API telemetry summary (scraper_utils.py):
#       from logger_config import get_summary_logger
#       get_summary_logger().info("Total Success: 34/34 (100.0%)")

import logging
import logging.handlers
import os
import re
import sys
import threading

# ====================================================================
# 📂 CONSTANTS
# ====================================================================
DEFAULT_LOG_DIR = os.getenv("HHC_LOG_DIR", "logs")

MAIN_LOG_FILENAME = "scraper.log"
MAX_MAIN_LOG_BYTES = 10 * 1024 * 1024  # 10 MB per file before rotating
MAIN_LOG_BACKUP_COUNT = 5              # keep last 5 rotated files

CONSOLE_FORMAT = "%(asctime)s | %(levelname)-8s | %(message)s"
CONSOLE_DATE_FORMAT = "%H:%M:%S"

FILE_FORMAT = (
    "%(asctime)s | %(levelname)-8s | %(name)s | "
    "%(module)s:%(funcName)s:%(lineno)d | %(message)s"
)
FILE_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

AUDIT_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(message)s"
AUDIT_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Third-party libraries are extremely verbose at INFO/DEBUG. We keep them
# quiet on our console/file unless something actually goes wrong, so our
# own log signal doesn't get drowned out.
_NOISY_THIRD_PARTY_LOGGERS = ("urllib3", "selenium", "webdriver_manager", "WDM")

_SUMMARY_LOGGER_CACHE_KEY = "__run_summary__"

# ====================================================================
# 🔒 MODULE STATE (thread-safe)
# ====================================================================
_setup_lock = threading.Lock()
_category_logger_lock = threading.Lock()
_is_configured = False
_category_loggers = {}  # sanitized_name -> logging.Logger


# ====================================================================
# 🔧 INTERNAL HELPERS
# ====================================================================
def _level_from_env(env_var_name: str, default_level: int) -> int:
    """
    Resolves a logging level from an environment variable (e.g. "DEBUG",
    "INFO"). Falls back to default_level if the variable is unset or holds
    an unrecognized value.
    """
    raw_value = os.getenv(env_var_name)
    if not raw_value:
        return default_level
    resolved = getattr(logging, raw_value.strip().upper(), None)
    return resolved if isinstance(resolved, int) else default_level


def _sanitize_filename_component(name: str) -> str:
    """
    Converts a free-text category name (e.g. "Home & Living") into a
    filesystem-safe component (e.g. "Home_Living") for use in log filenames.
    Mirrors the sanitization already used for CSV output filenames elsewhere
    in the project, so log files and data files stay consistently named.
    """
    if not name:
        return "Unknown"
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", "", name).strip()
    cleaned = re.sub(r"\s+", "_", cleaned)
    return cleaned if cleaned else "Unknown"


def _ensure_log_dir(log_dir: str) -> str:
    os.makedirs(log_dir, exist_ok=True)
    return log_dir


# ====================================================================
# 🚀 PUBLIC API
# ====================================================================
def setup_logging(log_dir: str = None, console_level: int = None, file_level: int = None) -> None:
    """
    Configures the root logger for the entire application. MUST be called
    once, as early as possible, from the application's entry point
    (main.py) — before any other module emits a log message.

    Idempotent: safe to call more than once (e.g. across module reloads or
    tests). Subsequent calls are no-ops so handlers are never duplicated.

    Sets up two handlers on the root logger:
      1. A console (stdout) handler — human-readable, timestamped, for
         live progress visibility while the scraper runs.
      2. A rotating file handler — full detail (module/function/line
         number), so overnight/long scrapes can be fully debugged after
         the fact without relying on terminal scrollback.

    Args:
        log_dir: Directory to write log files into. Defaults to the
            HHC_LOG_DIR environment variable, or "logs" if unset.
        console_level: Minimum level shown on the console. Defaults to the
            HHC_CONSOLE_LOG_LEVEL environment variable, or INFO.
        file_level: Minimum level written to the main log file. Defaults
            to the HHC_FILE_LOG_LEVEL environment variable, or DEBUG.
    """
    global _is_configured

    with _setup_lock:
        if _is_configured:
            return

        resolved_console_level = (
            console_level if console_level is not None
            else _level_from_env("HHC_CONSOLE_LOG_LEVEL", logging.INFO)
        )
        resolved_file_level = (
            file_level if file_level is not None
            else _level_from_env("HHC_FILE_LOG_LEVEL", logging.DEBUG)
        )

        resolved_log_dir = _ensure_log_dir(log_dir or DEFAULT_LOG_DIR)

        root_logger = logging.getLogger()
        root_logger.setLevel(min(resolved_console_level, resolved_file_level))

        # --- Console Handler ---
        console_handler = logging.StreamHandler(stream=sys.stdout)
        console_handler.setLevel(resolved_console_level)
        console_handler.setFormatter(
            logging.Formatter(CONSOLE_FORMAT, datefmt=CONSOLE_DATE_FORMAT)
        )
        root_logger.addHandler(console_handler)

        # --- Rotating Main File Handler ---
        main_log_path = os.path.join(resolved_log_dir, MAIN_LOG_FILENAME)
        file_handler = logging.handlers.RotatingFileHandler(
            main_log_path,
            maxBytes=MAX_MAIN_LOG_BYTES,
            backupCount=MAIN_LOG_BACKUP_COUNT,
            encoding="utf-8",
        )
        file_handler.setLevel(resolved_file_level)
        file_handler.setFormatter(
            logging.Formatter(FILE_FORMAT, datefmt=FILE_DATE_FORMAT)
        )
        root_logger.addHandler(file_handler)

        for noisy_logger_name in _NOISY_THIRD_PARTY_LOGGERS:
            logging.getLogger(noisy_logger_name).setLevel(logging.WARNING)

        _is_configured = True

        bootstrap_logger = logging.getLogger(__name__)
        bootstrap_logger.info(
            "📝 [Logging] Initialized. Console >= %s, File >= %s -> '%s'",
            logging.getLevelName(resolved_console_level),
            logging.getLevelName(resolved_file_level),
            main_log_path,
        )


def get_logger(name: str) -> logging.Logger:
    """
    Returns a standard named logger for a module (call as
    get_logger(__name__)). If setup_logging() has not been called yet,
    it is invoked here once with safe defaults, so no log message is ever
    silently lost even if a module forgets to bootstrap logging explicitly.
    """
    if not _is_configured:
        setup_logging()
    return logging.getLogger(name)


def get_category_api_logger(category_name: str) -> logging.Logger:
    """
    Returns a dedicated, isolated audit-trail logger for AI API key usage
    for a specific product category. Writes ONLY to its own file
    (logs/api_usage_<Category>.log) and does NOT propagate to the
    console/main log — this keeps the live console clean while still
    preserving a complete, queryable audit trail per category.

    Safe to call repeatedly for the same category: the underlying logger
    and its file handler are created once and cached for the life of the
    process (important once multi-threaded scraping is introduced, so
    concurrent threads never race to create duplicate handlers).

    Args:
        category_name: Human-readable category name, e.g. "Groceries".

    Returns:
        A logging.Logger configured to write only to its own audit file.
    """
    if not _is_configured:
        setup_logging()

    safe_name = _sanitize_filename_component(category_name)

    with _category_logger_lock:
        if safe_name in _category_loggers:
            return _category_loggers[safe_name]

        resolved_log_dir = _ensure_log_dir(DEFAULT_LOG_DIR)
        log_path = os.path.join(resolved_log_dir, f"api_usage_{safe_name}.log")

        cat_logger = logging.getLogger(f"api_usage.{safe_name}")
        cat_logger.setLevel(logging.INFO)
        cat_logger.propagate = False  # isolate from root's console/main file

        handler = logging.FileHandler(log_path, encoding="utf-8")
        handler.setLevel(logging.INFO)
        handler.setFormatter(
            logging.Formatter(AUDIT_LOG_FORMAT, datefmt=AUDIT_DATE_FORMAT)
        )
        cat_logger.addHandler(handler)

        _category_loggers[safe_name] = cat_logger
        return cat_logger


def get_summary_logger() -> logging.Logger:
    """
    Returns a dedicated, isolated logger for the end-of-run AI API
    telemetry summary (logs/run_summary.log). Isolated from the
    console/main log for the same reason as get_category_api_logger: it's
    a persistent audit artifact meant to be reviewed after the run, not a
    live progress stream that should clutter the console.

    Safe to call repeatedly across a run; the underlying logger and its
    file handler are created once and cached.
    """
    if not _is_configured:
        setup_logging()

    with _category_logger_lock:
        if _SUMMARY_LOGGER_CACHE_KEY in _category_loggers:
            return _category_loggers[_SUMMARY_LOGGER_CACHE_KEY]

        resolved_log_dir = _ensure_log_dir(DEFAULT_LOG_DIR)
        log_path = os.path.join(resolved_log_dir, "run_summary.log")

        summary_logger = logging.getLogger("run_summary")
        summary_logger.setLevel(logging.INFO)
        summary_logger.propagate = False

        handler = logging.FileHandler(log_path, encoding="utf-8")
        handler.setLevel(logging.INFO)
        handler.setFormatter(
            logging.Formatter(AUDIT_LOG_FORMAT, datefmt=AUDIT_DATE_FORMAT)
        )
        summary_logger.addHandler(handler)

        _category_loggers[_SUMMARY_LOGGER_CACHE_KEY] = summary_logger
        return summary_logger


# ====================================================================
# 🧪 LOCAL TESTING (Optional — mirrors testing style used elsewhere
# in the project, e.g. config_loader.py / chrome_driver_handler.py)
# ====================================================================
if __name__ == "__main__":
    setup_logging(console_level=logging.DEBUG)

    test_logger = get_logger(__name__)
    test_logger.debug("Debug message — file only by default level, visible here since console_level=DEBUG")
    test_logger.info("✅ Info message — normal progress update")
    test_logger.warning("⚠️ Warning message — something worth noting")

    try:
        1 / 0
    except ZeroDivisionError:
        test_logger.exception("❌ Exception message — full traceback should appear below")

    groceries_logger = get_category_api_logger("Groceries")
    groceries_logger.info("Key #1 (Gemini) exhausted after 42 requests — cooling down 60s")
    groceries_logger.info("Key #2 (Groq) success rate: 18/20 (90.0%)")

    another_call = get_category_api_logger("Groceries")
    assert groceries_logger is another_call, "Category logger was not cached/reused correctly"

    get_summary_logger().info("Total Attempts: 34 | Success: 34 | Failures: 0")

    print("\n✅ logger_config.py self-test complete. Check the 'logs/' directory for output files:")
    print("   - logs/scraper.log")
    print("   - logs/api_usage_Groceries.log")
    print("   - logs/run_summary.log")