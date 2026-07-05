"""
Unit tests for the resolver module.
"""

from unittest.mock import MagicMock, patch

import pytest

from pyreqscan.resolver import (
    PackageVersion,
    _is_stable_version,
    _parse_version_tuple,
    resolve_multiple,
    resolve_package_version,
)


class TestIsStableVersion:
    """Tests for _is_stable_version."""

    def test_stable_versions(self) -> None:
        assert _is_stable_version("1.0.0") is True
        assert _is_stable_version("2.31.0") is True
        assert _is_stable_version("0.1.0") is True

    def test_unstable_versions(self) -> None:
        assert _is_stable_version("1.0.0a1") is False
        assert _is_stable_version("2.0.0b2") is False
        assert _is_stable_version("3.0.0rc1") is False
        assert _is_stable_version("1.0.0dev3") is False
        assert _is_stable_version("1.0.0alpha1") is False
        assert _is_stable_version("1.0.0beta2") is False


class TestParseVersionTuple:
    """Tests for _parse_version_tuple."""

    def test_simple_version(self) -> None:
        assert _parse_version_tuple("1.2.3") == (1, 2, 3)

    def test_two_part_version(self) -> None:
        assert _parse_version_tuple("1.2") == (1, 2)

    def test_single_version(self) -> None:
        assert _parse_version_tuple("42") == (42,)

    def test_version_with_suffix(self) -> None:
        result = _parse_version_tuple("1.2.3rc1")
        assert result[0] == 1
        assert result[1] == 2

    def test_empty_version(self) -> None:
        assert _parse_version_tuple("") == (0,)


class TestResolvePackageVersion:
    """Tests for resolve_package_version."""

    @patch("pyreqscan.resolver.requests")
    def test_successful_resolve(self, mock_requests: MagicMock) -> None:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "info": {"version": "2.31.0"},
            "releases": {"2.31.0": [{}], "2.30.0": [{}]},
        }
        mock_requests.get.return_value = mock_response

        result = resolve_package_version("requests")

        assert result.resolved is True
        assert result.version == "2.31.0"
        assert result.package_name == "requests"

    @patch("pyreqscan.resolver.requests")
    def test_not_found(self, mock_requests: MagicMock) -> None:
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_requests.get.return_value = mock_response

        result = resolve_package_version("nonexistent-pkg-xyz")

        assert result.resolved is False
        assert "not found" in (result.error or "").lower()

    @patch("pyreqscan.resolver.requests")
    def test_timeout(self, mock_requests: MagicMock) -> None:
        import requests as real_requests
        mock_requests.get.side_effect = real_requests.exceptions.Timeout()
        mock_requests.exceptions = real_requests.exceptions

        result = resolve_package_version("some-package")

        assert result.resolved is False
        assert "timeout" in (result.error or "").lower()

    @patch("pyreqscan.resolver.requests")
    def test_connection_error(self, mock_requests: MagicMock) -> None:
        import requests as real_requests
        mock_requests.get.side_effect = real_requests.exceptions.ConnectionError()
        mock_requests.exceptions = real_requests.exceptions

        result = resolve_package_version("some-package")

        assert result.resolved is False
        assert "connection" in (result.error or "").lower() or "internet" in (result.error or "").lower()


class TestResolveMultiple:
    """Tests for resolve_multiple."""

    @patch("pyreqscan.resolver.resolve_package_version")
    def test_resolves_all(self, mock_resolve: MagicMock) -> None:
        mock_resolve.return_value = PackageVersion(
            package_name="test",
            version="1.0.0",
            resolved=True,
        )

        results = resolve_multiple(["pkg1", "pkg2", "pkg3"])

        assert len(results) == 3
        assert all(r.resolved for r in results.values())

    def test_empty_list(self) -> None:
        results = resolve_multiple([])
        assert results == {}

    @patch("pyreqscan.resolver.resolve_package_version")
    def test_progress_callback(self, mock_resolve: MagicMock) -> None:
        mock_resolve.return_value = PackageVersion(
            package_name="test", version="1.0.0", resolved=True,
        )

        calls: list = []
        results = resolve_multiple(
            ["pkg1", "pkg2"],
            on_progress=lambda pkg, res, cur, tot: calls.append(cur),
        )

        assert len(calls) == 2


class TestPackageVersion:
    """Tests for PackageVersion dataclass."""

    def test_defaults(self) -> None:
        pv = PackageVersion(package_name="test")
        assert pv.version is None
        assert pv.resolved is False
        assert pv.error is None
