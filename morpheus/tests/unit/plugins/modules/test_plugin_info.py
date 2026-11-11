# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the plugin_info lookup module.

The lookups against the appliance (by code, by id, not found) are the
integration target's (tests/integration/targets/plugin_info/). What is here:
the module against its generated schema, the provider's selector-validation
tests (refused before any API call, so a live appliance adds nothing), the
boolean rule, and the pin that plugin and plugin_info report a plugin alike.
"""

from __future__ import annotations

from unittest import mock

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import plugin_gen, plugin_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import plugin as plugin_module
from ansible_collections.hpe.morpheus.plugins.modules import plugin_info as plugin_info_module
from ansible_collections.hpe.morpheus.tests.unit import payloads


def assert_no_call(sdk: mock.MagicMock, request_json: mock.MagicMock) -> None:
    sdk.plugins.list_plugins.assert_not_called()
    request_json.assert_not_called()


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert plugin_info_module.RETURN.strip() == plugin_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped."""
    mapped = plugin_info_module.plugin_from_api(payloads.plugin())

    assert set(plugin_info_gen.COMPUTED_FIELDS) == set(mapped)
    # The canned payload sets every attribute, so each one is really mapped.
    assert [field for field, value in mapped.items() if value is None] == []


def test_booleans_are_true_or_false_never_null():
    booleans = ["enabled", "has_valid_update", "is_prepackaged", "valid"]
    payload = {key: value for key, value in payloads.plugin().items() if key not in ("enabled", "hasValidUpdate", "isPrepackaged", "valid")}

    mapped = plugin_info_module.plugin_from_api(payload)

    assert {name: mapped[name] for name in booleans} == {name: False for name in booleans}
    assert plugin_info_module.plugin_from_api(payloads.plugin(enabled=None))["enabled"] is False


def test_plugin_and_plugin_info_report_a_plugin_alike():
    """Both map the GET through morpheus_plugin; plugin adds only its jar arguments."""
    api = payloads.plugin()
    from_plugin = plugin_module.plugin_from_api(api, None, {})
    jar_fields = set(plugin_gen.PluginModel.__dataclass_fields__) - set(plugin_info_gen.COMPUTED_FIELDS)

    assert jar_fields == {"jar_path", "jar_url", "jar_sha256"}
    assert {k: v for k, v in from_plugin.items() if k not in jar_fields} == plugin_info_module.plugin_from_api(api)


def test_config_masked_secret_kept_hash_companion_dropped():
    """The API returns a secret masked plus its <key>Hash HMAC; the mask is reported, the HMAC is not."""
    mapped = plugin_info_module.plugin_from_api(payloads.plugin())

    assert mapped["config"] == {"url": "https://ipam", "password": "************"}
    assert [p["type"] for p in mapped["providers"]] == ["DNS", "IPAM"]


# -- selectors -----------------------------------------------------------------


def test_no_selector_is_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusPluginDataSourceNoSearchAttrs (datasources/plugin/datasource_test.go:180)."""
    with mock.patch.object(MorpheusModule, "request_json") as request_json:
        result = run_module(plugin_info_module.main, {})

    assert result["failed"]
    assert "one of the following is required: id, code" in result["msg"]
    assert_no_call(sdk, request_json)


def test_id_and_code_are_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusPluginDataSourceConflict (datasources/plugin/datasource_test.go:148)."""
    with mock.patch.object(MorpheusModule, "request_json") as request_json:
        result = run_module(plugin_info_module.main, {"id": 1, "code": "morpheus-infoblox-plugin"})

    assert result["failed"]
    assert "mutually exclusive: code|id" in result["msg"]
    assert_no_call(sdk, request_json)


def test_blank_code_is_refused_before_any_call(sdk, run_module):
    """find_one names the selector it was given: a blank code, not a blank name."""
    with mock.patch.object(MorpheusModule, "request_json") as request_json:
        result = run_module(plugin_info_module.main, {"code": "  "})

    assert result["failed"]
    assert result["msg"] == "code must not be empty"
    assert_no_call(sdk, request_json)
