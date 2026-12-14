# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""How a Morpheus role reads back from the API, shared by hpe.morpheus.role
and hpe.morpheus.role_info so both report a role identically.

Read side only: the GET of a role with all of its tenant copies (read_role),
the wire keys of the permission blocks, the role-type and access-level
spellings, and the mapping of a GET /api/roles/{id} response onto a
generated schema's models. Everything that decides or writes a change stays
in the role module.

The tables are model-free: role_gen and role_info_gen each generate their own
(identically named) model classes, so a table entry names its model and
permission_lists() binds the names to one schema module. Like
morpheus_convert.py this file carries no AnsibleModule wiring; it imports
only unset_to_none from morpheus.py, which never imports this file.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, fields
from typing import Any, List, Optional, cast

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import unset_to_none

# Role types. The API calls a tenant role an "account" role; the modules (like
# the Terraform provider) use the newer name.
ROLE_TYPE_USER = "user"
ROLE_TYPE_TENANT = "tenant"
ROLE_TYPE_TENANT_API = "account"

# A resource permission entry at this access level inherits the role's
# default access level for its kind; the API drops the entry and never
# reports one with it.
DEFAULT_ACCESS = "default"

# The legacy default access level older roles may still carry; the API
# treats it as "none" under the current permissions model (as the Terraform
# provider does on import).
LEGACY_CUSTOM_ACCESS = "custom"


@dataclass(frozen=True)
class DefaultAccess:
    """A permissions.default_*_access sub-option: the default access level of one resource kind.

    ``key`` is the wire key, the same in the request body and the GET
    response. ``role_type`` is the only role type that takes it, or None when
    both do.
    """

    name: str
    key: str
    role_type: Optional[str] = None


DEFAULT_ACCESS_FIELDS = [
    DefaultAccess("default_blueprint_access", "globalAppTemplateAccess"),
    DefaultAccess("default_catalog_item_type_access", "globalCatalogItemTypeAccess"),
    DefaultAccess("default_cloud_access", "globalZoneAccess", ROLE_TYPE_TENANT),
    DefaultAccess("default_group_access", "globalSiteAccess", ROLE_TYPE_USER),
    DefaultAccess("default_instance_type_access", "globalInstanceTypeAccess"),
    DefaultAccess("default_persona_access", "globalPersonaAccess"),
    DefaultAccess("default_report_type_access", "globalReportTypeAccess"),
    DefaultAccess("default_task_access", "globalTaskAccess"),
    DefaultAccess("default_vdi_pool_access", "globalVdiPoolAccess"),
    DefaultAccess("default_workflow_access", "globalTaskSetAccess"),
]


@dataclass(frozen=True)
class PermissionList:
    """A permissions.*_permissions sub-option: per-entry access levels for one resource kind.

    ``key`` is the wire key (request body and GET response alike), ``selector``
    the entry attribute that identifies an entry on the wire and in the
    playbook (``id`` or ``code``), ``model`` the generated entry model: a
    class name in PERMISSION_LIST_SPECS, the class itself once
    permission_lists() has bound the table to a schema.
    Feature permissions differ from the resource kinds: the GET reports every
    one with its access level, and there is no "default" to fall back to.
    """

    name: str
    key: str
    selector: str
    model: Any
    features: bool = False
    role_type: Optional[str] = None


PERMISSION_LIST_SPECS = [
    PermissionList("blueprint_permissions", "appTemplatePermissions", "id", "RolePermissionsBlueprintPermissionsModel"),
    PermissionList("catalog_item_type_permissions", "catalogItemTypePermissions", "id", "RolePermissionsCatalogItemTypePermissionsModel"),
    PermissionList("cloud_permissions", "zones", "id", "RolePermissionsCloudPermissionsModel", role_type=ROLE_TYPE_TENANT),
    PermissionList("feature_permissions", "featurePermissions", "code", "RolePermissionsFeaturePermissionsModel", features=True),
    PermissionList("group_permissions", "sites", "id", "RolePermissionsGroupPermissionsModel", role_type=ROLE_TYPE_USER),
    PermissionList("instance_type_permissions", "instanceTypePermissions", "id", "RolePermissionsInstanceTypePermissionsModel"),
    PermissionList("persona_permissions", "personaPermissions", "code", "RolePermissionsPersonaPermissionsModel"),
    PermissionList("report_type_permissions", "reportTypePermissions", "code", "RolePermissionsReportTypePermissionsModel"),
    PermissionList("task_permissions", "taskPermissions", "id", "RolePermissionsTaskPermissionsModel"),
    PermissionList("vdi_pool_permissions", "vdiPoolPermissions", "id", "RolePermissionsVdiPoolPermissionsModel"),
    PermissionList("workflow_permissions", "taskSetPermissions", "id", "RolePermissionsWorkflowPermissionsModel"),
]


def permission_lists(schema: Any) -> List[PermissionList]:
    """PERMISSION_LIST_SPECS with each entry model bound to ``schema``'s generated class."""
    return [
        PermissionList(spec.name, spec.key, spec.selector, getattr(schema, spec.model), features=spec.features, role_type=spec.role_type)
        for spec in PERMISSION_LIST_SPECS
    ]


def response_attr(key: str) -> str:
    """The SDK response attribute for a wire key: globalSiteAccess -> global_site_access."""
    return re.sub(r"(?<!^)(?=[A-Z])", "_", key).lower()


def blank_to_none(value: Any) -> Any:
    """A cleared string the appliance may store as "" reads as unset."""
    return None if value == "" else value


def api_role_type(role_type: str) -> str:
    """The wire form of a role type."""
    return ROLE_TYPE_TENANT_API if role_type == ROLE_TYPE_TENANT else role_type


def module_role_type(role_type: Optional[str]) -> Optional[str]:
    """The modules' form of a role type the API reported."""
    return ROLE_TYPE_TENANT if role_type == ROLE_TYPE_TENANT_API else role_type


def normalize_default_access(access: Optional[str]) -> Optional[str]:
    return "none" if access == LEGACY_CUSTOM_ACCESS else access


def entry_selector(plist: PermissionList, entry: Any) -> Any:
    return getattr(entry, plist.selector)


def sort_entries(plist: PermissionList, entries: List[Any]) -> List[Any]:
    """Entries in a stable order (by id or code) so results and diffs do not churn."""
    return sorted(entries, key=lambda entry: (entry_selector(plist, entry) is None, entry_selector(plist, entry)))


def entry_from_api(plist: PermissionList, api_entry: Any) -> Any:
    """One GET entry as the bound entry model: every attribute the model has that the API reports."""
    data = {field.name: unset_to_none(getattr(api_entry, field.name, None)) for field in fields(plist.model)}

    return plist.model.from_dict(data)


def permissions_from_api(api: Any, schema: Any, plists: Optional[List[PermissionList]] = None) -> Any:
    """The permission keys of a GET /api/roles/{id} response as ``schema.RolePermissionsModel``.

    Reported as the API reports them: every feature permission, and only the
    resource entries whose access differs from the default.
    """
    permissions = schema.RolePermissionsModel()

    for default in DEFAULT_ACCESS_FIELDS:
        setattr(permissions, default.name, normalize_default_access(unset_to_none(getattr(api, response_attr(default.key)))))

    for plist in plists if plists is not None else permission_lists(schema):
        api_entries = cast(Optional[List[Any]], unset_to_none(getattr(api, response_attr(plist.key)))) or []
        setattr(permissions, plist.name, sort_entries(plist, [entry_from_api(plist, entry) for entry in api_entries]))

    return permissions


def tenant_copies_from_api(api_role: Any, schema: Any) -> List[Any]:
    """The role's tenant copies as ``schema.RoleTenantCopiesModel`` entries.

    Reported for a multitenant master role on Morpheus 9.0.2 and later; an
    empty list otherwise, so the result always has the same shape. Pass the
    role object of a response read with read_role(), which has every copy.
    """
    api_copies = unset_to_none(api_role.tenant_copies) or []

    return [
        schema.RoleTenantCopiesModel(diverged=unset_to_none(c.diverged), role_id=unset_to_none(c.role_id), tenant_id=unset_to_none(c.tenant_id))
        for c in api_copies
    ]


# The largest page of tenantCopies the role show API gives (RoleService
# .loadRoleTenantCopies caps max at 1000); without max it gives 10.
TENANT_COPIES_PAGE = 1000


def read_role(roles: Any, role_id: int) -> Any:
    """GET /api/roles/{id} with every tenant copy of a multitenant master role.

    The show API pages ``tenantCopies`` -- 10 by default, at most 1000 a page
    -- and reports the total in ``tenantCopiesMeta``; a read without ``max``
    silently has only the first 10 copies. The first page is read at the
    cap, and any further page is appended to the response's role object, so
    the response reads as if the API had answered with every copy. Nothing
    else in the response is paged. A page that answers with no copies ends
    the walk even when the total says otherwise.

    ``roles`` is the SDK's ``Roles`` API; an SDK error propagates to the
    caller, which classifies a 404 or reports it through api_call().
    """
    response = roles.get_role(id=role_id, max=TENANT_COPIES_PAGE)
    role = response.role

    if role is None:
        return response

    copies: List[Any] = list(unset_to_none(role.tenant_copies) or [])
    meta = unset_to_none(response.tenant_copies_meta)
    total = unset_to_none(meta.total) if meta is not None else None

    while total is not None and len(copies) < total:
        page = roles.get_role(id=role_id, max=TENANT_COPIES_PAGE, offset=len(copies))
        more = list(unset_to_none(page.role.tenant_copies) or []) if page.role is not None else []

        if not more:
            break

        copies.extend(more)

    role.tenant_copies = copies

    return response
