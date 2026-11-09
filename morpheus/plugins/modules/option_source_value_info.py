#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: option_source_value_info
short_description: Look up exactly one value of a Morpheus option source
version_added: 0.1.0
description:
  - Morpheus option sources are the lookups behind the UI's dropdowns (the
    resource pools and networks the provisioning wizard offers, an SCVMM
    library share, the members of a select list), served at
    C(GET /api/options/{source}).
  - Reads one option source, keeps the values matching O(name) and/or O(value)
    exactly, and returns the single match.
  - The task fails when no value matches (the failure lists what the source did
    return, or says which provisioning context is missing) and when several
    match (the failure lists them; narrow the result with O(name) or O(value)).
  - Nothing is ever changed, so the task always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.option_source_value_info
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - Unlike the other modules, the option documentation (the
    C(hpe.morpheus.option_source_value_info) fragment), the argument spec and
    the RETURN block are hand-written, not generated. The provider's
    C(hpe_morpheus_option_source_value) data source this module ports is itself
    hand-written and has no specification entry to generate from; they are kept
    in step with it by hand.
  - The option sources are read with a raw request rather than a generated SDK
    operation, which can neither send query parameters to C(/api/options/{source})
    nor reach C(/api/options/{service_type}/{source}).
  - The value is returned as the source reports it; only header rows (option
    group labels) are dropped.
  - Unlike the Terraform data source, the module does not carry the catalogue of
    option sources known for a Morpheus release, so it does not warn about an
    unknown source name or a missing O(service_type) before the call. Morpheus
    answers both, and a source given missing or malformed parameters, with the
    same generic server error (HTTP 500); the task failure then names those
    three likely causes and the parameters sent.
  - In check mode the lookup still runs, since it changes nothing.
'''

EXAMPLES = r'''
- name: The resource pool of an HVM cluster, by cluster name
  hpe.morpheus.option_source_value_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    source: zonePools
    cloud_id: 1
    layout_id: 1193
    name: Duck
  register: pool

- name: A network of the cloud, from the object-shaped zoneNetworkOptions source
  hpe.morpheus.option_source_value_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    source: zoneNetworkOptions
    cloud_id: 1
    layout_id: 1193
    pool_id: "{{ pool.option_source_value.value }}"
    collection: networks
    name: Management

- name: An SCVMM library share, through the service-specific path
  hpe.morpheus.option_source_value_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    source: scvmmLibraryShares
    service_type: scvmm
    credential_id: 12
    name: MSSCVMMLibrary
'''

# Hand-written; identical to schemas.option_source_value_info.RETURN_DOC (a
# unit test keeps them in step). ansible-doc only reads string literals, so it
# cannot be referenced from the schema.
RETURN = r'''
option_source_value:
  description:
    - The one value of the option source that matched.
  returned: success
  type: dict
  contains:
    attributes:
      description:
        - Every other key the source returned for the option, as strings (numbers
          and booleans in their textual form, nested objects as JSON).
          Source-specific, for example C(zonePools) returns C(providerType) and
          C(type), C(zoneNetworkOptions) returns C(dhcpServer) and C(pool).
      returned: success
      type: dict
    name:
      description:
        - The display label.
      returned: success
      type: str
    value:
      description:
        - The value to use in configuration, the source's C(value), or its
          C(id) when it has no C(value) (as C(zoneNetworkOptions) items do).
          Already in the form the API takes on input, for example C(pool-2).
      returned: success
      type: str
'''

import json
from typing import Any, Dict, List, Optional, Tuple, cast
from urllib.parse import quote, urlencode

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import option_source_value_info as schema

OptionSourceValueModel = schema.OptionSourceValueModel

# At most this many candidates are listed in a failure (the provider's candidateLimit).
CANDIDATE_LIMIT = 10

# The text Morpheus returns for an unhandled failure inside a source
# (optionsource.gasket): the same for an unknown source name and for a source
# given missing or malformed parameters.
GASKET = "threw a gasket"

# The typed arguments and the parameter keys each sets, in the provider's
# order (optionsource.typedKeys and the entries list of MergeParameters).
# Where sources read the same thing under more than one name, the argument is
# sent under every name.
TYPED_KEYS: List[Tuple[str, List[str]]] = [
    ("cloud_id", ["zoneId", "cloudId"]),
    ("phrase", ["phrase"]),
    ("parent_id", ["parentId", "parentid"]),
    ("credential_id", ["credential.type"]),
    ("group_id", ["groupId", "siteId"]),
    ("layout_id", ["layoutId"]),
    ("provision_type_code", ["provisionTypeCode", "provisionType"]),
    ("provision_type_id", ["provisionTypeId"]),
    ("pool_id", ["poolId"]),
    ("plan_id", ["planId"]),
    ("server_group_id", ["serverGroupId"]),
    ("provider_id", ["providerId"]),
]

# The parameters the server sets itself on every option-source call,
# discarding what the caller sent (OptionSourceService.getOptionSourceParams).
SERVER_SET_KEYS: List[str] = [
    "accountId",
    "user",
    "currentUser",
    "currentUserEmail",
    "currentUsername",
    "jsonPayload",
    "serviceType",
    "namespace",
    "requestSourceType",
]

# Sources that answer with an empty list, not an error, when the parameters
# that give them a provisioning context are absent (optionsource/hints.go:
# a curated table of observed behaviour, not a validator).
CONTEXT_HINTS: Dict[str, Tuple[List[str], str]] = {
    "zonePools": (
        ["layoutId", "provisionTypeCode", "provisionType", "provisionTypeId"],
        "set layout_id or provision_type_code in addition to cloud_id",
    ),
    "zoneNetworkOptions": (
        ["layoutId", "provisionType", "provisionTypeId", "provisionTypeCode"],
        "set layout_id or provision_type_code in addition to cloud_id (and pool_id to scope to a resource pool)",
    ),
}


class OptionSourceError(Exception):
    """A request that cannot be built, or a response that cannot be read as asked."""


# -- the request ----------------------------------------------------------------


def parameter_text(value: Any) -> str:
    """A parameters value as the string sent (Terraform's map(string) coerces the same way)."""
    if isinstance(value, bool):
        return "true" if value else "false"

    return str(value)


def merge_parameters(parameters: Optional[Dict[str, Any]], typed: Dict[str, Any]) -> Dict[str, str]:
    """Combine the free-form parameters with the typed arguments (optionsource.MergeParameters).

    A key given both ways is an error rather than a silent precedence rule: the
    two spellings are equivalent, so a conflict is always a mistake.
    """
    out = {key: parameter_text(value) for key, value in (parameters or {}).items()}

    for argument, keys in TYPED_KEYS:
        value = typed.get(argument)

        if value is None:
            continue

        for key in keys:
            if key in out:
                raise OptionSourceError('parameter "%s" is set both by %s and in parameters ("%s"); use one' % (key, argument, out[key]))

            out[key] = parameter_text(value)

    return out


def server_set_parameters(params: Dict[str, str]) -> List[str]:
    """The keys of params the server replaces with its own values, in a stable order."""
    return [key for key in SERVER_SET_KEYS if key in params]


def server_set_advice(key: str) -> str:
    if key == "accountId":
        return (
            "Morpheus sets accountId to the authenticated user's tenant on every option-source call and "
            "discards the value supplied, so this source is read for the caller's tenant. To read it as "
            "another tenant, authenticate as a user of that tenant."
        )

    return "Morpheus sets %s itself on every option-source call and discards the value supplied; it has no effect here." % key


def path_escape(segment: str) -> str:
    """Escape one path segment as Go's url.PathEscape does (the provider's request path).

    Letters, digits and -_.~ pass through, as do $&+:=@; everything else,
    including the segment-significant / ; , ? and the RFC 2396 marks !*'(),
    is percent-encoded.
    """
    return quote(segment, safe="$&+:=@")


def request_path(source: str, service_type: Optional[str]) -> str:
    if service_type:
        return "/api/options/%s/%s" % (path_escape(service_type), path_escape(source))

    return "/api/options/%s" % path_escape(source)


def request_query(params: Dict[str, str], style: Optional[str]) -> List[Tuple[str, str]]:
    """The query pairs for the parameters, per style, sorted by key (Go's url.Values.Encode).

    Morpheus reads a parameter either top-level or as config[<key>], and one in
    the wrong place is silently ignored, so ``auto`` sends it in both.
    """
    style = style or "auto"
    pairs: List[Tuple[str, str]] = []

    for key, value in params.items():
        if style in ("auto", "top_level"):
            pairs.append((key, value))

        if style in ("auto", "config"):
            pairs.append(("config[%s]" % key, value))

    return sorted(pairs)


def describe_parameters(params: Dict[str, str]) -> str:
    if not params:
        return "(none)"

    return ", ".join("%s=%s" % (key, params[key]) for key in sorted(params))


# -- the response ---------------------------------------------------------------


def stringify(raw: Any) -> Optional[str]:
    """A decoded JSON value as the string returned; None has none."""
    if raw is None:
        return None

    if isinstance(raw, str):
        return raw

    if isinstance(raw, bool):
        return "true" if raw else "false"

    if isinstance(raw, (int, float)):
        return str(raw)

    return json.dumps(raw, separators=(",", ":"), sort_keys=True)


def is_header_row(item: Dict[str, Any]) -> bool:
    """An option-group label the UI shows (isGroup: true), not an option."""
    group = item.get("isGroup")

    if isinstance(group, bool):
        return group

    return isinstance(group, str) and group.lower() == "true"


def value_from_object(item: Dict[str, Any]) -> Dict[str, Any]:
    """One option: its value is "value", else "id" (also kept in attributes)."""
    value = stringify(item.get("value"))

    if value is None:
        value = stringify(item.get("id"))

    attributes: Dict[str, str] = {}

    for key, raw in item.items():
        if key in ("name", "value"):
            continue

        text = stringify(raw)

        if text is not None:
            attributes[key] = text

    return {"name": stringify(item.get("name")) or "", "value": value or "", "attributes": attributes}


def parse_array(items: List[Any]) -> List[Dict[str, Any]]:
    values: List[Dict[str, Any]] = []

    for item in items:
        if isinstance(item, str):
            values.append({"name": item, "value": item, "attributes": {}})
        elif isinstance(item, dict):
            option = cast(Dict[str, Any], item)

            if not is_header_row(option):
                values.append(value_from_object(option))
        # Numbers, booleans and nested lists are not options.

    return values


def parse_data(source: str, data: Any, collection: Optional[str]) -> List[Dict[str, Any]]:
    """Turn a source's ``data`` into values (optionsource/parse.go).

    An array is a list of options. An object is a set of lists, of which
    ``collection`` names the one to read, so an object-shaped source never
    yields a silent empty result.
    """
    if data is None:
        if collection:
            raise OptionSourceError('option source "%s" has no list named "%s"; the lists available are: ' % (source, collection))

        return []

    if isinstance(data, list):
        if collection:
            raise OptionSourceError('option source "%s" returns a list, so collection "%s" does not apply; remove it' % (source, collection))

        return parse_array(cast(List[Any], data))

    if isinstance(data, dict):
        members = cast(Dict[str, Any], data)
        available = sorted(key for key, member in members.items() if isinstance(member, list))

        if not collection:
            raise OptionSourceError(
                'option source "%s" returns an object, not a list; set collection to one of: %s' % (source, ", ".join(available))
            )

        if collection not in available:
            raise OptionSourceError(
                'option source "%s" has no list named "%s"; the lists available are: %s' % (source, collection, ", ".join(available))
            )

        return parse_array(cast(List[Any], members[collection]))

    raise OptionSourceError('option source "%s": unexpected response data: %s' % (source, json.dumps(data)[:200]))


# -- the result -------------------------------------------------------------------


def missing_context_hint(source: str, params: Dict[str, str]) -> str:
    """Advice for a source that returned nothing for want of its provisioning context, else ""."""
    hint = CONTEXT_HINTS.get(source)

    if hint is None:
        return ""

    keys, advice = hint

    if any(params.get(key) for key in keys):
        return ""

    return "%s requires a provisioning context: %s. Without one the server returns an empty list rather than an error." % (source, advice)


def describe_candidates(values: List[Dict[str, Any]], limit: int = CANDIDATE_LIMIT) -> str:
    names = sorted(
        "%s (%s)" % (value["name"], value["value"]) if value["name"] and value["name"] != value["value"] else value["value"]
        for value in values
    )

    if len(names) > limit:
        names = names[:limit] + ["… and %d more" % (len(names) - limit)]

    return "\n    ".join(names)


def no_match_detail(source: str, params: Dict[str, str], values: List[Dict[str, Any]], name: Optional[str], value: Optional[str]) -> str:
    if not values:
        hint = missing_context_hint(source, params)

        if hint:
            return "The source returned no values. " + hint

        return "The source returned no values. Parameters sent: %s." % describe_parameters(params)

    criteria = []

    if name is not None:
        criteria.append('name "%s"' % name)

    if value is not None:
        criteria.append('value "%s"' % value)

    return "None of the %d values the source returned has %s. The values are:\n    %s" % (
        len(values),
        " and ".join(criteria),
        describe_candidates(values),
    )


def select(source: str, params: Dict[str, str], values: List[Dict[str, Any]], name: Optional[str], value: Optional[str]) -> Dict[str, Any]:
    """The one value matching name and value exactly; OptionSourceError for none or several."""
    matches = [entry for entry in values if (name is None or entry["name"] == name) and (value is None or entry["value"] == value)]

    if not matches:
        raise OptionSourceError('no match for option source "%s": %s' % (source, no_match_detail(source, params, values, name, value)))

    if len(matches) > 1:
        raise OptionSourceError(
            'multiple matches for option source "%s": Expected exactly one value, found %d:\n    %s\n\nNarrow the result with name or value.'
            % (source, len(matches), describe_candidates(matches))
        )

    return matches[0]


def main() -> None:
    module = MorpheusModule(schema, supports_check_mode=True)
    params = module.params

    source = params["source"]

    if not source or not source.strip():
        module.fail_json(msg="source must not be empty")

    try:
        merged = merge_parameters(params.get("parameters"), params)
    except OptionSourceError as err:
        module.fail_json(msg="conflicting parameters: %s" % err)

    # Not an error -- the call succeeds -- but silently not what was asked.
    for key in server_set_parameters(merged):
        module.warn("parameter %s is set by the server: %s" % (key, server_set_advice(key)))

    path = request_path(source, params.get("service_type"))
    query = request_query(merged, params.get("parameter_style"))
    request_line = "GET %s%s" % (path, "?" + urlencode(query) if query else "")
    what = "reading option source %r (%s)" % (source, request_line)

    try:
        body = module.request_json("GET", path, query=query)
    except Exception as err:  # noqa: BLE001 - anything is re-raised through api_call below
        # Morpheus answers an unknown source name, a source defined only under
        # a service type called without it, and a source given missing or
        # malformed parameters with the same unhandled-failure 500, so the
        # response alone cannot tell them apart; say so, as the provider does.
        # (The provider's catalogue of known sources narrows it further; the
        # module does not carry the catalogue.)
        if MorpheusModule.is_api_error(err) and GASKET in str(module.describe_api_error(err)):
            what += (
                ". Morpheus returns this for an unknown source name, for a source defined only under a "
                "service_type and called without it, and for a source whose parameters are missing or "
                "malformed alike; parameters sent: %s" % describe_parameters(merged)
            )

        with module.api_call(what):
            raise

    if not isinstance(body, dict):
        module.fail_json(msg='option source "%s": the response is not the usual envelope. Request: %s' % (source, request_line))

    envelope = cast(Dict[str, Any], body)

    if envelope.get("success") is False:
        module.fail_json(msg='option source "%s" failed (%s). Request: %s' % (source, envelope.get("msg") or "no message", request_line))

    try:
        values = parse_data(source, envelope.get("data"), params.get("collection"))
        match = select(source, merged, values, params.get("name"), params.get("value"))
    except OptionSourceError as err:
        module.fail_json(msg=str(err))

    result = OptionSourceValueModel.from_dict(match)

    module.exit_json(changed=False, option_source_value=result.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
