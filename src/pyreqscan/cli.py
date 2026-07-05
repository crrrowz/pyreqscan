"""
Command-line interface for pyreqscan.
"""

import argparse
import json
import subprocess
import sys
import venv
from pathlib import Path
from typing import List, Optional

from pyreqscan import __version__
from pyreqscan.colors import ColorPrinter
from pyreqscan.generator import generate_requirements, write_requirements
from pyreqscan.resolver import resolve_multiple
from pyreqscan.scanner import scan_directory


def parse_args(args: Optional[List[str]] = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="pyreqscan",
        description=(
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "  📦 PyReqScan — Smart Python Requirements Generator\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "\n"
            "  Scans Python projects for import statements and\n"
            "  auto-generates requirements.txt with latest PyPI versions.\n"
            "\n"
            "  Features:\n"
            "    • AST-based import scanning (no regex)\n"
            "    • Dynamic stdlib detection (sys.stdlib_module_names)\n"
            "    • Concurrent PyPI version resolution\n"
            "    • 100+ import→PyPI name mappings (cv2→opencv-python)\n"
            "    • Cross-platform venv creation\n"
        ),
        epilog=(
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "  Examples:\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "\n"
            "  pyreqscan .                         Scan current directory\n"
            "  pyreqscan ./my-project              Scan specific project\n"
            "  pyreqscan . -o reqs.txt             Custom output file\n"
            "  pyreqscan . --pin compatible        Pin with ~= operator\n"
            "  pyreqscan . --no-version            Offline mode (no PyPI)\n"
            "  pyreqscan . --dry-run               Preview without writing\n"
            "  pyreqscan . --install               Generate + pip install\n"
            "  pyreqscan . --init-env              Create .venv + install\n"
            "  pyreqscan . --init-env --install    Full setup in one command\n"
            "\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "  One-Command Auto Setup (venv + install + activate):\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "\n"
            "  Windows PowerShell:   .\\scripts\\setup-env.ps1\n"
            "  macOS / Linux:        source scripts/setup-env.sh\n"
            "\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "  Manual Activation (after --init-env):\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "\n"
            "  Windows PowerShell:   .\\.venv\\Scripts\\Activate.ps1\n"
            "  Windows CMD:          .\\.venv\\Scripts\\activate.bat\n"
            "  Windows Git Bash:     source .venv/Scripts/activate\n"
            "  macOS / Linux:        source .venv/bin/activate\n"
            "\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "directory",
        nargs="?",
        default=None,
        help="Directory to scan (required)",
    )

    parser.add_argument(
        "-V", "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    parser.add_argument(
        "-o", "--output",
        default="requirements.txt",
        metavar="FILE",
        help="Output file path (default: requirements.txt)",
    )

    parser.add_argument(
        "--pin",
        choices=["exact", "compatible", "minimum", "none"],
        default="exact",
        help="Version pinning style (default: exact ==)",
    )

    parser.add_argument(
        "--no-version",
        action="store_true",
        help="Skip PyPI version resolution (offline mode)",
    )

    parser.add_argument(
        "--no-header",
        action="store_true",
        help="Don't include header comments in output",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview output without writing to file",
    )

    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="Don't backup existing requirements.txt",
    )

    parser.add_argument(
        "--include-stdlib",
        action="store_true",
        help="Include standard library modules in output",
    )

    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colorized output",
    )

    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show detailed scanning information",
    )

    parser.add_argument(
        "--install",
        action="store_true",
        help="Auto-install packages after generating requirements.txt",
    )

    parser.add_argument(
        "--init-env",
        action="store_true",
        help="Create a .venv virtual environment in the target directory",
    )

    parser.add_argument(
        "--env-path",
        default=".venv",
        metavar="PATH",
        help="Virtual environment directory name (default: .venv)",
    )

    parsed = parser.parse_args(args)

    # Show help if no directory provided (bare `pyreqscan`)
    if parsed.directory is None:
        parser.print_help(sys.stderr)
        sys.exit(0)

    return parsed


def _get_venv_python(env_dir: Path) -> Path:
    """Get the Python executable path inside a venv (cross-platform)."""
    if sys.platform == "win32":
        return env_dir / "Scripts" / "python.exe"
    return env_dir / "bin" / "python"


def _get_venv_pip(env_dir: Path) -> Path:
    """Get the pip executable path inside a venv (cross-platform)."""
    if sys.platform == "win32":
        return env_dir / "Scripts" / "pip.exe"
    return env_dir / "bin" / "pip"


def _get_activation_command(env_dir: Path) -> str:
    """Get the activation command for the current platform."""
    if sys.platform == "win32":
        return f".\\{env_dir.name}\\Scripts\\Activate.ps1"
    return f"source {env_dir.name}/bin/activate"


def _setup_vscode_env(project_root: Path, env_name: str, printer: ColorPrinter) -> None:
    """Create .vscode/settings.json to auto-activate in VS Code."""
    vscode_dir = project_root / ".vscode"
    vscode_dir.mkdir(exist_ok=True)
    
    settings_file = vscode_dir / "settings.json"
    settings = {}
    
    if settings_file.exists():
        try:
            settings = json.loads(settings_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
            
    # Set the Python interpreter path based on OS
    if sys.platform == "win32":
        python_path = f"${{workspaceFolder}}/{env_name}/Scripts/python.exe"
    else:
        python_path = f"${{workspaceFolder}}/{env_name}/bin/python"
        
    settings["python.defaultInterpreterPath"] = python_path
    settings["python.terminal.activateEnvironment"] = True
    
    settings_file.write_text(json.dumps(settings, indent=4), encoding="utf-8")
    print(
        f"  {printer.success('✓')} Configured VS Code auto-activation (.vscode/settings.json)",
        file=sys.stderr,
    )


def _create_venv(env_dir: Path, printer: ColorPrinter) -> bool:
    """
    Create a virtual environment.

    Args:
        env_dir: Path to create the venv in.
        printer: ColorPrinter for output.

    Returns:
        True if successful, False otherwise.
    """
    if env_dir.exists():
        python_path = _get_venv_python(env_dir)
        if python_path.exists():
            print(
                f"  {printer.info('ℹ')} Virtual environment already exists at "
                f"{printer.filepath(str(env_dir))}",
                file=sys.stderr,
            )
            
            # Setup VS Code auto-activation even if it exists
            _setup_vscode_env(env_dir.parent, env_dir.name, printer)
            
            # Show activation command
            activate_cmd = _get_activation_command(env_dir)
            print(
                f"\n  {printer.header('To activate:')}\n"
                f"    {printer.info(activate_cmd)}\n",
                file=sys.stderr,
            )
            return True

    print(
        f"  Creating virtual environment at {printer.filepath(str(env_dir))}...",
        file=sys.stderr,
    )

    try:
        venv.create(str(env_dir), with_pip=True, clear=False)

        python_path = _get_venv_python(env_dir)
        if python_path.exists():
            print(
                f"  {printer.success('✓')} Virtual environment created successfully!",
                file=sys.stderr,
            )
            
            # Setup VS Code auto-activation
            _setup_vscode_env(env_dir.parent, env_dir.name, printer)

            # Show activation command
            activate_cmd = _get_activation_command(env_dir)
            print(
                f"\n  {printer.header('To activate:')}\n"
                f"    {printer.info(activate_cmd)}\n",
                file=sys.stderr,
            )
            return True
        else:
            print(
                printer.error("  ✗ venv created but Python executable not found."),
                file=sys.stderr,
            )
            return False

    except Exception as e:
        print(
            printer.error(f"  ✗ Failed to create venv: {e}"),
            file=sys.stderr,
        )
        return False


def _print_progress(
    pkg: str,
    result: object,
    current: int,
    total: int,
    printer: ColorPrinter,
) -> None:
    """Print version resolution progress."""
    from pyreqscan.resolver import PackageVersion
    if not isinstance(result, PackageVersion):
        return

    status = printer.success("✓") if result.resolved else printer.warning("✗")
    ver = printer.version(result.version or "???")
    name = printer.package(pkg)
    progress = printer.dim(f"[{current}/{total}]")
    print(f"  {progress} {status} {name} → {ver}", file=sys.stderr)


def main(args: Optional[List[str]] = None) -> int:
    """Main entry point for the CLI."""
    parsed = parse_args(args)
    printer = ColorPrinter(enabled=not parsed.no_color)

    target = Path(parsed.directory).resolve()

    try:
        # ── Step 0: Init virtual environment (if requested) ─────────────
        venv_python = None
        if parsed.init_env:
            print(
                printer.header("\n🐍 PyReqScan — Setting up virtual environment...\n"),
                file=sys.stderr,
            )

            env_dir = target / parsed.env_path
            success = _create_venv(env_dir, printer)
            if not success:
                return 1

            venv_python = _get_venv_python(env_dir)

            if not parsed.install:
                # If only --init-env was passed (without --install), we stop here.
                return 0

        # ── Step 1: Scan ────────────────────────────────────────────────
        print(printer.header("\n📦 PyReqScan — Scanning for imports...\n"), file=sys.stderr)

        scan_result = scan_directory(
            root=target,
            include_stdlib=parsed.include_stdlib,
        )

        third_party = scan_result.third_party
        stdlib_count = len(scan_result.stdlib)

        print(
            f"  Scanned {printer.info(str(scan_result.scanned_files))} Python files",
            file=sys.stderr,
        )
        print(
            f"  Found {printer.info(str(len(third_party)))} third-party imports "
            f"({printer.dim(str(stdlib_count) + ' stdlib skipped')})",
            file=sys.stderr,
        )

        if scan_result.errors and parsed.verbose:
            print(printer.warning(f"\n  ⚠ {len(scan_result.errors)} file(s) had errors:"), file=sys.stderr)
            for fpath, err in scan_result.errors[:5]:
                print(f"    {printer.dim(fpath)}: {err}", file=sys.stderr)

        if not third_party:
            print(printer.warning("\n  No third-party dependencies found."), file=sys.stderr)
            return 0

        # Show discovered packages
        if parsed.verbose:
            print(printer.header("\n  Discovered packages:"), file=sys.stderr)
            for name, info in sorted(third_party.items()):
                pypi = info.pypi_name or name
                files_count = len(info.source_files)
                print(
                    f"    {printer.package(pypi)} "
                    f"(import: {name}, {files_count} file{'s' if files_count > 1 else ''})",
                    file=sys.stderr,
                )

        # ── Step 2: Resolve versions ────────────────────────────────────
        versions = None
        if not parsed.no_version:
            print(
                printer.header("\n🔍 Resolving latest versions from PyPI...\n"),
                file=sys.stderr,
            )

            pypi_names = list({
                info.pypi_name or name
                for name, info in third_party.items()
            })

            progress_cb = (
                lambda pkg, res, cur, tot: _print_progress(pkg, res, cur, tot, printer)
            ) if parsed.verbose else None

            versions = resolve_multiple(
                pypi_names,
                on_progress=progress_cb,
            )

            resolved = sum(1 for v in versions.values() if v.resolved)
            failed = len(versions) - resolved
            print(
                f"\n  Resolved {printer.success(str(resolved))}/{len(versions)} versions",
                file=sys.stderr,
            )
            if failed > 0:
                print(
                    f"  {printer.warning(str(failed))} package(s) could not be resolved",
                    file=sys.stderr,
                )

        # ── Step 3: Generate requirements.txt ───────────────────────────
        content = generate_requirements(
            scan_result=scan_result,
            versions=versions,
            pin_style=parsed.pin if not parsed.no_version else "none",
            header=not parsed.no_header,
        )

        if parsed.dry_run:
            print(printer.header("\n📋 Preview (--dry-run):\n"), file=sys.stderr)
            print(content)
            return 0

        # Write the file
        output_path = Path(parsed.output)
        write_requirements(
            content=content,
            output_path=output_path,
            backup=not parsed.no_backup,
        )

        print(
            f"\n{printer.success('✅ Generated')} {printer.filepath(str(output_path))} "
            f"with {printer.info(str(len(third_party)))} dependencies",
            file=sys.stderr,
        )

        # ── Step 4: Auto-install ────────────────────────────────────────
        if parsed.install:
            print(
                printer.header("\n📥 Installing packages...\n"),
                file=sys.stderr,
            )

            # Determine which Python executable to use for pip
            if venv_python:
                # We just created a venv with --init-env
                python_exe = str(venv_python)
            else:
                # Check if we are currently inside an activated virtual environment
                import os
                virtual_env = os.environ.get("VIRTUAL_ENV")
                if virtual_env:
                    venv_path = Path(virtual_env)
                    if sys.platform == "win32":
                        python_exe = str(venv_path / "Scripts" / "python.exe")
                    else:
                        python_exe = str(venv_path / "bin" / "python")
                else:
                    # Fallback to the Python that is running pyreqscan
                    python_exe = sys.executable

            install_cmd = [
                python_exe, "-m", "pip", "install", "-r", str(output_path),
            ]

            try:
                result = subprocess.run(
                    install_cmd,
                    check=False,
                    capture_output=False,
                )

                if result.returncode == 0:
                    print(
                        f"\n{printer.success('✅ All packages installed successfully!')}",
                        file=sys.stderr,
                    )
                    if venv_python:
                        activate_cmd = _get_activation_command(
                            target / parsed.env_path
                        )
                        print(
                            f"\n  {printer.header('Activate your environment:')}\n"
                            f"    {printer.info(activate_cmd)}\n",
                            file=sys.stderr,
                        )
                else:
                    print(
                        printer.error(
                            f"\n❌ pip install failed (exit code {result.returncode}). "
                            f"Run manually: pip install -r {output_path}\n"
                        ),
                        file=sys.stderr,
                    )
                    return result.returncode
            except OSError as e:
                print(
                    printer.error(f"\n❌ Could not run pip: {e}\n"),
                    file=sys.stderr,
                )
                return 1
        else:
            print("", file=sys.stderr)

        return 0

    except FileNotFoundError as e:
        print(printer.error(f"Error: {e}"), file=sys.stderr)
        return 1
    except NotADirectoryError as e:
        print(printer.error(f"Error: {e}"), file=sys.stderr)
        return 1
    except PermissionError as e:
        print(printer.error(f"Error: Permission denied — {e}"), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
