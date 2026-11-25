# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""How a module tells an omitted argument from a null (module_utils/morpheus.py).

A clearable attribute is cleared by setting its argument to null in the
task, and left alone by omitting the argument. Ansible hands the module both
as None in ``params``; the raw task arguments tell them apart. These tests
pin raw_params(), given(), is_given(), clears(), supplied(), clear_lists()
and refuse_zero() on a real argument spec, through the same mechanism
Ansible runs a module with (the arguments serialised as ANSIBLE_MODULE_ARGS),
and the fallback when the raw arguments cannot be read.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Dict, List
from unittest import mock

import pytest
from ansible.module_utils import basic
from ansible.module_utils.testing import patch_module_args

from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus as morpheus_utils
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.tests.unit.payloads import BASE_URL, TOKEN

AUTH_ARGS = {"api_url": BASE_URL, "api_token": TOKEN}

ARGUMENT_SPEC: Dict[str, Any] = {
    "name": {"type": "str"},
    "code": {"type": "str"},
    "port": {"type": "int"},
    "count": {"type": "int"},
    "enabled": {"type": "bool"},
    "labels": {"type": "list", "elements": "str"},
    "persona": {"type": "str", "choices": [None, "api", "standard"]},
    "block": {"type": "dict", "options": {"mode": {"type": "str", "default": "all"}, "size": {"type": "int"}}},
}


class Schema:
    """Stands in for a generated schema module: the argument spec and the rule merger."""

    @staticmethod
    def module_kwargs(extra: Dict[str, Any]) -> Dict[str, Any]:
        spec = dict(ARGUMENT_SPEC)
        spec.update(extra.pop("argument_spec"))

        return {"argument_spec": spec, "required_by": {}, **extra}


class Failed(Exception):
    """fail_json() called: the module would have exited with these arguments."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(kwargs.get("msg"))
        self.kwargs = kwargs


def fail_json(self: Any, **kwargs: Any) -> None:
    raise Failed(**kwargs)


def build_with(module_args: Dict[str, Any]) -> MorpheusModule:
    """A MorpheusModule run with exactly ``module_args`` as the task's arguments."""
    with patch_module_args(module_args), mock.patch.object(basic.AnsibleModule, "fail_json", fail_json):
        module = MorpheusModule(Schema)

        # Read while the arguments are in place, as a module does.
        module.raw_params()

    return module


def build(args: Dict[str, Any]) -> MorpheusModule:
    """build_with() plus the connection arguments."""
    module_args = dict(AUTH_ARGS)
    module_args.update(args)

    return build_with(module_args)


def test_a_null_argument_is_given_and_clears():
    module = build({"name": "x", "code": None, "port": None, "labels": None, "persona": None, "enabled": None})

    for name in ("code", "port", "labels", "persona", "enabled"):
        assert module.params[name] is None
        assert module.is_given(name)
        assert module.clears(name)
        assert module.given(name) is None


def test_an_omitted_argument_is_neither_given_nor_a_clear():
    module = build({"name": "x"})

    for name in ("code", "port", "labels", "persona", "enabled"):
        assert module.params[name] is None
        assert not module.is_given(name)
        assert not module.clears(name)
        assert module.given(name) is None


def test_a_value_is_given_and_never_a_clear():
    """The old sentinels included: "", 0 and [] are values to these helpers."""
    module = build({"name": "x", "code": "", "port": 0, "count": 7, "labels": [], "persona": "api", "enabled": False})

    for name, value in (("code", ""), ("port", 0), ("count", 7), ("labels", []), ("persona", "api"), ("enabled", False)):
        assert module.params[name] == value
        assert module.is_given(name)
        assert not module.clears(name)
        assert module.given(name) == value


def test_given_params_are_the_raw_arguments_and_fall_back_to_the_valued_ones():
    module = build({"name": "x", "code": None, "port": 0})

    given = module.given_params()
    assert {k: given[k] for k in ("name", "code", "port")} == {"name": "x", "code": None, "port": 0}
    assert "count" not in given
    assert "api_url" in given

    module._raw_params = None  # pylint: disable=protected-access
    fallback = module.given_params()
    assert {k: fallback[k] for k in ("name", "port")} == {"name": "x", "port": 0}
    assert "code" not in fallback and "count" not in fallback


def test_given_params_fallback_drops_the_sub_options_ansible_left_at_none():
    module = build({"name": "x", "block": {"size": 3}})

    assert module.given_params()["block"] == {"size": 3}

    module._raw_params = None  # pylint: disable=protected-access
    assert module.params["block"] == {"mode": "all", "size": 3}
    assert module.given_params()["block"] == {"mode": "all", "size": 3}

    module.params["block"]["size"] = None
    assert module.given_params()["block"] == {"mode": "all"}


def test_a_connection_argument_from_the_environment_is_not_given():
    """fallback fills params from the environment; the task did not give it."""
    with mock.patch.dict("os.environ", {"MORPHEUS_API_URL": "https://env.test", "MORPHEUS_API_TOKEN": "t"}):
        module = build_with({"name": "x"})

    assert module.params["api_url"] == "https://env.test"
    assert not module.is_given("api_url")
    assert module.given("api_url") is None


def test_supplied_applies_a_value_always_and_a_null_only_when_clearable():
    module = build({"name": "x", "code": None, "port": 0, "enabled": None})

    assert module.supplied("name")
    assert module.supplied("port")
    assert module.supplied("port", clearable=True)

    # A null on a clearable attribute is a clear to apply; on any other it
    # leaves the attribute alone, like an omitted argument.
    assert module.supplied("code", clearable=True)
    assert not module.supplied("code")
    assert module.supplied("enabled", clearable=True)
    assert not module.supplied("enabled")

    # An omitted argument is never supplied, clearable or not.
    assert not module.supplied("count")
    assert not module.supplied("count", clearable=True)


def test_a_null_choice_passes_argument_validation():
    """A clearable attribute with choices admits the null only if the spec lists None: this one does."""
    module = build({"name": "x", "persona": None})

    assert module.clears("persona")

    with pytest.raises(Failed) as failed:
        build({"name": "x", "persona": "nope"})

    assert "value of persona must be one of" in str(failed.value)


def test_clear_lists_empties_the_lists_given_as_null_only():
    module = build({"name": "x", "labels": None})
    desired = SimpleNamespace(labels=None, other=None)

    module.clear_lists(desired, ["labels", "other"])

    assert desired.labels == []
    assert desired.other is None


def test_refuse_zero_fails_on_a_zero_and_passes_everything_else():
    module = build({"name": "x", "port": 0, "count": 0, "enabled": False})

    with mock.patch.object(basic.AnsibleModule, "fail_json", fail_json):
        # Only the names listed are checked; a false boolean is not a zero,
        # and neither is an omitted argument.
        module.refuse_zero(["enabled", "name", "code"])

        with pytest.raises(Failed) as failed:
            module.refuse_zero(["port", "count", "code"])

    assert str(failed.value) == (
        "port cannot be 0: Morpheus would store 0, not clear it; set it to null to clear it; "
        "count cannot be 0: Morpheus would store 0, not clear it; set it to null to clear it"
    )


def test_a_nested_block_is_read_raw():
    """given() shows the sub-options the task set; params has the default filled in."""
    module = build({"name": "x", "block": {"size": 3}})

    assert module.params["block"] == {"mode": "all", "size": 3}
    assert module.given("block") == {"size": 3}


def test_without_the_raw_arguments_a_null_reads_as_omitted_with_one_warning():
    """The fallback when _load_params() cannot be read: params decide, a null is left unapplied, the module warns once."""
    module = build({"name": "x", "code": None, "port": 0})
    module._raw_params = morpheus_utils._RAW_PARAMS_UNREAD  # pylint: disable=protected-access
    warnings: List[str] = []

    with mock.patch.object(basic, "_load_params", side_effect=RuntimeError("gone")), mock.patch.object(module, "warn", warnings.append):
        assert module.raw_params() is None
        assert module.given("name") == "x"
        assert module.given("code") is None
        assert module.is_given("name")
        assert module.is_given("port")
        assert not module.is_given("code")
        assert not module.clears("code")
        assert not module.supplied("code", clearable=True)
        assert module.supplied("port")
        assert module.raw_params() is None

    assert warnings == [MorpheusModule.RAW_PARAMS_UNAVAILABLE]


def test_without_the_raw_arguments_a_block_reads_without_the_sub_options_left_at_none():
    """The fallback for a nested block: params less the sub-options Ansible
    left at None, so that none of them reads as a null the task gave -- the
    cloud and network modules judge a sub-option's clear by its key being
    present in the block given() returns. The defaults params fills in stay,
    as the warning says.
    """
    module = build({"name": "x", "block": {"size": 3}})
    module._raw_params = None  # pylint: disable=protected-access

    assert module.params["block"] == {"mode": "all", "size": 3}
    assert module.given("block") == {"mode": "all", "size": 3}

    module.params["block"]["size"] = None
    assert module.given("block") == {"mode": "all"}
    assert module.given("block") == module.given_params()["block"]
