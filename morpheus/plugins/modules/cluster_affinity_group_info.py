#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: cluster_affinity_group_info
short_description: Look up a Morpheus cluster affinity group
version_added: 0.1.0
description:
  - Look up one affinity group of the cluster O(cluster_id) in HPE Morpheus,
    by O(id) or by O(name), and return it.
  - Exactly one of O(id) or O(name) must be given. Affinity group names are
    matched case-insensitively, as the API matches them.
  - Since Morpheus 8.0.10 an affinity group name is not unique within a
    cluster. When several groups of the cluster share the name, the task
    fails listing their C(ids); select one by O(id).
  - The task fails when no affinity group of the cluster matches, and with
    the appliance's message when the cluster does not exist.
  - This module makes no changes and always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.cluster_affinity_group_info_gen
attributes:
  check_mode:
    description: Runs the lookup in check mode without modifying the appliance.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.cluster_affinity_group_info_gen)
    fragment and the RETURN block are generated from the Morpheus OpenAPI
    specification.
  - Affinity groups require Morpheus 8.0.10 or later. On older versions, the
    module fails before the lookup. If it cannot read the version, it skips
    this check and lets the API validate the request.
  - See the collection README for shared lookup behaviour and examples.
  - The group is returned as the API reports it, including groups cloud sync
    discovered (RV(cluster_affinity_group.source) C(sync)). RV(cluster_affinity_group.servers)
    and RV(cluster_affinity_group.tenant_ids) are sorted ids, empty lists when
    the group has none; RV(cluster_affinity_group.resource_permissions.groups)
    are sorted by id, each with an explicit C(default) flag (C(false) when the
    API reports none). These are the forms the
    M(hpe.morpheus.cluster_affinity_group) module reports, so the two results
    compare equal.
  - On Morpheus 9.0.x a group with a permission row - one given tenant
    permissions and, the server code suggests, one given resource permissions
    too - can no longer be read on its own (MORPH-15806, fixed in 9.1.2). Such
    a group is read from the cluster's listing instead, with a warning, and
    RV(cluster_affinity_group.resource_permissions) and
    RV(cluster_affinity_group.tenant_ids) are then null because the listing
    does not carry them; the M(hpe.morpheus.cluster_affinity_group) module
    reads it the same way.
seealso:
  - module: hpe.morpheus.cluster_affinity_group
'''

EXAMPLES = r'''
- name: Look up an affinity group by name
  hpe.morpheus.cluster_affinity_group_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    cluster_id: 12
    name: web-tier
  register: web_tier

- name: Look up an affinity group by id
  hpe.morpheus.cluster_affinity_group_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    cluster_id: 12
    id: 4
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.cluster_affinity_group_info_gen.RETURN_DOC (a unit test keeps them
# in step). ansible-doc only reads string literals, so it cannot be
# referenced from the schema.
RETURN = r'''
cluster_affinity_group:
  description:
    - The cluster_affinity_group object.
  returned: success
  type: dict
  contains:
    active:
      description:
        - Whether the affinity group is active.
      returned: success
      type: bool
    affinity_type:
      description:
        - The affinity type (KEEP_TOGETHER or KEEP_SEPARATE).
      returned: success
      type: str
    cluster_id:
      description:
        - The ID of the parent cluster.
      returned: success
      type: int
    host_group:
      description:
        - >-
          The Host Group side of a combined VM-to-Host rule. Null for a legacy VM-to-VM rule. When
          present, `vmGroup` is also present and `servers` is empty.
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
    id:
      description:
        - The ID of the cluster affinity group.
      returned: success
      type: int
    name:
      description:
        - The name of the cluster affinity group. Must not be empty.
      returned: success
      type: str
    owner:
      description:
        - Owning tenant account
      returned: success
      type: dict
      contains:
        id:
          description:
            - No description available.
          returned: success
          type: int
    pool:
      description:
        - The resource pool associated with the affinity group.
      returned: success
      type: dict
      contains:
        id:
          description:
            - The ID of the resource pool.
          returned: success
          type: int
    ref_id:
      description:
        - The reference ID.
      returned: success
      type: int
    ref_type:
      description:
        - The reference type.
      returned: success
      type: str
    resource_permissions:
      description:
        - Resource permissions for group access.
      returned: success
      type: dict
      contains:
        all:
          description:
            - Whether access is allowed to all groups.
          returned: success
          type: bool
        groups:
          description:
            - Set of groups allowed access.
          returned: success
          type: list
          elements: dict
          contains:
            default:
              description:
                - Whether this is the default group.
              returned: success
              type: bool
            id:
              description:
                - Group ID.
              returned: success
              type: int
    servers:
      description:
        - Set of compute server IDs in the affinity group.
      returned: success
      type: list
      elements: int
    source:
      description:
        - The source of the affinity group (e.g. user, sync).
      returned: success
      type: str
    tenant_ids:
      description:
        - >-
          Tenant account IDs allowed access. Before Morpheus 9.1.2 the API did not apply tenant
          assignment on affinity groups (MORPH-15806): there this is empty, and a group that was
          nonetheless sent tenant permissions answers its own read with a server error from then on.
      returned: success
      type: list
      elements: int
    visibility:
      description:
        - The visibility of the affinity group.
      returned: success
      type: str
    vm_group:
      description:
        - >-
          The VM Group side of a combined VM-to-Host rule. Null for a legacy VM-to-VM rule. When
          present, `hostGroup` is also present and `servers` is empty.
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
'''

from typing import TYPE_CHECKING, List, Optional, Tuple, Union

from ansible_collections.hpe.morpheus.plugins.module_utils import version_check
from ansible_collections.hpe.morpheus.plugins.module_utils.affinity import (
    AFFINITY_GROUP_MIN_VERSION,
    ClusterAffinityGroups,
    named_reference,
    nullable,
    permission_groups,
    reference_id,
    server_ids,
)
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_lookup import find_one
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cluster_affinity_group_info_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models.
    from openapi import models as sdk_models
    from openapi.clusters import Clusters

    # The single-item read and the listing report a group in the same shape.
    ApiGroup = Union[sdk_models.GetClusterAffinityGroupAffinityGroup, sdk_models.ListClusterAffinityGroupsAffinityGroup]

ClusterAffinityGroupModel = schema.ClusterAffinityGroupModel

# The feature the version gate names, as the cluster_affinity_group module does.
FEATURE = "cluster affinity groups"

# The appliance's 404 for a cluster that does not exist or is not the caller's
# (AffinityGroupsController.loadServerGroup); a group's own GET answers it
# just as the listing does.
CLUSTER_NOT_FOUND = "Cluster not found"


def cluster_affinity_group_from_api(api: ApiGroup, cluster_id: int, partial: bool = False) -> ClusterAffinityGroupModel:
    """Map the SDK's affinity group to the generated info model, as the provider's affinityGroupAsState does.

    The membership and the permission groups use affinity.py's canonical
    forms (sorted ids; groups by id with an explicit default flag), so the
    result compares equal to what the cluster_affinity_group module reports.
    A ``partial`` read came from the cluster's listing (see ``lookup``),
    which carries neither the resource permissions nor the tenants: both are
    reported as unknown rather than as none.
    """
    owner_id = reference_id(api.owner)
    pool_id = reference_id(api.pool)
    permissions = None if partial else nullable(api.resource_permissions)

    return ClusterAffinityGroupModel.from_dict(
        {
            "id": nullable(api.id),
            "cluster_id": cluster_id,
            "name": nullable(api.name),
            "active": nullable(api.active),
            "affinity_type": nullable(api.affinity_type),
            "ref_id": nullable(api.ref_id),
            "ref_type": nullable(api.ref_type),
            "visibility": nullable(api.visibility),
            "source": nullable(api.source),
            "pool": None if pool_id is None else {"id": pool_id},
            "owner": None if owner_id is None else {"id": owner_id},
            "host_group": named_reference(api.host_group),
            "vm_group": named_reference(api.vm_group),
            "servers": server_ids(nullable(api.servers)),
            # Tenants are {id} objects; server_ids reads their ids the same way.
            "tenant_ids": None if partial else server_ids(nullable(api.tenants)),
            "resource_permissions": (
                None if permissions is None else {"all": nullable(permissions.all), "groups": permission_groups(permissions.sites)}
            ),
        }
    )


def lookup(module: MorpheusModule, cluster_id: int) -> Tuple[ApiGroup, bool]:
    """The group the task selects, and whether it was read from the listing rather than on its own."""
    clusters: Clusters = module.sdk.clusters
    scope = ClusterAffinityGroups(module, cluster_id)
    name: Optional[str] = module.params.get("name")
    partial = False

    def from_listing(group_id: int, err: Exception) -> Optional[sdk_models.ListClusterAffinityGroupsAffinityGroup]:
        # A group with a permission row (tenant permissions; by the server
        # code, resource permissions too) answers its own GET with 500 from
        # then on, although its record is undamaged and the cluster's
        # listing still renders it (MORPH-15806, fixed in 9.1.2).
        # The cluster_affinity_group module reads such a group from the
        # listing (ClusterAffinityGroups.find_in_listing); so does this
        # lookup, since a group the resource can manage should be one it can
        # look up. The listing lacks the resource permissions and the tenants.
        nonlocal partial

        for entry in scope.list(exact_name=None):
            if entry.id == group_id:
                partial = True
                module.warn(
                    "cluster affinity group %s cannot be read on its own: %s. That is how a group with a permission row answers "
                    "on Morpheus 9.0.x (MORPH-15806, fixed in 9.1.2); it was read from the cluster's listing, which carries "
                    "neither its resource permissions nor its tenants" % (group_id, module.describe_api_error(err))
                )

                return entry

        return None

    def get(group_id: int) -> Optional[ApiGroup]:
        what = "reading cluster affinity group %s of cluster %s" % (group_id, cluster_id)

        try:
            return clusters.get_cluster_affinity_group(cluster_id=cluster_id, id=group_id).affinity_group
        except Exception as err:  # noqa: BLE001 - the cluster's 404, a name match's 404 and an unexplained 500 are reported here; the group's own 404 is for find_one's read
            if module.is_not_found(err):
                if module.describe_api_error(err).message == CLUSTER_NOT_FOUND:
                    # The GET answers an unknown cluster with a 404 like an
                    # unknown group's; find_one's read would report the
                    # cluster's as a missing group. The name path gets this
                    # 404 from the listing and fails with the appliance's
                    # message; so does this one.
                    with module.api_call(what):
                        raise

                if name is not None:
                    # The listing renders other tenants' public groups too
                    # (AffinityGroupService.loadAffinityGroups), which the
                    # group's own GET refuses as not the caller's
                    # (AffinityGroupsController.show). find_one's read would
                    # report the name it matched as "not found with id N", an
                    # id the task never gave; the cluster_affinity_group
                    # module names the case (AffinityGroups.find_by_name).
                    module.fail_json(
                        msg="looking up cluster affinity group %r: the cluster's listing has affinity group %s of that name, but it "
                        "cannot be read: another tenant's group made public, or one deleted meanwhile. Only this tenant's own groups "
                        "can be looked up" % (name, group_id)
                    )

                raise

            if not module.sdk_status_is(err, 500):
                raise

            found = from_listing(group_id, err)

            if found is None:
                # Not what MORPH-15806 looks like, which leaves the group in
                # the listing: the 500 is the failure, reported with what was
                # tried, rather than lost behind a "no object" answer.
                with module.api_call(what, explain=lambda _err: "the cluster's listing has no affinity group %s either" % group_id):
                    raise

            return found

    def search(name: str, page: int) -> Tuple[List[sdk_models.ListClusterAffinityGroupsAffinityGroup], Optional[int]]:
        # name= is an exact filter under the database collation, so it is
        # case-insensitive. A cluster that does not exist answers 404 here,
        # which fails the task with the appliance's message.
        response = clusters.list_cluster_affinity_groups(cluster_id=cluster_id, name=name, max=page)
        meta = nullable(response.meta)

        return response.affinity_groups or [], nullable(meta.total) if meta is not None else None

    # Since Morpheus 8.0.10 names are not unique per cluster (or pool), so
    # same-name groups are a real outcome: they fail with their ids.
    group = find_one(
        module,
        "cluster affinity group",
        "cluster affinity groups",
        module.params.get("id"),
        module.params.get("name"),
        get=get,
        search=search,
        id_of=lambda entry: entry.id,
        name_of=lambda entry: entry.name,
    )

    return group, partial


def main() -> None:
    module = MorpheusModule(
        schema,
        required_one_of=[["id", "name"]],
        supports_check_mode=True,
    )

    cluster_id: int = module.params["cluster_id"]
    version_check.require(module, FEATURE, AFFINITY_GROUP_MIN_VERSION)
    found, partial = lookup(module, cluster_id)
    group = cluster_affinity_group_from_api(found, cluster_id, partial)

    module.exit_json(changed=False, cluster_affinity_group=group.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
