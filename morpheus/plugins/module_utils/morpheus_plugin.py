# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""How a plugin read from GET /api/plugins/{id} is reported, shared by plugin and plugin_info.

Both modules return the same attributes from the same GET, so a playbook sees
an installed plugin identically through either: the free-form ``config`` as
the appliance returns it (secrets stay masked, their ``<key>Hash`` companion
is dropped), the providers in a stable order, and every boolean true or false.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import flag

# The appliance masks a secret as asterisks (ConfigUtility.maskSecret); its
# length is not the secret's.
MASK_PREFIX = "******"


def is_masked(value: Any) -> bool:
    return isinstance(value, str) and value.startswith(MASK_PREFIX)


def clean_config(config: Any) -> Optional[Dict[str, Any]]:
    """The config as returned: without the <key>Hash companion of each masked key.

    The companion is a deterministic HMAC of the secret.
    """
    if not isinstance(config, dict) or not config:
        return None

    masked = {key for key, value in config.items() if is_masked(value)}

    return {key: value for key, value in config.items() if not (key.endswith("Hash") and key[: -len("Hash")] in masked)}


def sort_providers(providers: Any) -> List[Dict[str, Any]]:
    """The providers ordered by type, then name: the API orders them differently on every read."""
    entries = [{"name": p.get("name"), "type": p.get("type")} for p in providers or [] if isinstance(p, dict)]

    return sorted(entries, key=lambda p: (p["type"] or "", p["name"] or ""))


def plugin_attributes(api: Dict[str, Any]) -> Dict[str, Any]:
    """The attributes both modules report for the plugin JSON of GET /api/plugins/{id} (camelCase keys)."""
    return {
        "author": api.get("author"),
        "code": api.get("code"),
        "config": clean_config(api.get("config")),
        "date_created": api.get("dateCreated"),
        "description": api.get("description"),
        "enabled": flag(api.get("enabled")),
        "has_valid_update": flag(api.get("hasValidUpdate")),
        "id": api.get("id"),
        "is_prepackaged": flag(api.get("isPrepackaged")),
        "issue_tracker_url": api.get("issueTrackerUrl"),
        "last_updated": api.get("lastUpdated"),
        "name": api.get("name"),
        "providers": sort_providers(api.get("providers")),
        "source_code_location_url": api.get("sourceCodeLocationUrl"),
        "status": api.get("status"),
        "status_message": api.get("statusMessage"),
        "valid": flag(api.get("valid")),
        "version": api.get("version"),
        "website_url": api.get("websiteUrl"),
    }
