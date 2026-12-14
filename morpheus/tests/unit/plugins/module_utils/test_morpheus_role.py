# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""The role read side shared by hpe.morpheus.role and hpe.morpheus.role_info
(module_utils/morpheus_role.py): one pin per API quirk it codes around. The
mapping itself is pinned by the two modules' own tests.
"""

from __future__ import annotations

from typing import Any, Dict, List
from unittest import mock

from openapi.roles import Roles

from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus_role
from ansible_collections.hpe.morpheus.tests.unit import payloads


def copies(*tenant_ids: int) -> List[Dict[str, Any]]:
    return [{"tenantId": tenant_id, "roleId": 1000 + tenant_id, "diverged": False} for tenant_id in tenant_ids]


def page(total: int, *tenant_ids: int) -> Any:
    """GET /api/roles/{id} answering one page of tenantCopies out of ``total``."""
    return payloads.get_role_full(
        {"multitenant": True, "tenantCopies": copies(*tenant_ids)},
        tenantCopiesMeta={"offset": 0, "max": morpheus_role.TENANT_COPIES_PAGE, "size": len(tenant_ids), "total": total},
    )


def test_read_role_reads_every_page_of_tenant_copies():
    """The show API pages tenantCopies (10 without max, at most 1000 a page)
    and says how many there are in tenantCopiesMeta; a plain GET silently has
    the first ten. read_role() asks for the largest page and walks the rest,
    so the role object carries every copy."""
    roles = mock.create_autospec(Roles, instance=True)
    roles.get_role.side_effect = [page(3, 11, 12), page(3, 13)]

    response = morpheus_role.read_role(roles, 300)

    assert roles.get_role.call_args_list == [
        mock.call(id=300, max=morpheus_role.TENANT_COPIES_PAGE),
        mock.call(id=300, max=morpheus_role.TENANT_COPIES_PAGE, offset=2),
    ]
    assert response.role is not None
    assert [c.tenant_id for c in response.role.tenant_copies or []] == [11, 12, 13]


def test_read_role_stops_on_an_empty_page():
    """A total the pages never deliver (a copy removed mid-walk) ends the walk
    rather than looping."""
    roles = mock.create_autospec(Roles, instance=True)
    roles.get_role.side_effect = [page(3, 11, 12), page(3)]

    response = morpheus_role.read_role(roles, 300)

    assert roles.get_role.call_count == 2
    assert response.role is not None
    assert [c.tenant_id for c in response.role.tenant_copies or []] == [11, 12]


def test_read_role_without_copies_is_one_call():
    """A role that is not a multitenant master (or an appliance before 9.0.2)
    carries no tenantCopiesMeta: one GET, no paging."""
    roles = mock.create_autospec(Roles, instance=True)
    roles.get_role.return_value = payloads.get_role_full()

    response = morpheus_role.read_role(roles, 300)

    roles.get_role.assert_called_once_with(id=300, max=morpheus_role.TENANT_COPIES_PAGE)
    assert response.role is not None
    assert response.role.tenant_copies == []
