#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: whoami_info
short_description: Return the authenticated Morpheus user
version_added: 0.1.0
description:
  - Return the user the connection authenticates as, with its tenant, roles,
    permissions and the appliance build version (C(GET /api/whoami)).
  - The module takes no options besides the connection options.
  - C(is_master_account) tells whether the user belongs to the master tenant;
    it is the gate for master-tenant-only settings (the cloud, role and image
    modules use the same check internally). The API reports it only when it is
    true; the module reports V(false) when the API leaves it out, which it
    does for a sub-tenant user.
  - Nothing is ever changed, so the task always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.whoami_info_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The RETURN block is generated from the Morpheus OpenAPI specification.
  - In check mode the lookup still runs, since it changes nothing.
  - C(roles) and C(permissions) are returned as the API reports them.
  - Every boolean is reported as V(true) or V(false), as the Terraform
    provider reports it; one the API leaves unset or out is V(false).
  - The user's stored Linux and Windows passwords and the detailed access
    lists the API also reports are deliberately not returned.
'''

EXAMPLES = r'''
- name: Read the authenticated user
  hpe.morpheus.whoami_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
  register: me

- name: Show the tenant the token belongs to
  ansible.builtin.debug:
    msg: "Tenant {{ me.whoami.tenant_id }} ({{ me.whoami.tenant.name }})"

- name: Only the master tenant may share this role
  hpe.morpheus.role:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: shared-operators
    multitenant: true
  when: me.whoami.is_master_account
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.whoami_info_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
whoami:
  description:
    - The whoami object.
  returned: success
  type: dict
  contains:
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
    appliance_build_version:
      description:
        - No description available.
      returned: success
      type: str
    date_created:
      description:
        - No description available.
      returned: success
      type: str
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
        - Morpheus ID of the authenticated user
      returned: success
      type: int
    is_master_account:
      description:
        - No description available.
      returned: success
      type: bool
    is_using_2fa:
      description:
        - No description available.
      returned: success
      type: bool
    last_login_date:
      description:
        - No description available.
      returned: success
      type: str
    last_name:
      description:
        - No description available.
      returned: success
      type: str
    last_updated:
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
    login_attempts:
      description:
        - No description available.
      returned: success
      type: int
    login_count:
      description:
        - No description available.
      returned: success
      type: int
    password_expired:
      description:
        - No description available.
      returned: success
      type: bool
    permissions:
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
        - No description available.
      returned: success
      type: int
    username:
      description:
        - No description available.
      returned: success
      type: str
    windows_username:
      description:
        - No description available.
      returned: success
      type: str
'''

from typing import TYPE_CHECKING

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import flag, to_rfc3339
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import whoami_info_gen as schema

if TYPE_CHECKING:
    from openapi import models as sdk_models

WhoamiModel = schema.WhoamiModel

USER_MISSING = "user object missing from whoami response"


def whoami_from_api(response: sdk_models.WhoamiResponse) -> WhoamiModel:
    """Map the SDK's whoami response to the generated WhoamiModel, as the data source's Read does.

    Raises ValueError when the response carries no user.
    """
    user = response.user
    if user is None:
        raise ValueError(USER_MISSING)

    account = user.account
    persona = unset_to_none(user.default_persona)
    appliance = response.appliance

    return WhoamiModel(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        enabled=flag(user.enabled),
        receive_notifications=flag(user.receive_notifications),
        is_using_2fa=flag(user.is_using2_fa),
        account_expired=flag(user.account_expired),
        account_locked=flag(user.account_locked),
        password_expired=flag(user.password_expired),
        login_count=user.login_count,
        login_attempts=user.login_attempts,
        last_login_date=to_rfc3339(user.last_login_date),
        date_created=to_rfc3339(user.date_created),
        last_updated=to_rfc3339(user.last_updated),
        tenant_id=user.account_id,
        tenant=None if account is None else schema.WhoamiTenantModel(id=account.id, name=account.name),
        linux_username=unset_to_none(user.linux_username),
        linux_key_pair_id=unset_to_none(user.linux_key_pair_id),
        windows_username=unset_to_none(user.windows_username),
        # Null rather than an object of nulls, as the data source does.
        default_persona=None if persona is None else schema.WhoamiDefaultPersonaModel(code=persona.code, id=persona.id, name=persona.name),
        roles=[
            schema.WhoamiRolesModel(authority=role.authority, description=unset_to_none(role.description), id=role.id, name=role.name)
            for role in user.roles or []
        ],
        permissions=[
            schema.WhoamiPermissionsModel(access=permission.access, code=permission.code, name=permission.name)
            for permission in response.permissions or []
        ],
        # The whoami view writes isMasterAccount only when it is true, so a
        # sub-tenant user's response has no key at all: that absence is false.
        is_master_account=flag(response.is_master_account),
        appliance_build_version=None if appliance is None else appliance.build_version,
    )


def main() -> None:
    module = MorpheusModule(schema, supports_check_mode=True)

    with module.api_call("reading the authenticated user"):
        response = module.sdk.authentication.whoami()

    try:
        whoami = whoami_from_api(response)
    except ValueError as err:
        module.fail_json(msg="reading the authenticated user: %s" % err)

    module.exit_json(changed=False, whoami=whoami.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
