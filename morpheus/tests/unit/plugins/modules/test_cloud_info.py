# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the cloud_info lookup module.

The lookups themselves (by id, by name, not found, the configuration round
trip) are deliberately not unit-tested against a simulated Morpheus: that only
proves the module against its own model of the appliance. They are covered by
the integration target (tests/integration/targets/cloud_info/), which runs
only against a live appliance.

What is here: the module against its generated schema, the provider's two
selector-validation tests (refused before any API call, so a live appliance
adds nothing), one pin per lookup rule the module codes around, and the
serialisation contract of the SDK configuration union it flattens.
"""

from __future__ import annotations

from typing import Any, Dict, Optional
from unittest import mock

from openapi import models as sdk_models

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cloud_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import cloud_info as cloud_info_module
from ansible_collections.hpe.morpheus.tests.unit import payloads


def list_clouds(*zones: Dict[str, Any], total: Optional[int] = None) -> sdk_models.ListCloudsResponse:
    return sdk_models.ListCloudsResponse.model_validate(
        {"zones": list(zones), "meta": {"size": len(zones), "total": len(zones) if total is None else total, "offset": 0, "max": 100}}
    )


def assert_no_call(sdk: mock.MagicMock) -> None:
    sdk.clouds.get_clouds.assert_not_called()
    sdk.clouds.list_clouds.assert_not_called()


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert cloud_info_module.RETURN.strip() == cloud_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped."""
    zone = payloads.get_cloud(7).zone
    assert zone is not None
    mapped = cloud_info_module.cloud_from_api(zone)

    assert set(cloud_info_gen.COMPUTED_FIELDS) == set(mapped.to_dict(omit_none=False))


# -- selectors (ported from the provider) ------------------------------------


def test_no_selector_is_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindCloudNoSearchAttrs (datasources/cloud/datasource_test.go:284-321)."""
    result = run_module(cloud_info_module.main, {})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    assert_no_call(sdk)


def test_id_and_name_are_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindCloudBothSearchAttrs (datasources/cloud/datasource_test.go:322-356)."""
    result = run_module(cloud_info_module.main, {"id": 1, "name": "vmware"})

    assert result["failed"]
    assert "mutually exclusive: id|name" in result["msg"]
    assert_no_call(sdk)


def test_blank_name_is_refused_before_any_call(sdk, run_module):
    result = run_module(cloud_info_module.main, {"name": ""})

    assert result["failed"]
    assert result["msg"] == "name must not be empty"
    assert_no_call(sdk)


# -- lookup rules --------------------------------------------------------------


def test_name_is_matched_case_insensitively(sdk, run_module):
    """The API's name filter is case-insensitive; every lookup module matches the same way."""
    sdk.clouds.list_clouds.return_value = list_clouds({"id": 7, "name": "VMware"})
    sdk.clouds.get_clouds.return_value = payloads.get_cloud(7, name="VMware")

    result = run_module(cloud_info_module.main, {"name": "vmware"})

    assert not result.get("failed"), result
    assert result["cloud"]["id"] == 7
    sdk.clouds.get_clouds.assert_called_once_with(id=7)


def test_more_matches_than_one_page_fail(sdk, run_module):
    sdk.clouds.list_clouds.return_value = list_clouds({"id": 7, "name": "vmware"}, total=101)

    result = run_module(cloud_info_module.main, {"name": "vmware"})

    assert result["failed"]
    assert "more than one page; use id to select one" in result["msg"]
    sdk.clouds.get_clouds.assert_not_called()


# -- SDK contract ----------------------------------------------------------------


class TestSDKContract:
    def test_typed_config_is_flattened_to_the_api_map(self):
        """The config union decodes to a typed variant; the module returns the
        API's camelCase map, undeclared keys included, and leaves the raw
        "off" a string."""
        raw = {"certificateProvider": "internal", "enableNetworkTypeSelection": "off", "applianceUrl": "https://somewhere.com", "undeclaredKey": "x"}
        zone = payloads.get_cloud(7, config=raw).zone
        assert zone is not None
        assert not isinstance(zone.config, dict), "the SDK no longer decodes this config as a typed variant; the pin is moot"

        config = cloud_info_module.config_map(zone)

        assert config is not None
        for key, value in raw.items():
            assert config[key] == value
        assert all("_" not in key for key in config)
