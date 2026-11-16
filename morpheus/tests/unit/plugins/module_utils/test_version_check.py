# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Appliance version checking (module_utils/version_check.py).

parse_appliance_version() and version_at_least() pin the rows the Terraform
provider's gate_test.go checks its own gate against, and what counts as no
version at all. require() and at_least() pin the gate's policy: a hard gate
fails with the exact message and fails open on an unreadable version; the
best-effort check treats an unknown version as "not at least".
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, List, Optional, Tuple

import pytest
from openapi import errors as sdk_errors

from ansible_collections.hpe.morpheus.plugins.module_utils import version_check
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule


class TestApplianceVersion:
    """parse_appliance_version() and version_at_least(), behind
    require(): the rows the provider's gate_test.go checks its own gate
    against, and what counts as no version at all (the gate fails open on
    those)."""

    @pytest.mark.parametrize(
        ("text", "parsed"),
        [
            ("8.0.10", (8, 0, 10)),
            ("9.0.2.18", (9, 0, 2, 18)),
            ("8.0.10-rc1", (8, 0, 10)),
            ("8.0.10+build.7", (8, 0, 10)),
            (" 8.0.10 ", (8, 0, 10)),
            ("v8.0.10", (8, 0, 10)),
        ],
    )
    def test_parses_the_numeric_segments(self, text: str, parsed: Tuple[int, ...]):
        assert version_check.parse_appliance_version(text) == parsed

    @pytest.mark.parametrize("text", [None, "", "9", "dev", "unknown", 9, {"buildVersion": "9.0.1"}])
    def test_anything_without_two_numeric_segments_is_no_version(self, text: Any):
        assert version_check.parse_appliance_version(text) is None

    @pytest.mark.parametrize("version", ["8.0.8", "8.0.9", "8.0.9.4", "7.0.4", "8.0.1"])
    def test_blocks_below_the_minimum(self, version: str):
        assert not version_check.version_at_least(version_check.parse_appliance_version(version) or (), (8, 0, 10))

    @pytest.mark.parametrize("version", ["8.0.10", "8.0.10.1", "8.0.11", "8.1.0", "9.0.2.18", "8.0.10-rc1", " 8.0.10 ", "8.0.100"])
    def test_allows_at_or_above_the_minimum(self, version: str):
        assert version_check.version_at_least(version_check.parse_appliance_version(version) or (), (8, 0, 10))

    def test_a_missing_segment_counts_as_zero(self):
        assert version_check.version_at_least((8, 0, 10), (8, 0, 10, 0))
        assert not version_check.version_at_least((8, 0, 10), (8, 0, 10, 1))


class Failed(Exception):
    """fail_json() called: the module would have exited with these arguments."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(kwargs.get("msg"))
        self.kwargs = kwargs


def fake_module(build_version: Optional[Any] = None, whoami_error: Optional[Exception] = None) -> MorpheusModule:
    """A MorpheusModule whose whoami reports ``build_version``, or raises.

    Built without __init__ so no argument spec or SDK client is needed; only
    the pieces version_check reads are filled in.
    """
    module = object.__new__(MorpheusModule)
    module.params = {}
    module._logged: List[str] = []  # type: ignore[attr-defined]

    def whoami() -> SimpleNamespace:
        if whoami_error is not None:
            raise whoami_error
        return SimpleNamespace(appliance=SimpleNamespace(build_version=build_version))

    # The sdk property returns _sdk when it is already set, so no connection happens.
    module._sdk = SimpleNamespace(authentication=SimpleNamespace(whoami=whoami))  # type: ignore[attr-defined]

    def fail_json(**kwargs: Any) -> None:
        raise Failed(**kwargs)

    module.fail_json = fail_json  # type: ignore[method-assign]
    module.log = module._logged.append  # type: ignore[method-assign, attr-defined]
    return module


def sdk_error() -> sdk_errors.SDKError:
    import httpx

    res = httpx.Response(502, text="bad gateway", request=httpx.Request("GET", "https://morpheus.test/api/whoami"))
    return sdk_errors.SDKError("Bad Gateway", res)


class TestApplianceVersionLookup:
    """appliance_version(): the version, what the appliance reported, and why there is none."""

    def test_a_known_version_has_no_reason(self):
        assert version_check.appliance_version(fake_module("9.0.2.18"), "features") == ((9, 0, 2, 18), "9.0.2.18", None)

    def test_a_failed_whoami_gives_the_api_error_as_the_reason(self):
        version, reported, reason = version_check.appliance_version(fake_module(whoami_error=sdk_error()), "features")

        assert (version, reported) == (None, None)
        assert reason is not None and reason.startswith("the appliance version could not be read (")
        assert "HTTP 502" in reason

    def test_an_unparseable_version_is_named_in_the_reason(self):
        assert version_check.appliance_version(fake_module("dev"), "features") == (None, "dev", "the appliance reports no version ('dev')")


def test_a_minimum_that_is_not_a_version_raises():
    # A malformed constant must not turn into "every appliance passes".
    assert version_check.parse_minimum_version("8.1.2") == (8, 1, 2)

    with pytest.raises(ValueError, match="'dev' is not a version"):
        version_check.parse_minimum_version("dev")


class TestRequire:
    """require(), the hard gate the affinity group modules call before any request."""

    def test_fails_below_the_minimum_with_the_exact_message(self):
        module = fake_module("8.0.9")

        with pytest.raises(Failed) as failed:
            version_check.require(module, "Cluster affinity groups", "8.0.10")

        assert failed.value.kwargs == {
            "msg": "Cluster affinity groups need Morpheus 8.0.10 or later; this appliance reports version 8.0.9. Nothing was changed",
            "appliance_version": "8.0.9",
        }

    @pytest.mark.parametrize("version", ["8.0.10", "9.0.2.18"])
    def test_passes_at_or_above_the_minimum(self, version: str):
        version_check.require(fake_module(version), "Cluster affinity groups", "8.0.10")

    def test_fails_open_when_whoami_fails(self):
        module = fake_module(whoami_error=sdk_error())
        version_check.require(module, "Cluster affinity groups", "8.0.10")
        assert "the appliance version could not be read" in module._logged[0]  # type: ignore[attr-defined]

    @pytest.mark.parametrize("reported", [None, "", "dev"])
    def test_fails_open_on_an_unparseable_version(self, reported: Optional[str]):
        module = fake_module(reported)
        version_check.require(module, "Cluster affinity groups", "8.0.10")
        assert "the appliance reports no version" in module._logged[0]  # type: ignore[attr-defined]

    def test_a_non_api_error_propagates(self):
        with pytest.raises(RuntimeError):
            version_check.require(fake_module(whoami_error=RuntimeError("bug")), "features", "8.0.10")

    def test_a_bad_minimum_is_a_programming_error(self):
        with pytest.raises(ValueError, match="not a version"):
            version_check.require(fake_module("9.0.0"), "features", "dev")


class TestAtLeast:
    """at_least(), the best-effort check: an unknown version counts as not at least."""

    def test_true_at_or_above(self):
        assert version_check.at_least(fake_module("9.0.2.18"), "features", "8.0.10")

    def test_false_below(self):
        assert not version_check.at_least(fake_module("8.0.9"), "features", "8.0.10")

    def test_false_when_the_version_is_unknown(self):
        assert not version_check.at_least(fake_module(whoami_error=sdk_error()), "features", "8.0.10")
        assert not version_check.at_least(fake_module("dev"), "features", "8.0.10")

    def test_a_bad_minimum_is_a_programming_error(self):
        with pytest.raises(ValueError, match="not a version"):
            version_check.at_least(fake_module("9.0.0"), "features", "dev")
