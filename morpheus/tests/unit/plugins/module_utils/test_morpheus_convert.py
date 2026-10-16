# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""The Morpheus wire-value conversions (module_utils/morpheus_convert.py)."""

from __future__ import annotations

import pytest

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import is_secret_key, to_bool, to_onoff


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
