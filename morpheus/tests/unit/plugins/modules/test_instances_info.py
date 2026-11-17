# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and rule pins for the instances_info lookup module.

Listing instances against an appliance (each argument, the element mapping,
an empty result) is covered by the integration target
(tests/integration/targets/instances_info/). What is here: the module against
its generated schema, the refusals made before any API call, and one pin per
rule the module codes around - paging and de-duplication, the client-side
filter semantics, the phrase derivation and the query it sends.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

import pydantic
import pytest
from openapi import models as sdk_models

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import instances_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import instances_info as module_under_test
from ansible_collections.hpe.morpheus.tests.unit import payloads

main = module_under_test.main


def instance(**overrides: Any) -> sdk_models.ListInstancesInstance:
    # Through the module's own parse, so a key it drops shows up as unmapped.
    return module_under_test.listed_instance(payloads.listed_instance(**overrides))


def compiled(*blocks: Dict[str, Any]) -> List[module_under_test.CompiledFilter]:
    return [(block["name"], [re.compile(value) for value in block["values"]]) for block in blocks]


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert module_under_test.RETURN.strip() == instances_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new element attribute fails here until it is mapped."""
    mapped = module_under_test.instance_from_api(instance()).to_dict(omit_none=False)

    assert set(instances_info_gen.COMPUTED_FIELDS) == set(mapped)


def test_element_keys_cover_every_computed_field():
    """Every returned field's API key is kept by listed_instance, and nothing else is.

    listed_instance parses only ELEMENT_KEYS, so a field whose camelCase key
    is missing from the set would map silently to None; the pin above cannot
    see that, since it checks the keys of the result, not their values.
    tenant_id is derived from two keys, tenant and accountId.
    """
    fields = sdk_models.ListInstancesInstance.model_fields
    aliases = {field.alias or name for name, field in fields.items()}

    for name in instances_info_gen.COMPUTED_FIELDS:
        for source in (["tenant", "account_id"] if name == "tenant_id" else [name]):
            assert source in fields, name
            assert (fields[source].alias or source) in module_under_test.ELEMENT_KEYS, name

    assert module_under_test.ELEMENT_KEYS <= aliases, sorted(module_under_test.ELEMENT_KEYS - aliases)


def test_every_argument_is_routed():
    """Each argument is a query parameter the SDK accepts, or applied by the module."""
    import inspect

    accepted = set(inspect.signature(sdk_models.ListInstancesRequest).parameters) | set(sdk_models.ListInstancesRequest.model_fields)

    for name in instances_info_gen.ARGUMENT_SPEC:
        if name in module_under_test.CLIENT_SIDE:
            continue
        assert module_under_test.SDK_KEYWORDS.get(name, name) in accepted, name


def test_selectors_stay_optional():
    assert instances_info_gen.MUTUALLY_EXCLUSIVE == []
    assert instances_info_gen.REQUIRED_ONE_OF == []


# -- element mapping -------------------------------------------------------------


def test_booleans_are_false_when_unset():
    absent = {key: payloads.ABSENT for key in ("autoScale", "expireWarningSent", "firewallEnabled", "isBusy", "locked", "shutdownWarningSent")}
    mapped = module_under_test.instance_from_api(instance(**absent)).to_dict(omit_none=False)

    for field in ("auto_scale", "expire_warning_sent", "firewall_enabled", "is_busy", "locked", "shutdown_warning_sent"):
        assert mapped[field] is False, field


def test_absent_lists_are_empty_and_absent_objects_null():
    absent = {key: payloads.ABSENT for key in ("labels", "servers", "containers", "tags", "connectionInfo", "plan", "cluster")}
    mapped = module_under_test.instance_from_api(instance(**absent)).to_dict(omit_none=False)

    for field in ("labels", "servers", "containers", "tags", "connection_info"):
        assert mapped[field] == [], field
    assert mapped["plan"] is None
    assert mapped["cluster"] is None


def test_date_created_is_rfc3339_utc():
    mapped = module_under_test.instance_from_api(instance(dateCreated="2026-03-04T06:06:07+01:00"))

    assert mapped.date_created == "2026-03-04T05:06:07Z"


def test_tenant_id_falls_back_to_account_id():
    assert module_under_test.tenant_id_of(instance(tenant={"id": 4, "name": "t"}, accountId=1)) == 4
    assert module_under_test.tenant_id_of(instance(tenant=payloads.ABSENT, accountId=9)) == 9
    assert module_under_test.field_value(instance(tenant=payloads.ABSENT, accountId=9), "tenant_id") == "9"


# -- refusals before any call ------------------------------------------------------


def test_invalid_regular_expression_is_refused_before_any_call(request_json, run_module):
    result = run_module(main, {"filter": [{"name": "name", "values": ["("]}]})

    assert result["failed"]
    assert result["msg"].startswith('invalid regular expression "(" for filter "name": ')
    assert request_json.calls == []


def test_invalid_last_updated_is_refused_before_any_call(request_json, run_module):
    result = run_module(main, {"last_updated": "yesterday"})

    assert result["failed"]
    assert result["msg"] == 'invalid last_updated "yesterday": must be an RFC 3339 timestamp such as 2026-01-31T00:00:00Z'
    assert request_json.calls == []


# -- client-side filters -------------------------------------------------------------


def test_blocks_are_anded_values_ored():
    inst = instance(name="web-01", status="running")

    assert module_under_test.matches_filters(inst, compiled({"name": "name", "values": ["^db", "^web"]}))
    assert not module_under_test.matches_filters(inst, compiled({"name": "name", "values": ["^web"]}, {"name": "status", "values": ["stopped"]}))


def test_matching_is_unanchored_and_case_sensitive():
    inst = instance(name="web-01")

    assert module_under_test.matches_filters(inst, compiled({"name": "name", "values": ["b-0"]}))
    assert not module_under_test.matches_filters(inst, compiled({"name": "name", "values": ["WEB"]}))


def test_absent_field_never_matches():
    assert not module_under_test.matches_filters(instance(plan=payloads.ABSENT), compiled({"name": "plan_code", "values": [".*"]}))


def test_numeric_ids_match_on_decimal_text():
    assert module_under_test.matches_filters(instance(cloud={"id": 2, "name": "hvm"}), compiled({"name": "cloud_id", "values": ["^2$"]}))


def test_every_filter_field_resolves():
    names = instances_info_gen.ARGUMENT_SPEC["filter"]["options"]["name"]["choices"]
    inst = instance()

    for name in names:
        assert module_under_test.field_value(inst, name) is not None, name


# -- phrase derivation ------------------------------------------------------------------


@pytest.mark.parametrize(
    "blocks, phrase",
    [
        ([{"name": "name", "values": ["^web-01$"]}], "web-01"),
        ([{"name": "name", "values": ["web.*"]}], "web"),
        ([{"name": "name", "values": ["webs?"]}], "web"),
        ([{"name": "name", "values": [".*web"]}], None),
        ([{"name": "name", "values": ["web|db"]}], None),
        ([{"name": "name", "values": ["web", "db"]}], None),
        ([{"name": "display_name", "values": ["^web"]}], None),
    ],
)
def test_phrase_from_filters(blocks, phrase):
    assert module_under_test.phrase_from_filters(compiled(*blocks)) == phrase


# -- the query ----------------------------------------------------------------------------


def test_pages_are_all_read_and_deduplicated(request_json, run_module, monkeypatch):
    """Offset paging over a non-unique sort can serve a record twice; it is returned once."""
    monkeypatch.setattr(module_under_test, "PAGE_SIZE", 2)
    request_json.responses = [
        payloads.list_instances(payloads.listed_instance(id=1), payloads.listed_instance(id=2), total=4),
        payloads.list_instances(payloads.listed_instance(id=2), payloads.listed_instance(id=3), total=4),
    ]

    result = run_module(main, {})

    assert [entry["id"] for entry in result["instances"]] == [1, 2, 3]
    assert [dict(call[3])["offset"] for call in request_json.calls] == [0, 2]


def test_a_page_adding_no_instance_ends_the_walk(request_json, run_module, monkeypatch):
    """An appliance serving the same full page regardless of offset, under a total it never reaches, is read twice and no more."""
    monkeypatch.setattr(module_under_test, "PAGE_SIZE", 2)
    same_page = payloads.list_instances(payloads.listed_instance(id=1), payloads.listed_instance(id=2), total=6)
    request_json.responses = [same_page, dict(same_page), dict(same_page)]

    result = run_module(main, {})

    assert [entry["id"] for entry in result["instances"]] == [1, 2]
    assert [dict(call[3])["offset"] for call in request_json.calls] == [0, 2]


def test_query_always_asks_for_summary_without_details_and_forwards_false(request_json, run_module):
    request_json.responses = [payloads.list_instances()]

    result = run_module(
        main,
        {
            "deleted": False,
            "cloud_id": 2,
            "plan_name": ["small", "large"],
            "last_updated": "2026-01-31T01:00:00+01:00",
            "filter": [{"name": "name", "values": ["^web"]}],
        },
    )

    assert result["instances"] == []
    assert not result["changed"]
    method, path, body, query = request_json.calls[0]
    assert (method, path, body) == ("GET", "/api/instances", None)
    assert ("summaryDetails", "false") in query
    assert ("deleted", "false") in query
    assert ("zoneId", 2) in query
    assert [value for key, value in query if key == "plan"] == ["small", "large"]
    assert ("lastUpdated", "2026-01-31T00:00:00.000000Z") in query
    assert ("phrase", "web") in query
    assert "showDeleted" not in dict(query)


def test_a_record_the_model_cannot_read_names_the_instance_and_field(request_json, run_module):
    """A kept field of the wrong type fails that listing with the instance id and the field, not a pydantic dump."""
    request_json.responses = [payloads.list_instances(payloads.listed_instance(id=94, maxCpu="two"), total=1)]

    result = run_module(main, {})

    assert result["failed"]
    assert result["msg"].startswith("listing instances: instance 94: maxCpu is 'two', which the SDK cannot read")
    assert "specification may need updating" in result["msg"]


def test_config_cannot_fail_a_listing():
    """Only the element's keys are validated, so config is never what fails a listing.

    The backup block's retention count once did: an integer against a string
    typing. The SDK now reads it as an integer, a numeric string included,
    and a value the full model still rejects is not the module's concern.
    """
    for count in (21, "21"):
        raw = payloads.listed_instance(config={"backup": {"jobRetentionCount": count}})

        assert module_under_test.listed_instance(raw).id == 94

        config = sdk_models.ListInstancesInstance.model_validate(raw).config
        assert config is not None and config.backup is not None
        assert config.backup.job_retention_count == 21

    unreadable = payloads.listed_instance(config={"backup": {"jobRetentionCount": "twenty-one"}})

    with pytest.raises(pydantic.ValidationError):
        sdk_models.ListInstancesInstance.model_validate(unreadable)

    assert module_under_test.listed_instance(unreadable).id == 94
