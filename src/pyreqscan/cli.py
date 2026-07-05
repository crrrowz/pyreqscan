"""
Command-line interface for pyreqscan.
"""

import argparse
import sys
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
        description="Scan Python projects for imports and auto-generate requirements.txt.",
        epilog="Examples:\n"
               "  pyreqscan                       # Scan current directory\n"
               "  pyreqscan ./my-project           # Scan specific directory\n"
               "  pyreqscan -o reqs.txt            # Custom output file\n"
               "  pyreqscan --pin exact             # Pin exact versions (==)\n"
               "  pyreqscan --no-version            # Skip version resolution\n"
               "  pyreqscan --dry-run               # Preview without writing\n",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "directory",
        nargs="?",
        default=".",
        help="Directory to scan (default: current directory)",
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
        default="compatible",
        help="Version pinning style (default: compatible ~=)",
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

    return parser.parse_args(args)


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
            f"with {printer.info(str(len(third_party)))} dependencies\n",
            file=sys.stderr,
        )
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
