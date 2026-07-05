"""
Cross-platform terminal color support for pyreqscan.
"""

import os
import sys
from typing import Dict

COLORS: Dict[str, str] = {
    "reset": "\033[0m",
    "bold": "\033[1m",
    "dim": "\033[2m",
    "red": "\033[31m",
    "green": "\033[32m",
    "yellow": "\033[33m",
    "blue": "\033[34m",
    "magenta": "\033[35m",
    "cyan": "\033[36m",
    "white": "\033[37m",
    "bright_blue": "\033[94m",
    "bright_green": "\033[92m",
    "bright_magenta": "\033[95m",
    "bright_white": "\033[97m",
}


def _supports_color() -> bool:
    """Check if the terminal supports color output."""
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    if not hasattr(sys.stdout, "isatty") or not sys.stdout.isatty():
        return False
    if sys.platform == "win32":
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
            return True
        except Exception:
            return bool(
                os.environ.get("WT_SESSION")
                or os.environ.get("TERM_PROGRAM") == "vscode"
                or os.environ.get("ANSICON")
            )
    return True


_COLOR_SUPPORTED: bool = _supports_color()


class ColorPrinter:
    """A utility class for printing colored text to the terminal."""

    def __init__(self, enabled: bool = True) -> None:
        self._enabled = enabled and _COLOR_SUPPORTED

    @property
    def enabled(self) -> bool:
        return self._enabled

    def colorize(self, text: str, color: str, bold: bool = False) -> str:
        if not self._enabled:
            return text
        color_code = COLORS.get(color, "")
        bold_code = COLORS["bold"] if bold else ""
        return f"{bold_code}{color_code}{text}{COLORS['reset']}"

    def success(self, text: str) -> str:
        return self.colorize(text, "green")

    def error(self, text: str) -> str:
        return self.colorize(text, "red", bold=True)

    def warning(self, text: str) -> str:
        return self.colorize(text, "yellow")

    def info(self, text: str) -> str:
        return self.colorize(text, "cyan")

    def dim(self, text: str) -> str:
        return self.colorize(text, "dim")

    def package(self, text: str) -> str:
        return self.colorize(text, "bright_blue", bold=True)

    def version(self, text: str) -> str:
        return self.colorize(text, "bright_green")

    def filepath(self, text: str) -> str:
        return self.colorize(text, "bright_magenta")

    def header(self, text: str) -> str:
        return self.colorize(text, "bright_white", bold=True)


default_printer = ColorPrinter()
