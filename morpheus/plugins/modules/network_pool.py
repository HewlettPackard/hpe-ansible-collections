#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: network_pool
short_description: Manage Morpheus IPv4 address pools
version_added: 0.1.0
description:
  - Create, update or delete an IPv4 address pool in HPE Morpheus
    (Infrastructure > Network > IP Pools).
  - IPv6 pools are not supported. O(ip_ranges) is a starting and ending
    address; it cannot express the IPv6 CIDR that the C(morpheusipv6) pool
    type takes, so creating a pool of that type fails before any API call.
    An existing IPv6 pool can still be read and deleted by O(id) or O(name).
  - An existing pool is located by O(id) when given, otherwise by O(name).
    The module matches names exactly because the API's name filter does not.
    You can manage only pools in the connection's tenant.
  - Creating a pool requires O(name), O(type_code) and O(ip_ranges) with
    both addresses; updating or deleting one only needs O(id) or O(name).
    To rename a pool select it by O(id); selecting it by the old O(name)
    creates a second pool.
  - Omitted arguments leave the corresponding attributes unchanged.
    The module sends only attributes that differ.
  - Set O(dns_domain), O(gateway), O(netmask) or O(subnet_address) to V(null)
    to clear it. An empty string clears it too.
  - O(type_code) cannot be changed on an existing pool; a different value
    fails the task rather than replacing the pool.
  - O(ip_ranges) defines one address range. On update, only the sub-options
    you provide are changed. The appliance replaces all the pool's ranges
    with this range. Release any IP reservations before changing a range;
    the appliance refuses to remove a range that still has reservations.
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.network_pool_gen
attributes:
  check_mode:
    description: Predicts changes without modifying the appliance.
    support: full
  diff_mode:
    description: Shows changes, or predicted changes in check mode.
    support: full
notes:
  - The option documentation in the C(hpe.morpheus.network_pool_gen) fragment
    and the RETURN block are generated from the Morpheus OpenAPI specification.
  - In check mode the predicted RV(network_pool.ip_count) and
    RV(network_pool.free_count) are the current ones; the appliance computes
    them from the range when the change is made.
'''

EXAMPLES = r'''
- name: Ensure a Morpheus IP pool exists
  hpe.morpheus.network_pool:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: lab-pool
    type_code: morpheus
    subnet_address: 10.0.1.0
    netmask: 255.255.255.0
    gateway: 10.0.1.1
    dns_domain: example.com
    ip_ranges:
      starting_address: 10.0.1.10
      ending_address: 10.0.1.50

- name: Widen the range and clear the DNS domain
  hpe.morpheus.network_pool:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: lab-pool
    dns_domain: null
    ip_ranges:
      ending_address: 10.0.1.100

- name: Remove the pool
  hpe.morpheus.network_pool:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: lab-pool
    state: absent
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.network_pool_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the schema.
RETURN = r'''
network_pool:
  description:
    - The network_pool object.
  returned: success; null when state=absent and the object did not exist
  type: dict
  contains:
    dhcp_server:
      description:
        - Whether DHCP server is enabled.
      returned: success
      type: bool
    dns_domain:
      description:
        - The DNS domain for the network pool.
      returned: success
      type: str
    free_count:
      description:
        - The number of free IPs in the pool.
      returned: success
      type: int
    gateway:
      description:
        - The gateway IP address.
      returned: success
      type: str
    id:
      description:
        - The ID of the network pool.
      returned: success
      type: int
    ip_count:
      description:
        - The total number of IPs in the pool.
      returned: success
      type: int
    ip_ranges:
      description:
        - The IPv4 IP address pool IP ranges.
      returned: success
      type: dict
      contains:
        ending_address:
          description:
            - No description available.
          returned: success
          type: str
        starting_address:
          description:
            - No description available.
          returned: success
          type: str
    name:
      description:
        - The name of the network pool.
      returned: success
      type: str
    netmask:
      description:
        - The netmask.
      returned: success
      type: str
    pool_enabled:
      description:
        - Whether the pool is enabled.
      returned: success
      type: bool
    subnet_address:
      description:
        - The subnet IP address.
      returned: success
      type: str
    type_code:
      description:
        - >-
          The code of the network pool type. Default available codes are morpheus, morpheusipv6,
          vcd, and nsx-t. Plugins can add additional pool types.
      returned: success
      type: str
'''

from typing import TYPE_CHECKING, Any, Dict, List, Optional

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import network_pool_gen as schema

if TYPE_CHECKING:
    from openapi import models as sdk_models
    from openapi.networks import Networks

NetworkPoolModel = schema.NetworkPoolModel
IpRangesModel = schema.NetworkPoolIpRangesModel

# Attributes sent with PUT /api/networks/pools/{id}. Each is also the
# request model's field name (a unit test pins it against the SDK).
UPDATABLE_FIELDS = ["name", "dns_domain", "dhcp_server", "gateway", "netmask", "subnet_address", "ip_ranges"]

# Why each remaining argument is never sent in an update.
NOT_UPDATABLE = {
    "type_code": "immutable (the provider's RequiresReplace); a different value fails the task",
}

# Nullable attributes (the provider's clearable.go): a null in the playbook
# clears the value (an empty string does too: Morpheus would store a literal
# "", which could never read back as given), sent as an explicit JSON null as
# the provider sends it.
CLEARABLE_STRINGS = ["dns_domain", "gateway", "netmask", "subnet_address"]

# Why each remaining updatable attribute is not cleared by an empty value
# (the provider's notClearable). A unit test holds the two against UPDATABLE_FIELDS.
NOT_CLEARABLE = {
    "name": "the pool's name; required by the API",
    "dhcp_server": "boolean",
    "ip_ranges": "a pool always holds its address range",
}

IP_RANGE_OPTIONS = ["starting_address", "ending_address"]

# Pool types whose ranges are an IPv6 CIDR (the API's cidrIPv6), which
# ip_ranges cannot express: a create of one is refused before any call. The
# API would reject it anyway, as an IPv6 pool type needs a CIDR on every
# range, but with a less helpful "invalid CIDR" message.
IPV6_POOL_TYPE_CODES = ["morpheusipv6"]


def nullable_str(value: Any) -> Optional[str]:
    """Map the SDK's Unset marker and the empty string to None: both mean "no value"."""
    value = unset_to_none(value)

    return None if value in (None, "") else value


def pool_from_api(api_pool: sdk_models.GetNetworkPoolNetworkPool) -> NetworkPoolModel:
    """Map the SDK's pool response model to the generated model (the provider's mapReadResponseToModel)."""
    ip_ranges = None

    if api_pool.ip_ranges:
        first = api_pool.ip_ranges[0]
        ip_ranges = IpRangesModel(
            starting_address=nullable_str(first.start_address),
            ending_address=nullable_str(first.end_address),
        )

    return NetworkPoolModel(
        id=api_pool.id,
        name=api_pool.name,
        type_code=api_pool.type.code if api_pool.type is not None else None,
        dns_domain=nullable_str(api_pool.dns_domain),
        dhcp_server=api_pool.dhcp_server,
        gateway=nullable_str(api_pool.gateway),
        netmask=nullable_str(api_pool.netmask),
        subnet_address=nullable_str(api_pool.subnet_address),
        ip_count=api_pool.ip_count,
        free_count=api_pool.free_count,
        pool_enabled=api_pool.pool_enabled,
        ip_ranges=ip_ranges,
    )


def pool_result(pool: NetworkPoolModel) -> Dict[str, Any]:
    """The RETURN payload: every attribute the API reports, never the write-only ones."""
    data = pool.to_dict(omit_none=False)

    for name in schema.WRITE_ONLY_FIELDS:
        data.pop(name, None)

    return data


def ip_ranges_payload(ip_range: Dict[str, Any]) -> List[sdk_models.CreateNetworkPoolIPRangeRequestTypedDict]:
    """The range as a one-element ip_ranges list.

    The appliance's updateNetworkPool treats ipRanges as the complete set:
    ranges of the pool missing from the list are removed (refused while one
    holds reservations) and the list becomes the pool's ranges, so the single
    element replaces whatever the pool had, as the provider's update does.
    """
    return [{"start_address": ip_range["starting_address"], "end_address": ip_range["ending_address"]}]


def update_payload(name: str, changes: Dict[str, Any]) -> sdk_models.UpdateNetworkPoolNetworkPoolRequestTypedDict:
    """The PUT body: the name (sent on every update, as the provider does) plus what changes.

    A clear is the key present with None, which the model sends as JSON null;
    an attribute not in the payload is left out of the body.
    """
    pool: sdk_models.UpdateNetworkPoolNetworkPoolRequestTypedDict = {"name": name}

    if "dns_domain" in changes:
        pool["dns_domain"] = changes["dns_domain"]
    if "gateway" in changes:
        pool["gateway"] = changes["gateway"]
    if "netmask" in changes:
        pool["netmask"] = changes["netmask"]
    if "subnet_address" in changes:
        pool["subnet_address"] = changes["subnet_address"]
    if "dhcp_server" in changes:
        pool["dhcp_server"] = changes["dhcp_server"]
    if "ip_ranges" in changes:
        pool["ip_ranges"] = ip_ranges_payload(changes["ip_ranges"])

    return pool


def create_payload(desired: Dict[str, Any]) -> sdk_models.CreateNetworkPoolNetworkPoolRequestTypedDict:
    """The POST body (the provider's Create): type by code, the range as a one-element list."""
    pool: sdk_models.CreateNetworkPoolNetworkPoolRequestTypedDict = {
        "name": desired["name"],
        "type": {"code": desired["type_code"]},
        "ip_ranges": ip_ranges_payload(desired["ip_ranges"]),
    }

    if desired.get("dns_domain") is not None:
        pool["dns_domain"] = desired["dns_domain"]
    if desired.get("gateway") is not None:
        pool["gateway"] = desired["gateway"]
    if desired.get("netmask") is not None:
        pool["netmask"] = desired["netmask"]
    if desired.get("subnet_address") is not None:
        pool["subnet_address"] = desired["subnet_address"]
    if desired.get("dhcp_server") is not None:
        pool["dhcp_server"] = desired["dhcp_server"]

    return pool


class NetworkPoolManager:
    def __init__(self, module: MorpheusModule) -> None:
        self.module = module
        self.params = module.params

        if self.params.get("name") is not None and not self.params["name"].strip():
            module.fail_json(msg="name must not be empty")

    @property
    def networks(self) -> Networks:
        return self.module.sdk.networks

    # -- lookup -------------------------------------------------------------

    def find(self) -> Optional[sdk_models.GetNetworkPoolNetworkPool]:
        if self.params.get("id") is not None:
            return self.find_by_id(self.params["id"])

        return self.find_by_name(self.params["name"])

    def find_by_id(self, pool_id: int) -> Optional[sdk_models.GetNetworkPoolNetworkPool]:
        try:
            response = self.networks.get_network_pool(id=pool_id)
        except Exception as err:  # noqa: BLE001 - anything but a 404 is re-raised through api_call
            if self.module.is_not_found(err):
                return None

            with self.module.api_call("reading network pool %s" % pool_id):
                raise

        return self.pool_object(response, pool_id)

    def get(self, pool_id: int) -> sdk_models.GetNetworkPoolNetworkPool:
        with self.module.api_call("reading network pool %s" % pool_id):
            response = self.networks.get_network_pool(id=pool_id)

        return self.pool_object(response, pool_id)

    def pool_object(self, response: sdk_models.GetNetworkPoolResponse, pool_id: int) -> sdk_models.GetNetworkPoolNetworkPool:
        if response.network_pool is None:
            self.module.fail_json(msg="reading network pool %s: the API returned no networkPool object" % pool_id)

        return response.network_pool

    def find_by_name(self, name: str) -> Optional[sdk_models.GetNetworkPoolNetworkPool]:
        with self.module.api_call("looking up network pool %r" % name):
            response = self.networks.get_network_pools(name=name)

        # The API's name filter is not an exact match; match exactly
        # client-side, as the provider's data source does.
        matches = [p for p in (response.network_pools or []) if p.name == name]

        if not matches:
            return None

        if len(matches) > 1:
            self.module.fail_json(
                msg="looking up network pool %r: %d pools match; use id to select one" % (name, len(matches)),
                ids=[p.id for p in matches],
            )

        match_id = matches[0].id

        if match_id is None:
            self.module.fail_json(msg="looking up network pool %r: the API returned a pool without an id" % name)

        return self.get(match_id)

    # -- desired state ------------------------------------------------------

    def desired_value(self, name: str, current: Optional[NetworkPoolModel]) -> Any:
        """The value the task asks for (None, or "", is a clear), or the current one when omitted."""
        value = self.params.get(name)

        if name == "ip_ranges":
            given = {k: v for k, v in (value or {}).items() if v is not None}
            base = current.ip_ranges.to_dict(omit_none=False) if current is not None and current.ip_ranges is not None else {}
            return {**{k: base.get(k) for k in IP_RANGE_OPTIONS}, **given}

        if name in CLEARABLE_STRINGS and value == "":
            return None

        return value

    def changes(self, current: NetworkPoolModel) -> Dict[str, Any]:
        """Attributes the task sets to a value different from the appliance's; a null on a clearable one is the cleared form."""
        changed: Dict[str, Any] = {}

        for name in UPDATABLE_FIELDS:
            if not self.module.supplied(name, clearable=name in CLEARABLE_STRINGS):
                continue

            wanted = self.desired_value(name, current)
            have = current.ip_ranges.to_dict(omit_none=False) if name == "ip_ranges" and current.ip_ranges is not None else getattr(current, name)

            if wanted != have:
                changed[name] = wanted

        if "ip_ranges" in changed and any(changed["ip_ranges"].get(k) is None for k in IP_RANGE_OPTIONS):
            self.module.fail_json(msg="updating network pool %r: ip_ranges needs both starting_address and ending_address" % current.name)

        return changed

    def check_immutable(self, current: NetworkPoolModel) -> None:
        """Refuse a different type_code: the provider replaces the pool, this module never does."""
        for name in schema.IMMUTABLE_FIELDS:
            wanted = self.params.get(name)

            if wanted is not None and wanted != getattr(current, name):
                self.module.fail_json(
                    msg="network pool %r (id %s): %s cannot be changed (%r -> %r); delete and recreate the pool instead"
                    % (current.name, current.id, name, getattr(current, name), wanted)
                )

    # -- state handlers -----------------------------------------------------

    def ensure_present(self) -> Dict[str, Any]:
        api_pool = self.find()

        if api_pool is None:
            if self.params.get("id") is not None:
                self.module.fail_json(msg="network pool %s not found; omit id to create a new network pool" % self.params["id"])

            return self.create()

        current = pool_from_api(api_pool)
        self.check_immutable(current)
        changes = self.changes(current)

        if not changes:
            return {"changed": False, "network_pool": pool_result(current)}

        after = NetworkPoolModel.from_dict({**current.to_dict(omit_none=False), **changes})
        diff = {"before": pool_result(current), "after": pool_result(after)}

        if self.module.check_mode:
            return {"changed": True, "network_pool": pool_result(after), "diff": diff}

        pool_id = current.id

        if pool_id is None or current.name is None:
            self.module.fail_json(msg="updating network pool: the API returned a pool without an id or name")

        with self.module.api_call("updating network pool %r" % current.name):
            self.networks.update_network_pool(id=pool_id, network_pool=update_payload(changes.get("name", current.name), changes))

        updated = pool_from_api(self.get(pool_id))

        return {"changed": True, "network_pool": pool_result(updated), "diff": {"before": pool_result(current), "after": pool_result(updated)}}

    def create(self) -> Dict[str, Any]:
        desired: Dict[str, Any] = {name: self.desired_value(name, None) for name in UPDATABLE_FIELDS}
        desired["type_code"] = self.params.get("type_code")
        ip_range: Dict[str, Any] = desired["ip_ranges"]

        if self.params.get("ip_ranges") is None:
            desired["ip_ranges"] = None

        what = "creating network pool %r" % self.params["name"]
        self.module.validate_create(desired, what)

        if desired["type_code"] in IPV6_POOL_TYPE_CODES:
            self.module.fail_json(
                msg="%s: IPv6 pools are not supported; type_code %r takes an IPv6 CIDR range, which ip_ranges cannot express"
                % (what, desired["type_code"])
            )

        if any(ip_range.get(k) is None for k in IP_RANGE_OPTIONS):
            self.module.fail_json(msg="%s: ip_ranges needs both starting_address and ending_address" % what)

        model = NetworkPoolModel.from_dict(desired)
        self.module.apply_create_defaults(model)
        desired = model.to_dict()
        predicted = pool_result(model)

        if self.module.check_mode:
            return {"changed": True, "network_pool": predicted, "diff": {"before": None, "after": predicted}}

        with self.module.api_call(what):
            response = self.networks.create_network_pool(request={"network_pool": create_payload(desired)})

        created_id = response.network_pool.id if response.network_pool is not None else None

        if created_id is None:
            self.module.fail_json(msg="%s: the API returned no network pool id" % what, response=response.model_dump(mode="json"))

        created = pool_result(pool_from_api(self.get(created_id)))

        return {"changed": True, "network_pool": created, "diff": {"before": None, "after": created}}

    def ensure_absent(self) -> Dict[str, Any]:
        api_pool = self.find()

        if api_pool is None:
            return {"changed": False, "network_pool": None}

        current = pool_from_api(api_pool)
        self.check_immutable(current)
        diff = {"before": pool_result(current), "after": None}

        if self.module.check_mode:
            return {"changed": True, "network_pool": pool_result(current), "diff": diff}

        pool_id = current.id

        if pool_id is None:
            self.module.fail_json(msg="deleting network pool %r: the API returned a pool without an id" % current.name)

        with self.module.api_call("deleting network pool %s" % pool_id):
            response = self.networks.delete_network_pool(id=pool_id)

        if response.success is False:
            self.module.fail_json(msg="deleting network pool %s: the API reported success=false" % pool_id)

        return {"changed": True, "network_pool": pool_result(current), "diff": diff}


def main() -> None:
    module = MorpheusModule(
        schema,
        required_one_of=[["id", "name"]],
        supports_check_mode=True,
    )

    manager = NetworkPoolManager(module)

    if module.params["state"] == "absent":
        result = manager.ensure_absent()
    else:
        result = manager.ensure_present()

    module.exit_json(**result)


if __name__ == "__main__":
    main()
