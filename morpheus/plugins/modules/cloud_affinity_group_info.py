#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: cloud_affinity_group_info
short_description: Look up a Morpheus cloud affinity group
version_added: 0.1.0
description:
  - Look up one affinity group of a cloud in HPE Morpheus by O(id) or by
    O(name) and return it.
  - O(cloud_id) is required and selects the cloud whose affinity groups are
    searched. Exactly one of O(id) or O(name) must be given.
  - Affinity group names are matched case-insensitively, as the API matches
    them. Names are not unique within a cloud (since Morpheus 8.0.10), so
    when several groups share the name the task fails listing their
    C(ids); select one by O(id).
  - The task fails when no affinity group matches.
  - This module makes no changes and always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.cloud_affinity_group_info_gen
attributes:
  check_mode:
    description: Runs the lookup in check mode without modifying the appliance.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.cloud_affinity_group_info_gen)
    fragment and the RETURN block are generated from the Morpheus OpenAPI
    specification.
  - See the collection README for shared lookup behaviour and examples.
  - Affinity groups require Morpheus 8.0.10 or later. On older versions, the
    module fails before the lookup. If it cannot read the version, it skips
    this check and lets the API validate the request.
  - Morpheus enables cloud affinity groups on the VMware, VMware Cloud on
    AWS and MacStadium cloud types. A cloud the API does not know, or one
    this user cannot access, fails the task with the API's own message
    (C(Cloud not found), C(No cloud access)) whichever selector was given.
    For an HVM cluster's groups use M(hpe.morpheus.cluster_affinity_group).
  - The cloud's listing also shows other tenants' public groups, which
    cannot be read on their own. A name that matches one fails saying so;
    select by O(id) or use a name of this tenant's own.
  - The group is returned as the API reports it; the cloud is reported as
    RV(cloud_affinity_group.ref_type) C(ComputeZone) and
    RV(cloud_affinity_group.ref_id), the pool the group was created on as
    RV(cloud_affinity_group.pool), and the members by server id.
  - On Morpheus 9.0.x a group that was given tenant permissions can no longer
    be read on its own (MORPH-15806, fixed in 9.1.2). Such a group is read from
    the cloud's listing instead, with a warning, and
    RV(cloud_affinity_group.resource_permissions) and
    RV(cloud_affinity_group.tenant_ids) are then null because the listing does
    not carry them; the M(hpe.morpheus.cloud_affinity_group) module reads it
    the same way. A group that has no permissions reports null too, and the
    warning is what tells the two apart.
'''

EXAMPLES = r'''
- name: Look up a cloud affinity group by name
  hpe.morpheus.cloud_affinity_group_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    cloud_id: 2
    name: db-tier
  register: group

- name: Look up a cloud affinity group by id
  hpe.morpheus.cloud_affinity_group_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    cloud_id: 2
    id: 6045

- name: Put a server into the group found above
  hpe.morpheus.cloud_affinity_group_member:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    cloud_id: 2
    affinity_group_id: "{{ group.cloud_affinity_group.id }}"
    server_ids: [572308]
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.cloud_affinity_group_info_gen.RETURN_DOC (a unit test keeps them in
# step). ansible-doc only reads string literals, so it cannot be referenced
# from the schema.
RETURN = r'''
cloud_affinity_group:
  description:
    - The cloud_affinity_group object.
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
    cloud_id:
      description:
        - The ID of the parent cloud.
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
        - The ID of the cloud affinity group.
      returned: success
      type: int
    name:
      description:
        - The name of the cloud affinity group. Must not be empty.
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
          Tenant account IDs allowed access. The Morpheus API does not currently apply tenant
          assignment on affinity groups, so this is typically empty regardless of what has been
          requested. Tracked as MORPH-15806.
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

from typing import Any, Dict, List, Optional, Tuple

from ansible_collections.hpe.morpheus.plugins.module_utils import version_check
from ansible_collections.hpe.morpheus.plugins.module_utils.affinity import AFFINITY_GROUP_MIN_VERSION, CloudAffinityGroups, group_dict
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_lookup import find_one
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cloud_affinity_group_info_gen as schema

CloudAffinityGroupModel = schema.CloudAffinityGroupModel

FEATURE = "cloud affinity groups"

# What the API answers, with a 404, when the cloud rather than the group is
# missing: AffinityGroupsController.loadZone ("Cloud not found") and its
# access check ("No cloud access"). Any other 404 of the group's GET is the
# group's own.
CLOUD_404_MESSAGES = ("Cloud not found", "No cloud access")


def tenant_ids(tenants: Any) -> List[int]:
    """The ids of the API's tenants list ([{id, name}]), in canonical order."""
    return sorted({int(tenant["id"]) for tenant in tenants or [] if isinstance(tenant, dict) and tenant.get("id") is not None})


def cloud_affinity_group_from_api(group: Dict[str, Any], cloud_id: int, partial: bool = False) -> CloudAffinityGroupModel:
    """Map a cloud affinity group as the API reports it (raw JSON) to the generated CloudAffinityGroupModel.

    The group is read as raw JSON, as the cloud_affinity_group module reads
    it (affinity.CloudAffinityGroups): the cloud specification leaves the
    resource permission sites without properties, so the SDK's models would
    report no group ids. affinity.group_dict maps what the two shapes share
    (servers and permission groups by id, canonical; host_group / vm_group
    as {id, name}; owner as {id}); this lookup's schema reports the pool as
    a nested {id} rather than pool_id, and adds the reference and tenants.
    A ``partial`` read came from the cloud's listing (see ``lookup``), which
    carries neither the resource permissions nor the tenants: both are
    reported as unknown rather than as none.
    """
    mapped = group_dict(group)
    pool_id = mapped.pop("pool_id")
    mapped.update(
        cloud_id=cloud_id,
        pool=None if pool_id is None else {"id": pool_id},
        ref_id=group.get("refId"),
        ref_type=group.get("refType"),
        tenant_ids=tenant_ids(group.get("tenants")),
    )

    if partial:
        mapped["resource_permissions"] = None
        mapped["tenant_ids"] = None

    return CloudAffinityGroupModel.from_dict(mapped)


def lookup(module: MorpheusModule, cloud_id: int) -> Tuple[Dict[str, Any], bool]:
    """The group the task selects, and whether it was read from the listing rather than on its own."""
    groups = CloudAffinityGroups(module, cloud_id)
    partial = False
    name: Optional[str] = module.params.get("name")

    def from_listing(group_id: int, err: Exception) -> Optional[Dict[str, Any]]:
        # A group that has been sent tenant permissions answers its own GET
        # with 500 from then on, although its record is undamaged and the
        # cloud's listing still renders it (MORPH-15806, fixed in 9.1.2).
        # The cloud_affinity_group module reads such a group from the listing
        # (AffinityGroups.find_in_listing); so does this lookup, since a
        # group the resource can manage should be one it can look up. The
        # listing lacks the resource permissions and the tenants.
        nonlocal partial

        for entry in groups.list(exact_name=None):
            if entry.get("id") == group_id:
                partial = True
                module.warn(
                    "cloud affinity group %s cannot be read on its own: %s. That is how a group that was given tenant "
                    "permissions answers on Morpheus 9.0.x (MORPH-15806, fixed in 9.1.2); it was read from the cloud's "
                    "listing, which carries neither its resource permissions nor its tenants" % (group_id, module.describe_api_error(err))
                )

                return entry

        return None

    def get(group_id: int) -> Optional[Dict[str, Any]]:
        try:
            return groups.api_get(group_id)
        except Exception as err:  # noqa: BLE001 - the 404s are told apart here, a 500 takes the listing route; the rest is for find_one's read
            if module.is_not_found(err):
                message = module.describe_api_error(err).message

                if message in CLOUD_404_MESSAGES:
                    # The cloud, not the group, is what the API does not know
                    # (or this user may not see): say so, with its words,
                    # rather than "no cloud affinity group found with id N".
                    module.fail_json(msg="cloud %d: %s" % (cloud_id, message))

                if name is not None:
                    # The re-read of a name match. The listing renders other
                    # tenants' public groups too, which the read refuses, as
                    # the cloud_affinity_group module says in the same case.
                    module.fail_json(
                        msg="looking up cloud affinity group %r: the cloud's listing has affinity group %s of that name, but it "
                        "cannot be read: another tenant's group made public, or one deleted meanwhile. Select the group by id, "
                        "or use a name of this tenant's own" % (name, group_id)
                    )

                raise

            if not module.sdk_status_is(err, 500):
                raise

            entry = from_listing(group_id, err)

            if entry is None:
                # Not in the listing either: the 500 is the answer, which
                # find_one's read reports with its body, not "no object".
                raise

            return entry

    def search(name: str, page: int) -> Tuple[List[Dict[str, Any]], Optional[int]]:
        # The resource's own listing (every page, so find_one's one-page
        # guard has nothing to do: no total is reported), which explains a
        # 403 -- the API's does not say which permission the user lacks. The
        # listing's name filter is the API's own (case-insensitive under the
        # database collation). A cloud the API does not know answers 404
        # here, which fails through find_one's api_call with the API's message.
        del page

        return groups.list(exact_name=name), None

    # Names are not unique since Morpheus 8.0.10, so several matches fail
    # with their ids rather than one being picked.
    group = find_one(
        module,
        "cloud affinity group",
        "cloud affinity groups",
        module.params.get("id"),
        module.params.get("name"),
        get=get,
        search=search,
        id_of=lambda entry: entry.get("id"),
        name_of=lambda entry: entry.get("name"),
    )

    return group, partial


def main() -> None:
    module = MorpheusModule(
        schema,
        required_one_of=[["id", "name"]],
        supports_check_mode=True,
    )

    # A blank name matches nothing: refused here, before the version gate's
    # whoami call (find_one refuses it too, but only after the gate).
    name = module.params.get("name")

    if name is not None and not name.strip():
        module.fail_json(msg="name must not be empty")

    # Before any affinity call, as the provider's data source (MORPH-15506).
    version_check.require(module, FEATURE, AFFINITY_GROUP_MIN_VERSION)

    cloud_id = module.params["cloud_id"]
    found, partial = lookup(module, cloud_id)
    group = cloud_affinity_group_from_api(found, cloud_id, partial)

    module.exit_json(changed=False, cloud_affinity_group=group.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
