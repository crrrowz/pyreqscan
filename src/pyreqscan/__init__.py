"""
PyReqScan - A smart CLI tool to scan Python projects and auto-generate requirements.txt.

This package scans all Python files for import statements, identifies third-party
packages, resolves their latest versions from PyPI, and generates a complete
requirements.txt file.
"""

from pyreqscan.generator import generate_requirements
from pyreqscan.resolver import resolve_package_version
from pyreqscan.scanner import scan_directory, scan_file

__version__ = "1.0.1"
__author__ = "PyReqScan Contributors"

__all__ = [
    "__version__",
    "scan_directory",
    "scan_file",
    "resolve_package_version",
    "generate_requirements",
]
