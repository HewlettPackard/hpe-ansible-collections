#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: tenant_info
short_description: Look up a Morpheus tenant
version_added: 0.1.0
description:
  - Look up one tenant in HPE Morpheus by O(id) or by O(name) and return it.
  - Exactly one of O(id) or O(name) must be given. Tenant names are matched
    case-insensitively, as the API matches them.
  - The task fails when no tenant matches, or when more than one tenant
    matches the name (the failure lists their C(ids); select one by O(id)).
  - Nothing is ever changed, so the task always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.tenant_info_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.tenant_info_gen) fragment
    and the RETURN block are generated from the Morpheus OpenAPI specification.
  - In check mode the lookup still runs, since it changes nothing.
  - The lookup needs the Tenants permission (C(admin-accounts)). A master-tenant
    user can look up any tenant; a sub-tenant user can only look up its own
    sub-tenants, not itself.
  - The master tenant has no parent, so its C(parent_id), C(parent_name) and
    C(parent_subdomain) are null.
'''

EXAMPLES = r'''
- name: Look up the master tenant by name
  hpe.morpheus.tenant_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: Master Tenant
  register: t

- name: Look up a tenant by id
  hpe.morpheus.tenant_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 42

- name: Assign a cloud to the tenant found above
  hpe.morpheus.cloud:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: vmware-dublin
    tenant_id: "{{ t.tenant.id }}"
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.tenant_info_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
tenant:
  description:
    - The tenant object.
  returned: success
  type: dict
  contains:
    account_name:
      description:
        - An optional field that can be used for billing and accounting.
      returned: success
      type: str
    account_number:
      description:
        - An optional field that can be used for billing and accounting.
      returned: success
      type: str
    base_role_id:
      description:
        - >-
          The ID of the tenant's base role, which restricts the access available to this tenant's
          roles and users.
      returned: success
      type: int
    base_role_name:
      description:
        - The authority (name) of the tenant's base role.
      returned: success
      type: str
    currency:
      description:
        - Currency ISO 4217 code for the tenant (e.g. USD, EUR, GBP).
      returned: success
      type: str
    customer_number:
      description:
        - An optional field that can be used for billing and accounting.
      returned: success
      type: str
    date_created:
      description:
        - The date the tenant was created.
      returned: success
      type: str
    description:
      description:
        - The description of the tenant.
      returned: success
      type: str
    enabled:
      description:
        - Whether the tenant is enabled. Disabled tenants cannot be logged into.
      returned: success
      type: bool
    external_id:
      description:
        - The external ID of the tenant.
      returned: success
      type: str
    id:
      description:
        - The ID of the tenant.
      returned: success
      type: int
    instance_count:
      description:
        - The number of instances in the tenant.
      returned: success
      type: int
    last_updated:
      description:
        - The date the tenant was last updated.
      returned: success
      type: str
    master:
      description:
        - Whether this is the master tenant.
      returned: success
      type: bool
    name:
      description:
        - The name of the tenant. Must not be empty.
      returned: success
      type: str
    parent_id:
      description:
        - The ID of the parent tenant.
      returned: success
      type: int
    parent_name:
      description:
        - >-
          The name of the parent tenant. Null on Morpheus versions before 8.1.0, which have no
          tenant hierarchy.
      returned: success
      type: str
    parent_subdomain:
      description:
        - >-
          The subdomain of the parent tenant. Null on Morpheus versions before 8.1.0, which have no
          tenant hierarchy.
      returned: success
      type: str
    subdomain:
      description:
        - >-
          The custom login subdomain (login URL prefix) for sub-tenant users. May contain only
          letters, numbers, and hyphens, must not start or end with a hyphen, must be 1-63
          characters long, cannot be entirely numeric, and must be globally unique across all
          tenants.
      returned: success
      type: str
    user_count:
      description:
        - The number of users in the tenant.
      returned: success
      type: int
'''

from typing import TYPE_CHECKING, Any, List, Optional, Tuple

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import to_rfc3339
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_lookup import find_one
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import tenant_info_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models.
    from openapi import models as sdk_models
    from openapi.tenants import Tenants

TenantModel = schema.TenantModel


def nullable_str(value: Any) -> Optional[str]:
    """Map the SDK's Unset marker and the empty string to None: both mean "no value"."""
    value = unset_to_none(value)

    return None if value in (None, "") else value


def tenant_from_api(api_tenant: sdk_models.GetTenantAccount) -> TenantModel:
    """Map the SDK's tenant response model to the generated TenantModel."""
    role = unset_to_none(api_tenant.role)
    # The master tenant has no parent.
    parent = unset_to_none(api_tenant.parent)
    stats = unset_to_none(api_tenant.stats)

    return TenantModel(
        id=api_tenant.id,
        name=api_tenant.name,
        description=nullable_str(api_tenant.description),
        subdomain=nullable_str(api_tenant.subdomain),
        currency=unset_to_none(api_tenant.currency),
        external_id=nullable_str(api_tenant.external_id),
        customer_number=nullable_str(api_tenant.customer_number),
        account_number=nullable_str(api_tenant.account_number),
        account_name=nullable_str(api_tenant.account_name),
        enabled=unset_to_none(api_tenant.active),
        master=unset_to_none(api_tenant.master),
        base_role_id=unset_to_none(role.id) if role is not None else None,
        base_role_name=unset_to_none(role.authority) if role is not None else None,
        parent_id=unset_to_none(parent.id) if parent is not None else None,
        parent_name=unset_to_none(parent.name) if parent is not None else None,
        parent_subdomain=nullable_str(parent.subdomain) if parent is not None else None,
        instance_count=unset_to_none(stats.instance_count) if stats is not None else None,
        user_count=unset_to_none(stats.user_count) if stats is not None else None,
        date_created=to_rfc3339(unset_to_none(api_tenant.date_created)),
        last_updated=to_rfc3339(unset_to_none(api_tenant.last_updated)),
    )


def lookup(module: MorpheusModule) -> sdk_models.GetTenantAccount:
    tenants: Tenants = module.sdk.tenants

    def get(tenant_id: int) -> Optional[sdk_models.GetTenantAccount]:
        return tenants.get_tenant(id=tenant_id).account

    def search(name: str, page: int) -> Tuple[List[sdk_models.ListTenantsAccount], Optional[int]]:
        response = tenants.list_tenants(name=name, max=page)
        meta = unset_to_none(response.meta)

        return response.accounts or [], unset_to_none(meta.total) if meta is not None else None

    # Tenant names are unique under the database's case-insensitive
    # collation, and the API's name filter matches case-insensitively,
    # so find_one's match can never see two tenants.
    return find_one(
        module,
        "tenant",
        "tenants",
        module.params.get("id"),
        module.params.get("name"),
        get=get,
        search=search,
        id_of=lambda entry: entry.id,
        name_of=lambda entry: entry.name,
    )


def main() -> None:
    module = MorpheusModule(
        schema,
        required_one_of=[["id", "name"]],
        supports_check_mode=True,
    )

    tenant = tenant_from_api(lookup(module))

    module.exit_json(changed=False, tenant=tenant.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
