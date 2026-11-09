#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: group_info
short_description: Look up a Morpheus group
version_added: 0.1.0
description:
  - Look up one group in HPE Morpheus by O(id) or by O(name) and return it.
  - Exactly one of O(id) or O(name) must be given. Group names are matched
    case-insensitively, as the API matches them.
  - The task fails when no group matches, or when more than one group
    matches the name (the failure lists their C(ids); select one by O(id)).
  - Nothing is ever changed, so the task always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.group_info_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.group_info_gen) fragment
    and the RETURN block are generated from the Morpheus OpenAPI specification.
  - In check mode the lookup still runs, since it changes nothing.
'''

EXAMPLES = r'''
- name: Look up a group by name
  hpe.morpheus.group_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: Production
  register: grp

- name: Look up a group by id
  hpe.morpheus.group_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 42

- name: Assign a cloud to the group found above
  hpe.morpheus.cloud:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: vmware-dublin
    group_id: "{{ grp.group.id }}"
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.group_info_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
group:
  description:
    - The group object.
  returned: success
  type: dict
  contains:
    code:
      description:
        - Optional code for use with policies
      returned: success
      type: str
    id:
      description:
        - Morpheus ID of the Object being referenced
      returned: success
      type: int
    location:
      description:
        - Optional location argument for your group
      returned: success
      type: str
    name:
      description:
        - The name of the Morpheus group. Must not be empty.
      returned: success
      type: str
'''

from typing import TYPE_CHECKING, Any, List, Optional, Tuple

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_lookup import find_one
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import group_info_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models.
    from openapi import models as sdk_models
    from openapi.groups import Groups

GroupModel = schema.GroupModel


def nullable_str(value: Any) -> Optional[str]:
    """Map the SDK's Unset marker and the empty string to None: both mean "no value"."""
    value = unset_to_none(value)

    return None if value in (None, "") else value


def group_from_api(api_group: sdk_models.GetGroupsGroup) -> GroupModel:
    """Map the SDK's group response model to the generated GroupModel."""
    return GroupModel(
        id=api_group.id,
        name=api_group.name,
        code=nullable_str(api_group.code),
        location=nullable_str(api_group.location),
    )


def lookup(module: MorpheusModule) -> sdk_models.GetGroupsGroup:
    groups: Groups = module.sdk.groups

    def get(group_id: int) -> Optional[sdk_models.GetGroupsGroup]:
        return groups.get_groups(id=group_id).group

    def search(name: str, page: int) -> Tuple[List[sdk_models.ListGroupsGroup], Optional[int]]:
        response = groups.list_groups(name=name, max=page)
        meta = unset_to_none(response.meta)

        return response.groups or [], unset_to_none(meta.total) if meta is not None else None

    # The API filters names by the database collation, which is
    # case-insensitive (as is the per-tenant uniqueness constraint), so
    # two matches cannot happen within one tenant.
    return find_one(
        module,
        "group",
        "groups",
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

    group = group_from_api(lookup(module))

    module.exit_json(changed=False, group=group.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
