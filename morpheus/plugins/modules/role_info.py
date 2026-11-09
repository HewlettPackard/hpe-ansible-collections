#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: role_info
short_description: Look up a Morpheus role
version_added: 0.1.0
description:
  - Look up one role in HPE Morpheus by O(id) or by O(name) and return it.
  - Exactly one of O(id) or O(name) must be given. Role names are matched
    case-insensitively, as the API matches them (and as M(hpe.morpheus.role)
    selects a role by name).
  - The task fails when no role matches, or when more than one role matches
    the name (the failure lists their C(ids); select one by O(id)).
  - RV(role.permissions) is reported as the API reports it, every feature
    permission with its access level, and only the group, cloud, blueprint
    and other resource entries whose access level differs from the role's
    default access level for that kind.
  - RV(role.role_type) is V(user) or V(tenant) (the API's C(account)), the
    names M(hpe.morpheus.role) takes and reports.
  - RV(role.default_persona) is the persona object (C(code), C(id), C(name));
    each is null when the role has no default persona.
  - RV(role.tenant_copies) is reported on Morpheus 9.0.2 and later for a
    multitenant role of the master tenant; it is an empty list otherwise.
    Every copy is reported (the API pages them; the module reads every page).
  - Nothing is ever changed, so the task always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.role_info_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.role_info_gen) fragment
    and the RETURN block are generated from the Morpheus OpenAPI specification.
  - In check mode the lookup still runs, since it changes nothing.
  - A C(default_*_access) level the appliance still stores as the legacy
    V(custom) is reported as V(none), which is how the appliance treats it
    under the current permissions model and how M(hpe.morpheus.role) reports
    it; the Terraform data source reports the stored value.
seealso:
  - module: hpe.morpheus.role
'''

EXAMPLES = r'''
- name: Look up a role by name
  hpe.morpheus.role_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: operators
  register: operators

- name: Look up a role by id
  hpe.morpheus.role_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 42

- name: Give jdoe the role found above
  hpe.morpheus.user:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    username: jdoe
    role_ids:
      - "{{ operators.role.id }}"

- name: Look up a role that may not exist
  hpe.morpheus.role_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: auditors
  register: auditors
  failed_when: auditors.failed and 'no role found' not in auditors.msg
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.role_info_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
role:
  description:
    - The role object.
  returned: success
  type: dict
  contains:
    default_persona:
      description:
        - The default Persona assigned to the Role.
      returned: success
      type: dict
      contains:
        code:
          description:
            - No description available.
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
    description:
      description:
        - No description available.
      returned: success
      type: str
    id:
      description:
        - Morpheus ID of the Object being referenced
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
          Multitenant Locked prevents sub-tenant users from modifying their copy of multitenant
          roles. *Only available to master tenant*
      returned: success
      type: bool
    name:
      description:
        - The name of the Morpheus role. Must not be empty.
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

from typing import TYPE_CHECKING, List, Optional, Tuple

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_lookup import find_one
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_role import (
    blank_to_none,
    module_role_type,
    permission_lists,
    permissions_from_api,
    read_role,
    tenant_copies_from_api,
)
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import role_info_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models.
    from openapi import models as sdk_models
    from openapi.roles import Roles

RoleModel = schema.RoleModel
DefaultPersonaModel = schema.RoleDefaultPersonaModel

# The shared permission tables bound to this module's generated models.
PERMISSION_LISTS = permission_lists(schema)


# A role as GET /api/roles/{id} answers it: the response (the permission
# lists sit beside the role object) and the role object itself, which the
# lookup has checked is present.
FoundRole = Tuple["sdk_models.GetRoleResponse", "sdk_models.GetRoleRole"]


def role_from_api(api: sdk_models.GetRoleResponse, api_role: sdk_models.GetRoleRole) -> RoleModel:
    """Map the SDK's role response to the generated RoleModel, as the data source's roleAsState does.

    The permission, tenant-copy and role-type mapping is shared with the role
    module (module_utils/morpheus_role.py), so both report a role alike.
    """
    persona = unset_to_none(api_role.default_persona)

    if persona is not None:
        default_persona = DefaultPersonaModel(code=unset_to_none(persona.code), id=unset_to_none(persona.id), name=unset_to_none(persona.name))
    else:
        # No default persona: every key present and null, as the data source reports it.
        default_persona = DefaultPersonaModel()

    return RoleModel(
        id=api_role.id,
        name=api_role.authority if api_role.authority is not None else api_role.name,
        description=blank_to_none(unset_to_none(api_role.description)),
        landing_url=blank_to_none(unset_to_none(api_role.landing_url)),
        default_persona=default_persona,
        multitenant=unset_to_none(api_role.multitenant),
        multitenant_locked=unset_to_none(api_role.multitenant_locked),
        role_type=module_role_type(unset_to_none(api_role.role_type)),
        permissions=permissions_from_api(api, schema, PERMISSION_LISTS),
        tenant_copies=tenant_copies_from_api(api_role, schema),
    )


def lookup(module: MorpheusModule) -> FoundRole:
    roles: Roles = module.sdk.roles

    def get(role_id: int) -> Optional[FoundRole]:
        # read_role() pages the tenant copies the show API would otherwise
        # truncate to its first ten.
        response: sdk_models.GetRoleResponse = read_role(roles, role_id)

        return (response, response.role) if response.role is not None else None

    def search(name: str, page: int) -> Tuple[List[sdk_models.ListRolesRole], Optional[int]]:
        # The listing excludes the tenant copies of multitenant roles, so the
        # master tenant sees each role once.
        response = roles.list_roles(authority=name, max=page)
        meta = unset_to_none(response.meta)

        return response.roles or [], unset_to_none(meta.total) if meta is not None else None

    # The API filters the authority exactly but case-insensitively (an
    # ilike), which is how find_one() matches every lookup's name and how
    # the role module matches a role by name too.
    return find_one(
        module,
        "role",
        "roles",
        module.params.get("id"),
        module.params.get("name"),
        get=get,
        search=search,
        id_of=lambda entry: entry.id,
        name_of=lambda entry: entry.authority or entry.name,
    )


def main() -> None:
    module = MorpheusModule(
        schema,
        required_one_of=[["id", "name"]],
        supports_check_mode=True,
    )

    role = role_from_api(*lookup(module))

    module.exit_json(changed=False, role=role.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
