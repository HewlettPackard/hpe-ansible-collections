#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: user_info
short_description: Look up a Morpheus user
version_added: 0.1.0
description:
  - Look up one user in HPE Morpheus by O(id) or by O(username) and return it,
    with its roles, its tenant and the access its roles grant.
  - Exactly one of O(id) or O(username) must be given. Usernames are matched
    case-insensitively, as the API matches them.
  - O(username) is the username as stored, without a tenant subdomain (a
    sub-tenant user signs in as C(subdomain\username), but is stored and
    looked up as C(username)).
  - The lookup by O(username) covers every tenant the caller may see - all
    tenants for a master-tenant caller with the C(admin-accounts) permission,
    its own and its child tenants for a sub-tenant caller, its own tenant for
    anyone else - the same tenants a lookup by O(id) can reach. The same
    username may therefore exist in several tenants; the task then fails and
    lists their C(ids), and one is selected by O(id).
  - The task fails when no user matches, or when more than one user matches
    the username (the failure lists their C(ids); select one by O(id)).
  - Nothing is ever changed, so the task always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.user_info_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.user_info_gen) fragment
    and the RETURN block are generated from the Morpheus OpenAPI specification.
  - In check mode the lookup still runs, since it changes nothing.
  - The user is returned as the API reports it; every boolean is C(true) or
    C(false), never null (the API leaves some false booleans out). The
    attributes M(hpe.morpheus.user) also returns are reported identically.
'''

EXAMPLES = r'''
- name: Look up a user by username
  hpe.morpheus.user_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    username: jdoe
  register: found

- name: Look up a user by id
  hpe.morpheus.user_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 42

- name: Show the roles the user holds
  ansible.builtin.debug:
    msg: "{{ found.user.roles | map(attribute='authority') | list }}"
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.user_info_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
user:
  description:
    - The user object.
  returned: success
  type: dict
  contains:
    access:
      description:
        - No description available.
      returned: success
      type: dict
      contains:
        blueprints:
          description:
            - No description available.
          returned: success
          type: list
          elements: dict
          contains:
            access:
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
        catalog_item_types:
          description:
            - No description available.
          returned: success
          type: list
          elements: dict
          contains:
            access:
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
        clouds:
          description:
            - No description available.
          returned: success
          type: list
          elements: dict
          contains:
            access:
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
        features:
          description:
            - No description available.
          returned: success
          type: list
          elements: dict
          contains:
            access:
              description:
                - No description available.
              returned: success
              type: str
            code:
              description:
                - No description available.
              returned: success
              type: str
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
        groups:
          description:
            - No description available.
          returned: success
          type: list
          elements: dict
          contains:
            access:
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
        instance_types:
          description:
            - No description available.
          returned: success
          type: list
          elements: dict
          contains:
            access:
              description:
                - No description available.
              returned: success
              type: str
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
        personas:
          description:
            - No description available.
          returned: success
          type: list
          elements: dict
          contains:
            access:
              description:
                - No description available.
              returned: success
              type: str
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
        report_types:
          description:
            - No description available.
          returned: success
          type: list
          elements: dict
          contains:
            access:
              description:
                - No description available.
              returned: success
              type: str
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
        tasks:
          description:
            - No description available.
          returned: success
          type: list
          elements: dict
          contains:
            access:
              description:
                - No description available.
              returned: success
              type: str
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
        vdi_pools:
          description:
            - No description available.
          returned: success
          type: list
          elements: dict
          contains:
            access:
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
        workflows:
          description:
            - No description available.
          returned: success
          type: list
          elements: dict
          contains:
            access:
              description:
                - No description available.
              returned: success
              type: str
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
    account_expired:
      description:
        - No description available.
      returned: success
      type: bool
    account_locked:
      description:
        - No description available.
      returned: success
      type: bool
    default_persona:
      description:
        - No description available.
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
    display_name:
      description:
        - No description available.
      returned: success
      type: str
    email:
      description:
        - No description available.
      returned: success
      type: str
    enabled:
      description:
        - No description available.
      returned: success
      type: bool
    first_name:
      description:
        - No description available.
      returned: success
      type: str
    id:
      description:
        - Morpheus ID of the Object being referenced
      returned: success
      type: int
    is_using2fa:
      description:
        - No description available.
      returned: success
      type: bool
    last_name:
      description:
        - No description available.
      returned: success
      type: str
    linux_key_pair_id:
      description:
        - No description available.
      returned: success
      type: int
    linux_username:
      description:
        - No description available.
      returned: success
      type: str
    password_expired:
      description:
        - No description available.
      returned: success
      type: bool
    receive_notifications:
      description:
        - No description available.
      returned: success
      type: bool
    roles:
      description:
        - No description available.
      returned: success
      type: list
      elements: dict
      contains:
        authority:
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
            - No description available.
          returned: success
          type: int
        name:
          description:
            - No description available.
          returned: success
          type: str
    tenant:
      description:
        - No description available.
      returned: success
      type: dict
      contains:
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
    tenant_id:
      description:
        - The ID of the tenant (account) that owns the user.
      returned: success
      type: int
    username:
      description:
        - The username of the user
      returned: success
      type: str
    windows_username:
      description:
        - No description available.
      returned: success
      type: str
'''

from typing import TYPE_CHECKING, Any, List, Optional, Tuple

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import flag
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_lookup import find_one
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_user import common_attributes
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import user_info_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models.
    from openapi import models as sdk_models
    from openapi.users import Users

UserModel = schema.UserModel


def items(values: Optional[List[Any]]) -> List[Any]:
    """A list the API reports, or none at all: an absent list is empty, as the provider reports it."""
    return list(unset_to_none(values) or [])


def access_from_api(access: Any) -> Optional[schema.UserAccessModel]:
    """Map the SDK's GetUserAccess (absent unless the GET asks for it) to UserAccessModel.

    The API's names differ from the provider's: appTemplates are blueprints,
    sites groups, taskSets workflows and zones clouds.
    """
    access = unset_to_none(access)
    if access is None:
        return None

    return schema.UserAccessModel(
        blueprints=[schema.UserAccessBlueprintsModel(access=e.access, id=e.id, name=e.name) for e in items(access.app_templates)],
        catalog_item_types=[
            schema.UserAccessCatalogItemTypesModel(access=e.access, id=e.id, name=e.name) for e in items(access.catalog_item_types)
        ],
        clouds=[schema.UserAccessCloudsModel(access=e.access, id=e.id, name=e.name) for e in items(access.zones)],
        features=[
            schema.UserAccessFeaturesModel(access=e.access, code=e.code, name=e.name, sub_category=e.sub_category)
            for e in items(access.features)
        ],
        groups=[schema.UserAccessGroupsModel(access=e.access, id=e.id, name=e.name) for e in items(access.sites)],
        instance_types=[
            schema.UserAccessInstanceTypesModel(access=e.access, code=e.code, id=e.id, name=e.name) for e in items(access.instance_types)
        ],
        personas=[schema.UserAccessPersonasModel(access=e.access, code=e.code, id=e.id, name=e.name) for e in items(access.personas)],
        report_types=[
            schema.UserAccessReportTypesModel(access=e.access, code=e.code, id=e.id, name=e.name) for e in items(access.report_types)
        ],
        tasks=[
            schema.UserAccessTasksModel(access=e.access, code=unset_to_none(e.code), id=e.id, name=e.name) for e in items(access.tasks)
        ],
        vdi_pools=[schema.UserAccessVdiPoolsModel(access=e.access, id=e.id, name=e.name) for e in items(access.vdi_pools)],
        workflows=[
            schema.UserAccessWorkflowsModel(access=e.access, code=unset_to_none(e.code), id=e.id, name=e.name)
            for e in items(access.task_sets)
        ],
    )


def user_from_api(api_user: sdk_models.GetUserUser) -> UserModel:
    """Map the SDK's user response model to the generated UserModel."""
    account = unset_to_none(api_user.account)
    persona = unset_to_none(api_user.default_persona)

    common = common_attributes(api_user)
    # The provider reads the tenant id from the account object; fall back to
    # accountId, which the shared mapping (and the user module) reports.
    if account is not None and account.id is not None:
        common["tenant_id"] = account.id

    return UserModel(
        **common,
        display_name=unset_to_none(api_user.display_name),
        enabled=flag(api_user.enabled),
        account_expired=flag(api_user.account_expired),
        account_locked=flag(api_user.account_locked),
        is_using2fa=flag(api_user.is_using2_fa),
        roles=sorted(
            (
                schema.UserRolesModel(authority=role.authority, description=unset_to_none(role.description), id=role.id, name=role.name)
                for role in items(api_user.roles)
            ),
            key=lambda role: role.id or 0,
        ),
        tenant=schema.UserTenantModel(id=account.id, name=account.name) if account is not None else None,
        default_persona=(schema.UserDefaultPersonaModel(code=persona.code, id=persona.id, name=persona.name) if persona is not None else None),
        access=access_from_api(api_user.access),
    )


def lookup(module: MorpheusModule) -> sdk_models.GetUserUser:
    users: Users = module.sdk.users

    def get(user_id: int) -> Optional[sdk_models.GetUserUser]:
        # include_access adds the access block, as the provider asks for it.
        return users.get_user(id=user_id, include_access=True).user

    def search(username: str, page: int) -> Tuple[List[sdk_models.ListUsersUser], Optional[int]]:
        # global_: every tenant the caller may see -- all of them for a
        # master-tenant caller with admin-accounts, its own and its child
        # tenants for a sub-tenant one; the controller turns it off for
        # anyone else -- so a sub-tenant user is found by username as it is
        # by id (GET /api/users/{id} already reads across tenants).
        response = users.list_users(username=username, max=page, global_=True)
        meta = unset_to_none(response.meta)

        return response.users or [], unset_to_none(meta.total) if meta is not None else None

    # The API filters usernames exactly but by the database collation, which
    # is case-insensitive (as is the per-tenant uniqueness constraint), so
    # within one tenant two matches cannot happen; across the tenants the
    # caller sees (global_ above) the same username can recur, and a
    # collision then fails with the candidates' ids.
    return find_one(
        module,
        "user",
        "users",
        module.params.get("id"),
        module.params.get("username"),
        get=get,
        search=search,
        id_of=lambda entry: entry.id,
        name_of=lambda entry: entry.username,
        key="username",
    )


def main() -> None:
    module = MorpheusModule(
        schema,
        required_one_of=[["id", "username"]],
        supports_check_mode=True,
    )

    user = user_from_api(lookup(module))

    module.exit_json(changed=False, user=user.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
