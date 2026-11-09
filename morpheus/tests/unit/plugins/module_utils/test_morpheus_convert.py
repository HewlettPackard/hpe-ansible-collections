# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""The Morpheus wire-value conversions (module_utils/morpheus_convert.py)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from openapi.types import UNSET

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import flag, is_secret_key, to_bool, to_onoff, to_rfc3339


@pytest.mark.parametrize(
    ("value", "expected"),
    [("on", True), ("off", False), (True, True), (False, False), ("true", True), ("no", False), (None, None), ("", None), ("maybe", None)],
)
def test_to_bool(value, expected):
    assert to_bool(value) is expected


@pytest.mark.parametrize("value", [True, False])
def test_onoff_round_trips(value):
    assert to_bool(to_onoff(value)) is value


@pytest.mark.parametrize(
    ("key", "expected"),
    [
        ("password", True),
        ("apiPassword", True),
        ("winrmPwd", True),
        ("clientSecret", True),
        ("sshKey", True),
        ("privateKey", True),
        ("username", False),
        ("applianceUrl", False),
        ("passwordHash", True),  # hashes are filtered separately, but the key still looks secret
    ],
)
def test_is_secret_key(key, expected):
    assert is_secret_key(key) is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, None),
        (datetime(2027, 10, 7, tzinfo=timezone.utc), "2027-10-07T00:00:00Z"),
        # Another zone is rendered in UTC; a naive timestamp is taken as UTC.
        (datetime(2027, 10, 7, 2, 30, tzinfo=timezone(timedelta(hours=2))), "2027-10-07T00:30:00Z"),
        (datetime(2027, 10, 7, 0, 0, 5, 123456), "2027-10-07T00:00:05Z"),
    ],
)
def test_to_rfc3339(value, expected):
    assert to_rfc3339(value) == expected


@pytest.mark.parametrize("value, expected", [(True, True), (False, False), (None, False), (UNSET, False), ("true", False), (1, False)])
def test_flag_is_true_only_when_the_api_says_so(value, expected):
    assert flag(value) is expected
