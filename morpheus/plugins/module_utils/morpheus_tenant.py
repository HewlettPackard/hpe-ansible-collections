# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""How a tenant is reported, shared by the ``tenant`` and ``tenant_info`` modules.

Both modules read the same GET /api/accounts/{id} object; its attributes are
mapped here so that a tenant reads back identically from either module.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import to_rfc3339


def nullable_str(value: Any) -> Optional[str]:
    """Map the SDK's Unset marker and the empty string to None: both mean "no value"."""
    value = unset_to_none(value)

    return None if value in (None, "") else value


def common_attributes(api_tenant: Any) -> Dict[str, Any]:
    """The attributes both modules report, keyed by argument name.

    ``api_tenant`` is the SDK's ``GetTenantAccount``. The master tenant has
    no parent and no role, so those attributes are null for it. A cleared
    string reads back as null or "", both reported as null.
    """
    role = unset_to_none(api_tenant.role)
    parent = unset_to_none(api_tenant.parent)
    stats = unset_to_none(api_tenant.stats)

    return {
        "id": api_tenant.id,
        "name": api_tenant.name,
        "description": nullable_str(api_tenant.description),
        "subdomain": nullable_str(api_tenant.subdomain),
        "currency": unset_to_none(api_tenant.currency),
        "external_id": nullable_str(api_tenant.external_id),
        "customer_number": nullable_str(api_tenant.customer_number),
        "account_number": nullable_str(api_tenant.account_number),
        "account_name": nullable_str(api_tenant.account_name),
        "enabled": unset_to_none(api_tenant.active),
        "master": unset_to_none(api_tenant.master),
        "base_role_id": unset_to_none(role.id) if role is not None else None,
        "base_role_name": unset_to_none(role.authority) if role is not None else None,
        "parent_id": unset_to_none(parent.id) if parent is not None else None,
        "parent_name": unset_to_none(parent.name) if parent is not None else None,
        "parent_subdomain": nullable_str(parent.subdomain) if parent is not None else None,
        "instance_count": unset_to_none(stats.instance_count) if stats is not None else None,
        "user_count": unset_to_none(stats.user_count) if stats is not None else None,
        "date_created": to_rfc3339(unset_to_none(api_tenant.date_created)),
        "last_updated": to_rfc3339(unset_to_none(api_tenant.last_updated)),
    }
