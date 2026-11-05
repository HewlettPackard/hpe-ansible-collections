# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Explanations of provisioning failures that Morpheus reports tersely.

Ported from the Terraform provider's ``provisionhint`` package. The code here
runs only after a request has already failed, and it never replaces the API's
own error: every function returns "" when it cannot add anything, so a module
appends the result (after a blank line) to the message it would have shown
anyway.

The case covered is the "Invalid network" rejection of an instance create.
Morpheus emits it when a requested network is not selectable for the
instance's cloud, group and resource pool -- most often because the network
belongs to the resource pool of the HVM cluster it was discovered on and the
request named a different pool -- but the response says none of that. The
facts needed to say it are one GET per network away, and the networks that
would have been accepted are one option-source call away:
zoneNetworkOptions runs the same selectability query the validation did, for
the same cloud, group, layout and pool, so its answer is authoritative. When
that answer is empty -- a pool with nothing selectable -- the explanation says
so outright.

Pure functions only: no AnsibleModule and no SDK. The lookups are callables
the module passes in (built on ``request_json``), so a later clone or
datastore module can reuse this with its own request.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple, cast

# What Morpheus puts in errors.networkInterfaces when a network fails the
# selectability check.
INVALID_NETWORK_TEXT = "Invalid network"

# The selectable list in the message is capped: an appliance with hundreds of
# networks does not need them all in an error.
MAX_LISTED = 15

# A network lookup: (the network object of GET /api/networks/{id}, or None when
# it could not be read; the HTTP status when one was received).
NetworkGetter = Callable[[int], Tuple[Optional[Dict[str, Any]], Optional[int]]]

# A selectable-network lookup: the response of GET
# /api/options/zoneNetworkOptions for the given query; raises when it fails.
SelectableLister = Callable[[Dict[str, str]], Any]


@dataclass
class HintRequest:
    """What the failed request sent, as far as the explanation needs it.

    ``interfaces`` and ``config`` are the request's wire forms
    (``networkInterfaces`` and ``config``); ``pool_option`` names the module
    option that set the resource pool, for the message.
    """

    cloud_id: int = 0
    group_id: int = 0
    layout_id: int = 0
    config: Any = None
    interfaces: Any = None
    pool_option: str = "the configuration block's resource_pool_id"
    interfaces_option: str = "network_interfaces"


@dataclass
class Scope:
    """The context Morpheus evaluated selectability in (0 = not known)."""

    cloud_id: int = 0
    group_id: int = 0
    layout_id: int = 0
    pool_id: int = 0

    def describe(self) -> str:
        parts = []
        for label, value in (("cloud", self.cloud_id), ("group", self.group_id), ("layout", self.layout_id), ("resource pool", self.pool_id)):
            if value:
                parts.append("%s %d" % (label, value))
        return ", ".join(parts)

    def query(self) -> Dict[str, str]:
        """The zoneNetworkOptions query: zoneId and layoutId, siteId and poolId only when known."""
        out = {"zoneId": str(self.cloud_id), "layoutId": str(self.layout_id)}
        if self.group_id:
            out["siteId"] = str(self.group_id)
        if self.pool_id:
            out["poolId"] = str(self.pool_id)
        return out

    def api_call(self) -> str:
        return "GET /api/options/zoneNetworkOptions?" + "&".join("%s=%s" % item for item in self.query().items())


@dataclass
class NetworkFacts:
    """What GET /api/networks/{id} says about one network, and which interfaces asked for it."""

    id: int
    interfaces: List[int] = field(default_factory=lambda: cast(List[int], []))
    name: str = ""
    cloud_id: int = 0
    active: Optional[bool] = None
    # zonePool first, then any assignedZonePools not already listed: (id, name).
    pools: List[Tuple[int, str]] = field(default_factory=lambda: cast(List[Tuple[int, str]], []))
    lookup_failed: bool = False
    lookup_status: Optional[int] = None


def _as_dict(value: Any) -> Dict[str, Any]:
    return cast(Dict[str, Any], value) if isinstance(value, dict) else {}


def _to_int(value: Any) -> Optional[int]:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value.strip())
        except ValueError:
            return None
    return None


def is_invalid_network(body: Any) -> bool:
    """True for Morpheus's rejection {"errors": {"networkInterfaces": "Invalid network"}, ...}."""
    if isinstance(body, (bytes, bytearray)):
        body = body.decode("utf-8", "replace")

    if isinstance(body, str):
        try:
            body = json.loads(body)
        except ValueError:
            return False

    message = _as_dict(_as_dict(body).get("errors")).get("networkInterfaces")

    return isinstance(message, str) and INVALID_NETWORK_TEXT in message


def resource_pool_id(config: Any) -> int:
    """config.resourcePoolId as a number, from "pool-7", "7" or 7; 0 when there is none ("poolGroup-7" is not a pool)."""
    value = _as_dict(config).get("resourcePoolId")

    if isinstance(value, str):
        text = value[len("pool-") :] if value.startswith("pool-") else value
        return _to_int(text) or 0

    return _to_int(value) or 0


def network_ids(interfaces: Any) -> List[Tuple[int, List[int]]]:
    """The bare network ids of the request's top-level interfaces, each with the interface positions that asked for it.

    network.id may be "7" or "network-7"; "networkGroup-" and "subnet-" ids
    are not networks and are skipped. Duplicates are merged, in first-seen order.
    """
    out: List[Tuple[int, List[int]]] = []
    seen: Dict[int, List[int]] = {}

    if not isinstance(interfaces, list):
        return out

    for index, iface in enumerate(cast(List[Any], interfaces)):
        raw = _as_dict(_as_dict(iface).get("network")).get("id")
        text = str(raw) if raw is not None else ""
        network_id = _to_int(text[len("network-") :] if text.startswith("network-") else text)

        if network_id is None or network_id <= 0:
            continue

        if network_id in seen:
            seen[network_id].append(index)
            continue

        seen[network_id] = [index]
        out.append((network_id, seen[network_id]))

    return out


def facts_from_network(network_id: int, network: Dict[str, Any]) -> NetworkFacts:
    facts = NetworkFacts(id=network_id)
    facts.name = network.get("name") or ""
    facts.cloud_id = _to_int(_as_dict(network.get("zone")).get("id")) or 0
    active = network.get("active")
    facts.active = active if isinstance(active, bool) else None

    seen = set()
    pool = _as_dict(network.get("zonePool"))
    pool_id = _to_int(pool.get("id"))

    if pool_id is not None:
        facts.pools.append((pool_id, pool.get("name") or ""))
        seen.add(pool_id)

    extra: List[Tuple[int, str]] = []
    assigned = network.get("assignedZonePools")

    for item in cast(List[Any], assigned) if isinstance(assigned, list) else []:
        item_id = _to_int(_as_dict(item).get("id"))
        if item_id is None or item_id in seen:
            continue
        seen.add(item_id)
        extra.append((item_id, _as_dict(item).get("name") or ""))

    facts.pools.extend(sorted(extra))

    return facts


def selectable_from_options(response: Any) -> List[Tuple[int, str]]:
    """The networks of a zoneNetworkOptions response: data.networks, items {"id"|"value": "network-<id>", "name"}.

    Group header rows are skipped. Raises ValueError when the response does not have the collection.
    """
    data = _as_dict(response).get("data")
    items = _as_dict(data).get("networks")

    if not isinstance(items, list):
        raise ValueError("zoneNetworkOptions returned no networks collection")

    out: List[Tuple[int, str]] = []

    for item in cast(List[Any], items):
        item = _as_dict(item)
        group = item.get("isGroup")
        if group is True or (isinstance(group, str) and group.lower() == "true"):
            continue
        value = item.get("value") if item.get("value") is not None else item.get("id")
        text = str(value) if value is not None else ""
        network_id = _to_int(text[len("network-") :] if text.startswith("network-") else text)
        if network_id is None or network_id <= 0:
            continue
        out.append((network_id, str(item.get("name") or "")))

    return out


def network_label(network_id: int, name: str) -> str:
    return "network %d %s" % (network_id, json.dumps(name)) if name else "network %d" % network_id


def describe_pools(pools: List[Tuple[int, str]]) -> str:
    parts = ["%d %s" % (pool_id, json.dumps(name)) if name else str(pool_id) for pool_id, name in pools]

    return ("resource pool " if len(parts) == 1 else "resource pools ") + ", ".join(parts)


def _requested_by(facts: NetworkFacts, interfaces_option: str) -> str:
    if not facts.interfaces:
        return ""

    return " (%s)" % ", ".join("%s[%d].network_id" % (interfaces_option, index) for index in facts.interfaces)


def network_line(scope: Scope, facts: NetworkFacts, interfaces_option: str) -> Tuple[str, bool]:
    """One network's explanation, and whether it is a pool mismatch.

    The pool cases mirror the server's selectability query: a network is
    selectable for a pool when it belongs to that pool, is assigned to it --
    or belongs to no pool at all, so a pool-less network is never excluded by
    the pool and the line must not say it was.
    """
    label = network_label(facts.id, facts.name) + _requested_by(facts, interfaces_option)
    unusable = (
        "it is not of a type this layout's provision type can use, or it is not visible to the instance's group or tenant "
        "(check the network's type, group access and tenant permissions)."
    )

    if facts.lookup_failed and facts.lookup_status == 404:
        return label + " does not exist, or is not visible to this user.", False

    if facts.lookup_failed and facts.lookup_status:
        return "%s could not be read (HTTP %d)." % (label, facts.lookup_status), False

    if facts.lookup_failed:
        return label + " could not be read.", False

    if scope.cloud_id and facts.cloud_id and facts.cloud_id != scope.cloud_id:
        return "%s is in cloud %d; this instance targets cloud %d." % (label, facts.cloud_id, scope.cloud_id), False

    if facts.active is False:
        return label + " is inactive.", False

    if scope.pool_id and not facts.pools:
        return "%s belongs to no resource pool, which does not exclude it from resource pool %d; %s" % (label, scope.pool_id, unusable), False

    if scope.pool_id and all(pool[0] != scope.pool_id for pool in facts.pools):
        return "%s belongs to %s; this instance targets resource pool %d." % (label, describe_pools(facts.pools), scope.pool_id), True

    return label + " is in this cloud and active; " + unusable, False


def selectable_paragraph(scope: Scope, networks: List[Tuple[int, str]]) -> str:
    """Which networks Morpheus would accept for the scope, or that there are none.

    The list comes from the same query the validation ran, so an empty list
    is a fact about the pool, group and layout, not a lookup failure.
    """
    where = scope.describe()

    if not networks:
        return (
            "No network at all is selectable for this instance (%s), so no network interface can be provisioned with this "
            "combination; change the resource pool, group or layout. %s lists what is selectable for a given cloud, group, "
            "layout and resource pool." % (where, scope.api_call())
        )

    parts = [network_label(network_id, name) for network_id, name in networks[:MAX_LISTED]]

    if len(networks) > MAX_LISTED:
        parts.append("and %d more" % (len(networks) - MAX_LISTED))

    return "Networks Morpheus would accept for this instance (%s): %s. %s returns this list." % (where, ", ".join(parts), scope.api_call())


def message(scope: Scope, facts: List[NetworkFacts], selectable: Optional[List[Tuple[int, str]]], request: HintRequest) -> str:
    """The explanation; ``selectable`` None means the accepted networks are unknown."""
    lines = []
    pool_mismatch = False

    for f in facts:
        line, mismatch = network_line(scope, f, request.interfaces_option)
        pool_mismatch = pool_mismatch or mismatch
        lines.append("\n  - " + line)

    text = "Morpheus rejected a network interface because its network is not selectable for this instance's cloud, group and resource pool:\n"
    text += "".join(lines)

    if pool_mismatch:
        text += (
            "\n\nNetworks discovered on an HVM cluster are bound to that cluster's resource pool. Provision into the cluster's "
            "pool (the resource pool Morpheus created for the cluster, shown on the cluster in Infrastructure > Clusters; "
            "set %s to pool-<its id>)" % request.pool_option
        )
        if selectable is None:
            text += ", or choose a network that belongs to resource pool %d." % scope.pool_id
        elif not selectable:
            text += "."
        else:
            text += ", or choose one of the networks listed below."

    if selectable is not None:
        text += "\n\n" + selectable_paragraph(scope, selectable)

    return text


def invalid_network(body: Any, request: HintRequest, get_network: NetworkGetter, list_selectable: Optional[SelectableLister]) -> str:
    """The explanation of an "Invalid network" rejection, or "" when ``body`` is something else or nothing can be said.

    One network lookup per distinct requested network and at most one
    zoneNetworkOptions call. A failed network lookup is reported in its line;
    a failed option-source call leaves the accepted networks unknown; any
    other failure gives "" so the API's own error stands alone.
    """
    try:
        if not is_invalid_network(body):
            return ""

        ids = network_ids(request.interfaces)

        if not ids:
            return ""

        scope = Scope(request.cloud_id or 0, request.group_id or 0, request.layout_id or 0, resource_pool_id(request.config))
        facts: List[NetworkFacts] = []

        for network_id, positions in ids:
            network, status = get_network(network_id)
            f = facts_from_network(network_id, network) if network is not None else NetworkFacts(id=network_id, lookup_failed=True, lookup_status=status)
            f.interfaces = positions
            facts.append(f)

        return message(scope, facts, selectable_networks(scope, list_selectable), request)
    except Exception:  # noqa: BLE001 - an explanation must never replace the API's error
        return ""


def selectable_networks(scope: Scope, list_selectable: Optional[SelectableLister]) -> Optional[List[Tuple[int, str]]]:
    """The networks Morpheus would accept, or None when the question cannot be put reliably or the call fails.

    Without the cloud the source answers for every cloud, and without the
    layout it returns nothing; either would mislead.
    """
    if list_selectable is None or not scope.cloud_id or not scope.layout_id:
        return None

    try:
        return selectable_from_options(list_selectable(scope.query()))
    except Exception:  # noqa: BLE001 - unknown, not wrong
        return None
