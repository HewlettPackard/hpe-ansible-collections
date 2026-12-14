# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Appliance version checking for hpe.morpheus modules.

The appliance's build version is read from GET /api/whoami (rather than
/api/health, which needs the admin-health permission; whoami works for any
authenticated caller), parsed, and compared against a feature's minimum.

The checks fail open: when the version cannot be read -- the whoami endpoint
blocked by a proxy, a build string the appliance leaves empty -- the module
carries on, since failing would make a working appliance unusable over a
check that is only advisory. The feature's own request then reports whatever
the appliance says.

A module calls ``require()`` for a hard gate; one that behaves differently
rather than fails uses ``at_least()``, or ``appliance_version()`` when it
reports the outcome in its own words.
"""

from __future__ import annotations

import re
from typing import Any, Optional, Tuple

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none


def parse_appliance_version(text: Any) -> Optional[Tuple[int, ...]]:
    """The numeric segments of an appliance version, or None when it has none.

    An appliance reports its build as ``9.0.2.18`` (four segments on a
    maintenance build) or ``8.0.10-rc1``; a pre-release or build suffix is
    dropped, and the leading ``v`` some sources add. A text with fewer than
    two numeric segments is not a version.
    """
    if not isinstance(text, str):
        return None

    match = re.match(r"\s*v?(\d+(?:\.\d+)+)", text)

    if match is None:
        return None

    return tuple(int(part) for part in match.group(1).split("."))


def version_at_least(version: Tuple[int, ...], minimum: Tuple[int, ...]) -> bool:
    """Compare two parsed versions segment by segment, a missing segment counting as 0."""
    width = max(len(version), len(minimum))

    return version + (0,) * (width - len(version)) >= minimum + (0,) * (width - len(minimum))


def parse_minimum_version(minimum: str) -> Tuple[int, ...]:
    """A feature's minimum as a parsed version.

    A minimum is a constant in the code, so one that is not a version is a
    programming error and raises: comparing against nothing would let every
    appliance through and the gate would silently disappear.
    """
    wanted = parse_appliance_version(minimum)

    if wanted is None:
        raise ValueError("%r is not a version" % (minimum,))

    return wanted


def appliance_version(module: MorpheusModule, feature: str) -> Tuple[Optional[Tuple[int, ...]], Optional[str], Optional[str]]:
    """The appliance's parsed build version, the string it reported, and why there is no version.

    Best effort: ``(version, reported, None)`` when the version is known.
    Otherwise the version is None and the third value says why, for a caller
    that tells the playbook: whoami failed (with the API's error; ``reported``
    is None too) or the appliance reported something that is not a version.
    Either way the module logs the skip under ``feature`` and carries on (the
    checks fail open).
    """
    try:
        whoami = module.sdk.authentication.whoami()
    except Exception as err:  # noqa: BLE001 - an API failure fails open; anything else propagates
        if not module.is_api_error(err):
            raise

        reason = "the appliance version could not be read (%s)" % module.describe_api_error(err)
        module.log("%s: %s; the version check is skipped" % (feature, reason))
        return None, None, reason

    appliance = unset_to_none(getattr(whoami, "appliance", None))
    reported = unset_to_none(getattr(appliance, "build_version", None))
    version = parse_appliance_version(reported)

    if version is None:
        reason = "the appliance reports no version (%r)" % (reported,)
        module.log("%s: %s; the version check is skipped" % (feature, reason))
        return None, reported, reason

    return version, reported, None


def at_least(module: MorpheusModule, feature: str, minimum: str) -> bool:
    """True when the appliance is known to be at least ``minimum``, best effort.

    False when it is older *or when its version could not be read* -- a caller
    deciding between behaviours should take the older-appliance path on an
    unknown version, since that path works everywhere. A hard gate is
    ``require()``, which fails open instead.
    """
    wanted = parse_minimum_version(minimum)
    version, _reported, _reason = appliance_version(module, feature)

    return version is not None and version_at_least(version, wanted)


def require(module: MorpheusModule, feature: str, minimum: str) -> None:
    """Fail unless the appliance is at least ``minimum``, before anything is sent.

    For a feature whose API exists on older appliances with different
    semantics, where a request would otherwise fail (or succeed) with a
    message that does not say why. ``feature`` names it in the plural, as
    in "cluster affinity groups". The version is what GET /api/whoami
    reports as the appliance build. Fails open when the version cannot be
    read (see the module docstring).
    """
    wanted = parse_minimum_version(minimum)
    version, reported, _reason = appliance_version(module, feature)

    if version is None:
        return

    if not version_at_least(version, wanted):
        module.fail_json(
            msg="%s need Morpheus %s or later; this appliance reports version %s. Nothing was changed" % (feature, minimum, reported),
            appliance_version=reported,
        )
