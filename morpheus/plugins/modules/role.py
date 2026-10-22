#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: role
short_description: Manage Morpheus roles
version_added: 0.1.0
description:
  - Create, update or delete a role in HPE Morpheus.
  - An existing role is located by O(id) when given, otherwise by O(name)
    (role names are unique and matched case-insensitively, as the API matches
    them). To rename a role select it by O(id); selecting it by the old O(name)
    creates a second role.
  - Creating a role requires only O(name); updating or deleting one needs O(id)
    or O(name). Arguments that are omitted leave the corresponding attribute
    unchanged, and only the attributes that differ are sent to the API.
  - Set O(description), O(landing_url) or O(default_persona_code) to an empty
    string to clear it.
  - O(permissions) is compared sub-option by sub-option, so only the sub-options
    it sets are managed. A C(default_*_access) sub-option sets that default
    access level. Each C(*_permissions) list names the entries whose access level
    the role must have, and entries it does not name are left as they are, so
    the module never resets an access level it was not told about; to return a
    group, cloud, blueprint or other entry to the default access level, list it
    with V(access=default). Morpheus reports only the entries whose access
    differs from the default, so RV(role.permissions) never lists one with
    V(default) access.
  - Feature permission codes are validated by the appliance (plugins add
    permissions of their own); a code it does not know, or an access level a
    permission does not offer, is reported as an API error. For the
    C(terminal-access) permission V(yes) and V(no) are accepted as aliases of
    V(full) and V(none), which is what the appliance stores.
  - O(role_type) cannot be changed on an existing role; the module fails rather
    than deleting and recreating the role. User roles (V(user)) take
    C(group_permissions) and C(default_group_access) but not
    C(cloud_permissions) or C(default_cloud_access); tenant roles (V(tenant))
    the other way round. O(multitenant) and O(multitenant_locked) apply to user
    roles only.
  - A tenant role's C(cloud_permissions) apply to public clouds only (the
    clouds the master tenant shares with its tenants; only the master tenant
    can make a cloud public). Morpheus never consults a role for a private
    cloud, so the module fails rather than store an entry for one, and reports
    only the public clouds' entries.
  - Only the master tenant can create multitenant roles. Morpheus silently
    ignores O(multitenant) and O(multitenant_locked) for other tenants, so the
    module fails when a sub-tenant asks for either, and checks the stored value
    after every change.
  - A role that is still assigned to a user, or is a tenant's base role, cannot
    be deleted; the API's refusal is reported as a failure.
author:
  - Hewlett Packard Enterprise (@HPE)
options:
  # Overrides the generated option: the generated choices leave no room for
  # the empty string that clears the attribute (a unit test keeps the rest
  # of the choices identical to the schema's).
  default_persona_code:
    description:
      - The code of the default Persona to assign to the Role.
      - Set to an empty string to clear it. A role without a default persona
        defers to the user's own default persona, or to another of the user's
        roles that has one.
    type: str
    choices:
      - ""
      - api
      - serviceCatalog
      - standard
      - vdi
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.role_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: full
notes:
  - The option documentation in the C(hpe.morpheus.role_gen) fragment and the
    RETURN block are generated from the Morpheus OpenAPI specification.
  - RV(role.permissions.feature_permissions) lists every feature permission the
    appliance reports for the role with its current access level, not only the
    ones the task set. A sub-tenant role only reports the permissions its
    tenant's base role grants, so a feature permission the task sets beyond
    those is sent on every run and refused by the API.
  - The private-cloud check costs one cloud lookup per C(cloud_permissions)
    entry about to be written, none when the role is already in sync. A cloud
    the lookup cannot read is left to the API to validate, and an entry the
    API accepted but does not report back is failed after the change.
  - RV(role.tenant_copies) is reported on Morpheus 9.0.2 and later for a
    multitenant role of the master tenant; it is empty otherwise.
'''

EXAMPLES = r'''
- name: Ensure an operator role exists
  hpe.morpheus.role:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: operators
    description: Day-to-day operations
    default_persona_code: standard
    permissions:
      default_group_access: read
      default_instance_type_access: full
      group_permissions:
        - id: 1
          access: full
      feature_permissions:
        - code: provisioning
          access: full
        - code: admin-roles
          access: none

- name: Create a tenant role with read access to one cloud
  hpe.morpheus.role:
    api_url: https://morpheus.example.com
    api_username: admin
    api_password: "{{ morpheus_admin_password }}"
    name: tenant-readers
    role_type: tenant
    permissions:
      default_cloud_access: none
      cloud_permissions:
        - id: 3
          access: read

- name: Return a group to the role's default access level
  hpe.morpheus.role:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: operators
    permissions:
      group_permissions:
        - id: 1
          access: default

- name: Clear a role's description and landing page
  hpe.morpheus.role:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: operators
    description: ""
    landing_url: ""

- name: Remove a role by id
  hpe.morpheus.role:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 42
    state: absent
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.role_gen.RETURN_DOC (a unit test keeps them in step). ansible-doc
# only reads string literals, so it cannot be referenced from the schema.
RETURN = r'''
role:
  description:
    - The role object.
  returned: success; null when state=absent and the object did not exist
  type: dict
  contains:
    default_persona_code:
      description:
        - The code of the default Persona to assign to the Role.
      returned: success
      type: str
    description:
      description:
        - Description
      returned: success
      type: str
    id:
      description:
        - The ID of the role
      returned: success
      type: int
    landing_url:
      description:
        - An optional override for the default landing page after login for a user.
      returned: success
      type: str
    multitenant:
      description:
        - >-
          Multitenant roles are copied to all tenant accounts and kept in sync until a sub-tenant
          user modifies their copy of the role. *Only available to master tenant*
      returned: success
      type: bool
    multitenant_locked:
      description:
        - >-
          Multitenant Locked, prevents sub-tenant users from modifying their copy of multienant
          roles. *Only available to master tenant*
      returned: success
      type: bool
    name:
      description:
        - A unique name for the role
      returned: success
      type: str
    permissions:
      description:
        - The set of permissions to assign to the role
      returned: success
      type: dict
      contains:
        blueprint_permissions:
          description:
            - Set the access level for the specified blueprints (appTemplates)
          returned: success
          type: list
          elements: dict
          contains:
            access:
              description:
                - The new access level.
              returned: success
              type: str
            id:
              description:
                - "`id` of the blueprint (appTemplate)"
              returned: success
              type: int
            name:
              description:
                - No description available.
              returned: success
              type: str
        catalog_item_type_permissions:
          description:
            - Set the access level for the specified catalog item types
          returned: success
          type: list
          elements: dict
          contains:
            access:
              description:
                - The new access level.
              returned: success
              type: str
            id:
              description:
                - "`id` of the catalog item type"
              returned: success
              type: int
            name:
              description:
                - No description available.
              returned: success
              type: str
        cloud_permissions:
          description:
            - >-
              Set the access level for the specified clouds (zones). Only applies to base account
              (tenant) roles.
          returned: success
          type: list
          elements: dict
          contains:
            access:
              description:
                - The new access level.
              returned: success
              type: str
            id:
              description:
                - "`id` of the cloud (zone)"
              returned: success
              type: int
            name:
              description:
                - No description available.
              returned: success
              type: str
        default_blueprint_access:
          description:
            - Set the default access level for blueprints
          returned: success
          type: str
        default_catalog_item_type_access:
          description:
            - Set the default access level for catalog item types
          returned: success
          type: str
        default_cloud_access:
          description:
            - >-
              Set the default access level for for clouds (zones). Only applies to base account
              (tenant) roles.
          returned: success
          type: str
        default_group_access:
          description:
            - Set the default access level for for groups (sites). Only applies to user roles.
          returned: success
          type: str
        default_instance_type_access:
          description:
            - Set the default access level for for instance types
          returned: success
          type: str
        default_persona_access:
          description:
            - Set the default access level for personas
          returned: success
          type: str
        default_report_type_access:
          description:
            - Set the default access level for report types
          returned: success
          type: str
        default_task_access:
          description:
            - Set the default access level for tasks
          returned: success
          type: str
        default_vdi_pool_access:
          description:
            - Set the default access level for VDI pools
          returned: success
          type: str
        default_workflow_access:
          description:
            - Set the default access level for workflows (taskSets)
          returned: success
          type: str
        feature_permissions:
          description:
            - Set the access level for the specified permissions.
          returned: success
          type: list
          elements: dict
          contains:
            access:
              description:
                - The new access level.
              returned: success
              type: str
            code:
              description:
                - "`code` of the feature permission"
              returned: success
              type: str
            id:
              description:
                - No description available.
              returned: success
              type: int
            name:
              description:
                - No description available.
              returned: success
              type: str
            sub_category:
              description:
                - No description available.
              returned: success
              type: str
        group_permissions:
          description:
            - Set the access level for the specified groups (sites). Only applies to user roles.
          returned: success
          type: list
          elements: dict
          contains:
            access:
              description:
                - The new access level.
              returned: success
              type: str
            id:
              description:
                - "`id` of the group (site)"
              returned: success
              type: int
            name:
              description:
                - No description available.
              returned: success
              type: str
        instance_type_permissions:
          description:
            - Set the access level for the specified instance types
          returned: success
          type: list
          elements: dict
          contains:
            access:
              description:
                - The new access level.
              returned: success
              type: str
            code:
              description:
                - No description available.
              returned: success
              type: str
            id:
              description:
                - "`id` of the instance type"
              returned: success
              type: int
            name:
              description:
                - No description available.
              returned: success
              type: str
        persona_permissions:
          description:
            - Set the access level for the specified personas
          returned: success
          type: list
          elements: dict
          contains:
            access:
              description:
                - The new access level.
              returned: success
              type: str
            code:
              description:
                - "`code` of the persona"
              returned: success
              type: str
            id:
              description:
                - No description available.
              returned: success
              type: int
            name:
              description:
                - No description available.
              returned: success
              type: str
        report_type_permissions:
          description:
            - Set the access level for the specified report types
          returned: success
          type: list
          elements: dict
          contains:
            access:
              description:
                - The new access level.
              returned: success
              type: str
            code:
              description:
                - "`code` of the report type"
              returned: success
              type: str
            id:
              description:
                - No description available.
              returned: success
              type: int
            name:
              description:
                - No description available.
              returned: success
              type: str
        task_permissions:
          description:
            - Set the access level for the specified tasks
          returned: success
          type: list
          elements: dict
          contains:
            access:
              description:
                - The new access level.
              returned: success
              type: str
            code:
              description:
                - No description available.
              returned: success
              type: str
            id:
              description:
                - "`id` of the task"
              returned: success
              type: int
            name:
              description:
                - No description available.
              returned: success
              type: str
        vdi_pool_permissions:
          description:
            - Set the access level for the specified VDI pools
          returned: success
          type: list
          elements: dict
          contains:
            access:
              description:
                - The new access level.
              returned: success
              type: str
            id:
              description:
                - "`id` of the VDI pool"
              returned: success
              type: int
            name:
              description:
                - No description available.
              returned: success
              type: str
        workflow_permissions:
          description:
            - Set the access level for the specified workflows (taskSets)
          returned: success
          type: list
          elements: dict
          contains:
            access:
              description:
                - The new access level.
              returned: success
              type: str
            id:
              description:
                - "`id` of the workflow (taskSet)"
              returned: success
              type: int
            name:
              description:
                - No description available.
              returned: success
              type: str
    role_type:
      description:
        - Role type
      returned: success
      type: str
    tenant_copies:
      description:
        - >-
          The per-tenant copies of a multitenant master role, each identifying a subtenant and the
          id of the role copy propagated into it. Populated only for multitenant=true master roles
          on Morpheus 9.0.2 and later; empty or absent otherwise.
      returned: success
      type: list
      elements: dict
      contains:
        diverged:
          description:
            - >-
              Whether the subtenant has modified (diverged) its copy, which stops further
              propagation of changes from the master role.
          returned: success
          type: bool
        role_id:
          description:
            - The id of the propagated per-tenant role copy.
          returned: success
          type: int
        tenant_id:
          description:
            - The id of the subtenant (account) the copy belongs to.
          returned: success
          type: int
'''

import copy
import re
from dataclasses import dataclass, fields
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple, cast

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import role_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models.
    from openapi import models as sdk_models
    from openapi.roles import Roles

RoleModel = schema.RoleModel
PermissionsModel = schema.RolePermissionsModel
TenantCopyModel = schema.RoleTenantCopiesModel

# Role types. The API calls a tenant role an "account" role; the module (like
# the Terraform provider) uses the newer name.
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

# The permission list whose entries the appliance only honours, and only
# reports, for clouds of this visibility (see RoleManager's cloud
# permissions section).
CLOUD_PERMISSIONS = "cloud_permissions"
CLOUD_VISIBILITY_PUBLIC = "public"

# Top-level attributes compared against the existing role to decide whether
# a PUT is needed, in the order they are reported in --diff output.
UPDATABLE_FIELDS = [
    "name",
    "description",
    "landing_url",
    "default_persona_code",
    "multitenant",
    "multitenant_locked",
]

# Top-level arguments deliberately absent from UPDATABLE_FIELDS, with the
# reason. A unit test (test_every_argument_is_classified) fails until every
# generated argument is updatable or recorded here - so a regenerated schema
# cannot add an attribute the module silently ignores.
NOT_UPDATABLE = {
    "id": "selects the role; never sent",
    "state": "the present/absent switch; not a role attribute",
    "role_type": "create-only; immutable, a change is refused",
    "permissions": "nested block; compared sub-option by sub-option (DEFAULT_ACCESS_FIELDS and PERMISSION_LISTS)",
}

# Nullable attributes an empty string clears: sent as null, read back as
# null. Which attributes clear, and how, is Morpheus behaviour declared here
# after the schema is generated (the provider's clearable.go), never derived
# by the generator. default_persona_code is a choice, so its argument spec
# is overridden in main() to admit the empty string.
CLEARABLE_STRINGS = ["description", "landing_url", "default_persona_code"]

# Why each remaining updatable attribute is not cleared by an empty value
# (the provider's notClearable). A unit test holds the two lists against
# UPDATABLE_FIELDS so an attribute cannot be left unclassified.
NOT_CLEARABLE = {
    "name": "the role's name; required by the API",
    "multitenant": "boolean",
    "multitenant_locked": "boolean",
}

# The clear sentinel the argument spec must admit for a clearable attribute
# whose generated choices leave no room for it.
CLEAR_SENTINEL = ""

# Request keys of the top-level attributes (the GET reports them under
# role.<key>; the name is reported as both authority and name).
ROLE_KEYS = {
    "name": "authority",
    "description": "description",
    "landing_url": "landingUrl",
    "default_persona_code": "defaultPersona",
    "multitenant": "multitenant",
    "multitenant_locked": "multitenantLocked",
}

# Master-tenant-only booleans: Morpheus silently ignores them for sub-tenant
# callers (MORPH-17516), and only user roles carry them.
MASTER_ONLY_FIELDS = ["multitenant", "multitenant_locked"]

# The appliance rewrites these access levels of the terminal-access feature
# permission before storing them (and offers only the stored forms), so a
# task that uses the aliases would otherwise never converge.
TERMINAL_ACCESS_CODE = "terminal-access"
TERMINAL_ACCESS_ALIASES = {"yes": "full", "no": "none"}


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
    playbook (``id`` or ``code``), ``model`` the generated entry model.
    Feature permissions differ from the resource kinds: the GET reports every
    one with its access level, and there is no "default" to fall back to.
    """

    name: str
    key: str
    selector: str
    model: Any
    features: bool = False
    role_type: Optional[str] = None


PERMISSION_LISTS = [
    PermissionList("blueprint_permissions", "appTemplatePermissions", "id", schema.RolePermissionsBlueprintPermissionsModel),
    PermissionList("catalog_item_type_permissions", "catalogItemTypePermissions", "id", schema.RolePermissionsCatalogItemTypePermissionsModel),
    PermissionList("cloud_permissions", "zones", "id", schema.RolePermissionsCloudPermissionsModel, role_type=ROLE_TYPE_TENANT),
    PermissionList("feature_permissions", "featurePermissions", "code", schema.RolePermissionsFeaturePermissionsModel, features=True),
    PermissionList("group_permissions", "sites", "id", schema.RolePermissionsGroupPermissionsModel, role_type=ROLE_TYPE_USER),
    PermissionList("instance_type_permissions", "instanceTypePermissions", "id", schema.RolePermissionsInstanceTypePermissionsModel),
    PermissionList("persona_permissions", "personaPermissions", "code", schema.RolePermissionsPersonaPermissionsModel),
    PermissionList("report_type_permissions", "reportTypePermissions", "code", schema.RolePermissionsReportTypePermissionsModel),
    PermissionList("task_permissions", "taskPermissions", "id", schema.RolePermissionsTaskPermissionsModel),
    PermissionList("vdi_pool_permissions", "vdiPoolPermissions", "id", schema.RolePermissionsVdiPoolPermissionsModel),
    PermissionList("workflow_permissions", "taskSetPermissions", "id", schema.RolePermissionsWorkflowPermissionsModel),
]

# An entry's identifier and the access level it must have.
Change = Tuple[Any, str]


def response_attr(key: str) -> str:
    """The SDK response attribute for a wire key: globalSiteAccess -> global_site_access."""
    return re.sub(r"(?<!^)(?=[A-Z])", "_", key).lower()


def is_set(value: Any) -> bool:
    """True when the playbook supplied the argument (an empty string or list counts as supplied)."""
    return value is not None


def blank_to_none(value: Any) -> Any:
    """A cleared string the appliance may store as "" reads as unset."""
    return None if value == "" else value


def api_role_type(role_type: str) -> str:
    """The wire form of a role type."""
    return ROLE_TYPE_TENANT_API if role_type == ROLE_TYPE_TENANT else role_type


def module_role_type(role_type: Optional[str]) -> Optional[str]:
    """The module's form of a role type the API reported."""
    return ROLE_TYPE_TENANT if role_type == ROLE_TYPE_TENANT_API else role_type


def normalize_access(plist: PermissionList, selector: Any, access: Optional[str]) -> Optional[str]:
    """The access level as the appliance stores it."""
    if plist.features and selector == TERMINAL_ACCESS_CODE and access in TERMINAL_ACCESS_ALIASES:
        return TERMINAL_ACCESS_ALIASES[access]

    return access


def normalize_default_access(access: Optional[str]) -> Optional[str]:
    return "none" if access == LEGACY_CUSTOM_ACCESS else access


def entry_selector(plist: PermissionList, entry: Any) -> Any:
    return getattr(entry, plist.selector)


def sort_entries(plist: PermissionList, entries: List[Any]) -> List[Any]:
    """Entries in a stable order (by id or code) so results and diffs do not churn."""
    return sorted(entries, key=lambda entry: (entry_selector(plist, entry) is None, entry_selector(plist, entry)))


def entry_from_api(plist: PermissionList, api_entry: Any) -> Any:
    """One GET entry as the generated entry model: every attribute the model has that the API reports."""
    data = {field.name: unset_to_none(getattr(api_entry, field.name, None)) for field in fields(plist.model)}

    return plist.model.from_dict(data)


def list_changes(plist: PermissionList, desired: List[Any], current: List[Any]) -> List[Change]:
    """The desired entries whose access level differs from the appliance's.

    An entry absent from the GET has the default access level when it is a
    resource permission (the API only reports the others). A feature
    permission the GET does not list cannot be compared (the API filters the
    list by licence and, for a sub-tenant role, by the tenant's base role), so
    it is sent and the API has the last word.
    """
    held = {entry_selector(plist, entry): entry.access for entry in current}
    changed: List[Change] = []

    for entry in desired:
        selector = entry_selector(plist, entry)
        wanted = normalize_access(plist, selector, entry.access)

        if plist.features:
            have = held.get(selector)
        else:
            have = held.get(selector, DEFAULT_ACCESS)

        if wanted != have:
            changed.append((selector, cast(str, wanted)))

    return changed


def apply_list_changes(plist: PermissionList, current: List[Dict[str, Any]], changes: List[Change]) -> List[Dict[str, Any]]:
    """The list as it will read back after ``changes`` are applied (the check-mode prediction).

    A resource entry returned to the default access level disappears from the
    list, as the API drops it; a new entry's computed attributes (name, ...)
    are unknown until the API reports them.
    """
    by_selector = {entry[plist.selector]: dict(entry) for entry in current}

    for selector, access in changes:
        if access == DEFAULT_ACCESS and not plist.features:
            by_selector.pop(selector, None)
            continue

        entry = by_selector.setdefault(selector, {field.name: None for field in fields(plist.model)})
        entry[plist.selector] = selector
        entry["access"] = access

    predicted = [plist.model.from_dict(entry) for entry in by_selector.values()]

    return [entry.to_dict(omit_none=False) for entry in sort_entries(plist, predicted)]


def role_from_api(api: sdk_models.GetRoleResponse, api_role: sdk_models.GetRoleRole) -> RoleModel:
    """Map the SDK's role response to the generated RoleModel.

    Permissions are reported as the API reports them: every feature
    permission, and only the resource entries whose access differs from the
    default.
    """
    persona = unset_to_none(api_role.default_persona)

    permissions = PermissionsModel()

    for default in DEFAULT_ACCESS_FIELDS:
        setattr(permissions, default.name, normalize_default_access(unset_to_none(getattr(api, response_attr(default.key)))))

    for plist in PERMISSION_LISTS:
        api_entries = cast(Optional[List[Any]], unset_to_none(getattr(api, response_attr(plist.key)))) or []
        setattr(permissions, plist.name, sort_entries(plist, [entry_from_api(plist, entry) for entry in api_entries]))

    api_copies = unset_to_none(api_role.tenant_copies) or []

    return RoleModel(
        id=api_role.id,
        name=api_role.authority if api_role.authority is not None else api_role.name,
        description=blank_to_none(unset_to_none(api_role.description)),
        landing_url=blank_to_none(unset_to_none(api_role.landing_url)),
        default_persona_code=unset_to_none(persona.code) if persona is not None else None,
        multitenant=unset_to_none(api_role.multitenant),
        multitenant_locked=unset_to_none(api_role.multitenant_locked),
        role_type=module_role_type(unset_to_none(api_role.role_type)),
        permissions=permissions,
        # Reported for a multitenant master role on 9.0.2 and later; an
        # empty list otherwise, so the result always has the same shape.
        tenant_copies=[
            TenantCopyModel(diverged=unset_to_none(c.diverged), role_id=unset_to_none(c.role_id), tenant_id=unset_to_none(c.tenant_id)) for c in api_copies
        ],
    )


def normalize_desired(desired: RoleModel) -> RoleModel:
    """Apply the playbook's clear-value conventions and the appliance's access-level spellings."""
    for name in CLEARABLE_STRINGS:
        if getattr(desired, name) == CLEAR_SENTINEL:
            setattr(desired, name, None)

    if desired.permissions is not None:
        for plist in PERMISSION_LISTS:
            entries = getattr(desired.permissions, plist.name)

            if entries is None:
                continue

            for entry in entries:
                entry.access = normalize_access(plist, entry_selector(plist, entry), entry.access)

            setattr(desired.permissions, plist.name, sort_entries(plist, entries))

    return desired


def duplicate_selectors(plist: PermissionList, entries: List[Any]) -> List[Any]:
    """Identifiers that appear more than once in a permission list."""
    seen: Dict[Any, int] = {}

    for entry in entries:
        selector = entry_selector(plist, entry)
        seen[selector] = seen.get(selector, 0) + 1

    return [selector for selector, count in seen.items() if count > 1]


def role_result(role: RoleModel) -> Dict[str, Any]:
    """The RETURN payload: every attribute the API reports."""
    data = role.to_dict(omit_none=False)

    for name in schema.WRITE_ONLY_FIELDS:
        data.pop(name, None)

    return data


class RoleManager:
    def __init__(self, module: MorpheusModule) -> None:
        self.module = module
        self.params = module.params
        self.desired = normalize_desired(RoleModel.from_dict(module.params))
        # The permissions sub-options as the playbook gave them: none has an
        # argument_spec default, so an omitted one is None here.
        self.permission_params: Dict[str, Any] = module.params.get("permissions") or {}

        if self.desired.permissions is not None:
            for plist in PERMISSION_LISTS:
                entries = getattr(self.desired.permissions, plist.name) or []
                duplicates = duplicate_selectors(plist, entries)

                if duplicates:
                    module.fail_json(
                        msg="permissions.%s lists %s %s more than once; each entry's access level must be given once"
                        % (plist.name, plist.selector, ", ".join(repr(d) for d in duplicates))
                    )

    @property
    def roles(self) -> Roles:
        return self.module.sdk.roles

    def permission_given(self, name: str) -> bool:
        """True when the playbook set this permissions sub-option (an empty list counts)."""
        return is_set(self.permission_params.get(name))

    def desired_entries(self, plist: PermissionList) -> List[Any]:
        if self.desired.permissions is None:
            return []

        return getattr(self.desired.permissions, plist.name) or []

    # -- lookup -------------------------------------------------------------

    def find(self) -> Optional[RoleModel]:
        """The targeted role as the API reports it, or None."""
        if self.params.get("id") is not None:
            return self.find_by_id(self.params["id"])

        return self.find_by_name(self.params["name"])

    def find_by_id(self, role_id: int) -> Optional[RoleModel]:
        try:
            response = self.roles.get_role(id=role_id)
        except Exception as err:  # noqa: BLE001 - anything but a 404 is re-raised through api_call
            if self.module.is_not_found(err):
                return None

            with self.module.api_call("reading role %s" % role_id):
                raise

        return self.role_object(response, role_id)

    def get(self, role_id: int) -> RoleModel:
        """The role for an id that is known to exist."""
        with self.module.api_call("reading role %s" % role_id):
            response = self.roles.get_role(id=role_id)

        return self.role_object(response, role_id)

    def role_object(self, response: sdk_models.GetRoleResponse, role_id: int) -> RoleModel:
        if response.role is None:
            self.module.fail_json(msg="reading role %s: the API returned no role object" % role_id)

        return role_from_api(response, response.role)

    def find_by_name(self, name: str) -> Optional[RoleModel]:
        with self.module.api_call("looking up role %r" % name):
            response = self.roles.list_roles(authority=name, max=100)

        # The API filters the name exactly but case-insensitively; the list
        # excludes the tenant copies of multitenant roles, so a master
        # tenant sees each role once.
        wanted = name.casefold()
        matches = [r for r in (response.roles or []) if (r.authority or r.name or "").casefold() == wanted]

        if not matches:
            return None

        if len(matches) > 1:
            self.module.fail_json(
                msg="looking up role %r: %d roles match; use id to select one" % (name, len(matches)),
                ids=[r.id for r in matches],
            )

        match_id = matches[0].id

        if match_id is None:
            self.module.fail_json(msg="looking up role %r: the API returned a role without an id" % name)

        # The list entry is a summary without permissions; fetch the full object.
        return self.get(match_id)

    # -- validation ---------------------------------------------------------

    def effective_role_type(self, current: Optional[RoleModel]) -> str:
        """The role type the task applies to: the existing role's, else the one asked for or the default."""
        if current is not None and current.role_type is not None:
            return current.role_type

        return self.desired.role_type or cast(str, schema.CREATE_DEFAULTS["role_type"])

    def check_role_type_conflicts(self, role_type: str, what: str) -> None:
        """Fail when the task sets an attribute the role type does not carry.

        Morpheus either rejects (default_cloud_access on a user role) or
        silently ignores (cloud_permissions on a user role, multitenant on a
        tenant role) such attributes, so a task that sets them could never
        converge; refusing them up front matches the Terraform provider.
        """
        conflicts: List[str] = []

        for item in [*DEFAULT_ACCESS_FIELDS, *PERMISSION_LISTS]:
            if item.role_type is not None and item.role_type != role_type and self.permission_given(item.name):
                conflicts.append("permissions.%s (%s roles only)" % (item.name, item.role_type))

        if role_type != ROLE_TYPE_USER:
            for name in MASTER_ONLY_FIELDS:
                if is_set(self.params.get(name)):
                    conflicts.append("%s (%s roles only)" % (name, ROLE_TYPE_USER))

        if conflicts:
            self.module.fail_json(msg="%s: a %s role does not take %s" % (what, role_type, ", ".join(conflicts)))

    def check_master_only_allowed(self, what: str, names: List[str]) -> None:
        """Fail before changing anything when a sub-tenant asks for a master-tenant-only attribute.

        Morpheus silently ignores it for other tenants (MORPH-17516). Fails
        open when the caller's tenancy cannot be determined; the result is
        checked again after the change.
        """
        if not names:
            return

        try:
            whoami = self.module.sdk.authentication.whoami()
        except Exception as err:  # noqa: BLE001 - an API failure fails open; anything else propagates
            if not self.module.is_api_error(err):
                raise

            self.module.warn(
                "%s: could not determine whether the tenant is the master tenant (%s); %s will be checked after the change"
                % (what, self.module.describe_api_error(err), ", ".join(names))
            )
            return

        if not unset_to_none(whoami.is_master_account):
            self.module.fail_json(msg="%s: %s requires the master tenant; Morpheus ignores it for other tenants" % (what, " and ".join(names)))

    def check_master_only_applied(self, what: str, current: RoleModel, names: List[str]) -> None:
        ignored = [name for name in names if getattr(current, name) is not True]

        if ignored:
            self.module.fail_json(
                msg="%s: %s requires the master tenant; Morpheus did not store it" % (what, " and ".join(ignored)),
                role=role_result(current),
            )

    def master_only_requested(self, current: Optional[RoleModel]) -> List[str]:
        """The master-tenant-only attributes this run turns on."""
        return [name for name in MASTER_ONLY_FIELDS if getattr(self.desired, name) is True and (current is None or getattr(current, name) is not True)]

    # -- cloud permissions ----------------------------------------------------
    #
    # A tenant role's cloud permissions govern public clouds only: Morpheus
    # decides what a tenant may see from the tenant's own clouds plus the
    # public ones its base role allows, and consults the per-cloud role
    # permissions only for the latter. Only the master tenant can make a
    # cloud public. The API nevertheless accepts an entry for a private cloud
    # the caller owns, stores a permission nothing reads, and never reports
    # it (the role GET lists public clouds only) - a task carrying one could
    # never converge. The module refuses it instead, as it refuses
    # cloud_permissions on a user role.

    @staticmethod
    def cloud_entries_to_write(lists: Dict[str, List[Change]]) -> List[Change]:
        """The cloud entries a request sets to a non-default level (a "default" is a no-op on an unreported cloud)."""
        return [(cloud_id, access) for cloud_id, access in lists.get(CLOUD_PERMISSIONS, []) if access != DEFAULT_ACCESS]

    def check_clouds_governable(self, what: str, lists: Dict[str, List[Change]]) -> None:
        """Fail before writing a cloud permission the role could never govern.

        Only the entries about to be written are looked up, so a role in sync
        costs no extra calls. A cloud the API will not show the caller (404)
        or a lookup failure fails open: the API's own validation answers the
        former with HTTP 400, and check_clouds_applied() catches the rest.
        """
        for cloud_id, _access in self.cloud_entries_to_write(lists):
            try:
                response = self.module.sdk.clouds.get_clouds(id=cloud_id)
            except Exception as err:  # noqa: BLE001 - an API failure fails open; anything else propagates
                if not self.module.is_api_error(err):
                    raise

                if not self.module.is_not_found(err):
                    self.module.warn(
                        "%s: could not read cloud %s (%s); whether the role can govern it will be checked after the change"
                        % (what, cloud_id, self.module.describe_api_error(err))
                    )

                continue

            zone = response.zone

            if zone is None:
                continue

            if unset_to_none(zone.visibility) != CLOUD_VISIBILITY_PUBLIC:
                self.module.fail_json(msg=self.ungovernable_cloud_message(what, cloud_id, unset_to_none(zone.name)))

    def check_clouds_applied(self, what: str, lists: Dict[str, List[Change]], current: RoleModel) -> None:
        """Fail when a cloud permission that was sent is not reported back.

        The API reports every permission on a public cloud, so one that is
        missing was stored on a private cloud, where it has no effect.
        """
        reported = {entry.id for entry in (getattr(current.permissions, CLOUD_PERMISSIONS) if current.permissions is not None else None) or []}
        missing = [cloud_id for cloud_id, _access in self.cloud_entries_to_write(lists) if cloud_id not in reported]

        if missing:
            self.module.fail_json(
                msg=self.ungovernable_cloud_message(what, missing[0], None, stored=True),
                role=role_result(current),
            )

    @staticmethod
    def ungovernable_cloud_message(what: str, cloud_id: Any, name: Optional[str], stored: bool = False) -> str:
        cloud = "cloud %s (%r)" % (cloud_id, name) if name else "cloud %s" % cloud_id
        outcome = "Morpheus stored the permission but never consults it" if stored else "Morpheus never consults the permission"

        return (
            "%s: %s is private; a tenant role's cloud permissions apply to public clouds only, so %s. "
            "Make the cloud public from the master tenant, or drop the entry." % (what, cloud, outcome)
        )

    # -- comparison ---------------------------------------------------------

    def changes(self, current: RoleModel) -> Dict[str, Any]:
        """Top-level attributes the playbook sets to a value different from the appliance."""
        changed: Dict[str, Any] = {}

        for name in UPDATABLE_FIELDS:
            if not is_set(self.params.get(name)):
                continue

            if getattr(self.desired, name) != getattr(current, name):
                changed[name] = getattr(self.desired, name)

        return changed

    def default_access_changes(self, current: RoleModel) -> Dict[str, str]:
        """default_*_access sub-options the playbook sets to a value different from the appliance."""
        changed: Dict[str, str] = {}

        if self.desired.permissions is None:
            return changed

        for default in DEFAULT_ACCESS_FIELDS:
            if not self.permission_given(default.name):
                continue

            wanted = getattr(self.desired.permissions, default.name)
            have = getattr(current.permissions, default.name) if current.permissions is not None else None

            if wanted != have:
                changed[default.name] = wanted

        return changed

    def permission_list_changes(self, current: RoleModel) -> Dict[str, List[Change]]:
        """Per *_permissions list, the entries whose access level differs from the appliance."""
        changed: Dict[str, List[Change]] = {}

        for plist in PERMISSION_LISTS:
            if not self.permission_given(plist.name):
                continue

            current_entries = (getattr(current.permissions, plist.name) if current.permissions is not None else None) or []
            entries = list_changes(plist, self.desired_entries(plist), current_entries)

            if entries:
                changed[plist.name] = entries

        return changed

    # -- payloads -----------------------------------------------------------

    @staticmethod
    def permission_payload(default_access: Dict[str, str], lists: Dict[str, List[Change]]) -> Dict[str, Any]:
        """The permission keys of a request body."""
        body: Dict[str, Any] = {}

        for default in DEFAULT_ACCESS_FIELDS:
            if default.name in default_access:
                body[default.key] = default_access[default.name]

        for plist in PERMISSION_LISTS:
            if plist.name in lists:
                body[plist.key] = [{plist.selector: selector, "access": access} for selector, access in lists[plist.name]]

        return body

    def create_lists(self) -> Dict[str, List[Change]]:
        """The permission list entries a create sends: every entry the task gives
        except resource entries at the default access level, which is what a
        new role has anyway."""
        lists = {
            plist.name: [(entry_selector(plist, e), cast(str, e.access)) for e in self.desired_entries(plist) if plist.features or e.access != DEFAULT_ACCESS]
            for plist in PERMISSION_LISTS
            if self.permission_given(plist.name)
        }

        return {name: entries for name, entries in lists.items() if entries}

    def create_payload(self, role_type: str, lists: Dict[str, List[Change]]) -> Dict[str, Any]:
        d = self.desired
        role: Dict[str, Any] = {"authority": d.name, "roleType": api_role_type(role_type)}

        if d.description is not None:
            role["description"] = d.description
        if d.landing_url is not None:
            role["landingUrl"] = d.landing_url
        if d.default_persona_code is not None:
            role["defaultPersona"] = d.default_persona_code

        if role_type == ROLE_TYPE_USER:
            role["multitenant"] = bool(d.multitenant)
            role["multitenantLocked"] = bool(d.multitenant_locked)

        default_access = {default.name: getattr(d.permissions, default.name) for default in DEFAULT_ACCESS_FIELDS if self.permission_given(default.name)}

        role.update(self.permission_payload(default_access, lists))

        return {"role": role}

    @classmethod
    def update_payload(cls, changes: Dict[str, Any], default_access: Dict[str, str], lists: Dict[str, List[Change]]) -> Dict[str, Any]:
        """The PUT body: only what changes. The API binds just the keys present.

        Without resetPermissions/resetAllAccess the appliance leaves every
        access level the body does not name alone, which is the module's
        contract.
        """
        role: Dict[str, Any] = {}

        for name, value in changes.items():
            # A cleared attribute goes out as null, which the API accepts for
            # description and landingUrl.
            role[ROLE_KEYS[name]] = value

        role.update(cls.permission_payload(default_access, lists))

        return {"role": role}

    # -- prediction ---------------------------------------------------------

    def predicted(self, current: RoleModel, changes: Dict[str, Any], default_access: Dict[str, str], lists: Dict[str, List[Change]]) -> RoleModel:
        """The role as it will read back after the update."""
        data = current.to_dict(omit_none=False)
        data.update(changes)

        permissions = cast(Dict[str, Any], data.get("permissions") or PermissionsModel().to_dict(omit_none=False))
        permissions.update(default_access)

        for plist in PERMISSION_LISTS:
            if plist.name in lists:
                permissions[plist.name] = apply_list_changes(plist, permissions.get(plist.name) or [], lists[plist.name])

        data["permissions"] = permissions

        return RoleModel.from_dict(data)

    def predicted_create(self, role_type: str) -> RoleModel:
        """The role as it will read back after the create, as far as the task's arguments tell."""
        after = RoleModel.from_dict(self.desired.to_dict())
        after.role_type = role_type
        after.tenant_copies = []

        if role_type != ROLE_TYPE_USER:
            after.multitenant = False
            after.multitenant_locked = False

        permissions = after.permissions.to_dict(omit_none=False) if after.permissions is not None else PermissionsModel().to_dict(omit_none=False)

        for plist in PERMISSION_LISTS:
            entries = [(entry_selector(plist, e), cast(str, e.access)) for e in self.desired_entries(plist)]
            permissions[plist.name] = apply_list_changes(plist, [], entries)

        after.permissions = PermissionsModel.from_dict(permissions)

        return after

    # -- state handlers -----------------------------------------------------

    def ensure_present(self) -> Dict[str, Any]:
        current = self.find()

        if current is None:
            if self.params.get("id") is not None:
                self.module.fail_json(msg="role %s not found; omit id to create a new role" % self.params["id"])

            return self.create()

        what = "updating role %r" % current.name

        if is_set(self.params.get("role_type")) and self.desired.role_type != current.role_type:
            self.module.fail_json(
                msg="role %r is a %s role; its role_type cannot be changed to %s (role_type is immutable)"
                % (current.name, current.role_type, self.desired.role_type),
                role=role_result(current),
            )

        role_type = self.effective_role_type(current)
        self.check_role_type_conflicts(role_type, what)

        changes = self.changes(current)
        default_access = self.default_access_changes(current)
        lists = self.permission_list_changes(current)

        if not changes and not default_access and not lists:
            return {"changed": False, "role": role_result(current)}

        master_only = self.master_only_requested(current)
        self.check_master_only_allowed(what, master_only)
        self.check_clouds_governable(what, lists)

        after = self.predicted(current, changes, default_access, lists)
        diff = {"before": role_result(current), "after": role_result(after)}

        if self.module.check_mode:
            return {"changed": True, "role": role_result(after), "diff": diff}

        updated = self.update(current, changes, default_access, lists)
        self.check_master_only_applied(what, updated, master_only)
        self.check_clouds_applied(what, lists, updated)

        return {"changed": True, "role": role_result(updated), "diff": diff}

    def create(self) -> Dict[str, Any]:
        what = "creating role %r" % self.desired.name
        self.module.validate_create(self.desired.to_dict(), what)
        self.module.apply_create_defaults(self.desired)

        role_type = self.effective_role_type(None)
        self.check_role_type_conflicts(role_type, what)

        master_only = self.master_only_requested(None)
        self.check_master_only_allowed(what, master_only)

        lists = self.create_lists()
        self.check_clouds_governable(what, lists)

        after = self.predicted_create(role_type)
        diff = {"before": None, "after": role_result(after)}

        if self.module.check_mode:
            return {"changed": True, "role": role_result(after), "diff": diff}

        with self.module.api_call(what):
            response = self.module.request_json("POST", "/api/roles", body=self.create_payload(role_type, lists))

        created_id = ((response or {}).get("role") or {}).get("id") if isinstance(response, dict) else None

        if created_id is None:
            self.module.fail_json(msg="%s: the API returned no role id" % what, response=response)

        created = self.get(created_id)
        self.check_master_only_applied(what, created, master_only)
        self.check_clouds_applied(what, lists, created)

        return {"changed": True, "role": role_result(created), "diff": {"before": None, "after": role_result(created)}}

    def update(self, current: RoleModel, changes: Dict[str, Any], default_access: Dict[str, str], lists: Dict[str, List[Change]]) -> RoleModel:
        role_id = current.id

        if role_id is None:
            self.module.fail_json(msg="updating role %r: the API returned a role without an id" % current.name)

        with self.module.api_call("updating role %r" % current.name):
            self.module.request_json("PUT", "/api/roles/%d" % role_id, body=self.update_payload(changes, default_access, lists))

        return self.get(role_id)

    def ensure_absent(self) -> Dict[str, Any]:
        current = self.find()

        if current is None:
            return {"changed": False, "role": None}

        # A role_type that does not match describes a different role than
        # the one found; refuse rather than delete it.
        if is_set(self.params.get("role_type")) and self.desired.role_type != current.role_type:
            self.module.fail_json(
                msg="role %r is a %s role, not a %s role; it was not deleted" % (current.name, current.role_type, self.desired.role_type),
                role=role_result(current),
            )

        diff = {"before": role_result(current), "after": None}

        if self.module.check_mode:
            return {"changed": True, "role": role_result(current), "diff": diff}

        role_id = current.id

        if role_id is None:
            self.module.fail_json(msg="deleting role %r: the API returned a role without an id" % current.name)

        with self.module.api_call("deleting role %s" % role_id):
            self.roles.delete_role(id=role_id)

        return {"changed": True, "role": role_result(current), "diff": diff}


def clearable_choice_spec(name: str) -> Dict[str, Any]:
    """The generated argument spec of a choice-typed clearable attribute, admitting the clear sentinel.

    The generated choices come from the Terraform validator, which has no
    notion of clearing (Terraform clears by removing the attribute), and
    Ansible validates choices before the module runs; the real choices are
    still the generated ones, so the override cannot drift from the schema.
    The option is documented again in DOCUMENTATION for the same reason.
    """
    spec = copy.deepcopy(schema.ARGUMENT_SPEC[name])
    spec["choices"] = [CLEAR_SENTINEL] + [choice for choice in spec["choices"] if choice != CLEAR_SENTINEL]

    return spec


def main() -> None:
    module = MorpheusModule(
        schema,
        extra_argument_spec={"default_persona_code": clearable_choice_spec("default_persona_code")},
        required_one_of=[["id", "name"]],
        supports_check_mode=True,
    )

    manager = RoleManager(module)

    if module.params["state"] == "absent":
        result = manager.ensure_absent()
    else:
        result = manager.ensure_present()

    module.exit_json(**result)


if __name__ == "__main__":
    main()
