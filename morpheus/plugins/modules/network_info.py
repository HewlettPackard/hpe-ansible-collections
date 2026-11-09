#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: network_info
short_description: Look up a Morpheus network
version_added: 0.1.0
description:
  - Look up one network in HPE Morpheus by O(id) or by O(name) and return it.
  - Exactly one of O(id) or O(name) must be given.
  - Network names are matched case-insensitively, as the API filters them,
    against the network's C(name) only. The API's C(name) filter also
    matches the display name, so a network whose display name equals
    O(name) but whose name differs is not a match.
  - Names are unique within a cloud only. O(cloud_id) limits a name lookup to
    one cloud's networks, and O(cluster_id) to one cluster's networks. With
    O(id) they are checks instead - the network must belong to cloud
    O(cloud_id) and be one of cluster O(cluster_id)'s networks, or the task
    fails.
  - The task fails when no network matches, or when more than one network
    matches the name (the failure lists their C(ids); narrow the lookup with
    O(cloud_id) or O(cluster_id), or select one by O(id)).
  - Nothing is ever changed, so the task always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.network_info_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.network_info_gen) fragment
    and the RETURN block are generated from the Morpheus OpenAPI specification.
  - In check mode the lookup still runs, since it changes nothing.
  - The network is returned as the API reports it, except that a blank
    RV(network.display_name), RV(network.description), RV(network.cidr) or
    RV(network.visibility) is reported as C(null), as the other lookups
    report blanks (the C(hpe_morpheus_network) data source keeps the empty
    string). RV(network.cluster_id) is the O(cluster_id) the task gave,
    since a network record does not name its cluster.
  - Names are matched by the API's own name filter, an equality test under
    the database's case-insensitive collation, and the lookup then compares
    case-insensitively too. The C(hpe_morpheus_network) data source compares
    exactly on top of that filter, so a differently-cased name finds the
    network here and nothing there.
  - When several networks share the name, the failure lists their C(ids)
    and, as C(candidates), each network's cloud (C("7 (cloud 1)")), so
    O(cloud_id) or O(cluster_id) can select one.
  - The networks API returns one page of at most 25 networks and takes no page
    size. A name lookup (and the O(cluster_id) check of an O(id) lookup) that
    the API reports more matches for than the page holds fails rather than
    guess; select the network by O(id), or narrow the lookup.
'''

EXAMPLES = r'''
- name: Look up a network by name in one cloud
  hpe.morpheus.network_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: VM Network
    cloud_id: 2
  register: net

- name: Look up a network among an HVM cluster's networks
  hpe.morpheus.network_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: Management
    cluster_id: 1

- name: Look up a network by id
  hpe.morpheus.network_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 7
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.network_info_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
network:
  description:
    - The network object.
  returned: success
  type: dict
  contains:
    active:
      description:
        - No description available.
      returned: success
      type: bool
    cidr:
      description:
        - Network CIDR
      returned: success
      type: str
    cloud_id:
      description:
        - >-
          Cloud (zone) the network belongs to. Morpheus keeps one network record per cloud, so when
          two clouds cover the same account — one scoped to a resource group or region and one to
          the whole account, say — a network exists as a separate record in each, under the same
          name, and a lookup by `name` alone finds both. Set `cloud_id` to select the record of one
          cloud; with `id`, the network must belong to that cloud. Always returned.
      returned: success
      type: int
    cluster_id:
      description:
        - >-
          Cluster whose networks the lookup is limited to. An HVM cluster has networks of its own
          — the `Management` network Morpheus creates with it, the port groups on its virtual
          switches — and two clusters in one cloud can each have a network of the same name, which
          `name` and `cloud_id` together cannot tell apart. Set `cluster_id` to look the name up
          among that cluster's networks only; with `id`, the network must be one of that cluster's.
          A filter on the lookup, not an attribute of the network: it is never returned.
      returned: success
      type: int
    description:
      description:
        - Description
      returned: success
      type: str
    display_name:
      description:
        - Network Display Name
      returned: success
      type: str
    id:
      description:
        - Morpheus ID of the network being referenced
      returned: success
      type: int
    labels:
      description:
        - No description available.
      returned: success
      type: list
      elements: str
    name:
      description:
        - >-
          The name of the Morpheus network. Must not be empty. Names are unique within a cloud, not
          across clouds, and not across the clusters of one cloud; see `cloud_id` and `cluster_id`.
      returned: success
      type: str
    visibility:
      description:
        - No description available.
      returned: success
      type: str
'''

from typing import TYPE_CHECKING, Any, List, Optional, Tuple

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_lookup import find_one
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import network_info_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models.
    from openapi import models as sdk_models
    from openapi.networks import Networks

NetworkModel = schema.NetworkModel


def nullable_str(value: Any) -> Optional[str]:
    """Map the SDK's Unset marker and the empty string to None: both mean "no value"."""
    value = unset_to_none(value)

    return None if value in (None, "") else value


def network_from_api(api_network: sdk_models.GetNetworkNetwork, cluster_id: Optional[int]) -> NetworkModel:
    """Map the SDK's network response model to the generated NetworkModel.

    ``cluster_id`` is the task's filter, carried through as given: the
    network record does not name its cluster.
    """
    zone = unset_to_none(api_network.zone)

    return NetworkModel(
        id=api_network.id,
        name=api_network.name,
        display_name=nullable_str(api_network.display_name),
        description=nullable_str(api_network.description),
        cidr=nullable_str(api_network.cidr),
        cloud_id=unset_to_none(zone.id) if zone is not None else None,
        cluster_id=cluster_id,
        labels=sorted(unset_to_none(api_network.labels) or []),
        visibility=nullable_str(api_network.visibility),
        active=unset_to_none(api_network.active),
    )


def cloud_of(entry: sdk_models.ListNetworksNetwork) -> Optional[int]:
    """The id of the cloud a list entry belongs to, or None."""
    zone = unset_to_none(entry.zone)

    return unset_to_none(zone.id) if zone is not None else None


def total_of(response: sdk_models.ListNetworksResponse) -> Optional[int]:
    meta = unset_to_none(response.meta)

    return unset_to_none(meta.total) if meta is not None else None


def scope_text(cloud_id: Optional[int], cluster_id: Optional[int]) -> str:
    """The filters of a name lookup, worded as the provider words them."""
    if cluster_id is not None and cloud_id is not None:
        return "in cluster %d (cloud %d)" % (cluster_id, cloud_id)

    if cluster_id is not None:
        return "in cluster %d" % cluster_id

    if cloud_id is not None:
        return "in cloud %d" % cloud_id

    return ""


def check_in_cluster(module: MorpheusModule, networks: Networks, network: sdk_models.GetNetworkNetwork, cluster_id: int) -> None:
    """Fail unless the network is one of the cluster's networks.

    The network record does not name its cluster, so the cluster's networks
    are listed, narrowed to the network's own name to stay within the one
    page the API returns (as the provider does).
    """
    name = nullable_str(network.name)

    with module.api_call("listing cluster %d's networks" % cluster_id):
        response = networks.list_networks(name=name, cluster_id=cluster_id)

    entries = unset_to_none(response.networks) or []
    total = total_of(response)

    if any(entry.id == network.id for entry in entries):
        return

    if total is not None and total > len(entries):
        module.fail_json(
            msg="checking network %s against cluster %d: %d networks match, more than one page; cannot tell" % (network.id, cluster_id, total)
        )

    module.fail_json(msg="network %s is not one of cluster %d's networks" % (network.id, cluster_id))


def lookup(module: MorpheusModule) -> sdk_models.GetNetworkNetwork:
    networks: Networks = module.sdk.networks
    cloud_id: Optional[int] = module.params.get("cloud_id")
    cluster_id: Optional[int] = module.params.get("cluster_id")

    def get(network_id: int) -> Optional[sdk_models.GetNetworkNetwork]:
        return networks.get_network(id=network_id).network

    def search(name: str, page: int) -> Tuple[List[sdk_models.ListNetworksNetwork], Optional[int]]:
        # The page size is ignored: the spec declares no paging for
        # GET /api/networks (morpheus-openapi PR #414 adds it), and the
        # appliance returns a page of 25. find_one fails when meta.total
        # exceeds the entries returned, rather than guess.
        response = networks.list_networks(name=name, zone_id=cloud_id, cluster_id=cluster_id)

        return unset_to_none(response.networks) or [], total_of(response)

    found = find_one(
        module,
        "network",
        "networks",
        module.params.get("id"),
        module.params.get("name"),
        get=get,
        search=search,
        id_of=lambda entry: entry.id,
        # The API's name filter also matches displayName; only the name counts.
        name_of=lambda entry: entry.name,
        scope=scope_text(cloud_id, cluster_id),
        # Twin networks (one VNet seen by two clouds): say which cloud each
        # candidate is in, as the data source does, so cloud_id can pick one.
        label_of=lambda entry: "%s (cloud %s)" % (entry.id, cloud_of(entry)),
    )

    if module.params.get("id") is not None:
        zone = unset_to_none(found.zone)
        found_cloud = unset_to_none(zone.id) if zone is not None else None

        if cloud_id is not None and found_cloud != cloud_id:
            module.fail_json(
                msg="network %s belongs to %s, not cloud %d"
                % (found.id, "no cloud" if found_cloud is None else "cloud %d" % found_cloud, cloud_id)
            )

        if cluster_id is not None:
            check_in_cluster(module, networks, found, cluster_id)

    return found


def main() -> None:
    module = MorpheusModule(
        schema,
        required_one_of=[["id", "name"]],
        supports_check_mode=True,
    )

    network = network_from_api(lookup(module), module.params.get("cluster_id"))

    module.exit_json(changed=False, network=network.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
