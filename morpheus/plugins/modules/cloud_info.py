#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: cloud_info
short_description: Look up a Morpheus cloud
version_added: 0.1.0
description:
  - Look up one cloud in HPE Morpheus by O(id) or by O(name) and return it.
  - Exactly one of O(id) or O(name) must be given. Cloud names are matched
    case-insensitively, as the API matches them.
  - The task fails when no cloud matches, or when more than one cloud
    matches the name, for example identically named clouds in different
    tenants (the failure lists their C(ids); select one by O(id)).
  - Nothing is ever changed, so the task always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.cloud_info_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.cloud_info_gen) fragment
    and the RETURN block are generated from the Morpheus OpenAPI specification.
  - In check mode the lookup still runs, since it changes nothing.
  - RV(cloud.config) is returned as the API sends it, with the API's camelCase
    keys and its raw values (booleans stored as C(on)/C(off) stay strings).
    Secret values arrive masked (C(************)), and the C(*Hash) keys the
    API adds next to them are returned too.
'''

EXAMPLES = r'''
- name: Look up a cloud by name
  hpe.morpheus.cloud_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: vmware-dublin
  register: cld

- name: Look up a cloud by id
  hpe.morpheus.cloud_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 7

- name: Attach the cloud found above to a group
  hpe.morpheus.group:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: Production
    cloud_ids:
      - "{{ cld.cloud.id }}"
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.cloud_info_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
cloud:
  description:
    - The cloud object.
  returned: success
  type: dict
  contains:
    code:
      description:
        - Optional code for use with policies
      returned: success
      type: str
    config:
      description:
        - >-
          The cloud's configuration object as returned by the API. Contents vary by cloud type, and
          include values Morpheus discovers from the target system rather than ones supplied at
          creation.
      returned: success
      type: raw
    costing_mode:
      description:
        - The costing mode of the cloud
      returned: success
      type: str
    external_id:
      description:
        - The external id of the cloud
      returned: success
      type: str
    group_ids:
      description:
        - The ids of the groups granted access to the cloud
      returned: success
      type: list
      elements: int
    guidance_mode:
      description:
        - The guidance mode of the cloud
      returned: success
      type: str
    id:
      description:
        - Morpheus ID of the Object being referenced
      returned: success
      type: int
    inventory_level:
      description:
        - The inventory level of the cloud
      returned: success
      type: str
    labels:
      description:
        - The organization labels associated with the cloud
      returned: success
      type: list
      elements: str
    location:
      description:
        - Optional location for your cloud
      returned: success
      type: str
    name:
      description:
        - The name of the Morpheus cloud. Must not be empty.
      returned: success
      type: str
    time_zone:
      description:
        - The time zone of the cloud
      returned: success
      type: str
'''

from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple, cast

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_lookup import find_one
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cloud_info_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models.
    from openapi import models as sdk_models
    from openapi.clouds import Clouds

CloudModel = schema.CloudModel


def nullable_str(value: Any) -> Optional[str]:
    """Map the SDK's Unset marker and the empty string to None: both mean "no value"."""
    value = unset_to_none(value)

    return None if value in (None, "") else value


def config_map(api_cloud: sdk_models.GetCloudsZone) -> Optional[Dict[str, Any]]:
    """The cloud's configuration map as the API sent it, or None when it has none.

    The SDK decodes it as whichever typed variant matched first (or a plain
    dict); the variants allow undeclared keys and keep their raw values, so
    dumping by alias gives back the API's camelCase map.
    """
    cfg = unset_to_none(api_cloud.config)

    if cfg is None:
        return None

    if isinstance(cfg, dict):
        return dict(cast(Dict[str, Any], cfg))

    return cfg.model_dump(by_alias=True)


def cloud_from_api(api_cloud: sdk_models.GetCloudsZone) -> CloudModel:
    """Map the SDK's cloud response model to the generated CloudModel."""
    groups: List[sdk_models.GetCloudsGroup] = unset_to_none(api_cloud.groups) or []

    return CloudModel(
        id=api_cloud.id,
        name=api_cloud.name,
        code=nullable_str(api_cloud.code),
        location=nullable_str(api_cloud.location),
        external_id=nullable_str(api_cloud.external_id),
        labels=sorted(unset_to_none(api_cloud.labels) or []),
        group_ids=sorted(group.id for group in groups if group.id is not None),
        inventory_level=nullable_str(api_cloud.inventory_level),
        costing_mode=nullable_str(api_cloud.costing_mode),
        guidance_mode=nullable_str(api_cloud.guidance_mode),
        time_zone=nullable_str(api_cloud.timezone),
        config=config_map(api_cloud),
    )


def lookup(module: MorpheusModule) -> sdk_models.GetCloudsZone:
    clouds: Clouds = module.sdk.clouds

    def get(cloud_id: int) -> Optional[sdk_models.GetCloudsZone]:
        return clouds.get_clouds(id=cloud_id).zone

    def search(name: str, page: int) -> Tuple[List[sdk_models.ListCloudsZone], Optional[int]]:
        response = clouds.list_clouds(name=name, max=page)
        meta = unset_to_none(response.meta)

        return response.zones or [], unset_to_none(meta.total) if meta is not None else None

    # The API's name filter is a case-insensitive LIKE (and expands * to %),
    # so the list is a superset; find_one's match selects. Names are unique
    # per owning tenant under the case-insensitive collation, so two matches
    # can only be identically named clouds in different tenants.
    return find_one(
        module,
        "cloud",
        "clouds",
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

    cloud = cloud_from_api(lookup(module))

    module.exit_json(changed=False, cloud=cloud.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
