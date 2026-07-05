"""
Pytest fixtures for pyreqscan tests.
"""

import tempfile
from pathlib import Path
from typing import Generator

import pytest


@pytest.fixture
def temp_project() -> Generator[Path, None, None]:
    """
    Create a temporary Python project with various import styles.

    Structure:
        temp_project/
        ├── app/
        │   ├── __init__.py
        │   ├── main.py        (imports: requests, flask, os)
        │   └── utils.py       (imports: json, numpy, pandas)
        ├── tests/
        │   └── test_main.py   (imports: pytest, app.main)
        └── script.py          (imports: sys, click, yaml)
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        root = Path(tmpdir)

        (root / "app").mkdir()
        (root / "tests").mkdir()

        (root / "app" / "__init__.py").write_text("")

        (root / "app" / "main.py").write_text(
            "import os\n"
            "import requests\n"
            "from flask import Flask\n"
            "from collections import defaultdict\n"
        )

        (root / "app" / "utils.py").write_text(
            "import json\n"
            "import numpy as np\n"
            "import pandas as pd\n"
            "from datetime import datetime\n"
        )

        (root / "tests" / "test_main.py").write_text(
            "import pytest\n"
            "from app.main import something\n"
        )

        (root / "script.py").write_text(
            "import sys\n"
            "import click\n"
            "import yaml\n"
            "from pathlib import Path\n"
        )

        yield root


@pytest.fixture
def temp_empty_dir() -> Generator[Path, None, None]:
    """Create an empty temporary directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def temp_single_file() -> Generator[Path, None, None]:
    """Create a directory with a single Python file."""
    with tempfile.TemporaryDirectory() as tmpdir:
        root = Path(tmpdir)
        (root / "main.py").write_text(
            "import requests\n"
            "from bs4 import BeautifulSoup\n"
            "import os\n"
            "import sys\n"
        )
        yield root


@pytest.fixture
def temp_syntax_error() -> Generator[Path, None, None]:
    """Create a directory with a Python file containing syntax errors."""
    with tempfile.TemporaryDirectory() as tmpdir:
        root = Path(tmpdir)
        (root / "broken.py").write_text(
            "import requests\n"
            "def broken(\n"
            "    # missing closing paren\n"
        )
        yield root


@pytest.fixture
def temp_relative_imports() -> Generator[Path, None, None]:
    """Create a project with relative imports."""
    with tempfile.TemporaryDirectory() as tmpdir:
        root = Path(tmpdir)
        (root / "pkg").mkdir()
        (root / "pkg" / "__init__.py").write_text("")
        (root / "pkg" / "core.py").write_text(
            "import requests\n"
            "from . import utils\n"
            "from ..other import thing\n"
        )
        (root / "pkg" / "utils.py").write_text(
            "from .core import something\n"
            "import numpy\n"
        )
        yield root
