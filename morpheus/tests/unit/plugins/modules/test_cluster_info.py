# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the cluster_info lookup module.

The lookups themselves (by id, by name, not found) are deliberately not
unit-tested against a simulated Morpheus; the integration target
(tests/integration/targets/cluster_info/) covers them against a live
appliance.

What is here: the module against its generated schema, the provider's two
selector-validation tests (refused before any API call), one pin per lookup
rule the module codes around, and the SDK contract that makes the module read
the cluster as raw JSON.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from unittest import mock

import pytest
from openapi import models as sdk_models

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cluster_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import cluster_info as cluster_info_module
from ansible_collections.hpe.morpheus.tests.unit import payloads


@pytest.fixture
def get_calls(monkeypatch: pytest.MonkeyPatch) -> List[Any]:
    """Record the module's raw reads (request_json) and answer them with the canned cluster."""
    calls: List[Any] = []

    def request_json(self: MorpheusModule, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Any:
        calls.append((method, path))
        return {"cluster": payloads.cluster(id=int(path.rsplit("/", 1)[1]))}

    monkeypatch.setattr(MorpheusModule, "request_json", request_json)

    return calls


def assert_no_call(sdk: mock.MagicMock, get_calls: List[Any]) -> None:
    sdk.clusters.list_clusters.assert_not_called()
    assert get_calls == []


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert cluster_info_module.RETURN.strip() == cluster_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped."""
    mapped = cluster_info_module.cluster_from_api(payloads.cluster()).to_dict(omit_none=False)

    assert set(cluster_info_gen.COMPUTED_FIELDS) == set(mapped)
    assert set(cluster_info_gen.COMPUTED_FIELDS) - {"config", "integrations", "tenants"} >= set(cluster_info_module.SCALARS)


# -- selectors (ported from the provider) ------------------------------------


def test_no_selector_is_refused_before_any_call(sdk, run_module, get_calls):
    """TestAccMorpheusFindClusterNoSearchAttrs (datasources/cluster/datasource_test.go:208-240)."""
    result = run_module(cluster_info_module.main, {})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    assert_no_call(sdk, get_calls)


def test_id_and_name_are_refused_before_any_call(sdk, run_module, get_calls):
    """TestAccMorpheusFindClusterBothSearchAttrs (datasources/cluster/datasource_test.go:241-271)."""
    result = run_module(cluster_info_module.main, {"id": 1, "name": "Duck"})

    assert result["failed"]
    assert "mutually exclusive: id|name" in result["msg"]
    assert_no_call(sdk, get_calls)


def test_blank_name_is_refused_before_any_call(sdk, run_module, get_calls):
    result = run_module(cluster_info_module.main, {"name": " "})

    assert result["failed"]
    assert result["msg"] == "name must not be empty"
    assert_no_call(sdk, get_calls)


# -- lookup rules --------------------------------------------------------------


def test_more_matches_than_one_page_fail(sdk, run_module, get_calls):
    sdk.clusters.list_clusters.return_value = payloads.list_clusters({"id": 7, "name": "Duck"}, total=101)

    result = run_module(cluster_info_module.main, {"name": "Duck"})

    assert result["failed"]
    assert "more than one page; use id to select one" in result["msg"]
    assert get_calls == []


# -- SDK contract ----------------------------------------------------------------


class TestSDKContract:
    def test_get_cluster_model_rejects_a_fractional_used_cpu(self):
        """Why the module reads the cluster with request_json: the specification
        types workerStats.usedCpu as an integer, the API sends a number, and the
        generated model rejects a fraction. When a regenerated SDK accepts it,
        this fails: read through get_cluster again."""
        with pytest.raises(Exception):
            sdk_models.GetClusterResponse.model_validate({"cluster": payloads.cluster(workerStats={"usedCpu": 12.5})})

    def test_get_cluster_model_keeps_config(self):
        """The generated model keeps the free-form config (the specification declares
        it so since morpheus-openapi #418); the raw read is not for its sake."""
        response = sdk_models.GetClusterResponse.model_validate({"cluster": payloads.cluster()})
        assert response.cluster is not None

        assert response.cluster.config == payloads.CLUSTER["config"]

    def test_raw_config_is_returned_as_the_api_sent_it(self):
        mapped = cluster_info_module.cluster_from_api(payloads.cluster())

        assert mapped.config == payloads.CLUSTER["config"]
