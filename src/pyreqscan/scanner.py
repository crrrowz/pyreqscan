"""
Python import scanner for pyreqscan.

Scans Python files for import statements using AST parsing to accurately
identify all imported modules, then filters out standard library modules.

Uses dynamic stdlib detection via sys.stdlib_module_names (Python 3.10+),
stdlib-list package, or importlib.metadata heuristics.
"""

import ast
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, FrozenSet, List, Optional, Set, Tuple

from pyreqscan.config import IMPORT_TO_PYPI, SCAN_EXCLUSIONS, get_stdlib_modules


# Cache the stdlib set once at import time
_STDLIB_CACHE: Optional[Set[str]] = None


def _get_stdlib() -> Set[str]:
    """Get cached stdlib module set."""
    global _STDLIB_CACHE
    if _STDLIB_CACHE is None:
        _STDLIB_CACHE = get_stdlib_modules()
    return _STDLIB_CACHE


def _has_distribution(module_name: str) -> Optional[bool]:
    """
    Check if a module has an installed distribution (pip package).

    Uses importlib.metadata to determine if a module was installed via pip.
    Standard library modules have no distribution metadata.

    Returns:
        True if distribution found, False if not found, None if check failed.
    """
    try:
        from importlib.metadata import packages_distributions
        pkg_map = packages_distributions()
        return module_name in pkg_map
    except (ImportError, AttributeError):
        pass

    # Fallback for Python < 3.11
    try:
        from importlib.metadata import distributions
        installed = {
            pkg.metadata["Name"].lower()
            for pkg in distributions()
            if pkg.metadata["Name"]
        }
        return module_name.lower() in installed
    except (ImportError, AttributeError):
        return None


@dataclass
class ImportInfo:
    """
    Represents a discovered import statement.

    Attributes:
        module_name: The top-level module name.
        import_name: The full import path as written in code.
        source_files: Set of files where this import was found.
        is_stdlib: Whether this is a standard library module.
        pypi_name: The resolved PyPI package name.
    """
    module_name: str
    import_name: str
    source_files: Set[str] = field(default_factory=set)
    is_stdlib: bool = False
    pypi_name: Optional[str] = None

    def __hash__(self) -> int:
        return hash(self.module_name)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ImportInfo):
            return NotImplemented
        return self.module_name == other.module_name


@dataclass
class ScanResult:
    """
    Result of scanning a directory or file.

    Attributes:
        imports: Dictionary mapping module name to ImportInfo.
        scanned_files: Number of Python files scanned.
        errors: List of files that couldn't be parsed.
    """
    imports: Dict[str, ImportInfo] = field(default_factory=dict)
    scanned_files: int = 0
    errors: List[Tuple[str, str]] = field(default_factory=list)

    @property
    def third_party(self) -> Dict[str, ImportInfo]:
        """Get only third-party imports."""
        return {
            name: info for name, info in self.imports.items()
            if not info.is_stdlib
        }

    @property
    def stdlib(self) -> Dict[str, ImportInfo]:
        """Get only standard library imports."""
        return {
            name: info for name, info in self.imports.items()
            if info.is_stdlib
        }


def _extract_top_level(module_name: str) -> str:
    """Extract the top-level module name from a dotted import path."""
    return module_name.split(".")[0]


def _is_stdlib(module_name: str) -> bool:
    """
    Check if a module is part of Python's standard library.

    Uses dynamic detection (sys.stdlib_module_names on 3.10+).
    Falls back to importlib.metadata heuristic.
    """
    stdlib_set = _get_stdlib()

    if module_name in stdlib_set:
        return True

    # Private/internal modules starting with _ are likely stdlib
    if module_name.startswith("_") and not module_name.startswith("__"):
        return True

    return False


def _is_relative_import(node: ast.AST) -> bool:
    """Check if an import node is a relative import."""
    if isinstance(node, ast.ImportFrom):
        return node.level is not None and node.level > 0
    return False


def _is_local_package(module_name: str, root: Path) -> bool:
    """
    Check if a module corresponds to a local package in the project.

    Checks:
        1. root/module_name/ or root/module_name.py (flat layout)
        2. root/src/module_name/ or root/src/module_name.py (src layout)
        3. pyproject.toml [project] name match
    """
    # Flat layout
    if (root / module_name).is_dir() or (root / f"{module_name}.py").is_file():
        return True

    # src layout (e.g., src/pyreqscan/)
    src_dir = root / "src"
    if src_dir.is_dir():
        if (src_dir / module_name).is_dir() or (src_dir / f"{module_name}.py").is_file():
            return True

    # Check pyproject.toml project name
    pyproject = root / "pyproject.toml"
    if pyproject.is_file():
        try:
            content = pyproject.read_text(encoding="utf-8")
            for line in content.splitlines():
                stripped = line.strip()
                if stripped.startswith("name") and "=" in stripped:
                    # Extract: name = "pyreqscan"
                    val = stripped.split("=", 1)[1].strip().strip('"').strip("'")
                    # Package name may use hyphens, import uses underscores
                    normalized = val.replace("-", "_").lower()
                    if module_name.lower() == normalized:
                        return True
                    break  # Only check the first name = line
        except (OSError, UnicodeDecodeError):
            pass

    return False


def _resolve_pypi_name(module_name: str) -> str:
    """
    Resolve the PyPI package name for a given import name.

    Strategy:
        1. Check the known IMPORT_TO_PYPI mapping.
        2. Use importlib.metadata.packages_distributions() (Python 3.11+).
        3. Default: assume import name == PyPI name.
    """
    # 1. Known mapping
    if module_name in IMPORT_TO_PYPI:
        return IMPORT_TO_PYPI[module_name]

    # 2. Dynamic resolution via importlib.metadata (Python 3.11+)
    try:
        from importlib.metadata import packages_distributions
        pkg_map = packages_distributions()
        if module_name in pkg_map:
            dists = pkg_map[module_name]
            if dists:
                return dists[0]
    except (ImportError, AttributeError):
        pass

    # 3. Default fallback
    return module_name


def scan_file(
    filepath: Path,
    project_root: Optional[Path] = None,
) -> List[ImportInfo]:
    """
    Scan a single Python file for import statements using AST parsing.

    Args:
        filepath: Path to the Python file.
        project_root: Optional project root for local package detection.

    Returns:
        List of ImportInfo objects for imports found.
    """
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    try:
        source = filepath.read_text(encoding="utf-8", errors="replace")
    except (OSError, UnicodeDecodeError) as e:
        raise ValueError(f"Cannot read {filepath}: {e}") from e

    try:
        tree = ast.parse(source, filename=str(filepath))
    except SyntaxError as e:
        raise ValueError(f"Syntax error in {filepath}: {e}") from e

    imports: List[ImportInfo] = []
    root = project_root or filepath.parent

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top_level = _extract_top_level(alias.name)
                is_std = _is_stdlib(top_level)
                is_local = _is_local_package(top_level, root)

                if not is_local:
                    info = ImportInfo(
                        module_name=top_level,
                        import_name=alias.name,
                        source_files={str(filepath)},
                        is_stdlib=is_std,
                        pypi_name=None if is_std else _resolve_pypi_name(top_level),
                    )
                    imports.append(info)

        elif isinstance(node, ast.ImportFrom):
            if _is_relative_import(node):
                continue
            if node.module is None:
                continue

            top_level = _extract_top_level(node.module)
            is_std = _is_stdlib(top_level)
            is_local = _is_local_package(top_level, root)

            if not is_local:
                info = ImportInfo(
                    module_name=top_level,
                    import_name=node.module,
                    source_files={str(filepath)},
                    is_stdlib=is_std,
                    pypi_name=None if is_std else _resolve_pypi_name(top_level),
                )
                imports.append(info)

    return imports


def scan_directory(
    root: Path,
    exclusions: Optional[FrozenSet[str]] = None,
    include_stdlib: bool = False,
) -> ScanResult:
    """
    Recursively scan a directory for Python imports.

    Args:
        root: The root directory to scan.
        exclusions: Directory names to skip (defaults to SCAN_EXCLUSIONS).
        include_stdlib: Whether to include stdlib modules in results.

    Returns:
        A ScanResult containing all discovered imports.
    """
    root = Path(root).resolve()

    if not root.exists():
        raise FileNotFoundError(f"Directory not found: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {root}")

    if exclusions is None:
        exclusions = SCAN_EXCLUSIONS

    result = ScanResult()

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            d for d in dirnames
            if d not in exclusions and not d.startswith(".")
        ]

        for filename in filenames:
            if not filename.endswith(".py"):
                continue

            filepath = Path(dirpath) / filename
            result.scanned_files += 1

            try:
                file_imports = scan_file(filepath, project_root=root)
            except (ValueError, FileNotFoundError) as e:
                result.errors.append((str(filepath), str(e)))
                continue

            for imp in file_imports:
                if imp.is_stdlib and not include_stdlib:
                    if imp.module_name not in result.imports:
                        result.imports[imp.module_name] = imp
                    else:
                        result.imports[imp.module_name].source_files.update(
                            imp.source_files
                        )
                    continue

                if imp.module_name in result.imports:
                    result.imports[imp.module_name].source_files.update(
                        imp.source_files
                    )
                else:
                    result.imports[imp.module_name] = imp

    return result
