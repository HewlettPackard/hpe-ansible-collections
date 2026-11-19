# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""The schema of the hpe.morpheus.cluster_affinity_group_member module.

Hand-written, not generated: a membership is the pairing of a group and a
server that exists, not an object with a specification of its own -- the
provider's hpe_morpheus_cluster_affinity_group_member is hand-written for
the same reason. Shaped like the generated schemas so that MorpheusModule
composes it the same way, and named without the ``_gen`` suffix so that the
generator's --prune never touches it. The module returns the group the
membership belongs to, so its RETURN_DOC is the group's.
"""

from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cluster_affinity_group_gen

MODULE_NAME = "cluster_affinity_group_member"
SOURCE_NAME = "cluster_affinity_group_member"
KIND = "resource"

# Arguments accepted by the module.
ARGUMENT_SPEC: Dict[str, Any] = {
    "cluster_id": {"type": "int", "required": True},
    "affinity_group_id": {"type": "int"},
    "affinity_group_name": {"type": "str"},
    "server_ids": {"type": "list", "elements": "int", "required": True},
    "state": {"type": "str", "default": "present", "choices": ["present", "absent"]},
}

# AnsibleModule relationship rules for the root-level arguments.
REQUIRED_IF: List[Any] = []
MUTUALLY_EXCLUSIVE: List[List[str]] = [["affinity_group_id", "affinity_group_name"]]
REQUIRED_ONE_OF: List[List[str]] = [["affinity_group_id", "affinity_group_name"]]
REQUIRED_BY: Dict[str, List[str]] = {}

# A membership is never created with defaults or requirements of its own:
# the group exists, the servers are named, and the task adds or removes.
CREATE_REQUIRED: List[str] = []
CREATE_REQUIRED_ONE_OF: List[List[str]] = []
CREATE_DEFAULTS: Dict[str, Any] = {}
IMMUTABLE_FIELDS: List[str] = []
COMPUTED_FIELDS: List[str] = []
WRITE_ONLY_FIELDS: List[str] = []
CONSTRAINTS: Dict[str, Dict[str, Any]] = {}

# The module returns the group, as the group module does -- with one
# description of its own. The group's RETURN_DOC describes ``servers`` as the
# group module's option (set it to own the membership); here the membership
# is managed one server at a time with server_ids, so ``servers`` is read-only
# and says so. A textual substitution on the generated document, as
# module_utils have no YAML parser; a unit test holds the two documents equal
# but for this description.
SERVERS_RETURN_DESCRIPTION = """        - >-
          The compute servers in the affinity group, as the API reports them after the task.
          Read-only here: this module adds and removes members one server at a time with
          server_ids. To own the whole membership instead, set the servers option of
          hpe.morpheus.cluster_affinity_group (never both on one group)."""


def _group_return_doc() -> str:
    doc = cluster_affinity_group_gen.RETURN_DOC
    head, sep, rest = doc.partition("\n    servers:\n      description:\n")
    if not sep:
        return doc
    dummy, tail_sep, tail = rest.partition("\n      returned:")
    if not tail_sep:
        return doc
    return head + sep + SERVERS_RETURN_DESCRIPTION + tail_sep + tail


RETURN_DOC = _group_return_doc()


def argument_spec(extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Return a deep copy of ARGUMENT_SPEC, merged with ``extra`` if given."""
    spec = copy.deepcopy(ARGUMENT_SPEC)
    if extra:
        spec.update(copy.deepcopy(extra))
    return spec


def module_kwargs(*others: Dict[str, Any]) -> Dict[str, Any]:
    """Keyword arguments for ``AnsibleModule(**module_kwargs())``, composed as the generated schemas compose them."""
    kwargs: Dict[str, Any] = {
        "argument_spec": argument_spec(),
        "required_if": [list(rule) for rule in REQUIRED_IF],
        "mutually_exclusive": [list(group) for group in MUTUALLY_EXCLUSIVE],
        "required_one_of": [list(group) for group in REQUIRED_ONE_OF],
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
