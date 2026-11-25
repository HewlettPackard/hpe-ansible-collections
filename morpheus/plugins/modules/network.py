#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: network
short_description: Manage Morpheus networks
version_added: 0.1.0
description:
  - Create, update or delete a network in HPE Morpheus.
  - An existing network is located by O(id) when given, otherwise by O(name)
    (within O(cloud_id) when that is set). More than one network with the name
    is an error that lists their ids; select one with O(id) or O(cloud_id).
    Renaming a network needs O(id).
  - Creating a network requires O(name), O(cloud_id), O(group_id) and the network
    type, as O(type_code) or O(type_id). A typed configuration block implies the
    type when it serves a single one (O(config_ovs_port_group) implies
    C(ovsPortGroup)).
  - The type-specific configuration is given either as one typed block
    (O(config_ovs_port_group), O(config_hvm_data), O(config_hvm_overlay),
    O(config_hvm_private), O(config_hvm_sriov), O(config_nsxt),
    O(config_nsx_cloud), O(config_azure), O(config_gcp), O(config_openstack)) or,
    for a type with no block, as the free-form O(config) map. The block must
    match the network's type. Every block attribute must be supported by the
    appliance's definition of that type. Otherwise the task fails, because
    Morpheus would silently ignore the value. Unsupported keys in free-form
    O(config) produce a warning instead.
  - The configuration is write-only; the network's configuration map as Morpheus
    holds it is returned as RV(network.config_from_api). A block is compared
    sub-option by sub-option and the O(config) map key by key against it, so only
    what the task sets is managed; Morpheus merges the map on update, so keys not
    given are kept.
  - Morpheus never returns a secret, so a O(config) key whose name contains
    C(password) or C(pwd) reads back masked and cannot be compared with the
    value given. Such a key is sent, and reported as a change, on every run
    that sets it; an empty string (or C(null)) clears it, and a masked value
    given back is skipped, as Morpheus ignores one. Set C(no_log) on a task
    whose O(config) carries a secret, since Ansible echoes the arguments.
  - Omitted arguments leave the corresponding attributes unchanged. Set an
    attribute to V(null) to clear it - a string (also inside a typed block; an
    empty string clears it too), an id reference (O(pool_id), O(pool_ipv6_id),
    O(zone_pool_id), O(network_domain_id), O(network_proxy_id)), O(vlan_id), or
    a list (O(labels), O(tenant_ids); an empty list clears it too). An id
    reference of V(0) is refused rather than stored; O(vlan_id) V(0) is a VLAN
    id (untagged). Booleans and O(visibility) cannot be cleared.
  - O(tenant_ids) is the complete set of tenants allowed access. Morpheus always
    keeps the owning tenant, so an empty list revokes every other tenant and
    reads back as the owner alone. Repeating that task reports no change.
  - Whether Morpheus applies a change depends on the network type. Its flags
    (C(nameEditable), C(cidrEditable), C(gatewayEditable), C(vlanIdEditable),
    C(dhcpServerEditable), C(dnsEditable)) and the editability of its option
    types decide; a change Morpheus would accept and silently ignore (for
    example O(name) on an C(ovsPortGroup) network, or O(switch_id)) fails the
    module instead. The module never deletes and recreates a network.
  - O(cloud_id), O(type_code) and O(type_id) cannot be changed; the module fails.
    O(group_id), O(network_server_id), O(parent_network_id), O(scope_id),
    O(vxlan_id) and O(availability_zone) are applied on create only. Morpheus
    never returns the network server, the parent, the scope or the VXLAN id, so
    they are reported from the task. A different O(group_id) on an existing
    network is a warning.
  - On an C(ovsPortGroup), C(ovsBridge), C(ovsOverlay) or HVM port group network
    O(zone_pool_id) is the cluster the network lives on; clearing it is refused,
    since the network could then be neither updated nor deleted.
  - O(visibility=public) needs the master tenant and, on create, the caller's
    tenant in O(tenant_ids); Morpheus silently stores C(private) otherwise. The
    module fails before changing anything, naming the tenant id to add.
  - Morpheus answers a create while the network is still C(provisioning) (a cloud
    or a network plugin configuring it). The module waits up to five minutes for
    it to settle and fails, reporting the network id, when provisioning fails.
  - Morpheus may refuse a delete (HTTP 200 with C(success=false)) while the
    network's provider is busy; the module retries it three times, ten seconds
    apart, then fails with Morpheus's reason.
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.network_gen
attributes:
  check_mode:
    description: Predicts changes without modifying the appliance.
    support: full
  diff_mode:
    description: Shows changes, or predicted changes in check mode.
    support: full
notes:
  - The option documentation in the C(hpe.morpheus.network_gen) fragment and the
    RETURN block are generated from the Morpheus OpenAPI specification.
  - Values in RV(network.config_from_api) keep the JSON type Morpheus stored them
    with (a network edited in the UI holds C(on)/C(off) strings); the comparison
    treats C(true), C(on) and C("true"), and C(1500) and C("1500"), as equal.
  - A rename makes Morpheus fill an empty display name with the new name,
    whatever the request says for it; give O(display_name) in the same task to
    preserve the requested display name. If O(display_name) is empty, the module
    clears it in a second update after renaming.
'''

EXAMPLES = r'''
- name: Create a host network
  hpe.morpheus.network:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: lab-host-net
    cloud_id: 17
    group_id: 1
    type_code: host
    description: Lab host network
    cidr: 10.20.0.0/24
    gateway: 10.20.0.1
    dns_primary: 10.20.0.53
    labels: [lab]
    visibility: private
    tenant_ids: [1]

- name: Create an HVM standard network (OVS port group) on a cluster
  hpe.morpheus.network:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: vlan-2101
    cloud_id: 17
    group_id: 1
    zone_pool_id: 153047        # the HVM cluster
    network_server_id: 7834     # the cluster's hidden "HVM Network Server"
    switch_id: Compute
    vlan_id: 2101
    cidr: 10.209.101.0/24
    config_ovs_port_group:
      vlan_trunks: "100,200"
      trunk_only: false

- name: Create an Azure subnet network
  hpe.morpheus.network:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: azure-net
    cloud_id: 4617
    group_id: 1
    cidr: 10.61.0.0/16
    config_azure:
      resource_group_id: my-rg
      subnet_name: azure-net-subnet
      subnet_cidr: 10.61.1.0/24

- name: Create a network of a type with no typed block
  hpe.morpheus.network:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: kvm-bridge
    cloud_id: 21
    group_id: 1
    type_code: kvmBridge
    config:
      someTypeKey: value

- name: Rename a network and clear its display name, description and pool
  hpe.morpheus.network:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 42
    name: lab-host-net-v2
    display_name: null
    description: null
    pool_id: null

- name: Remove a network by id
  hpe.morpheus.network:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 42
    state: absent
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.network_gen.RETURN_DOC (a unit test keeps them in step). ansible-doc
# only reads string literals, so it cannot be referenced from the schema.
RETURN = r'''
network:
  description:
    - The network object.
  returned: success; null when state=absent and the object did not exist
  type: dict
  contains:
    active:
      description:
        - Activate (true) or disable (false) the network
      returned: success
      type: bool
    allow_static_override:
      description:
        - Allow IP Override
      returned: success
      type: bool
    appliance_url_proxy_bypass:
      description:
        - Bypass Proxy for Appliance URL
      returned: success
      type: bool
    assign_public_ip:
      description:
        - Assign Public IP
      returned: success
      type: bool
    availability_zone:
      description:
        - >-
          Availability zone of an Amazon subnet, e.g. `us-west-1a` (Morpheus `availabilityZone`).
          Set on create only; a change replaces the network.
      returned: success
      type: str
    cidr:
      description:
        - >-
          Network CIDR. Applied in place on network types whose `cidrEditable` flag is on; replaces
          the network otherwise.
      returned: success
      type: str
    cidr_ipv6:
      description:
        - >-
          Network IPv6 CIDR. Applied in place on network types whose `cidrEditable` flag is on;
          replaces the network otherwise.
      returned: success
      type: str
    cloud_id:
      description:
        - Cloud (zone) id
      returned: success
      type: int
    config_from_api:
      description:
        - >-
          The type-specific configuration as Morpheus returns it, read-only. Includes keys the
          server adds itself and masks secrets; a change here is visible but never enforced.
      returned: success
      type: raw
    description:
      description:
        - Description
      returned: success
      type: str
    dhcp_server:
      description:
        - DHCP Server enabled network
      returned: success
      type: bool
    dhcp_server_ipv6:
      description:
        - IPv6 DHCP Server enabled network
      returned: success
      type: bool
    display_name:
      description:
        - Display Name
      returned: success
      type: str
    dns_primary:
      description:
        - Primary DNS Server
      returned: success
      type: str
    dns_primary_ipv6:
      description:
        - Primary IPv6 DNS Server
      returned: success
      type: str
    dns_secondary:
      description:
        - Secondary DNS Server
      returned: success
      type: str
    dns_secondary_ipv6:
      description:
        - Secondary IPv6 DNS Server
      returned: success
      type: str
    gateway:
      description:
        - Network Gateway
      returned: success
      type: str
    gateway_ipv6:
      description:
        - IPv6 Network Gateway
      returned: success
      type: str
    group_id:
      description:
        - Group (site) id
      returned: success
      type: int
    id:
      description:
        - Network id
      returned: success
      type: int
    ipv4enabled:
      description:
        - No description available.
      returned: success
      type: bool
    ipv6enabled:
      description:
        - No description available.
      returned: success
      type: bool
    labels:
      description:
        - Array of label strings, can be used for filtering.
      returned: success
      type: list
      elements: str
    name:
      description:
        - >-
          Network name. Whether a change is applied in place or replaces the network depends on the
          network type: Morpheus ignores a new name on types whose `nameEditable` flag is off, so
          the provider plans a replacement for those.
      returned: success
      type: str
    netmask_ipv6:
      description:
        - No description available.
      returned: success
      type: str
    network_domain_id:
      description:
        - Network domain id
      returned: success
      type: int
    network_proxy_id:
      description:
        - Network proxy id
      returned: success
      type: int
    network_server_id:
      description:
        - >-
          Network server (integration) id. Required by network types that a network plugin manages
          (`hasNetworkServer`), such as the HVM port group types, whose network server is the
          cluster's hidden "HVM Network Server" — list it with `GET
          /api/networks/servers?showHidden=true`.
      returned: success
      type: int
    no_proxy:
      description:
        - >-
          Comma-separated list of ip addresses or name servers to exclude proxy traversal for.
          Typically locally routable servers are excluded.
      returned: success
      type: str
    parent_network_id:
      description:
        - >-
          Parent network of a custom child network (type `childNetwork`; Morpheus
          `parentNetwork.id`). Never returned by the API, so the configured value is kept in state.
      returned: success
      type: int
    pool_id:
      description:
        - Network Pool ID
      returned: success
      type: int
    pool_ipv6_id:
      description:
        - IPv6 Network Pool ID
      returned: success
      type: int
    resource_permissions:
      description:
        - No description available.
      returned: success
      type: dict
      contains:
        all:
          description:
            - Pass true to allow access all groups
          returned: success
          type: bool
        group_ids:
          description:
            - Array of group (site) IDs that are allowed access
          returned: success
          type: list
          elements: int
    scope_id:
      description:
        - >-
          NSX-T transport zone id for a segment on NSX-T 2.x (Morpheus `scopeId`). Morpheus accepts
          it on create and never returns it, so the configured value is kept in state; a change
          replaces the network.
      returned: success
      type: str
    search_domains:
      description:
        - Search Domains
      returned: success
      type: str
    switch_id:
      description:
        - Network switch identifier
      returned: success
      type: str
    tenant_ids:
      description:
        - >-
          Tenant account ids allowed access to the network; updated in place. A network is only
          `public` when this includes the master tenant — Morpheus makes it `private` otherwise.
      returned: success
      type: list
      elements: int
    type_code:
      description:
        - >-
          Network type code, e.g. `ovsPortGroup`, `nsxtLogicalSwitch`, `azureNetwork`; the codes are
          stable across appliances where ids are not. Set either `type_code` or `type_id`; the other
          is computed. Changing the type replaces the network.
      returned: success
      type: str
    type_id:
      description:
        - >-
          Network type id. Set either `type_id` or `type_code`; the other is computed. Changing the
          type replaces the network.
      returned: success
      type: int
    visibility:
      description:
        - Visibility, private or public.
      returned: success
      type: str
    vlan_id:
      description:
        - No description available.
      returned: success
      type: int
    vxlan_id:
      description:
        - >-
          VXLAN id of an OVS overlay network (type `ovsOverlay`; Morpheus `vxlanId`). Accepted on
          create and never returned, so the configured value is kept in state; a change replaces the
          network.
      returned: success
      type: int
    zone_pool_id:
      description:
        - Zone pool id
      returned: success
      type: int
'''

import time
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from typing import TYPE_CHECKING, Any, Dict, List, NoReturn, Optional, Set, Tuple, cast

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import network_gen as schema

if TYPE_CHECKING:
    # Type checking only: lets pyright verify every SDK attribute used below.
    from openapi import models as sdk_models
    from openapi.networks import Networks

NetworkModel = schema.NetworkModel

# -- lifecycle cadence ------------------------------------------------------------
#
# Module constants so the unit tests can set the pauses to 0 (the provider's
# lifecycle.go keeps the same values in package variables for the same reason).

# How often a network's status is read while waiting.
POLL_INTERVAL = 3
# How long a new network may stay "provisioning" before the module warns and continues.
POLL_TIMEOUT = 5 * 60
# Delete requests sent before a refusal (HTTP 200, success=false) is reported.
DELETE_ATTEMPTS = 3
# Pause before a refused delete is sent again.
DELETE_RETRY_AFTER = 10
# How long a deleted network may still be returned before the module warns.
DELETE_TIMEOUT = 2 * 60

# The status a network's provider reports while it works, and the ones for a failure.
STATUS_PROVISIONING = "provisioning"
STATUS_FAILED = ("error", "failed")

# Morpheus echoes a secret configuration value as asterisks, and ignores a
# request value that starts with them.
MASK_PREFIX = "*****"


# -- typed configuration blocks ---------------------------------------------------


@dataclass(frozen=True)
class Field:
    """One attribute of a typed block (or a config-context top-level attribute) and its config-map key.

    ``kind`` is the argument's type -- ``str``, ``int`` or ``bool`` -- and the
    value is sent as such; the comparison with the stored value is
    type-tolerant (config_text()).
    """

    name: str
    key: str
    kind: str = "str"


@dataclass(frozen=True)
class Variant:
    """A typed configuration block: the network types it serves, its fields, and the config keys it deliberately omits."""

    name: str
    type_codes: Tuple[str, ...]
    fields: Tuple[Field, ...]
    omit: Tuple[str, ...] = ()

    def field(self, name: str) -> Field:
        return next(f for f in self.fields if f.name == name)

    def serves(self, code: Optional[str]) -> bool:
        return code in self.type_codes


# An exact copy of the provider's networkconfig.Blocks
# (terraform-provider-hpe/morpheus/utils/networkconfig/catalogue.go), in its
# order; the provider's unit tests hold those against the harvested network
# type catalogue, so the keys are the appliance's option type field names.
VARIANTS: Dict[str, Variant] = {
    "config_ovs_port_group": Variant(
        "config_ovs_port_group",
        ("ovsPortGroup",),
        (
            Field("vlan_trunks", "hvmVlanTrunks"),
            Field("trunk_only", "hvmTrunkOnly", "bool"),
        ),
    ),
    "config_nsxt": Variant(
        "config_nsxt",
        ("nsxtLogicalSwitch",),
        (
            Field("connected_gateway", "connectedGateway"),
            Field("vlan_ids", "vlanIDs"),
            Field("subnet_ip_management_type", "subnetIpManagementType"),
            Field("subnet_ip_server_path", "subnetIpServerId"),
            Field("subnet_dhcp_server_address", "subnetDhcpServerAddress"),
            Field("dhcp_range", "dhcpRange"),
            Field("subnet_dhcp_lease_time", "subnetDhcpLeaseTime", "int"),
            Field("subnet_dhcp_server_address_ipv6", "subnetDhcpServerAddressIPv6"),
            Field("dhcp_range_ipv6", "dhcpRangeIPv6"),
            Field("dhcp_excluded_ranges_ipv6", "dhcpExcludedRangesIPv6"),
            Field("subnet_dhcp_lease_time_ipv6", "subnetDhcpLeaseTimeIPv6", "int"),
            Field("dhcp_domain_names_ipv6", "dhcpDomainNamesIPv6"),
            Field("dhcp_preferred_time_ipv6", "dhcpPreferredTimeIPv6", "int"),
            Field("dhcp_sntp_servers_ipv6", "dhcpSntpServersIPv6"),
        ),
        ("systemVersion", "project"),
    ),
    "config_nsx_cloud": Variant(
        "config_nsx_cloud",
        ("nsxCloudLogicalSwitch",),
        (
            Field("connected_gateway", "connectedGateway"),
            Field("vlan_ids", "vlanIDs"),
            Field("subnet_ip_management_type", "subnetIpManagementType"),
            Field("subnet_ip_server_path", "subnetIpServerId"),
            Field("subnet_dhcp_server_address", "subnetDhcpServerAddress"),
            Field("dhcp_range", "dhcpRange"),
            Field("subnet_dhcp_lease_time", "subnetDhcpLeaseTime", "int"),
        ),
        ("systemVersion", "project"),
    ),
    "config_hvm_data": Variant(
        "config_hvm_data",
        ("hvmPortGroupDataNetwork",),
        (
            Field("cluster_network_layout", "hvmClusterNetworkLayout"),
            Field("host_network_interface", "hvmHostNetworkInterface"),
            Field("virtual_switch_segment_id", "virtualSwitchSegmentId", "int"),
            Field("mtu", "hvmMtu", "int"),
        ),
    ),
    "config_hvm_overlay": Variant(
        "config_hvm_overlay",
        ("hvmPortGroupOverlayNetwork",),
        (
            Field("overlay_network_interface", "hvmOverlayNetworkInterface"),
            Field("overlay_port", "hvmOverlayPort", "int"),
            Field("overlay_id", "hvmOverlayId", "int"),
        ),
    ),
    "config_hvm_private": Variant(
        "config_hvm_private",
        ("hvmPortGroupPrivateNetwork",),
        (
            Field("cluster_network_layout", "hvmClusterNetworkLayout"),
            Field("host_network_interface", "hvmHostNetworkInterface"),
            Field("virtual_switch_id", "virtualSwitchId", "int"),
        ),
    ),
    "config_hvm_sriov": Variant(
        "config_hvm_sriov",
        ("hvmPortGroupSriovNetwork",),
        (Field("physical_function", "hvmPhysicalFunction"),),
    ),
    "config_azure": Variant(
        "config_azure",
        ("azureNetwork",),
        (
            Field("resource_group_id", "resourceGroupId"),
            Field("subnet_name", "subnetName"),
            Field("subnet_cidr", "subnetCidr"),
        ),
    ),
    "config_gcp": Variant(
        "config_gcp",
        ("googleNetwork",),
        (
            Field("auto_create", "autoCreate", "bool"),
            Field("mtu", "mtu", "int"),
        ),
    ),
    "config_openstack": Variant(
        "config_openstack",
        ("openstackPrivate", "huaweiPrivate", "opentelekomPrivate"),
        (
            Field("dhcp_range", "dhcpRange"),
            Field("host_routes", "hostRoutes"),
        ),
    ),
}

# The typed block for each network type a block serves.
VARIANT_BY_TYPE: Dict[str, Variant] = {code: variant for variant in VARIANTS.values() for code in variant.type_codes}

# -- top-level attributes ---------------------------------------------------------

# Attributes compared against the existing network to decide whether a PUT is
# needed, in the order they are reported in --diff output.
UPDATABLE_FIELDS = [
    "name",
    "display_name",
    "description",
    "labels",
    "cidr",
    "cidr_ipv6",
    "gateway",
    "gateway_ipv6",
    "netmask_ipv6",
    "dns_primary",
    "dns_secondary",
    "dns_primary_ipv6",
    "dns_secondary_ipv6",
    "dhcp_server",
    "dhcp_server_ipv6",
    "ipv4enabled",
    "ipv6enabled",
    "vlan_id",
    "switch_id",
    "pool_id",
    "pool_ipv6_id",
    "zone_pool_id",
    "network_domain_id",
    "network_proxy_id",
    "active",
    "allow_static_override",
    "assign_public_ip",
    "appliance_url_proxy_bypass",
    "no_proxy",
    "search_domains",
    "visibility",
    "tenant_ids",
]

# The request key of each updatable attribute.
NETWORK_KEYS = {
    "name": "name",
    "display_name": "displayName",
    "description": "description",
    "labels": "labels",
    "cidr": "cidr",
    "cidr_ipv6": "cidrIPv6",
    "gateway": "gateway",
    "gateway_ipv6": "gatewayIPv6",
    "netmask_ipv6": "netmaskIPv6",
    "dns_primary": "dnsPrimary",
    "dns_secondary": "dnsSecondary",
    "dns_primary_ipv6": "dnsPrimaryIPv6",
    "dns_secondary_ipv6": "dnsSecondaryIPv6",
    "dhcp_server": "dhcpServer",
    "dhcp_server_ipv6": "dhcpServerIPv6",
    "ipv4enabled": "ipv4Enabled",
    "ipv6enabled": "ipv6Enabled",
    "vlan_id": "vlanId",
    "switch_id": "switchId",
    "pool_id": "pool",
    "pool_ipv6_id": "poolIPv6",
    "zone_pool_id": "zonePool",
    "network_domain_id": "networkDomain",
    "network_proxy_id": "networkProxy",
    "active": "active",
    "allow_static_override": "allowStaticOverride",
    "assign_public_ip": "assignPublicIp",
    "appliance_url_proxy_bypass": "applianceUrlProxyBypass",
    "no_proxy": "noProxy",
    "search_domains": "searchDomains",
    "visibility": "visibility",
    "tenant_ids": "tenants",
}

# Associations, sent as {"id": n}; {"id": null} removes one.
ASSOCIATIONS = ["zone_pool_id", "network_domain_id", "network_proxy_id"]

# Request keys that are nullable in the update request: a clear goes out as
# null. The other clearable strings go out empty (Morpheus stores both as
# null), associations as {"id": null}, lists empty.
NULLABLE_WIRE_KEYS = ["description", "gatewayIPv6", "netmaskIPv6", "dnsPrimaryIPv6", "dnsSecondaryIPv6", "noProxy", "pool", "poolIPv6", "vlanId"]

# Attributes applied on create only, with the reason; CREATE_KEYS has their
# create-time request keys.
CREATE_ONLY = {
    "network_server_id": "accepted on create and never returned; re-sent on update when given (as the provider does), never a change",
    "parent_network_id": "accepted on create and never returned; re-sent on update when given (as the provider does), never a change",
    "scope_id": "accepted on create and never returned; not sent on update",
    "vxlan_id": "accepted on create and never returned; not sent on update",
    "availability_zone": "Morpheus binds availabilityZone on create only; a different value on an existing network fails",
    "group_id": "the network's group (site); the update request has none, so a mismatch is a warning",
}

CREATE_KEYS = {
    "network_server_id": "networkServer",
    "parent_network_id": "parentNetwork",
    "scope_id": "scopeId",
    "vxlan_id": "vxlanId",
    "availability_zone": "availabilityZone",
    "group_id": "site",
}

# Create-only references sent as {"id": n}.
CREATE_ASSOCIATIONS = ["network_server_id", "parent_network_id", "group_id"]

# Arguments that are not attributes the module updates, with the reason.
NOT_UPDATABLE = {
    "id": "selects the network; never sent",
    "state": "the present/absent switch; not a network attribute",
    "cloud_id": "the cloud (zone) the network lives in; immutable, a change is refused",
    "type_id": "selects the network type on create; immutable, a change is refused",
    "type_code": "selects the network type on create; immutable, a change is refused",
    "config": "free-form configuration; compared and merged key by key (config_changes), not as one attribute",
}

# Attributes that are returned and never arguments.
RETURN_ONLY = ["config_from_api", "resource_permissions"]

# -- clearing (the provider's clearable.go) -----------------------------------------
#
# A null in the task clears a clearable attribute; what goes on the wire is
# the attribute's cleared form (wire_value()).

# A null clears these; so does an empty string (Morpheus stores both as
# null, so a literal "" could never read back).
CLEARABLE_STRINGS = [
    "description",
    "display_name",
    "cidr",
    "cidr_ipv6",
    "gateway",
    "gateway_ipv6",
    "netmask_ipv6",
    "dns_primary",
    "dns_secondary",
    "dns_primary_ipv6",
    "dns_secondary_ipv6",
    "no_proxy",
    "search_domains",
    "switch_id",
]

# A null clears these: pool_id, pool_ipv6_id and vlan_id go out as null, the
# associations as {"id": null}.
CLEARABLE_INTS = ["pool_id", "pool_ipv6_id", "vlan_id", "zone_pool_id", "network_domain_id", "network_proxy_id"]

# The references among them refuse 0 before any call: no pool, cluster,
# domain or proxy has id 0, and Morpheus would store the 0 rather than clear
# the reference. vlan_id is not among them: 0 is a VLAN id (untagged).
ZERO_REFUSED = ["pool_id", "pool_ipv6_id", "zone_pool_id", "network_domain_id", "network_proxy_id"]

# A null, or an empty list, clears these (tenant_ids down to the owning tenant, whom Morpheus keeps).
CLEARABLE_LISTS = ["labels", "tenant_ids"]

CLEARABLE = CLEARABLE_STRINGS + CLEARABLE_INTS + CLEARABLE_LISTS

NOT_CLEARABLE = {
    "name": "the network's name; required",
    "visibility": "enum with a default, no empty value",
    "active": "boolean",
    "allow_static_override": "boolean",
    "appliance_url_proxy_bypass": "boolean",
    "assign_public_ip": "boolean",
    "dhcp_server": "boolean",
    "dhcp_server_ipv6": "boolean",
    "ipv4enabled": "boolean",
    "ipv6enabled": "boolean",
}

# Network types whose zone_pool_id is the HVM cluster the network lives on:
# the HVM network plugin resolves the cluster from it for every operation and
# fails without it ("Unable to identify cluster."), so a clear would leave the
# network undeletable (the provider's poolIsCluster).
POOL_IS_CLUSTER = frozenset(
    [
        "ovsPortGroup",
        "ovsBridge",
        "ovsOverlay",
        "hvmPortGroupDataNetwork",
        "hvmPortGroupOverlayNetwork",
        "hvmPortGroupPrivateNetwork",
        "hvmPortGroupSriovNetwork",
    ]
)

# -- how Morpheus binds an update (the provider's networkconfig/bind.go) -----------
#
# When a network is updated its service binds a fixed list of properties
# directly: some on every type, some only when the type's flag is on, one only
# on create. An option type whose field is on that list is applied (or not)
# according to the list; only the option types not on it are filtered by
# their own editable flag.

# Bound on every update, for every type.
ALWAYS_BOUND = frozenset(
    [
        "description",
        "displayName",
        "labelString",
        "labelArray",
        "zonePool",
        "zonePool.id",
        "networkDomain",
        "networkDomain.id",
        "networkProxy",
        "networkProxy.id",
        "noProxy",
        "assignPublicIp",
        "allowStaticOverride",
        "scanNetwork",
        "active",
        "visibility",
        "searchDomains",
        "applianceUrlProxyBypass",
        "guestConsoleJumpHost",
        "guestConsoleJumpPort",
        "guestConsoleJumpUsername",
        "guestConsoleJumpPassword",
        "guestConsoleJumpKeypair",
    ]
)

# Bound on update only when the type's flag (a TypeSpec.flags key) is on;
# otherwise a new value is dropped without error.
FLAG_BOUND = {
    "name": "name_editable",
    "cidr": "cidr_editable",
    "cidrIPv6": "cidr_editable",
    "ipv4Enabled": "cidr_editable",
    "ipv6Enabled": "cidr_editable",
    "gateway": "gateway_editable",
    "gatewayIPv6": "gateway_editable",
    "vlanId": "vlan_id_editable",
    "dhcpServer": "dhcp_server_editable",
    "dhcpServerIPv6": "dhcp_server_editable",
    "dnsPrimary": "dns_editable",
    "dnsSecondary": "dns_editable",
    "dnsPrimaryIPv6": "dns_editable",
    "dnsSecondaryIPv6": "dns_editable",
}

# Bound on create and never on update.
CREATE_ONLY_FIELDS = frozenset(["availabilityZone"])

# The argument that carries each network-context field.
ATTRIBUTE_FOR = {
    "name": "name",
    "cidr": "cidr",
    "cidrIPv6": "cidr_ipv6",
    "ipv4Enabled": "ipv4enabled",
    "ipv6Enabled": "ipv6enabled",
    "gateway": "gateway",
    "gatewayIPv6": "gateway_ipv6",
    "vlanId": "vlan_id",
    "dhcpServer": "dhcp_server",
    "dhcpServerIPv6": "dhcp_server_ipv6",
    "dnsPrimary": "dns_primary",
    "dnsSecondary": "dns_secondary",
    "dnsPrimaryIPv6": "dns_primary_ipv6",
    "dnsSecondaryIPv6": "dns_secondary_ipv6",
    "active": "active",
    "allowStaticOverride": "allow_static_override",
    "assignPublicIp": "assign_public_ip",
    "networkDomain.id": "network_domain_id",
    "zonePool.id": "zone_pool_id",
    "switchId": "switch_id",
    "scopeId": "scope_id",
    "vxlanId": "vxlan_id",
    "parentNetwork.id": "parent_network_id",
    "availabilityZone": "availability_zone",
}

# A network type's flags, and the response keys they are read from.
TYPE_FLAGS = {
    "name_editable": "nameEditable",
    "cidr_editable": "cidrEditable",
    "gateway_editable": "gatewayEditable",
    "vlan_id_editable": "vlanIdEditable",
    "dhcp_server_editable": "dhcpServerEditable",
    "dns_editable": "dnsEditable",
    "static_override_editable": "staticOverrideEditable",
    "network_domain_editable": "networkDomainEditable",
    "can_assign_pool": "canAssignPool",
}

CONTEXT_CONFIG = "config"
CONTEXT_NETWORK = "network"


@dataclass(frozen=True)
class FieldSpec:
    """One option type of a network type, as the appliance declares it."""

    name: str
    context: str
    editable: bool = True
    creatable: bool = True
    required: bool = False


def _no_flags() -> Dict[str, bool]:
    return {}


def _no_fields() -> List[FieldSpec]:
    return []


@dataclass
class TypeSpec:
    """A network type as the appliance declares it (the provider's networkconfig.TypeSpec)."""

    id: Optional[int]
    code: str
    name: str = ""
    flags: Dict[str, bool] = dataclass_field(default_factory=_no_flags)
    has_network_server: bool = False
    fields: List[FieldSpec] = dataclass_field(default_factory=_no_fields)

    @classmethod
    def from_api(cls, data: Dict[str, Any]) -> "TypeSpec":
        """Normalise a network type as the list or show endpoint returns it (camelCase keys), as the provider's FromAPI does.

        An option type's ``creatable`` and ``editable`` count as true when
        absent; its context is ``config`` only when ``fieldContext`` says so.
        """
        fields: List[FieldSpec] = []

        for option in cast(List[Dict[str, Any]], data.get("optionTypes") or []):
            name = option.get("fieldName")

            if not name:
                continue

            context = CONTEXT_CONFIG if str(option.get("fieldContext") or "").strip() == CONTEXT_CONFIG else CONTEXT_NETWORK
            fields.append(
                FieldSpec(
                    name=name,
                    context=context,
                    editable=option.get("editable") is not False,
                    creatable=option.get("creatable") is not False,
                    required=bool(option.get("required")),
                )
            )

        return cls(
            id=data.get("id"),
            code=str(data.get("code") or ""),
            name=str(data.get("name") or "").strip(),
            flags={flag: bool(data.get(key)) for flag, key in TYPE_FLAGS.items()},
            has_network_server=bool(data.get("hasNetworkServer")),
            fields=fields,
        )

    def field(self, name: str) -> Optional[FieldSpec]:
        return next((f for f in self.fields if f.name == name), None)

    def declares_config(self, key: str) -> bool:
        spec = self.field(key)
        return spec is not None and spec.context == CONTEXT_CONFIG

    def label(self) -> str:
        return "%s (%s)" % (self.code, self.name) if self.name else self.code


def immutable_attributes(spec: TypeSpec) -> Set[str]:
    """The top-level arguments Morpheus would accept and not apply on update for a network of this type.

    The flag-bound fields whose flag is off, the create-only fields, and the
    type's network-context option types that are neither on the bind list
    nor editable (the provider's ImmutableAttributes).
    """
    out: Set[str] = set()

    for field_name, flag in FLAG_BOUND.items():
        if not spec.flags.get(flag) and field_name in ATTRIBUTE_FOR:
            out.add(ATTRIBUTE_FOR[field_name])

    for f in spec.fields:
        if f.context != CONTEXT_NETWORK or f.name in ALWAYS_BOUND or f.name in FLAG_BOUND:
            continue

        if (f.name in CREATE_ONLY_FIELDS or not f.editable) and f.name in ATTRIBUTE_FOR:
            out.add(ATTRIBUTE_FOR[f.name])

    return out


# -- value helpers ------------------------------------------------------------------


def blank_to_none(value: Any) -> Any:
    """The SDK's Unset marker, null and the empty string all read as unset."""
    value = unset_to_none(value)
    return None if value == "" else value


def ref_id(obj: Any) -> Optional[int]:
    """The id of a {"id": n, ...} reference in a response model, or None."""
    obj = unset_to_none(obj)

    if obj is None:
        return None

    return unset_to_none(getattr(obj, "id", None))


def config_text(value: Any) -> Optional[str]:
    """A configuration value as comparable text; the one normaliser both sides of every config comparison go through.

    Morpheus returns the configuration map verbatim from what was stored: a
    network edited in the UI holds form strings ("on", "86400"), one created
    through the API the JSON types it was sent. Booleans and
    on/off/true/false become "true"/"false", integral numbers their decimal
    text, the empty string and null None.
    """
    value = unset_to_none(value)

    if value is None:
        return None

    if isinstance(value, bool):
        return "true" if value else "false"

    if isinstance(value, (int, float)):
        number = float(value)
        return str(int(number)) if number.is_integer() else repr(number)

    text = str(value).strip()

    if text == "":
        return None

    lowered = text.lower()

    if lowered in ("on", "true"):
        return "true"

    if lowered in ("off", "false"):
        return "false"

    return text


def is_masked(value: Any) -> bool:
    return isinstance(value, str) and value.startswith(MASK_PREFIX)


def is_secret_key(key: str) -> bool:
    """Whether Morpheus masks a configuration key on read-back (its rule: the key contains password or pwd)."""
    lowered = key.lower()
    return "password" in lowered or "pwd" in lowered


def masked_config(cfg: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """A predicted configuration map with its secrets masked, as the appliance would return them.

    A value that is already a mask (the appliance's read-back of an untouched
    secret) is kept as it is, so the diff shows only the secrets the task sets.
    """
    if cfg is None:
        return None

    return {key: (MASK_PREFIX if is_secret_key(key) and isinstance(value, str) and value and not is_masked(value) else value) for key, value in cfg.items()}


def config_map(api_network: "sdk_models.GetNetworkNetwork") -> Optional[Dict[str, Any]]:
    """The network's configuration map as the appliance returned it, every key kept (GetNetworkConfig allows extra keys)."""
    cfg = unset_to_none(api_network.config)

    if cfg is None:
        return None

    if isinstance(cfg, dict):
        return dict(cast(Dict[str, Any], cfg))

    return cfg.model_dump(by_alias=True)


def network_from_api(api_network: "sdk_models.GetNetworkNetwork", desired: NetworkModel) -> NetworkModel:
    """Map the SDK's network response model to the generated NetworkModel.

    Labels keep the task's casing where Morpheus re-cased them; the
    attributes Morpheus never returns (network server, parent, scope, VXLAN
    id) are the task's values.
    """
    cfg = config_map(api_network)

    wanted = {label.lower(): label for label in (desired.labels or [])}
    api_labels = cast(List[str], unset_to_none(api_network.labels) or [])
    labels = sorted(wanted.get(label.lower(), label) for label in api_labels)

    tenants = sorted(t.id for t in (api_network.tenants or []) if t.id is not None)

    permission = unset_to_none(api_network.resource_permission)
    permissions: Optional[schema.NetworkResourcePermissionsModel] = None

    if permission is not None:
        group_ids = sorted(s.id for s in (permission.sites or []) if s.id is not None)
        permissions = schema.NetworkResourcePermissionsModel(all=bool(permission.all), group_ids=group_ids or None)

    network_type = api_network.type

    return NetworkModel(
        id=api_network.id,
        name=api_network.name,
        display_name=blank_to_none(api_network.display_name),
        description=blank_to_none(api_network.description),
        labels=labels,
        cloud_id=ref_id(api_network.zone),
        group_id=ref_id(api_network.group),
        type_id=network_type.id if network_type is not None else None,
        type_code=network_type.code if network_type is not None else None,
        cidr=blank_to_none(api_network.cidr),
        cidr_ipv6=blank_to_none(api_network.cidr_i_pv6),
        gateway=blank_to_none(api_network.gateway),
        gateway_ipv6=blank_to_none(api_network.gateway_i_pv6),
        netmask_ipv6=blank_to_none(api_network.netmask_i_pv6),
        dns_primary=blank_to_none(api_network.dns_primary),
        dns_secondary=blank_to_none(api_network.dns_secondary),
        dns_primary_ipv6=blank_to_none(api_network.dns_primary_i_pv6),
        dns_secondary_ipv6=blank_to_none(api_network.dns_secondary_i_pv6),
        dhcp_server=api_network.dhcp_server,
        dhcp_server_ipv6=api_network.dhcp_server_i_pv6,
        ipv4enabled=api_network.ipv4_enabled,
        ipv6enabled=api_network.ipv6_enabled,
        vlan_id=unset_to_none(api_network.vlan_id),
        switch_id=blank_to_none(api_network.switch_id),
        pool_id=ref_id(api_network.pool),
        pool_ipv6_id=ref_id(api_network.pool_i_pv6),
        zone_pool_id=ref_id(api_network.zone_pool),
        network_domain_id=ref_id(api_network.network_domain),
        network_proxy_id=ref_id(api_network.network_proxy),
        active=api_network.active,
        allow_static_override=api_network.allow_static_override,
        assign_public_ip=api_network.assign_public_ip,
        appliance_url_proxy_bypass=api_network.appliance_url_proxy_bypass,
        no_proxy=blank_to_none(api_network.no_proxy),
        search_domains=blank_to_none(api_network.search_domains),
        visibility=api_network.visibility,
        tenant_ids=tenants,
        resource_permissions=permissions,
        config_from_api=cfg,
        availability_zone=blank_to_none(api_network.availability_zone) or blank_to_none(desired.availability_zone),
        network_server_id=desired.network_server_id or None,
        parent_network_id=desired.parent_network_id or None,
        scope_id=blank_to_none(desired.scope_id),
        vxlan_id=desired.vxlan_id,
    )


def network_result(network: NetworkModel) -> Dict[str, Any]:
    """The RETURN payload: every readable attribute, never the write-only configuration inputs."""
    data = network.to_dict(omit_none=False)

    for name in schema.WRITE_ONLY_FIELDS:
        data.pop(name, None)

    return data


def normalize_desired(desired: NetworkModel) -> NetworkModel:
    """Apply the clear conventions (an empty string is a cleared string) and deduplicate the lists."""
    for name in CLEARABLE_STRINGS:
        if getattr(desired, name) == "":
            setattr(desired, name, None)

    if desired.labels is not None:
        # Morpheus compares labels case-insensitively; keep the first spelling.
        seen: Dict[str, str] = {}
        for label in desired.labels:
            seen.setdefault(label.lower(), label)
        desired.labels = sorted(seen.values())

    if desired.tenant_ids is not None:
        desired.tenant_ids = sorted(set(desired.tenant_ids))

    return desired


def wire_value(name: str, value: Any) -> Any:
    """The request value of an updatable attribute; None is the attribute's cleared form."""
    key = NETWORK_KEYS[name]

    if name == "tenant_ids":
        return [{"id": tenant} for tenant in (value or [])]

    if name == "labels":
        return list(value or [])

    if name in ASSOCIATIONS:
        return {"id": value}

    if value is None:
        return None if key in NULLABLE_WIRE_KEYS else ""

    return value


def refusal_reason(response: Dict[str, Any]) -> str:
    """Morpheus's reason for refusing a delete: its msg and any validation errors."""
    parts: List[str] = []

    if response.get("msg"):
        parts.append(str(response["msg"]))

    errors = response.get("errors")

    if isinstance(errors, dict) and errors:
        parts.append("; ".join("%s: %s" % (k, v) for k, v in sorted(cast(Dict[str, Any], errors).items())))

    return "; ".join(parts) or "no reason given"


class NetworkManager:
    def __init__(self, module: MorpheusModule) -> None:
        self.module = module
        self.params = module.params
        module.refuse_zero(ZERO_REFUSED)
        self.desired = normalize_desired(NetworkModel.from_dict(module.params))
        module.clear_lists(self.desired, CLEARABLE_LISTS)
        self.variant = self.selected_variant()
        self.block_values = self.given_block_values()
        self.raw_config = self.free_form_config()
        self._type_spec: Optional[TypeSpec] = None

    @property
    def networks(self) -> "Networks":
        return self.module.sdk.networks

    # -- inputs -----------------------------------------------------------------

    def selected_variant(self) -> Optional[Variant]:
        given = [name for name in VARIANTS if self.params.get(name) is not None]

        if len(given) > 1:
            self.module.fail_json(msg="only one configuration block may be given, not %s" % ", ".join(given))

        return VARIANTS[given[0]] if given else None

    def given_block_values(self) -> Dict[str, Any]:
        """The typed block's sub-options the task set, with their (type-converted) values.

        "Set" is read from the raw task arguments (module.given(), as the
        cloud module does): an omitted sub-option leaves the stored value
        alone. A null on a string or integer sub-option is a clear, carried
        as the empty string -- the cleared form of a configuration key, and
        what an empty string given directly means too; a null on a boolean
        leaves it alone. 0 and false are values.
        """
        if self.variant is None:
            return {}

        raw = self.module.given(self.variant.name)
        raw_block = cast(Dict[str, Any], raw) if isinstance(raw, dict) else {}
        params_block = cast(Dict[str, Any], self.params.get(self.variant.name) or {})
        values: Dict[str, Any] = {}

        for f in self.variant.fields:
            if f.name not in raw_block:
                continue

            value = params_block.get(f.name)

            if value is None:
                if f.kind == "bool":
                    continue
                value = ""

            values[f.name] = value

        return values

    def free_form_config(self) -> Optional[Dict[str, Any]]:
        value = self.params.get("config")

        if value is None:
            return None

        if not isinstance(value, dict):
            self.module.fail_json(msg="config must be a mapping of configuration keys to values")

        # A null clears a key: Morpheus keeps a cleared key as the empty string.
        return {str(k): ("" if v is None else v) for k, v in cast(Dict[str, Any], value).items()}

    def desired_type_code(self, infer: bool) -> Optional[str]:
        """The network type the task asks for, checking that the block and type_code agree.

        With ``infer`` (create) a block that serves a single type implies
        it; on an existing network check_block_matches_type() reports a
        block for another type with the block to use instead.
        """
        code = self.params.get("type_code")

        if self.variant is None:
            return code

        if code is not None and not self.variant.serves(code):
            self.module.fail_json(
                msg="%s configures networks of type %s; it cannot be combined with type_code %r" % (self.variant.name, ", ".join(self.variant.type_codes), code)
            )

        if infer and code is None and self.params.get("type_id") is None and len(self.variant.type_codes) == 1:
            return self.variant.type_codes[0]

        return code

    # -- lookup -------------------------------------------------------------------

    def find(self) -> Optional["sdk_models.GetNetworkNetwork"]:
        if self.params.get("id") is not None:
            return self.find_by_id(self.params["id"])

        return self.find_by_name(self.params["name"])

    def find_by_id(self, network_id: int) -> Optional["sdk_models.GetNetworkNetwork"]:
        try:
            response = self.networks.get_network(id=network_id)
        except Exception as err:  # noqa: BLE001 - anything but a 404 is re-raised through api_call
            if self.module.is_not_found(err):
                return None

            with self.module.api_call("reading network %s" % network_id):
                raise

        return self.network_object(response, network_id)

    def get(self, network_id: int) -> "sdk_models.GetNetworkNetwork":
        with self.module.api_call("reading network %s" % network_id):
            response = self.networks.get_network(id=network_id)

        return self.network_object(response, network_id)

    def network_object(self, response: "sdk_models.GetNetworkResponse", network_id: int) -> "sdk_models.GetNetworkNetwork":
        if response.network is None:
            self.module.fail_json(msg="reading network %s: the API returned no network object" % network_id)

        return response.network

    def find_by_name(self, name: str) -> Optional["sdk_models.GetNetworkNetwork"]:
        cloud_id = self.params.get("cloud_id")

        with self.module.api_call("looking up network %r" % name):
            response = self.networks.list_networks(name=name, zone_id=cloud_id)

        # The list endpoint treats name as a search; keep the exact matches.
        matches = [n for n in (response.networks or []) if n.name == name]

        # More name matches than the page returned: an exact match may be on a
        # page not read, so the answer would be a guess (a duplicate create, a
        # false "absent" or a missed ambiguity). The specification declares no
        # paging parameters for this listing, so the SDK cannot ask for more;
        # fail instead, as the sweep does.
        meta = unset_to_none(response.meta)
        total = unset_to_none(meta.total) if meta is not None else None

        if total is not None and total > len(response.networks or []):
            hint = "" if cloud_id is not None else " or cloud_id"
            self.module.fail_json(msg="looking up network %r: %d networks match the name, more than one page; use id%s to select one" % (name, total, hint))

        if not matches:
            return None

        if len(matches) > 1:
            self.module.fail_json(
                msg="looking up network %r: %d networks match; use id%s to select one" % (name, len(matches), "" if cloud_id is not None else " or cloud_id"),
                ids=[n.id for n in matches],
            )

        match_id = matches[0].id

        if match_id is None:
            self.module.fail_json(msg="looking up network %r: the API returned a network without an id" % name)

        # The list entry is a summary; fetch the full object.
        return self.get(match_id)

    # -- network type -------------------------------------------------------------

    def type_spec(self, what: str, type_id: Optional[int], type_code: Optional[str]) -> TypeSpec:
        """The network type as this appliance declares it; read once per run."""
        if self._type_spec is None:
            self._type_spec = self.read_type(what, type_id, type_code)

        return self._type_spec

    def read_type(self, what: str, type_id: Optional[int], type_code: Optional[str]) -> TypeSpec:
        if type_id is not None:
            with self.module.api_call("%s: reading network type %s" % (what, type_id)):
                response = self.networks.get_network_type(id=type_id)

            if response.network_type is None:
                self.module.fail_json(msg="%s: the API returned no network type %s" % (what, type_id))

            return TypeSpec.from_api(response.network_type.model_dump(by_alias=True))

        if type_code is None:
            self.module.fail_json(msg="%s: the network type is unknown" % what)

        with self.module.api_call("%s: looking up network type %r" % (what, type_code)):
            listed = self.networks.list_network_types(code=type_code)

        matches = [t for t in (listed.network_types or []) if t.code == type_code]

        if not matches:
            self.module.fail_json(msg="%s: the appliance has no network type with the code %r" % (what, type_code))

        if len(matches) > 1:
            self.module.fail_json(msg="%s: %d network types have the code %r; use type_id" % (what, len(matches), type_code), ids=[t.id for t in matches])

        return TypeSpec.from_api(matches[0].model_dump(by_alias=True))

    def check_block_matches_type(self, spec: TypeSpec, what: str) -> None:
        if self.variant is None or self.variant.serves(spec.code):
            return

        msg = "%s: %s configures the network types %s; this network's type is %s." % (what, self.variant.name, ", ".join(self.variant.type_codes), spec.label())
        other = VARIANT_BY_TYPE.get(spec.code)
        msg += " Use %s instead." % other.name if other is not None else " Use the free-form config map for this type."

        self.module.fail_json(msg=msg)

    def check_declared(self, spec: TypeSpec, what: str) -> None:
        """Fail on a block attribute, and warn on a config key, that the appliance's network type does not declare.

        Morpheus applies only the option types a type declares: a value for
        one it lacks (an older release, or an older version of the plugin
        that provides the type) is accepted and ignored.
        """
        if self.variant is not None:
            missing = [f for f in self.variant.fields if f.name in self.block_values and not spec.declares_config(f.key)]

            if missing:
                self.module.fail_json(
                    msg="%s: network type %s on this appliance does not declare %s; Morpheus would accept the value and ignore it. "
                    "It needs a newer Morpheus release, or a newer version of the plugin that provides the network type."
                    % (what, spec.label(), ", ".join("%s, which %s.%s sets" % (f.key, self.variant.name, f.name) for f in missing))
                )

        if self.raw_config:
            undeclared = sorted(key for key in self.raw_config if not spec.declares_config(key))

            if undeclared:
                self.module.warn("%s: network type %s does not declare %s; Morpheus may ignore them" % (what, spec.label(), ", ".join(undeclared)))

    # -- tenancy --------------------------------------------------------------------

    def whoami(self, what: str) -> Optional["sdk_models.WhoamiResponse"]:
        """The caller, or None (with a warning) when it cannot be read: the visibility checks fail open, as the cloud module's."""
        try:
            return self.module.sdk.authentication.whoami()
        except Exception as err:  # noqa: BLE001 - an API failure fails open; anything else propagates
            if not self.module.is_api_error(err):
                raise

            self.module.warn(
                "%s: could not determine the caller's tenant (%s); visibility will be checked after the change" % (what, self.module.describe_api_error(err))
            )
            return None

    def check_visibility_allowed(self, what: str, creating: bool) -> None:
        """Fail before changing anything where Morpheus would silently store visibility=private.

        Public needs the master tenant and, on create, the caller's tenant
        among tenant_ids.
        """
        if self.desired.visibility != "public":
            return

        whoami = self.whoami(what)

        if whoami is None:
            return

        if not unset_to_none(whoami.is_master_account):
            self.module.fail_json(msg="%s: visibility 'public' requires the master tenant; this tenant can only create private networks" % what)

        user = unset_to_none(whoami.user)
        caller = unset_to_none(user.account_id) if user is not None else None

        if creating and caller is not None and caller not in (self.desired.tenant_ids or []):
            self.module.fail_json(
                msg="%s: visibility 'public' requires the master tenant in tenant_ids; Morpheus creates the network as 'private' otherwise. "
                "Add the master tenant's id (%s) to tenant_ids, or set visibility to 'private'." % (what, caller)
            )

    def check_visibility_applied(self, what: str, current: NetworkModel) -> None:
        if self.desired.visibility == "public" and current.visibility != "public":
            self.module.fail_json(
                msg="%s: visibility 'public' requires the master tenant (and, on create, its id in tenant_ids); Morpheus stored %r"
                % (what, current.visibility),
                network=network_result(current),
            )

    # -- comparison -----------------------------------------------------------------

    def changes(self, current: NetworkModel, owner_id: Optional[int]) -> Dict[str, Any]:
        """Top-level attributes the task sets to a value different from the appliance's.

        A null on a clearable attribute is a value here (None, the cleared
        form); on any other attribute, and when omitted, the argument leaves
        the attribute alone.
        """
        changed: Dict[str, Any] = {}

        for name in UPDATABLE_FIELDS:
            if not self.module.supplied(name, clearable=name in CLEARABLE):
                continue

            want = getattr(self.desired, name)
            have = getattr(current, name)

            if name == "labels":
                # Morpheus may re-case labels.
                if sorted(label.lower() for label in want) == sorted(label.lower() for label in (have or [])):
                    continue
            elif name == "tenant_ids":
                # Morpheus keeps the owning tenant: an empty list reads back as the owner alone.
                if want == sorted(have or []) or (not want and set(have or []) <= {owner_id}):
                    continue
            elif want == have:
                continue

            changed[name] = want

        return changed

    def config_changes(self, cfg: Dict[str, Any]) -> Dict[str, Tuple[str, Any]]:
        """Configuration-map keys to send, as key -> (the argument that sets it, value to send)."""
        changed: Dict[str, Tuple[str, Any]] = {}

        if self.variant is not None:
            for f in self.variant.fields:
                if f.name not in self.block_values:
                    continue

                value = self.block_values[f.name]

                if config_text(cfg.get(f.key)) != config_text(value):
                    changed[f.key] = ("%s.%s" % (self.variant.name, f.name), value)

        for key, value in (self.raw_config or {}).items():
            # Morpheus never returns a secret: a key whose name contains password or pwd reads back masked
            # (ConfigUtility.deepCleanValues), so the stored value cannot be compared with the task's. Its
            # update takes any submitted value that is not itself a mask as the new one -- an empty string
            # clears it -- and drops a masked echo, keeping the stored secret (NetworksController
            # serializeConfigProps). So: skip the echo, send anything else, every run.
            if is_masked(cfg.get(key)):
                if not is_masked(value):
                    changed[key] = ("config.%s" % key, value)

                continue

            if config_text(cfg.get(key)) != config_text(value):
                changed[key] = ("config.%s" % key, value)

        return changed

    def create_config(self) -> Optional[Dict[str, Any]]:
        """The configuration map to create the network with; None when the task configures none."""
        if self.raw_config is None and self.variant is None:
            return None

        cfg: Dict[str, Any] = dict(self.raw_config or {})

        if self.variant is not None:
            for name, value in self.block_values.items():
                if value != "":
                    cfg[self.variant.field(name).key] = value

        return cfg

    def refused_changes(self, spec: TypeSpec, changes: Dict[str, Any], cfg_changes: Dict[str, Tuple[str, Any]]) -> List[str]:
        """The changed arguments Morpheus would accept and silently ignore on a network of this type."""
        immutable = immutable_attributes(spec)
        refused = [name for name in changes if name in immutable]

        for key, (label, _value) in cfg_changes.items():
            f = spec.field(key)

            if f is not None and f.context == CONTEXT_CONFIG and not f.editable:
                refused.append(label)

        return refused

    # -- payloads -------------------------------------------------------------------

    def create_payload(self, spec: TypeSpec) -> Dict[str, Any]:
        """The POST body, as the provider's create.go sends it; clears ("" and 0) and empty lists are simply not sent."""
        d = self.desired
        net: Dict[str, Any] = {"name": d.name, "zone": {"id": d.cloud_id}, "type": {"id": spec.id}}

        for name in UPDATABLE_FIELDS:
            value = getattr(d, name)

            if name == "name" or value is None or value == []:
                continue

            net[NETWORK_KEYS[name]] = wire_value(name, value)

        for name, key in CREATE_KEYS.items():
            value = getattr(d, name)

            if value is None or value == "" or (name in CREATE_ASSOCIATIONS and value == 0):
                continue

            net[key] = {"id": value} if name in CREATE_ASSOCIATIONS else value

        cfg = self.create_config()

        if cfg is not None:
            net["config"] = cfg

        return {"network": net}

    def update_payload(self, changes: Dict[str, Any], cfg_changes: Dict[str, Tuple[str, Any]]) -> Dict[str, Any]:
        """The PUT body: only what changed (Morpheus binds just the keys sent and merges the configuration map).

        So name goes out only when it changes: Morpheus sets an empty
        displayName to the name it is sent (see refills_display_name), which
        would refill a cleared display name.
        """
        net: Dict[str, Any] = {NETWORK_KEYS[name]: wire_value(name, value) for name, value in changes.items()}

        if cfg_changes:
            net["config"] = {key: value for key, (_label, value) in cfg_changes.items()}

        # Passed through when given, as the provider does; never a change on their own.
        for name in ("network_server_id", "parent_network_id"):
            value = self.params.get(name)

            if value:
                net[CREATE_KEYS[name]] = {"id": value}

        return {"network": net}

    def refills_display_name(self, current: NetworkModel, changes: Dict[str, Any]) -> bool:
        """Whether Morpheus will fill the display name in from the new name this update sends.

        NetworksController.update sets displayName to the name sent when the
        request's displayName and the stored one are both blank -- a Groovy
        truth test, so an empty string sent counts as blank too. The request
        carries displayName only when it changes, so a task that gives the
        display name a value is not refilled; nothing a rename request says
        can keep an empty display name empty, though -- what the task wants
        for it is settled afterwards (ensure_present).
        """
        return "name" in changes and current.display_name is None and changes.get("display_name") is None

    def clears_display_name(self) -> bool:
        """Whether the task sets display_name to the empty string (a clear)."""
        return self.params.get("display_name") is not None and self.desired.display_name is None

    def predicted(self, current: NetworkModel, changes: Dict[str, Any], cfg_changes: Dict[str, Tuple[str, Any]], owner_id: Optional[int]) -> NetworkModel:
        """The network as it will read back after the update."""
        data = current.to_dict(omit_none=False)
        data.update(changes)

        if changes.get("tenant_ids") == [] and owner_id is not None:
            data["tenant_ids"] = [owner_id]

        # A rename onto an empty display name the task leaves alone: Morpheus fills the name in.
        if self.refills_display_name(current, changes) and not self.clears_display_name():
            data["display_name"] = changes["name"]

        after = NetworkModel.from_dict(data)

        if cfg_changes:
            cfg = dict(cast(Dict[str, Any], current.config_from_api or {}))

            for key, (_label, value) in cfg_changes.items():
                cfg[key] = value

            # The task's values, never the appliance's: mask the secrets as its read-back would.
            after.config_from_api = masked_config(cfg)

        return after

    # -- state handlers -------------------------------------------------------------

    def ensure_present(self) -> Dict[str, Any]:
        api_network = self.find()

        if api_network is None:
            if self.params.get("id") is not None:
                self.module.fail_json(msg="network %s not found; omit id to create a new network" % self.params["id"])

            return self.create()

        current = network_from_api(api_network, self.desired)
        what = "updating network %r" % current.name

        self.check_immutables(current, what)

        spec = self.type_spec(what, current.type_id, current.type_code)
        self.check_block_matches_type(spec, what)
        self.check_declared(spec, what)

        if self.desired.group_id is not None and current.group_id != self.desired.group_id:
            self.module.warn("%s: group_id is applied on create only; the network stays in group %s" % (what, current.group_id))

        owner_id = ref_id(api_network.owner)
        changes = self.changes(current, owner_id)
        cfg_changes = self.config_changes(cast(Dict[str, Any], current.config_from_api or {}))

        if not changes and not cfg_changes:
            return {"changed": False, "network": network_result(current)}

        if "zone_pool_id" in changes and changes["zone_pool_id"] is None and spec.code in POOL_IS_CLUSTER:
            self.module.fail_json(
                msg="%s: zone_pool_id cannot be cleared: for the %s type the pool is the cluster the network lives on, "
                "without which the network could neither be updated nor deleted" % (what, spec.label()),
                network=network_result(current),
            )

        refused = self.refused_changes(spec, changes, cfg_changes)

        if refused:
            self.module.fail_json(
                msg="%s: Morpheus accepts and ignores a change to %s on network type %s; recreate the network "
                "(state=absent, then create it again) to change it" % (what, ", ".join(refused), spec.label()),
                network=network_result(current),
            )

        if changes.get("visibility") == "public":
            self.check_visibility_allowed(what, creating=False)

        after = self.predicted(current, changes, cfg_changes, owner_id)
        diff = {"before": network_result(current), "after": network_result(after)}

        if self.module.check_mode:
            return {"changed": True, "network": network_result(after), "diff": diff}

        network_id = cast(int, current.id)
        url = "/api/networks/%d" % network_id

        with self.module.api_call(what):
            self.module.request_json("PUT", url, body=self.update_payload(changes, cfg_changes))

        updated = network_from_api(self.get(network_id), self.desired)

        # The rename filled the display name in (refills_display_name) and the task wants it empty.
        # Once the rename has landed the stored display name is no longer blank, so a second update
        # clearing it is not refilled: the only way this API gives to rename and keep the display name
        # empty in one run.
        if self.refills_display_name(current, changes) and self.clears_display_name() and updated.display_name is not None:
            with self.module.api_call(what):
                self.module.request_json("PUT", url, body=self.update_payload({"display_name": None}, {}))

            updated = network_from_api(self.get(network_id), self.desired)

        self.check_visibility_applied(what, updated)
        diff["after"] = network_result(updated)

        return {"changed": True, "network": network_result(updated), "diff": diff}

    def check_immutables(self, current: NetworkModel, what: str) -> None:
        """Fail when the task asks to move the network to another cloud or type, or another availability zone."""
        cloud_id = self.params.get("cloud_id")

        if cloud_id is not None and current.cloud_id != cloud_id:
            self.module.fail_json(
                msg="%s: the network is in cloud %s and cannot be moved to cloud %s (cloud_id is immutable)" % (what, current.cloud_id, cloud_id),
                network=network_result(current),
            )

        type_id = self.params.get("type_id")

        if type_id is not None and current.type_id != type_id:
            self.module.fail_json(
                msg="%s: the network's type is %s (id %s); it cannot be changed to type id %s"
                % (what, current.type_code, current.type_id, type_id),
                network=network_result(current),
            )

        type_code = self.desired_type_code(infer=False)

        if type_code is not None and current.type_code != type_code:
            via = " (%s configures %s networks)" % (self.variant.name, ", ".join(self.variant.type_codes)) if self.variant is not None else ""
            self.module.fail_json(
                msg="%s: the network's type is %r; it cannot be changed to %r%s" % (what, current.type_code, type_code, via),
                network=network_result(current),
            )

        zone = blank_to_none(self.params.get("availability_zone"))

        if zone is not None and current.availability_zone is not None and zone != current.availability_zone:
            self.module.fail_json(
                msg="%s: availability_zone is %r and Morpheus does not change it on update (%r requested); recreate the network"
                % (what, current.availability_zone, zone),
                network=network_result(current),
            )

    def create(self) -> Dict[str, Any]:
        what = "creating network %r" % self.desired.name
        self.desired.type_code = self.desired_type_code(infer=True)
        self.module.validate_create(self.desired.to_dict(), what)

        spec = self.type_spec(what, self.desired.type_id, self.desired.type_code)

        if spec.id is None:
            self.module.fail_json(msg="%s: the API returned network type %s without an id" % (what, spec.code))

        self.check_block_matches_type(spec, what)
        self.check_declared(spec, what)

        self.module.apply_create_defaults(self.desired)
        self.check_visibility_allowed(what, creating=True)

        after = NetworkModel.from_dict(self.desired.to_dict())
        after.type_id = spec.id
        after.type_code = spec.code
        after.labels = after.labels or []
        after.tenant_ids = after.tenant_ids or []
        after.config_from_api = masked_config(self.create_config())
        diff = {"before": None, "after": network_result(after)}

        if self.module.check_mode:
            return {"changed": True, "network": network_result(after), "diff": diff}

        with self.module.api_call(what):
            response = self.module.request_json("POST", "/api/networks", body=self.create_payload(spec))

        created_id = None

        if isinstance(response, dict):
            created_id = (cast(Dict[str, Any], response).get("network") or {}).get("id")

        if created_id is None:
            self.module.fail_json(msg="%s: the API returned no network id" % what, response=response)

        created = network_from_api(self.wait_settled(created_id, what), self.desired)
        self.check_visibility_applied(what, created)

        return {"changed": True, "network": network_result(created), "diff": {"before": None, "after": network_result(created)}}

    def wait_settled(self, network_id: int, what: str) -> "sdk_models.GetNetworkNetwork":
        """Wait for a new network to leave "provisioning" (the provider's waitForNetworkSettled).

        A failed provisioning fails the module with the network's id (the
        record exists and has to be removed); a network still provisioning
        when the wait runs out is a warning, and so is a status that could
        not be read. The response model has no statusMessage, so only the
        status is reported.
        """
        deadline = time.monotonic() + POLL_TIMEOUT
        last: Optional["sdk_models.GetNetworkNetwork"] = None

        while True:
            try:
                response = self.networks.get_network(id=network_id)
            except Exception as err:  # noqa: BLE001 - a failed read is retried until the deadline
                if self.module.is_not_found(err):
                    self.module.fail_json(msg="%s: network %s disappeared while provisioning" % (what, network_id))

                if not self.module.is_api_error(err):
                    raise
            else:
                last = self.network_object(response, network_id)
                status = unset_to_none(last.status)

                if status in STATUS_FAILED:
                    self.module.fail_json(
                        msg="%s: network %s provisioning failed: status %r; remove it with id=%s state=absent" % (what, network_id, status, network_id),
                        network=network_result(network_from_api(last, self.desired)),
                    )

                if status != STATUS_PROVISIONING:
                    return last

            if time.monotonic() >= deadline:
                break

            time.sleep(POLL_INTERVAL)

        if last is None:
            self.module.warn("%s: network %s was created but its status could not be read for %d seconds; continuing" % (what, network_id, POLL_TIMEOUT))
            return self.get(network_id)

        self.module.warn(
            "%s: network %s still reports status 'provisioning' after %d seconds; continuing. Its provider may not have finished configuring it."
            % (what, network_id, POLL_TIMEOUT)
        )
        return last

    def ensure_absent(self) -> Dict[str, Any]:
        api_network = self.find()

        if api_network is None:
            return {"changed": False, "network": None}

        current = network_from_api(api_network, self.desired)
        cloud_id = self.params.get("cloud_id")

        if cloud_id is not None and current.cloud_id != cloud_id:
            self.module.fail_json(
                msg="network %r is in cloud %s, not cloud %s; it was not deleted" % (current.name, current.cloud_id, cloud_id),
                network=network_result(current),
            )

        diff = {"before": network_result(current), "after": None}

        if self.module.check_mode:
            return {"changed": True, "network": network_result(current), "diff": diff}

        network_id = cast(int, current.id)

        if not self.delete(network_id):
            return {"changed": False, "network": None}

        self.wait_gone(network_id)

        return {"changed": True, "network": network_result(current), "diff": diff}

    def delete(self, network_id: int) -> bool:
        """Delete the network, retrying a refusal; False when it was gone before the first request.

        Morpheus refuses a delete with HTTP 200 and success=false (the
        network's provider may be mid host-side work), giving the reason in
        msg/errors, which the SDK's delete response model drops; so the
        request goes through request_json().
        """
        what = "deleting network %s" % network_id
        reason = "no reason given"

        for attempt in range(DELETE_ATTEMPTS):
            if attempt:
                time.sleep(DELETE_RETRY_AFTER)

            try:
                response = self.module.request_json("DELETE", "/api/networks/%d" % network_id)
            except Exception as err:  # noqa: BLE001 - anything but a 404 is re-raised through api_call
                if self.module.is_not_found(err):
                    return attempt > 0

                with self.module.api_call(what):
                    raise

            if not isinstance(response, dict) or cast(Dict[str, Any], response).get("success") is not False:
                return True

            reason = refusal_reason(cast(Dict[str, Any], response))

        self.refused(what, reason)

    def refused(self, what: str, reason: str) -> NoReturn:
        self.module.fail_json(msg="%s: Morpheus refused the delete %d times: %s" % (what, DELETE_ATTEMPTS, reason))

    def wait_gone(self, network_id: int) -> None:
        """Wait until the deleted network reads as 404; a guard, since Morpheus deletes synchronously."""
        deadline = time.monotonic() + DELETE_TIMEOUT

        while True:
            try:
                self.networks.get_network(id=network_id)
            except Exception as err:  # noqa: BLE001 - only a 404 ends the wait; other API failures are retried
                if self.module.is_not_found(err):
                    return

                if not self.module.is_api_error(err):
                    raise

            if time.monotonic() >= deadline:
                self.module.warn("deleting network %s: Morpheus reported it deleted but still returns it after %d seconds" % (network_id, DELETE_TIMEOUT))
                return

            time.sleep(POLL_INTERVAL)


def main() -> None:
    module = MorpheusModule(schema, required_one_of=[["id", "name"]], supports_check_mode=True)

    manager = NetworkManager(module)

    if module.params["state"] == "absent":
        result = manager.ensure_absent()
    else:
        result = manager.ensure_present()

    module.exit_json(**result)


if __name__ == "__main__":
    main()
