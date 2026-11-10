# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the datastore_info lookup module.

The lookups themselves (by id, by name, scoped to a cluster, not found, the
membership check) are deliberately not unit-tested against a simulated
Morpheus: they are covered by the integration target
(tests/integration/targets/datastore_info/), which runs only against a live
appliance.

What is here: the module against its generated schema, the provider's two
selector-validation tests (refused before any API call), the selector rules
the generated schema lacks, one pin per lookup rule -- the module's match_one
is its own copy of find_one's guard (a blank name, the case-insensitive
match, the one-page guard, same-name datastores with and without cluster_id,
an entry without an id), so the pins the other lookups get from
morpheus_lookup's do not cover it -- and one pin per API quirk the module
codes around: the single-read 404 fallback, the cluster listing's 404, the
typed configuration blocks, an association the appliance does not report,
a failed owner read, and the membership check by id doubling as the owner's
read of a datastore in its own cluster.
"""

from __future__ import annotations

from typing import Any
from unittest import mock

import pytest

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import datastore_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import datastore_info as datastore_info_module
from ansible_collections.hpe.morpheus.tests.unit import payloads


def assert_no_call(sdk: mock.MagicMock, request_json: Any) -> None:
    assert request_json.calls == []
    sdk.clusters.list_cluster_datastores.assert_not_called()
    sdk.clusters.get_cluster_datastore.assert_not_called()


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert datastore_info_module.RETURN.strip() == datastore_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped.

    A datastore carrying every attribute maps to a value for each computed
    field, except the typed blocks its type does not select.
    """
    raw = payloads.datastore(
        datastoreType={"id": 7, "code": "hpedatastore-alletra-mp"},
        config={"enableransomware": "true", "protocolType": "iscsi", "volume": "v1"},
        code="ds",
        statusMessage="ok",
        externalId="uuid",
        externalType="netfs",
        externalPath="/mnt",
        heartbeatTarget=False,
        allowProvision=True,
        allowWrite=True,
        allowRead=True,
        drsEnabled=False,
        defaultStore=False,
        zonePool={"id": 5},
        storageServer={"id": 6},
        datastores=[{"id": 13, "name": "member"}],
    )
    owner = {
        "tenants": [{"id": 1, "defaultStore": False, "defaultTarget": False}],
        "resourcePermissions": {"sites": [{"id": 2, "name": "g", "default": False}]},
    }

    mapped = datastore_info_module.datastore_from_api(raw, owner).to_dict(omit_none=False)

    unselected = {"config_nfs", "config_gfs2", "config_alletramp_bmaas"}
    assert set(datastore_info_gen.COMPUTED_FIELDS) <= set(mapped)
    assert [field for field in datastore_info_gen.COMPUTED_FIELDS if field not in unselected and mapped[field] is None] == []


def test_id_name_rules_are_added_by_the_module():
    """The generated schema has neither rule; the module must add both (cluster_id combines with either)."""
    schema_rules = (datastore_info_gen.MUTUALLY_EXCLUSIVE, datastore_info_gen.REQUIRED_ONE_OF)
    assert schema_rules == ([], []), "the schema now carries the rules; drop the hand-written ones"

    with mock.patch.object(datastore_info_module, "MorpheusModule", side_effect=RuntimeError("stop")) as module_class:
        with pytest.raises(RuntimeError):
            datastore_info_module.main()

    kwargs = module_class.call_args.kwargs
    assert kwargs["mutually_exclusive"] == [["id", "name"]]
    assert kwargs["required_one_of"] == [["id", "name"]]


# -- selectors (ported from the provider) ------------------------------------


def test_no_selector_is_refused_before_any_call(sdk, request_json, run_module):
    """TestAccMorpheusFindDatastoreNoSearchAttrs (datasources/datastore/datasource_test.go:188)."""
    result = run_module(datastore_info_module.main, {"cluster_id": 4})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    assert_no_call(sdk, request_json)


def test_id_and_name_are_refused_before_any_call(sdk, request_json, run_module):
    """TestAccMorpheusFindDatastoreBothSearchAttrs (datasources/datastore/datasource_test.go:224)."""
    result = run_module(datastore_info_module.main, {"id": 1, "name": "blah"})

    assert result["failed"]
    assert "mutually exclusive: id|name" in result["msg"]
    assert_no_call(sdk, request_json)


# -- API quirks the module codes around ---------------------------------------


# -- the lookup rules (match_one is the module's own copy of find_one's guard) --


def test_blank_name_is_refused_before_any_call(sdk, request_json, run_module):
    result = run_module(datastore_info_module.main, {"name": "  "})

    assert result["failed"]
    assert result["msg"] == "name must not be empty"
    assert_no_call(sdk, request_json)


def test_name_is_matched_case_insensitively(sdk, request_json, run_module):
    """The API's name filter is case-insensitive (the database collation); so is the match, as every lookup's."""
    request_json.responses = [payloads.list_datastores(payloads.datastore(id=12, name="LOCAL")), payloads.get_datastore(id=12, name="LOCAL")]

    result = run_module(datastore_info_module.main, {"name": "local"})

    assert not result.get("failed"), result
    assert result["datastore"]["id"] == 12
    assert [(method, path, query) for method, path, _body, query in request_json.calls] == [
        ("GET", "/api/data-stores", {"name": "local", "max": 100}),
        ("GET", "/api/data-stores/12", None),
    ]


def test_more_matches_than_one_page_fail(sdk, request_json, run_module):
    listed = payloads.list_datastores(payloads.datastore(id=12))
    listed["meta"]["total"] = 101
    request_json.responses = [listed]

    result = run_module(datastore_info_module.main, {"name": "local"})

    assert result["failed"]
    assert "more than one page; use id" in result["msg"]
    assert len(request_json.calls) == 1  # no read


def test_duplicate_names_fail_naming_cluster_id(sdk, request_json, run_module):
    """Every HVM cluster has a local: the failure says which option narrows the lookup, and lists the ids."""
    request_json.responses = [payloads.list_datastores(payloads.datastore(id=12), payloads.datastore(id=21))]

    result = run_module(datastore_info_module.main, {"name": "local"})

    assert result["failed"]
    assert "multiple datastores were returned for name 'local'; set cluster_id to select the cluster's, or use id" in result["msg"]
    assert sorted(result["ids"]) == [12, 21]
    assert len(request_json.calls) == 1  # no read


def test_duplicate_names_in_a_cluster_fail_with_their_ids(sdk, request_json, run_module):
    sdk.clusters.list_cluster_datastores.return_value = payloads.list_cluster_datastores(payloads.datastore(id=12), payloads.datastore(id=21))

    result = run_module(datastore_info_module.main, {"name": "local", "cluster_id": 4})

    assert result["failed"]
    assert "multiple datastores were returned for name 'local' in cluster 4; use id to select one" in result["msg"]
    assert sorted(result["ids"]) == [12, 21]
    assert request_json.calls == []  # no read


def test_entry_without_an_id_is_refused():
    """The listing's model requires an id, so this guard is pinned on match_one directly."""
    module = mock.MagicMock()
    module.fail_json.side_effect = SystemExit

    with pytest.raises(SystemExit):
        datastore_info_module.match_one(module, "local", [{"name": "local"}], 1, None)

    assert "the API returned a datastore without an id" in module.fail_json.call_args.kwargs["msg"]


# -- the API quirks ---------------------------------------------------------------


def test_failed_single_read_falls_back_to_the_listing_entry(sdk, request_json, run_module):
    """GET /api/data-stores/{id} answers 404 on some appliances for a datastore the listing returns."""
    request_json.responses = [
        payloads.list_datastores(payloads.datastore(refType=None, refId=None)),
        payloads.http_error(404, "/api/data-stores/12"),
    ]

    result = run_module(datastore_info_module.main, {"name": "local"})

    assert not result.get("failed"), result
    assert result["datastore"]["id"] == 12
    assert result["datastore"]["name"] == "local"
    assert [path for _m, path, _b, _q in request_json.calls] == ["/api/data-stores", "/api/data-stores/12"]


def test_thin_listing_entry_survives_a_failed_read(sdk, request_json, run_module):
    """A user without the storage permission is listed ids and names only (listBasic) and answered 403 by the
    read; older appliances list everyone so. Read as raw JSON the entry is still the answer -- the SDK's
    listing model would have rejected it for its missing datastoreType, type and status."""
    request_json.responses = [{"datastores": [{"id": 12, "name": "local"}], "meta": {"total": 1}}, payloads.http_error(403, "/api/data-stores/12")]

    result = run_module(datastore_info_module.main, {"name": "local"})

    assert not result.get("failed"), result
    assert result["datastore"]["id"] == 12
    assert result["datastore"]["name"] == "local"
    assert result["datastore"]["type"] is None


def test_thin_cluster_listing_entry_survives_a_failed_read(sdk, request_json, run_module):
    """Within a cluster too: the cluster listing's model is lenient, so an id-and-name-only entry is still the
    answer when the read fails."""
    sdk.clusters.list_cluster_datastores.return_value = payloads.list_cluster_datastores({"id": 12, "name": "local"})
    request_json.responses = [payloads.http_error(404, "/api/data-stores/12")]

    result = run_module(datastore_info_module.main, {"name": "local", "cluster_id": 4})

    assert not result.get("failed"), result
    assert result["datastore"]["id"] == 12
    assert result["datastore"]["name"] == "local"
    assert result["datastore"]["type"] is None
    assert result["datastore"]["cluster_id"] == 4


def test_cluster_listing_404_is_cluster_not_found(sdk, run_module):
    """The cluster's listing answers 404 when the cluster does not exist; the appliance's message is kept."""
    sdk.clusters.list_cluster_datastores.side_effect = payloads.api_error(
        "list_cluster_datastores", 404, msg="Cluster not found with id 2147483647", path="/api/clusters/2147483647/datastores"
    )

    result = run_module(datastore_info_module.main, {"name": "local", "cluster_id": 2147483647})

    assert result["failed"]
    assert "no datastore found with name 'local' in cluster 2147483647: the cluster was not found" in result["msg"]
    assert "Cluster not found with id 2147483647" in result["msg"]


@pytest.mark.parametrize(
    "code, config, expected",
    [
        ("libvirt-netfs-nfs", {"sourceHostname": "nfs1", "sourceDirPath": "/x"}, {"config_nfs": {"source_hostname": "nfs1", "source_dir_path": "/x"}}),
        ("libvirt-dir-gfs2", {"blockDevice": "/dev/sdb"}, {"config_gfs2": {"block_device": "/dev/sdb"}}),
        (
            "hpedatastore-alletra-mp",
            {"enableransomware": "true", "protocolType": "iscsi", "volume": "v1"},
            {"config_alletramp_hvm": {"enable_ransomware": True, "protocol_type": "iscsi"}, "config_from_api": {"volume": "v1"}},
        ),
        (
            "hpedatastore-alletra-mp",
            {"enableransomware": False, "protocolType": "fc"},
            {"config_alletramp_hvm": {"enable_ransomware": False, "protocol_type": "fc"}, "config_from_api": {}},
        ),
        (
            "hpedatastore-alletra-mp",
            {"enableransomware": "on", "protocolType": "iscsi"},
            {"config_alletramp_hvm": {"enable_ransomware": True, "protocol_type": "iscsi"}, "config_from_api": {}},
        ),
        (
            "hpedatastore-alletra-mp",
            {"enableransomware": "off", "protocolType": "fc"},
            {"config_alletramp_hvm": {"enable_ransomware": False, "protocol_type": "fc"}, "config_from_api": {}},
        ),
        (
            "hpedatastore-alletra-mp-bmaas",
            {"protocolType": "fc", "array": "a1"},
            {"config_alletramp_bmaas": {"protocol_type": "fc"}, "config_from_api": {"array": "a1"}},
        ),
        ("kvm-local", {"sourceHostname": "ignored"}, {}),
    ],
)
def test_typed_config_block_is_selected_by_type_code(code, config, expected):
    """The type code selects one block (enableransomware arrives as a bool, as the checkbox's "on"/"off", or as
    "true"/"false"); every other block is None."""
    blocks = datastore_info_module.typed_config(code, config)

    plain = {key: (value.to_dict(omit_none=False) if hasattr(value, "to_dict") else value) for key, value in blocks.items() if value is not None}
    assert plain == expected


@pytest.mark.parametrize("ref_type", [None, "SomethingNew"])
def test_unknown_association_leaves_the_four_fields_null(sdk, request_json, run_module, ref_type):
    """A datastore the appliance reports no (known) association for is still returned."""
    request_json.responses = [payloads.get_datastore(refType=ref_type, refId=None if ref_type is None else 4)]

    result = run_module(datastore_info_module.main, {"id": 12})

    assert not result.get("failed"), result
    for field in ("associated_resource_type", "associated_resource_id", "tenants", "resource_permissions"):
        assert result["datastore"][field] is None
    sdk.clouds.get_cloud_datastores.assert_not_called()
    sdk.clusters.get_cluster_datastore.assert_not_called()


def test_failed_owner_read_keeps_the_association(sdk, request_json, run_module):
    """The association is the datastore's own refType/refId; only tenants and permissions need the owner's read."""
    from ansible.module_utils.common.warnings import get_warning_messages

    request_json.responses = [payloads.get_datastore()]
    sdk.clusters.get_cluster_datastore.side_effect = payloads.api_error(
        "get_cluster_datastore", 403, "Forbidden", path="/api/clusters/%s/datastores/12" % payloads.DATASTORE["refId"]
    )

    result = run_module(datastore_info_module.main, {"id": 12})

    assert not result.get("failed"), result
    assert result["datastore"]["associated_resource_type"] == "Cluster"
    assert result["datastore"]["associated_resource_id"] == payloads.DATASTORE["refId"]
    assert result["datastore"]["tenants"] is None
    assert result["datastore"]["resource_permissions"] is None
    assert any("tenants and permissions are not returned" in warning for warning in get_warning_messages())


def test_the_membership_check_is_the_owner_read(sdk, request_json, run_module):
    """By id within the datastore's own cluster, the cluster-scoped read that checks the membership is the
    owner's read too: GET /api/clusters/{clusterId}/datastores/{id} is asked once, and the tenants and
    permissions come from that answer."""
    request_json.responses = [payloads.get_datastore()]
    sdk.clusters.get_cluster_datastore.return_value = payloads.get_cluster_datastore(
        tenants=[{"id": 1, "defaultStore": False, "defaultTarget": False}],
        resourcePermissions={"all": False, "sites": [{"id": 2, "name": "g", "default": False}]},
    )

    result = run_module(datastore_info_module.main, {"id": 12, "cluster_id": payloads.DATASTORE["refId"]})

    assert not result.get("failed"), result
    sdk.clusters.get_cluster_datastore.assert_called_once_with(cluster_id=payloads.DATASTORE["refId"], id=12)
    assert [tenant["id"] for tenant in result["datastore"]["tenants"]] == [1]
    assert [group["id"] for group in result["datastore"]["resource_permissions"]["groups"]] == [2]
    assert result["datastore"]["cluster_id"] == payloads.DATASTORE["refId"]
