# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Conversion helpers between Ansible values and the Morpheus API/SDK: how
the appliance represents values on the wire, independent of any one module.

AnsibleModule wiring and SDK plumbing live in ``morpheus.py``; helpers here
must not import either.
"""

from __future__ import annotations

from typing import Any, Optional

# The appliance's own words for a boolean stored in a configuration map.
ON = "on"
OFF = "off"


def to_bool(value: Any) -> Optional[bool]:
    """A configuration-map boolean: Morpheus stores "on"/"off" (or a real boolean).

    Returns None for unset or unrecognised values - never False, so an absent
    key cannot be mistaken for an explicit "off".
    """
    if isinstance(value, bool):
        return value

    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ("on", "true", "yes", "1"):
            return True
        if lowered in ("off", "false", "no", "0"):
            return False

    return None


def to_onoff(value: bool) -> str:
    """The wire form of a configuration-map boolean."""
    return ON if value else OFF


def is_secret_key(key: str) -> bool:
    """Whether the appliance masks this configuration key on read.

    ConfigUtility.deepCleanValues masks values under keys containing
    "password" or "pwd"; the zones controller additionally matches "secret",
    "sshkey" and "privatekey".
    """
    lowered = key.lower()

    return "password" in lowered or "pwd" in lowered or "secret" in lowered or "sshkey" in lowered or "privatekey" in lowered
