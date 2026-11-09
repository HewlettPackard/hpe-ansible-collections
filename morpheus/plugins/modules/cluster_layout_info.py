#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: cluster_layout_info
short_description: Look up a Morpheus cluster layout
version_added: 0.1.0
description:
  - Look up one cluster layout in HPE Morpheus by O(id) or by O(name) and
    return it.
  - Exactly one of O(id) or O(name) must be given. Cluster layout names are
    matched case-insensitively, as the API matches them.
  - Several cluster layouts may share a name (for example different versions
    of the same layout). The task then fails listing their C(ids); select one
    by O(id).
  - The task fails when no cluster layout matches.
  - Nothing is ever changed, so the task always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.cluster_layout_info_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.cluster_layout_info_gen)
    fragment and the RETURN block are generated from the Morpheus OpenAPI
    specification.
  - In check mode the lookup still runs, since it changes nothing.
  - "The API only exposes enabled cluster layouts: a disabled layout is
    reported as not found, so RV(cluster_layout.enabled) is always C(true)."
'''

EXAMPLES = r'''
- name: Look up a cluster layout by name
  hpe.morpheus.cluster_layout_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: HVM 2.0 Cluster on HVM/Ubuntu 26.04
  register: layout

- name: Look up a cluster layout by id
  hpe.morpheus.cluster_layout_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 449

- name: Create a cluster with the layout found above
  hpe.morpheus.cluster:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: hvm-dublin
    layout_id: "{{ layout.cluster_layout.id }}"
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.cluster_layout_info_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
cluster_layout:
  description:
    - The cluster_layout object.
  returned: success
  type: dict
  contains:
    cluster_version:
      description:
        - The cluster version associated with the layout
      returned: success
      type: str
    code:
      description:
        - The code identifier of the cluster layout
      returned: success
      type: str
    compute_version:
      description:
        - The compute version associated with the layout
      returned: success
      type: str
    creatable:
      description:
        - Whether clusters of this layout can be created
      returned: success
      type: bool
    date_created:
      description:
        - The date the cluster layout was created
      returned: success
      type: str
    description:
      description:
        - A description of the cluster layout
      returned: success
      type: str
    enabled:
      description:
        - Whether this cluster layout is enabled
      returned: success
      type: bool
    has_auto_scale:
      description:
        - Whether the layout supports auto scaling
      returned: success
      type: bool
    has_config:
      description:
        - Whether the layout has additional configuration
      returned: success
      type: bool
    has_settings:
      description:
        - Whether the layout has additional settings
      returned: success
      type: bool
    id:
      description:
        - The ID of the cluster layout
      returned: success
      type: int
    install_container_runtime:
      description:
        - Whether the container runtime is installed by this layout
      returned: success
      type: bool
    internal_id:
      description:
        - The internal identifier of the cluster layout
      returned: success
      type: str
    labels:
      description:
        - Labels associated with the cluster layout
      returned: success
      type: list
      elements: str
    last_updated:
      description:
        - The date the cluster layout was last updated
      returned: success
      type: str
    memory_requirement:
      description:
        - The memory requirement (in bytes) for this layout
      returned: success
      type: int
    name:
      description:
        - The name of the cluster layout. Must not be empty.
      returned: success
      type: str
    server_count:
      description:
        - The number of servers defined by this layout
      returned: success
      type: int
    sort_order:
      description:
        - The display order of the layout
      returned: success
      type: int
'''

from typing import TYPE_CHECKING, Any, List, Optional, Tuple

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import to_rfc3339
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_lookup import find_one
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cluster_layout_info_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models.
    from openapi import models as sdk_models
    from openapi.cluster_layouts import ClusterLayouts

ClusterLayoutModel = schema.ClusterLayoutModel


def nullable_str(value: Any) -> Optional[str]:
    """Map the SDK's Unset marker and the empty string to None: both mean "no value"."""
    value = unset_to_none(value)

    return None if value in (None, "") else value


def cluster_layout_from_api(layout: sdk_models.GetClusterLayoutLayout) -> ClusterLayoutModel:
    """Map the SDK's cluster layout response model to the generated ClusterLayoutModel."""
    return ClusterLayoutModel(
        id=unset_to_none(layout.id),
        name=unset_to_none(layout.name),
        code=nullable_str(layout.code),
        description=nullable_str(layout.description),
        internal_id=nullable_str(layout.internal_id),
        cluster_version=nullable_str(layout.cluster_version),
        compute_version=nullable_str(layout.compute_version),
        creatable=unset_to_none(layout.creatable),
        enabled=unset_to_none(layout.enabled),
        has_auto_scale=unset_to_none(layout.has_auto_scale),
        has_config=unset_to_none(layout.has_config),
        has_settings=unset_to_none(layout.has_settings),
        install_container_runtime=unset_to_none(layout.install_container_runtime),
        memory_requirement=unset_to_none(layout.memory_requirement),
        server_count=unset_to_none(layout.server_count),
        sort_order=unset_to_none(layout.sort_order),
        # No labels is an empty list, as the provider reports an empty set.
        labels=sorted(unset_to_none(layout.labels) or []),
        date_created=to_rfc3339(unset_to_none(layout.date_created)),
        last_updated=to_rfc3339(unset_to_none(layout.last_updated)),
    )


def lookup(module: MorpheusModule) -> sdk_models.GetClusterLayoutLayout:
    layouts: ClusterLayouts = module.sdk.cluster_layouts

    def get(layout_id: int) -> Optional[sdk_models.GetClusterLayoutLayout]:
        return layouts.get_cluster_layout(id=layout_id).layout

    def search(name: str, page: int) -> Tuple[List[sdk_models.ListClusterLayoutsLayout], Optional[int]]:
        # The OpenAPI spec declares no name filter for this endpoint, although
        # the API has one (?name= matches name or code), so the SDK only offers
        # phrase, a fuzzy search that may return other layouts; find_one's
        # match selects, as the provider's data source does. Once the spec
        # gains name/code and the SDK is regenerated, send name= instead.
        response = layouts.list_cluster_layouts(phrase=name, max=page)
        meta = unset_to_none(response.meta)

        return response.layouts or [], unset_to_none(meta.total) if meta is not None else None

    # Layout names are not unique (versions of a layout share one), so
    # several matches fail with their ids.
    return find_one(
        module,
        "cluster layout",
        "cluster layouts",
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

    layout = cluster_layout_from_api(lookup(module))

    module.exit_json(changed=False, cluster_layout=layout.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
