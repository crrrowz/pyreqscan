"""
Unit tests for the scanner module.
"""

from pathlib import Path

import pytest

from pyreqscan.scanner import ImportInfo, ScanResult, scan_directory, scan_file


class TestScanFile:
    """Tests for scan_file function."""

    def test_detects_import_statement(self, temp_single_file: Path) -> None:
        """Test that 'import x' statements are detected."""
        imports = scan_file(temp_single_file / "main.py")
        module_names = {i.module_name for i in imports}
        assert "requests" in module_names

    def test_detects_from_import(self, temp_single_file: Path) -> None:
        """Test that 'from x import y' statements are detected."""
        imports = scan_file(temp_single_file / "main.py")
        module_names = {i.module_name for i in imports}
        assert "bs4" in module_names

    def test_identifies_stdlib(self, temp_single_file: Path) -> None:
        """Test that stdlib modules are flagged."""
        imports = scan_file(temp_single_file / "main.py")
        stdlib_imports = {i.module_name for i in imports if i.is_stdlib}
        assert "os" in stdlib_imports
        assert "sys" in stdlib_imports

    def test_resolves_pypi_name(self, temp_single_file: Path) -> None:
        """Test that import names are resolved to PyPI names."""
        imports = scan_file(temp_single_file / "main.py")
        bs4_import = next(i for i in imports if i.module_name == "bs4")
        assert bs4_import.pypi_name == "beautifulsoup4"

    def test_nonexistent_file(self) -> None:
        """Test error for non-existent file."""
        with pytest.raises(FileNotFoundError):
            scan_file(Path("/nonexistent/file.py"))

    def test_syntax_error_file(self, temp_syntax_error: Path) -> None:
        """Test handling of files with syntax errors."""
        with pytest.raises(ValueError, match="Syntax error"):
            scan_file(temp_syntax_error / "broken.py")

    def test_skips_relative_imports(self, temp_relative_imports: Path) -> None:
        """Test that relative imports are skipped."""
        imports = scan_file(
            temp_relative_imports / "pkg" / "core.py",
            project_root=temp_relative_imports,
        )
        module_names = {i.module_name for i in imports}
        assert "requests" in module_names
        # Relative imports should NOT appear
        assert "utils" not in module_names

    def test_tracks_source_files(self, temp_single_file: Path) -> None:
        """Test that source file is tracked."""
        imports = scan_file(temp_single_file / "main.py")
        for imp in imports:
            assert str(temp_single_file / "main.py") in imp.source_files


class TestScanDirectory:
    """Tests for scan_directory function."""

    def test_scans_all_files(self, temp_project: Path) -> None:
        """Test that all Python files are scanned."""
        result = scan_directory(temp_project)
        # app/__init__.py, app/main.py, app/utils.py, tests/test_main.py, script.py
        assert result.scanned_files == 5

    def test_finds_third_party(self, temp_project: Path) -> None:
        """Test detection of third-party packages."""
        result = scan_directory(temp_project)
        tp_names = set(result.third_party.keys())

        assert "requests" in tp_names
        assert "flask" in tp_names
        assert "numpy" in tp_names
        assert "pandas" in tp_names
        assert "click" in tp_names
        assert "yaml" in tp_names

    def test_excludes_stdlib(self, temp_project: Path) -> None:
        """Test that stdlib modules are categorized correctly."""
        result = scan_directory(temp_project)
        tp_names = set(result.third_party.keys())

        assert "os" not in tp_names
        assert "json" not in tp_names
        assert "sys" not in tp_names
        assert "pathlib" not in tp_names

    def test_excludes_local_packages(self, temp_project: Path) -> None:
        """Test that local packages are excluded."""
        result = scan_directory(temp_project)
        tp_names = set(result.third_party.keys())

        # 'app' is a local package, should not appear
        assert "app" not in tp_names

    def test_merges_source_files(self, temp_project: Path) -> None:
        """Test that source files are merged across scans."""
        result = scan_directory(temp_project)
        # pytest is imported in tests/test_main.py
        if "pytest" in result.third_party:
            assert len(result.third_party["pytest"].source_files) >= 1

    def test_nonexistent_directory(self) -> None:
        """Test error for non-existent directory."""
        with pytest.raises(FileNotFoundError):
            scan_directory(Path("/nonexistent/path/12345"))

    def test_not_a_directory(self, temp_single_file: Path) -> None:
        """Test error when given a file instead of directory."""
        with pytest.raises(NotADirectoryError):
            scan_directory(temp_single_file / "main.py")

    def test_empty_directory(self, temp_empty_dir: Path) -> None:
        """Test scanning an empty directory."""
        result = scan_directory(temp_empty_dir)
        assert result.scanned_files == 0
        assert len(result.imports) == 0

    def test_handles_syntax_errors(self, temp_syntax_error: Path) -> None:
        """Test graceful handling of files with syntax errors."""
        result = scan_directory(temp_syntax_error)
        assert len(result.errors) > 0


class TestScanResult:
    """Tests for ScanResult properties."""

    def test_third_party_property(self) -> None:
        """Test third_party property filters correctly."""
        result = ScanResult()
        result.imports["requests"] = ImportInfo(
            module_name="requests", import_name="requests", is_stdlib=False
        )
        result.imports["os"] = ImportInfo(
            module_name="os", import_name="os", is_stdlib=True
        )

        assert "requests" in result.third_party
        assert "os" not in result.third_party

    def test_stdlib_property(self) -> None:
        """Test stdlib property filters correctly."""
        result = ScanResult()
        result.imports["requests"] = ImportInfo(
            module_name="requests", import_name="requests", is_stdlib=False
        )
        result.imports["os"] = ImportInfo(
            module_name="os", import_name="os", is_stdlib=True
        )

        assert "os" in result.stdlib
        assert "requests" not in result.stdlib


class TestImportInfo:
    """Tests for ImportInfo dataclass."""

    def test_equality(self) -> None:
        """Test that ImportInfo equality is based on module_name."""
        a = ImportInfo(module_name="requests", import_name="requests")
        b = ImportInfo(module_name="requests", import_name="requests.auth")
        assert a == b

    def test_hash(self) -> None:
        """Test that ImportInfo hash is based on module_name."""
        a = ImportInfo(module_name="requests", import_name="requests")
        b = ImportInfo(module_name="requests", import_name="requests.auth")
        assert hash(a) == hash(b)
