# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""The Morpheus wire-value conversions (module_utils/morpheus_convert.py)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from openapi.types import UNSET

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import (
    as_isoformat,
    flag,
    from_rfc3339,
    is_secret_key,
    to_bool,
    to_onoff,
    to_rfc3339,
)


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


@pytest.mark.parametrize(
    "text, expected",
    [
        # The forms fromisoformat refused before Python 3.11: "Z", and a
        # fraction of other than three or six digits. Pinned as the rewrite,
        # since on a current interpreter the parse would pass without it.
        ("2026-01-31T00:00:00Z", "2026-01-31T00:00:00+00:00"),
        ("2026-01-31t00:00:00z", "2026-01-31t00:00:00+00:00"),
        ("2026-01-31T00:00:00.1Z", "2026-01-31T00:00:00.100000+00:00"),
        ("2026-01-31T00:00:00.123456789+02:00", "2026-01-31T00:00:00.123456+02:00"),
        # Already in isoformat's form, or not a timestamp at all: unchanged.
        ("2026-01-31T00:00:00+02:00", "2026-01-31T00:00:00+02:00"),
        ("2026-01-31T00:00:00", "2026-01-31T00:00:00"),
        ("yesterday", "yesterday"),
    ],
)
def test_as_isoformat(text, expected):
    assert as_isoformat(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("2026-01-31T00:00:00Z", datetime(2026, 1, 31, tzinfo=timezone.utc)),
        ("2026-01-31T01:00:00.5+01:00", datetime(2026, 1, 31, 1, 0, 0, 500000, tzinfo=timezone(timedelta(hours=1)))),
        # RFC 3339 requires an offset; the standard library alone would take a naive time.
        ("2026-01-31T00:00:00", None),
        ("2026-13-01T00:00:00Z", None),
        ("yesterday", None),
    ],
)
def test_from_rfc3339(text, expected):
    assert from_rfc3339(text) == expected


@pytest.mark.parametrize("value, expected", [(True, True), (False, False), (None, False), (UNSET, False), ("true", False), (1, False)])
def test_flag_is_true_only_when_the_api_says_so(value, expected):
    assert flag(value) is expected
