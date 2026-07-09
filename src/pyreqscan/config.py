"""
Configuration and constants for pyreqscan.

Contains known import-to-PyPI name mappings, default scan exclusions,
and dynamic stdlib detection utilities.
"""

import sys
from typing import Dict, FrozenSet, Set

# ─── Dynamic Standard Library Detection ─────────────────────────────────────
# Instead of hardcoding 300+ module names, we detect stdlib dynamically:
#
# 1. Python 3.10+: sys.stdlib_module_names (authoritative, built-in)
# 2. Python 3.8-3.9: stdlib-list package (optional dependency)
# 3. Fallback: importlib.metadata check (no distribution = likely stdlib)


def get_stdlib_modules() -> Set[str]:
    """
    Dynamically retrieve the set of Python standard library module names.

    Strategy:
        1. Use sys.stdlib_module_names (Python 3.10+) — most reliable.
        2. Fall back to stdlib-list package if available (Python 3.8-3.9).
        3. Last resort: a minimal known set + importlib.metadata heuristic.

    Returns:
        Set of standard library top-level module names.
    """
    # Strategy 1: Python 3.10+ has this built-in
    if hasattr(sys, "stdlib_module_names"):
        return set(sys.stdlib_module_names)

    # Strategy 2: Use stdlib-list package (covers Python 3.8, 3.9)
    try:
        from stdlib_list import stdlib_list  # type: ignore[import-untyped,import-not-found]
        version = f"{sys.version_info.major}.{sys.version_info.minor}"
        return set(stdlib_list(version))
    except ImportError:
        pass

    # Strategy 3: Minimal fallback for common stdlib modules
    # Only needed for Python < 3.10 without stdlib-list installed
    return set(_MINIMAL_STDLIB_FALLBACK)


# Minimal fallback — only the most commonly imported stdlib modules.
# This is ONLY used when sys.stdlib_module_names is unavailable AND
# stdlib-list is not installed. Keep this small.
_MINIMAL_STDLIB_FALLBACK: FrozenSet[str] = frozenset({
    "abc", "argparse", "ast", "asyncio", "base64", "bisect", "builtins",
    "calendar", "collections", "configparser", "contextlib", "copy", "csv",
    "ctypes", "dataclasses", "datetime", "decimal", "difflib", "dis",
    "email", "enum", "errno", "fnmatch", "fractions", "functools", "gc",
    "getpass", "glob", "gzip", "hashlib", "heapq", "html", "http",
    "importlib", "inspect", "io", "itertools", "json", "keyword",
    "linecache", "locale", "logging", "lzma", "math", "mimetypes",
    "multiprocessing", "numbers", "operator", "os", "pathlib", "pdb",
    "pickle", "platform", "pprint", "profile", "queue", "random", "re",
    "reprlib", "secrets", "select", "shelve", "shlex", "shutil", "signal",
    "site", "socket", "sqlite3", "ssl", "stat", "statistics", "string",
    "struct", "subprocess", "sys", "sysconfig", "tempfile", "textwrap",
    "threading", "time", "timeit", "tkinter", "token", "tokenize",
    "tomllib", "trace", "traceback", "tracemalloc", "types", "typing",
    "unicodedata", "unittest", "urllib", "uuid", "venv", "warnings",
    "wave", "weakref", "webbrowser", "xml", "xmlrpc", "zipfile", "zlib",
    "__future__", "__main__", "_thread", "codecs", "code", "codeop",
    "cmd", "compileall", "concurrent", "copyreg", "cProfile",
})


# ─── Import Name → PyPI Package Name Mapping ───────────────────────────────
# Many packages have import names that differ from their PyPI distribution name.
# This dictionary maps: import_name -> pypi_package_name
IMPORT_TO_PYPI: Dict[str, str] = {
    # Data Science / ML
    "cv2": "opencv-python",
    "sklearn": "scikit-learn",
    "skimage": "scikit-image",
    "PIL": "Pillow",
    "bs4": "beautifulsoup4",
    "yaml": "PyYAML",
    "attr": "attrs",
    "dateutil": "python-dateutil",
    "dotenv": "python-dotenv",
    "gi": "PyGObject",
    "serial": "pyserial",
    "usb": "pyusb",
    "wx": "wxPython",
    "Crypto": "pycryptodome",
    "OpenSSL": "pyOpenSSL",
    "jwt": "PyJWT",
    "magic": "python-magic",
    "docx": "python-docx",
    "pptx": "python-pptx",

    # Web / API
    "flask": "Flask",
    "django": "Django",
    "jinja2": "Jinja2",
    "Jinja2": "Jinja2",
    "werkzeug": "Werkzeug",
    "markupsafe": "MarkupSafe",

    # Database
    "sqlalchemy": "SQLAlchemy",
    "MySQLdb": "mysqlclient",
    "mysql": "mysql-connector-python",
    "cassandra": "cassandra-driver",

    # ML / AI
    "tf": "tensorflow",

    # Async
    "apscheduler": "APScheduler",

    # Crypto / Security
    "nacl": "PyNaCl",

    # Parsing
    "avro": "avro-python3",
    "babel": "Babel",

    # Others
    "factory": "factory-boy",
    "faker": "Faker",
    "igraph": "python-igraph",
    "airflow": "apache-airflow",
    "sentry_sdk": "sentry-sdk",
    "more_itertools": "more-itertools",
    "pre_commit": "pre-commit",
    "charset_normalizer": "charset-normalizer",
    "tomli_w": "tomli-w",
    "cherrypy": "CherryPy",
}


# ─── Directories to Skip During Scanning ───────────────────────────────────
SCAN_EXCLUSIONS: FrozenSet[str] = frozenset({
    ".git", ".hg", ".svn", ".bzr",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    ".tox", ".nox", ".eggs", "htmlcov",
    "env", "venv", ".env", ".venv", "ENV", "virtualenv", "site-packages",
    "node_modules", ".npm", ".yarn", ".pnpm-store",
    "dist", "build", "out", "target", "_build",
    ".next", ".nuxt", ".cache", ".parcel-cache", ".turbo",
    ".idea", ".vscode", ".vs",
    ".DS_Store", "migrations",
})


# ─── PyPI API ──────────────────────────────────────────────────────────────
PYPI_API_URL = "https://pypi.org/pypi/{package}/json"
PYPI_TIMEOUT = 10
MAX_CONCURRENT_REQUESTS = 10
