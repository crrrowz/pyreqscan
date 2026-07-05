# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2024-12-24

### Added

- **Core Features**
  - AST-based Python import scanning (accurate, no regex)
  - Recursive directory scanning with smart exclusions
  - Automatic standard library detection via `sys.stdlib_module_names`
  - Cross-platform support (Windows, macOS, Linux)

- **Version Resolution**
  - PyPI JSON API integration for latest version lookup
  - Concurrent version resolution with ThreadPoolExecutor
  - Stable version filtering (excludes alpha/beta/rc/dev)
  - Offline mode with `--no-version` flag

- **Environment & Installation**
  - `--init-env` to auto-create cross-platform virtual environments
  - `--install` to automatically `pip install` generated requirements
  - Automatic VS Code integration: Generates `.vscode/settings.json` to auto-activate `.venv`
  - Helper wrapper scripts (`scripts/setup-env.ps1` and `.sh`) for one-click setup and activation

- **Requirements Generation**
  - Multiple version pinning styles: `exact` (==), `compatible` (~=), `minimum` (>=), `none`
  - Default pinning changed to `exact` (==)
  - Auto-generated header comments with metadata
  - Automatic backup of existing requirements.txt
  - Alphabetically sorted output

- **Smart Detection**
  - Dynamic stdlib detection (Python 3.10+ built-in, stdlib-list fallback)
  - Import name → PyPI package name mapping (cv2→opencv-python, PIL→Pillow, etc.)
  - Local package detection (skips project-internal imports)
  - Relative import filtering

- **CLI Options**
  - `--dry-run` — Preview without writing
  - `--pin <style>` — Choose version pinning strategy
  - `--no-version` — Skip PyPI lookups (offline mode)
  - `--verbose` — Detailed scanning output
  - `--no-color` — Disable colorized output
  - `-o <file>` — Custom output path

- **Developer Experience**
  - Installable as `pyreqscan` CLI command
  - Python API for library usage
  - Comprehensive test suite with mocked HTTP
  - CI/CD with GitHub Actions
  - Type hints throughout codebase

---

## [Unreleased]

### Planned

- Configuration file support (`.pyreqscanrc`)
- `pyproject.toml` / `setup.cfg` dependency format output
- Conda environment.yml output
- Package grouping by category
- Version constraint inference from code usage
