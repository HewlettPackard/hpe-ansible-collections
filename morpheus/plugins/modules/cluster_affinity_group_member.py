#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: cluster_affinity_group_member
short_description: Manage the members of a Morpheus cluster affinity group
version_added: 0.1.0
description:
  - Put compute servers into an affinity group of a cluster in HPE Morpheus,
    or take them out, leaving the group's other members as they are.
  - The group is located by O(affinity_group_id) when given, otherwise by
    O(affinity_group_name) within the cluster (matched case-insensitively;
    several groups of that name fail the task, naming their ids). A group
    that does not exist fails the task with V(state=present); with
    V(state=absent) there is nothing to take out of it.
  - O(server_ids) names the compute servers whose membership the task
    manages. With V(state=present) each of them is in the group afterwards,
    with V(state=absent) none of them is. Members the task does not name
    are not touched - an instance provisioned into the group, or the
    servers M(hpe.morpheus.cluster_affinity_group) lists with its
    O(hpe.morpheus.cluster_affinity_group#module:server_ids) - which is
    the point of managing memberships rather than the group's whole
    membership.
  - Morpheus writes a group's membership only as a whole. The module reads
    it, applies the change and writes the whole list back, under a lock on
    the group so that two tasks of one play do not overwrite each other,
    and reads the group again to confirm the change took. Every server the
    write carries is read first, since Morpheus empties a group's whole
    membership rather than write a list with a server it cannot load; an
    id that does not exist or that the user cannot see fails the task with
    nothing sent, as does a server that reports a host or a cloud not the
    cluster's. A server the user can see but not fully access passes the
    read and empties the group all the same, so a membership that is not
    as asked afterwards fails the task too, naming that cause and the
    other process that can overwrite it.
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
options:
  cluster_id:
    description:
      - The ID of the cluster the affinity group belongs to.
    type: int
    required: true
  affinity_group_id:
    description:
      - The ID of the affinity group.
      - One of O(affinity_group_id) and O(affinity_group_name) is required.
    type: int
  affinity_group_name:
    description:
      - The name of the affinity group, looked up within the cluster.
    type: str
  server_ids:
    description:
      - The compute servers whose membership the task manages, by id. A
        compute server is the machine record behind an instance - a guest
        virtual machine - not the hypervisor host it runs on.
    type: list
    elements: int
    required: true
  state:
    description:
      - V(present) puts every server in O(server_ids) into the group;
        V(absent) takes every one of them out.
    type: str
    choices:
      - present
      - absent
    default: present
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: full
notes:
  - The RETURN block is the affinity group's, generated from the Morpheus
    OpenAPI specification; the module returns the group as it is after the
    task.
  - Affinity groups need Morpheus 8.0.10 or later. The module reads the
    appliance version and fails before changing anything on an older one;
    when the version cannot be read the check is skipped and the API's own
    answer stands.
  - On HVM the rule is applied by the cluster's dynamic placement
    (O(hpe.morpheus.cluster#module:config_hvm.dynamic_placement), off by
    default). The task returns once Morpheus has recorded the membership;
    with placement on, the virtual machines move when it next runs.
  - A group that cloud sync discovered (RV(cluster_affinity_group.source) is
    C(sync)) belongs to the cloud; the module does not change its members.
    Nor those of a combined VM-to-Host rule of Morpheus 9.1
    (RV(cluster_affinity_group.host_group) and
    RV(cluster_affinity_group.vm_group) set), which holds no servers of
    its own.
'''

EXAMPLES = r'''
- name: Put a web server's virtual machine into the web tier's rule
  hpe.morpheus.cluster_affinity_group_member:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    cluster_id: 15056
    affinity_group_name: web-tier
    server_ids:
      - 572308

- name: Take two virtual machines out of a rule, by the group's id
  hpe.morpheus.cluster_affinity_group_member:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    cluster_id: 15056
    affinity_group_id: 6221
    server_ids:
      - 572308
      - 572309
    state: absent
'''

# The affinity group's RETURN, generated from the Morpheus OpenAPI
# specification; identical to schemas.cluster_affinity_group_member.RETURN_DOC,
# which is schemas.cluster_affinity_group_gen.RETURN_DOC (a unit test keeps
# them in step). ansible-doc only reads string literals, so it cannot be
# referenced from the schema.
RETURN = r'''
cluster_affinity_group:
  description:
    - The cluster_affinity_group object.
  returned: success; null when state=absent and the object did not exist
  type: dict
  contains:
    active:
      description:
        - Whether the affinity group is active.
      returned: success
      type: bool
    affinity_type:
      description:
        - The affinity type. Valid values are KEEP_TOGETHER and KEEP_SEPARATE.
      returned: success
      type: str
    cluster_id:
      description:
        - The ID of the cluster.
      returned: success
      type: int
    host_group:
      description:
        - >-
          The Host Group side of a combined VM-to-Host rule. Must be sent together with `vmGroup`,
          and `servers` must be empty.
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
        - The name of the affinity group.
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
    pool_id:
      description:
        - The ID of the resource pool associated with the affinity group.
      returned: success
      type: int
    resource_permissions:
      description:
        - Resource permissions for group access.
      returned: success
      type: dict
      contains:
        all:
          description:
            - Pass true to allow access to all groups.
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
        - >-
          The compute servers currently in this affinity group, reported by the API. Read-only:
          membership is managed with hpe_morpheus_cluster_affinity_group_member, one resource per
          member, so that servers added by other means -- an instance provisioned into the group, or
          a node added to one -- are not evicted.
      returned: success
      type: list
      elements: int
    source:
      description:
        - The source of the affinity group (e.g. user, sync).
      returned: success
      type: str
    visibility:
      description:
        - The visibility of the affinity group (public or private).
      returned: success
      type: str
    vm_group:
      description:
        - >-
          The VM Group side of a combined VM-to-Host rule. Must be sent together with `hostGroup`,
          and `servers` must be empty. Send `null` for both group fields to clear a combined rule.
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

from ansible_collections.hpe.morpheus.plugins.module_utils.affinity import AffinityGroupMemberManager, ClusterAffinityGroups
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cluster_affinity_group_member as schema


class ClusterAffinityGroupMemberManager(AffinityGroupMemberManager):
    feature = "cluster affinity groups"


def main() -> None:
    module = MorpheusModule(schema, supports_check_mode=True)
    manager = ClusterAffinityGroupMemberManager(module, ClusterAffinityGroups(module, module.params["cluster_id"]))

    module.exit_json(**manager.run())


if __name__ == "__main__":
    main()
