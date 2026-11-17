# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Conversion helpers between Ansible values and the Morpheus API/SDK: how
the appliance represents values on the wire, independent of any one module.

AnsibleModule wiring and SDK plumbing live in ``morpheus.py``; helpers here
must not import either.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Optional

# The appliance's own words for a boolean stored in a configuration map.
ON = "on"
OFF = "off"

# How the appliance writes a timestamp: RFC 3339 in UTC, whole seconds, "Z".
RFC3339 = "%Y-%m-%dT%H:%M:%SZ"


def to_rfc3339(value: Optional[datetime]) -> Optional[str]:
    """A timestamp as the appliance writes it (``2026-10-07T00:00:00Z``), or None.

    The SDK parses the API's timestamps into datetimes; a module returns them
    as the strings the API sent (the Terraform provider renders the same form
    with time.RFC3339), not as datetime objects for Ansible to serialise. A
    naive datetime is taken to be UTC, which is how the appliance reports.
    """
    if value is None:
        return None

    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc)

    return value.strftime(RFC3339)


# An RFC 3339 timestamp, split where fromisoformat before Python 3.11 was
# stricter than the RFC: it took no "Z" and only a fraction of three or six
# digits. The date-time and offset grammar is left to fromisoformat.
_RFC3339 = re.compile(r"^(?P<time>\d{4}-\d{2}-\d{2}[Tt ]\d{2}:\d{2}:\d{2})(?:\.(?P<fraction>\d+))?(?P<zone>[Zz]|[+-]\d{2}:\d{2})$")


def from_rfc3339(text: str) -> Optional[datetime]:
    """An RFC 3339 timestamp as an aware datetime, or None when ``text`` is not one.

    The inverse of to_rfc3339, for a timestamp a task passes in. The parsing
    is the standard library's, given the text in the form isoformat writes
    (see as_isoformat): Python 3.11 made fromisoformat accept the whole RFC
    3339 form, but the SDK supports 3.10, where it did not. fromisoformat
    also accepts a naive time, which RFC 3339 does not, so that is refused
    here.
    """
    try:
        value = datetime.fromisoformat(as_isoformat(text))
    except ValueError:
        return None

    return value if value.tzinfo is not None else None


def as_isoformat(text: str) -> str:
    """An RFC 3339 timestamp in the form ``datetime.isoformat`` writes; other text unchanged.

    ``Z`` becomes ``+00:00`` and a fraction is padded or cut to six digits -
    the two RFC 3339 forms fromisoformat refused before Python 3.11. Text that
    is not an RFC 3339 timestamp is returned as it is, for fromisoformat to
    refuse itself.
    """
    match = _RFC3339.match(text)

    if match is None:
        return text

    time, fraction, zone = match.group("time", "fraction", "zone")

    if zone in ("Z", "z"):
        zone = "+00:00"

    if fraction is not None:
        time += "." + fraction[:6].ljust(6, "0")

    return time + zone


def flag(value: Any) -> bool:
    """A boolean the API reports, as a module returns it: true or false, never null.

    The appliance leaves a false boolean out of some responses (whoami writes
    ``isMasterAccount`` only when it is true) and writes ``null`` for an unset
    one in others; both mean false. The provider reports every boolean as
    true or false for the same reason, and the modules follow it, so a
    playbook can compare ``== false`` and a resource module never sees a
    change between an absent boolean and an explicit false. The SDK's Unset
    marker is false too.
    """
    return value is True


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
