"""
PyPI version resolver for pyreqscan.

Queries the PyPI JSON API to fetch the latest stable version
for each discovered third-party package.
"""

import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from pyreqscan.config import MAX_CONCURRENT_REQUESTS, PYPI_API_URL, PYPI_TIMEOUT


@dataclass
class PackageVersion:
    """
    Resolved version information for a package.

    Attributes:
        package_name: The PyPI package name.
        version: The latest stable version string.
        resolved: Whether the version was successfully resolved.
        error: Error message if resolution failed.
    """
    package_name: str
    version: Optional[str] = None
    resolved: bool = False
    error: Optional[str] = None


def _is_stable_version(version: str) -> bool:
    """
    Check if a version string represents a stable release.

    Excludes pre-releases (alpha, beta, rc, dev).

    Args:
        version: Version string to check.

    Returns:
        True if the version is stable.
    """
    unstable_patterns = re.compile(
        r"(a|alpha|b|beta|rc|dev|pre|post)\d*",
        re.IGNORECASE,
    )
    return not bool(unstable_patterns.search(version))


def resolve_package_version(
    package_name: str,
    prefer_stable: bool = True,
) -> PackageVersion:
    """
    Query PyPI API to get the latest version of a package.

    Args:
        package_name: The PyPI package name to look up.
        prefer_stable: If True, prefer the latest stable version.

    Returns:
        PackageVersion with the resolved version info.
    """
    import requests

    url = PYPI_API_URL.format(package=package_name)

    try:
        response = requests.get(url, timeout=PYPI_TIMEOUT)

        if response.status_code == 404:
            return PackageVersion(
                package_name=package_name,
                resolved=False,
                error=f"Package '{package_name}' not found on PyPI",
            )

        response.raise_for_status()
        data = response.json()

        # Get the latest version from the API response
        latest_version = data.get("info", {}).get("version", "")

        if prefer_stable and not _is_stable_version(latest_version):
            # Try to find the latest stable version from releases
            releases = data.get("releases", {})
            stable_versions = [
                v for v in releases.keys()
                if _is_stable_version(v) and len(releases[v]) > 0
            ]

            if stable_versions:
                # Sort by parsed version components
                stable_versions.sort(
                    key=lambda v: _parse_version_tuple(v),
                    reverse=True,
                )
                latest_version = stable_versions[0]

        return PackageVersion(
            package_name=package_name,
            version=latest_version,
            resolved=bool(latest_version),
        )

    except requests.exceptions.Timeout:
        return PackageVersion(
            package_name=package_name,
            resolved=False,
            error=f"Timeout while querying PyPI for '{package_name}'",
        )
    except requests.exceptions.ConnectionError:
        return PackageVersion(
            package_name=package_name,
            resolved=False,
            error="No internet connection. Run with --no-version to skip version resolution.",
        )
    except requests.exceptions.RequestException as e:
        return PackageVersion(
            package_name=package_name,
            resolved=False,
            error=f"HTTP error for '{package_name}': {e}",
        )
    except (ValueError, KeyError) as e:
        return PackageVersion(
            package_name=package_name,
            resolved=False,
            error=f"Invalid response from PyPI for '{package_name}': {e}",
        )


def _parse_version_tuple(version: str) -> Tuple[int, ...]:
    """
    Parse a version string into a comparable tuple of integers.

    Args:
        version: Version string (e.g., '1.2.3').

    Returns:
        Tuple of integers for comparison.
    """
    parts: List[int] = []
    for part in version.split("."):
        # Extract only numeric portion
        match = re.match(r"(\d+)", part)
        if match:
            parts.append(int(match.group(1)))
    return tuple(parts) if parts else (0,)


def resolve_multiple(
    package_names: List[str],
    prefer_stable: bool = True,
    max_workers: Optional[int] = None,
    on_progress: Optional[object] = None,
) -> Dict[str, PackageVersion]:
    """
    Resolve versions for multiple packages concurrently.

    Args:
        package_names: List of PyPI package names.
        prefer_stable: If True, prefer stable versions.
        max_workers: Maximum concurrent threads (defaults to MAX_CONCURRENT_REQUESTS).
        on_progress: Optional callback(package_name, result, current, total).

    Returns:
        Dictionary mapping package name to PackageVersion.
    """
    if max_workers is None:
        max_workers = min(MAX_CONCURRENT_REQUESTS, len(package_names))

    results: Dict[str, PackageVersion] = {}
    total = len(package_names)

    if total == 0:
        return results

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_pkg = {
            executor.submit(resolve_package_version, pkg, prefer_stable): pkg
            for pkg in package_names
        }

        for i, future in enumerate(as_completed(future_to_pkg), 1):
            pkg = future_to_pkg[future]
            try:
                result = future.result()
                results[pkg] = result
            except Exception as e:
                results[pkg] = PackageVersion(
                    package_name=pkg,
                    resolved=False,
                    error=str(e),
                )

            if on_progress is not None and callable(on_progress):
                on_progress(pkg, results[pkg], i, total)  # type: ignore[operator]

    return results
