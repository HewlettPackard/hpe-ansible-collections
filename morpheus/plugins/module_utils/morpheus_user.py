# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""How a user is reported, shared by the ``user`` and ``user_info`` modules.

Both modules read the same GET /api/users/{id} object; the attributes they
have in common are mapped here so that a user reads back identically from
either module. Each module adds the attributes only it returns (``user`` its
``role_ids``, ``user_info`` the roles, tenant and access detail).
"""

from __future__ import annotations

from typing import Any, Dict

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import flag


def common_attributes(api_user: Any) -> Dict[str, Any]:
    """The attributes both modules report, keyed by argument name.

    ``api_user`` is the SDK's ``GetUserUser``. A linux key pair id of 0 or ""
    means none (the API writes either); booleans are true or false, never
    null (``flag``).
    """
    key_pair = unset_to_none(api_user.linux_key_pair_id)
    if key_pair in ("", 0):
        key_pair = None

    return {
        "id": api_user.id,
        "tenant_id": api_user.account_id,
        "username": api_user.username,
        "email": api_user.email,
        "first_name": unset_to_none(api_user.first_name),
        "last_name": unset_to_none(api_user.last_name),
        "linux_username": unset_to_none(api_user.linux_username),
        "windows_username": unset_to_none(api_user.windows_username),
        "linux_key_pair_id": key_pair,
        "password_expired": flag(api_user.password_expired),
        "receive_notifications": flag(api_user.receive_notifications),
    }
