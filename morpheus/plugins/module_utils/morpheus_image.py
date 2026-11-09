# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""How a Morpheus virtual image reads back from the API, shared by
hpe.morpheus.image and hpe.morpheus.image_info so both report an image alike.

Read side only, and model-free: image_gen and image_info_gen each generate
their own model classes (the resource reports ``tenant_ids``, the lookup
``tenants`` and a few more read-only attributes), so each module keeps its
own mapping and shares only the conversions below. Like morpheus_role.py
this file carries no AnsibleModule wiring.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import unset_to_none

# The API reports (and the create takes) minRam/minDisk in bytes; the modules
# use GB, as the provider does.
GB = 1024 * 1024 * 1024


def bytes_to_gb(value: Any) -> Optional[int]:
    """A size the API reports in bytes, in whole GB (rounded down, as the provider does)."""
    value = unset_to_none(value)
    return None if value is None else int(value) // GB


def azure_config(image_type: Optional[str], cfg: Any) -> Optional[Dict[str, Any]]:
    """The Azure marketplace reference of an azure-reference image, else None.

    The provider's rule, the same in its image resource and data source: an
    azure-reference image always reports the object, its keys null when the
    API's config is not the Azure variant; any other image type reports no
    config_azure at all. The image's config is a union, and only the
    azure-reference variant carries a publisher.
    """
    if image_type != "azure-reference":
        return None

    azure = cfg if hasattr(cfg, "publisher") else None

    return {
        "offer": getattr(azure, "offer", None),
        "publisher": getattr(azure, "publisher", None),
        "sku": getattr(azure, "sku", None),
        "version": getattr(azure, "version", None),
    }
