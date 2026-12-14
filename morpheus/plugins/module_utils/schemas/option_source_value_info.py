# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Hand-written schema for the hpe.morpheus.option_source_value_info module.
#
# The provider's hpe_morpheus_option_source_value data source is itself
# hand-written and has no specs/ entry, so the schema generator has nothing to
# generate from. This file mirrors the Go schema in
# terraform-provider-hpe/morpheus/framework/datasources/optionsourcevalue
# (name, value, attributes) and optionsourcecommon.InputAttributes() (the
# inputs), in the same shape as the generated *_gen.py schemas so that
# MorpheusModule and the usual unit-test pins work unchanged. It is kept in
# step with the provider by hand.

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, cast

MODULE_NAME = "option_source_value_info"
SOURCE_NAME = "option_source_value"
KIND = "info"

# The accepted parameter_style values (optionsource.Styles()); absent means auto.
PARAMETER_STYLES: List[str] = ["auto", "top_level", "config"]

# Arguments accepted by the module.
ARGUMENT_SPEC: Dict[str, Any] = {
    "cloud_id": {"type": "int"},
    "collection": {"type": "str"},
    "credential_id": {"type": "int"},
    "group_id": {"type": "int"},
    "layout_id": {"type": "int"},
    "name": {"type": "str"},
    "parameter_style": {"type": "str", "choices": list(PARAMETER_STYLES)},
    "parameters": {"type": "dict"},
    "parent_id": {"type": "int"},
    "phrase": {"type": "str"},
    "plan_id": {"type": "int"},
    "pool_id": {"type": "str"},
    "provider_id": {"type": "int"},
    "provision_type_code": {"type": "str"},
    "provision_type_id": {"type": "int"},
    "server_group_id": {"type": "int"},
    "service_type": {"type": "str"},
    "source": {"type": "str", "required": True},
    "value": {"type": "str"},
}

# AnsibleModule relationship rules for the root-level arguments.
REQUIRED_IF: List[Any] = []
MUTUALLY_EXCLUSIVE: List[List[str]] = []
REQUIRED_ONE_OF: List[List[str]] = []
REQUIRED_BY: Dict[str, List[str]] = {}

# Attributes whose value is produced by the API.
COMPUTED_FIELDS: List[str] = ["attributes", "name", "value"]

# Attributes the API accepts but never returns.
WRITE_ONLY_FIELDS: List[str] = []

# Validation hints that have no argument_spec equivalent.
CONSTRAINTS: Dict[str, Dict[str, Any]] = {
    "source": {"min_length": 1},
}

# RETURN documentation for the option_source_value object. Ansible reads a
# module's RETURN from a literal string in the module file itself, so this
# cannot be imported into one: paste it into the module's RETURN block and
# refresh it when this schema changes.
RETURN_DOC = r'''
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


def argument_spec(extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Return a deep copy of ARGUMENT_SPEC, merged with ``extra`` if given."""
    spec = copy.deepcopy(ARGUMENT_SPEC)
    if extra:
        spec.update(copy.deepcopy(extra))
    return spec


def module_kwargs(*others: Dict[str, Any]) -> Dict[str, Any]:
    """Keyword arguments for ``AnsibleModule(**module_kwargs())``.

    Pass the ``module_kwargs()`` of other schemas to compose them; their
    arguments *and* relationship rules are merged into the result.
    """
    kwargs: Dict[str, Any] = {
        "argument_spec": argument_spec(),
        "required_if": [list(rule) for rule in REQUIRED_IF],
        "mutually_exclusive": [list(group) for group in MUTUALLY_EXCLUSIVE],
        "required_one_of": [list(group) for group in REQUIRED_ONE_OF],
        # The merge target for hand-written rules composed in below, such as
        # the connection arguments' username and password pair.
        "required_together": [],
        "required_by": {key: list(value) for key, value in REQUIRED_BY.items()},
    }
    for other in others:
        if "argument_spec" not in other:
            raise TypeError("module_kwargs() composes other schemas' module_kwargs(), not argument specs")
        kwargs["argument_spec"].update(copy.deepcopy(other["argument_spec"]))
        for rule in ("required_if", "mutually_exclusive", "required_one_of", "required_together"):
            kwargs[rule].extend(copy.deepcopy(other.get(rule, [])))
        for key, value in other.get("required_by", {}).items():
            merged = kwargs["required_by"].setdefault(key, [])
            merged.extend(item for item in value if item not in merged)
    return kwargs


def _to_plain(value: Any, omit_none: bool) -> Any:
    """Recursively convert dataclass models to plain dicts/lists."""
    if hasattr(value, "to_dict"):
        return value.to_dict(omit_none=omit_none)
    if isinstance(value, list):
        return [_to_plain(item, omit_none) for item in cast(List[Any], value)]
    if isinstance(value, dict):
        return {key: _to_plain(item, omit_none) for key, item in cast(Dict[str, Any], value).items()}
    return value


@dataclass
class OptionSourceValueModel:
    attributes: Optional[Dict[str, str]] = None
    name: Optional[str] = None
    value: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Optional[Dict[str, Any]]) -> OptionSourceValueModel:
        """Build the model from any dict keyed by attribute name."""
        if data is None:
            return cls()
        return cls(
            attributes=data.get("attributes"),
            name=data.get("name"),
            value=data.get("value"),
        )

    def to_dict(self, omit_none: bool = True) -> Dict[str, Any]:
        """Convert the model to a plain dict, dropping ``None`` by default."""
        out: Dict[str, Any] = {}
        if self.attributes is not None or not omit_none:
            out["attributes"] = _to_plain(self.attributes, omit_none)
        if self.name is not None or not omit_none:
            out["name"] = _to_plain(self.name, omit_none)
        if self.value is not None or not omit_none:
            out["value"] = _to_plain(self.value, omit_none)
        return out
