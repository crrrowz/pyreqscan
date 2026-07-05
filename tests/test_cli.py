"""
Integration tests for the CLI module.
"""

from pathlib import Path

from pyreqscan.cli import main, parse_args


class TestParseArgs:
    """Tests for argument parsing."""

    def test_default_directory(self) -> None:
        args = parse_args([])
        assert args.directory == "."

    def test_custom_directory(self) -> None:
        args = parse_args(["/some/path"])
        assert args.directory == "/some/path"

    def test_output_option(self) -> None:
        args = parse_args(["-o", "deps.txt"])
        assert args.output == "deps.txt"

    def test_pin_style(self) -> None:
        args = parse_args(["--pin", "exact"])
        assert args.pin == "exact"

    def test_no_version(self) -> None:
        args = parse_args(["--no-version"])
        assert args.no_version is True

    def test_dry_run(self) -> None:
        args = parse_args(["--dry-run"])
        assert args.dry_run is True

    def test_no_header(self) -> None:
        args = parse_args(["--no-header"])
        assert args.no_header is True

    def test_no_backup(self) -> None:
        args = parse_args(["--no-backup"])
        assert args.no_backup is True

    def test_include_stdlib(self) -> None:
        args = parse_args(["--include-stdlib"])
        assert args.include_stdlib is True

    def test_no_color(self) -> None:
        args = parse_args(["--no-color"])
        assert args.no_color is True

    def test_verbose(self) -> None:
        args = parse_args(["-v"])
        assert args.verbose is True


class TestMain:
    """Integration tests for the main function."""

    def test_basic_execution(self, temp_project: Path, capsys) -> None:
        exit_code = main([
            str(temp_project), "--dry-run", "--no-version", "--no-color",
        ])
        assert exit_code == 0

        captured = capsys.readouterr()
        assert "requests" in captured.out.lower()

    def test_dry_run_no_file_written(self, temp_project: Path) -> None:
        main([str(temp_project), "--dry-run", "--no-version", "--no-color"])
        assert not (temp_project / "requirements.txt").exists()

    def test_nonexistent_directory(self, capsys) -> None:
        exit_code = main(["/nonexistent/path/12345", "--no-color"])
        assert exit_code == 1

    def test_empty_directory(self, temp_empty_dir: Path, capsys) -> None:
        exit_code = main([
            str(temp_empty_dir), "--no-version", "--no-color",
        ])
        assert exit_code == 0

    def test_writes_file(self, temp_project: Path) -> None:
        output = temp_project / "requirements.txt"
        main([
            str(temp_project),
            "-o", str(output),
            "--no-version",
            "--no-color",
            "--no-backup",
        ])
        assert output.exists()
        content = output.read_text()
        assert "requests" in content.lower()
