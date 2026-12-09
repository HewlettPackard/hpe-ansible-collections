# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the hand-written service_plan module.

The module's behaviour (lookups, idempotency, check/diff mode, error
handling) is deliberately not unit-tested against a simulated Morpheus: that
only proves the module against its own model of the appliance. It is covered
by the integration target (tests/integration/targets/service_plan/), which
runs only against a live appliance.

What is here: the module against its generated schema, and one pin per API
quirk the module codes around, mostly as serialisation-contract tests of the
SDK request models.

"""

from __future__ import annotations

import json
from unittest import mock

from openapi import models, utils

from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus as morpheus_utils
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import service_plan_gen
from ansible_collections.hpe.morpheus.plugins.modules import service_plan as service_plan_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

ServicePlanModel = service_plan_gen.ServicePlanModel
ConfigRangesModel = service_plan_gen.ServicePlanConfigRangesModel

# A plan with only the required attributes.
REQUIRED_ARGS = {
    "name": "ansible-test-plan",
    "code": "ansible-test-plan",
    "provision_type_code": "arm",
    "max_memory": 4294967296,
    "max_storage": 0,
    "cores_per_socket": 1,
}


def api_plan(**overrides):
    """The SDK model of a service plan as GET returns it, with ``overrides`` applied."""
    plan = payloads.get_service_plan(**overrides).service_plan
    assert plan is not None

    return plan


def desired(**args):
    """The normalised desired model for a set of task arguments."""
    return service_plan_module.normalize_desired(ServicePlanModel.from_dict(args))


def create_wire(desired_plan, provision_type_id=19):
    """The POST body the module sends for a desired plan (the manager's create_fields, unbound)."""
    manager = service_plan_module.ServicePlanManager.__new__(service_plan_module.ServicePlanManager)
    manager.desired = desired_plan

    return service_plan_module.create_body(manager.create_fields(provision_type_id))["servicePlan"]


def update_wire(changes, provision_type_id=None):
    """The PUT body the module sends for a set of changes."""
    manager = service_plan_module.ServicePlanManager.__new__(service_plan_module.ServicePlanManager)

    return service_plan_module.update_body(manager.update_fields(changes, provision_type_id))["servicePlan"]


# -- schema consistency -------------------------------------------------------


def test_return_doc_matches_generated_schema():
    assert service_plan_module.RETURN.strip() == service_plan_gen.RETURN_DOC.strip()


def test_every_argument_is_classified():
    """Every generated argument is classified exactly once: updatable, or
    deliberately not updatable with a reason.

    A regenerated schema with a new attribute fails here until a human decides
    how the module manages it.
    """
    options = set(service_plan_gen.ARGUMENT_SPEC)
    buckets = {
        "UPDATABLE_FIELDS": set(service_plan_module.UPDATABLE_FIELDS),
        "NOT_UPDATABLE": set(service_plan_module.NOT_UPDATABLE),
    }

    for name in sorted(options):
        holders = [bucket for bucket, names in buckets.items() if name in names]
        assert len(holders) == 1, "%s is classified by %s; classify it exactly once" % (name, holders or "nothing")

    for bucket, names in buckets.items():
        stale = names - options
        assert not stale, "%s entries not in the generated schema: %s" % (bucket, sorted(stale))

    assert all(reason.strip() for reason in service_plan_module.NOT_UPDATABLE.values())

    # The schema's immutable attributes are never updated in place.
    assert set(service_plan_gen.IMMUTABLE_FIELDS) <= set(service_plan_module.NOT_UPDATABLE)
    # Clearable attributes are updatable ones, each of the type its list says.
    assert set(service_plan_module.CLEARABLE) <= set(service_plan_module.UPDATABLE_FIELDS)
    spec = service_plan_gen.ARGUMENT_SPEC
    assert all(spec[n]["type"] == "str" for n in service_plan_module.CLEARABLE_STRINGS)
    assert all(spec[n]["type"] == "int" for n in service_plan_module.CLEARABLE_INTS)
    assert all(spec[n]["type"] == "list" for n in service_plan_module.CLEARABLE_LISTS)


def test_every_attribute_routes_to_one_request_field():
    """Every attribute the module sends maps to one field of both SDK request
    models (create and update name them alike), the config attributes to one
    field of both config models, and the range sub-options to the ranges
    models; no two attributes share a field."""
    sendable = set(service_plan_gen.ARGUMENT_SPEC) - set(service_plan_module.NOT_UPDATABLE)
    root_keys = service_plan_module.ROOT_KEYS
    config_keys = service_plan_module.CONFIG_KEYS

    assert set(root_keys) | set(config_keys) == sendable
    assert not set(root_keys) & set(config_keys)
    assert len(set(root_keys.values())) == len(root_keys)
    assert len(set(config_keys.values())) == len(config_keys)

    for model in (models.AddServicePlansServicePlan, models.UpdateServicePlansServicePlan):
        assert all(key in model.model_fields for key in root_keys.values()), model.__name__

    for model in (models.AddServicePlansConfig, models.UpdateServicePlansConfig):
        assert all(key in model.model_fields for key in config_keys.values()), model.__name__

    for model in (models.AddServicePlansRanges, models.UpdateServicePlansRanges):
        assert set(service_plan_module.RANGE_FIELDS) <= set(model.model_fields), model.__name__

    # The range flags name real ranges and real boolean arguments.
    assert set(service_plan_module.RANGE_FLAGS) <= set(service_plan_module.RANGE_FIELDS)
    assert all(service_plan_gen.ARGUMENT_SPEC[flag]["type"] == "bool" for flag in service_plan_module.RANGE_FLAGS.values())


# -- API quirks ---------------------------------------------------------------


def test_create_body_omits_unset_limits_and_carries_a_ranges_object():
    """Two create-time quirks in one body.

    MORPH-18341: the limits the task leaves out (maxDisks, maxCpu, maxCores,
    sortOrder) must be absent from the request, not sent as 0 -- Morpheus
    stores a literal 0 and then rejects every instance on the plan. An
    explicit 0 is sent as given. The SDK model's own spec defaults (editable,
    customMaxDataStorage) stay out too.

    And the API only merges config.ranges into a plan whose stored config
    already has a ranges key (an update without one is silently dropped), so
    a create always carries one, empty when no range is set.
    """
    plan = desired(**REQUIRED_ARGS, max_cpu=0, custom_max_storage=True)
    body = create_wire(plan)

    assert body["maxMemory"] == 4294967296
    assert body["maxStorage"] == 0
    assert body["maxCpu"] == 0
    assert body["provisionType"] == {"id": 19}
    for omitted in ("maxDisks", "maxCores", "sortOrder", "description", "priceSets", "editable", "customMaxDataStorage", "visibility"):
        assert omitted not in body, omitted

    assert body["config"] == {"ranges": {}}

    with_ranges = desired(**REQUIRED_ARGS, storage_size_type="gb", memory_size_type="mb", config_ranges={"min_storage": 1, "max_storage": 2})
    assert create_wire(with_ranges)["config"] == {"storageSizeType": "gb", "memorySizeType": "mb", "ranges": {"minStorage": 1, "maxStorage": 2}}


def test_update_model_serialiser_leaks_spec_defaults():
    """Why updates bypass update_service_plans(): the SDK's update model
    serialises its spec defaults for every field a request leaves out, so a
    ranges-only PUT would reset both size types and re-send editable.
    update_body() dumps only the fields that are set.

    If the SDK stops leaking defaults this test fails, and the module can go
    back to the typed operation.
    """
    model = models.UpdateServicePlansServicePlan.model_validate({"config": {"ranges": {"min_memory": 1}}})
    leaked = json.loads(utils.marshal_json(models.UpdateServicePlansRequestBody(service_plan=model), models.UpdateServicePlansRequestBody))

    assert leaked["servicePlan"]["editable"] is True
    assert leaked["servicePlan"]["config"]["storageSizeType"] == "gb"
    assert leaked["servicePlan"]["config"]["memorySizeType"] == "mb"

    assert update_wire({"config_ranges": {"min_memory": 1}}) == {"config": {"ranges": {"minMemory": 1}}}


def test_update_clears_description_with_null_and_price_sets_with_an_empty_list():
    """The clears go out as an explicit JSON null (description) and an empty
    array (priceSets, which the API syncs to the list it is given); anything
    not changed is absent rather than null."""
    body = update_wire({"description": None, "price_set_ids": []})

    assert json.loads(json.dumps(body)) == {"description": None, "priceSets": []}


def test_update_sends_only_the_changed_ranges_and_resolves_the_provision_type():
    """The API merges config keys and ranges individually, so a partial update
    names just the ranges that change; the provision type goes out as the id
    the module resolved from the code."""
    current = ConfigRangesModel(min_storage=1, max_storage=2, min_memory=1048576)
    wanted = ConfigRangesModel(min_storage=1, max_storage=4, max_memory=2097152)

    assert service_plan_module.ranges_changes(wanted, current) == {"max_storage": 4, "max_memory": 2097152}
    assert service_plan_module.ranges_changes(current, current) == {}

    body = update_wire({"config_ranges": {"max_storage": 4}, "provision_type_code": "kvm", "price_set_ids": [3, 1]}, provision_type_id=22)

    assert body == {"provisionType": {"id": 22}, "priceSets": [{"id": 3}, {"id": 1}], "config": {"ranges": {"maxStorage": 4}}}


def test_empty_ranges_read_back_as_no_ranges():
    """The empty ranges object the module stores at create time (and the
    all-null one an older plan may carry) is "no ranges", not a block of
    nulls, so a task without config_ranges compares equal."""
    assert service_plan_module.service_plan_from_api(api_plan()).config_ranges is None

    with_nulls = api_plan(config={"ranges": {"minStorage": None, "maxStorage": None}})
    assert service_plan_module.service_plan_from_api(with_nulls).config_ranges is None

    with_ranges = api_plan(config={"storageSizeType": "gb", "ranges": {"minStorage": 1, "maxStorage": 2}})
    plan = service_plan_module.service_plan_from_api(with_ranges)
    assert plan.config_ranges == ConfigRangesModel(min_storage=1, max_storage=2)
    assert plan.storage_size_type == "gb" and plan.memory_size_type is None


def test_validation_failure_envelope_is_reported(sdk, run_module, monkeypatch):
    """Morpheus answers a validation failure with HTTP 200 and {success: false,
    errors: {...}}, which the typed response models drop; the module reads the
    envelope and fails with the errors instead of reporting a created plan."""
    sdk.service_plans.list_service_plans.return_value = payloads.list_service_plans()
    sdk.provisioning.list_provision_types.return_value = payloads.list_provision_types("arm")
    request_json = mock.Mock(return_value={"success": False, "errors": {"storageRange": "Min must be less than max"}})
    monkeypatch.setattr(morpheus_utils.MorpheusModule, "request_json", request_json)

    result = run_module(service_plan_module.main, {**REQUIRED_ARGS, "custom_max_storage": True, "config_ranges": {"min_storage": 5, "max_storage": 2}})

    assert result["failed"] is True
    assert "storageRange: Min must be less than max" in result["msg"]
    assert result["errors"] == {"storageRange": "Min must be less than max"}
    request_json.assert_called_once()
    assert request_json.call_args.args[:2] == ("POST", "/api/service-plans")
    sdk.service_plans.get_service_plans.assert_not_called()


def test_non_editable_plan_update_is_refused(sdk, run_module, monkeypatch):
    """A PUT to a cloud-synchronised plan (editable: false) binds only
    `active`, answering a change to anything else with success and ignoring
    it, so the module refuses those before sending them. The price sets and
    the config keys are applied regardless of editable (the UI prices
    synchronised plans that way), so a change to those alone is sent."""
    sdk.service_plans.get_service_plans.return_value = payloads.get_service_plan(editable=False)
    request_json = mock.Mock()
    monkeypatch.setattr(morpheus_utils.MorpheusModule, "request_json", request_json)

    result = run_module(service_plan_module.main, {"id": 300, "description": "renamed", "price_set_ids": [14]})

    assert result["failed"] is True
    assert "not editable" in result["msg"] and "changes to description on it" in result["msg"]
    assert result["service_plan"]["id"] == 300
    request_json.assert_not_called()

    # Nothing to change is not a refusal, and a delete is allowed.
    unchanged = run_module(service_plan_module.main, {"id": 300, "max_memory": 4294967296})
    assert unchanged.get("failed") is not True and unchanged["changed"] is False

    # Price sets alone go through, and the read-back verifies them.
    sdk.service_plans.get_service_plans.side_effect = [
        payloads.get_service_plan(editable=False),
        payloads.get_service_plan(editable=False, priceSets=[{"id": 14, "name": "Price set", "code": "ps", "priceUnit": "month"}]),
    ]
    request_json.return_value = {"success": True}

    priced = run_module(service_plan_module.main, {"id": 300, "price_set_ids": [14]})

    assert priced.get("failed") is not True and priced["changed"] is True
    assert priced["service_plan"]["price_set_ids"] == [14]
    assert request_json.call_args.args[:2] == ("PUT", "/api/service-plans/300")
    assert request_json.call_args.kwargs["body"] == {"servicePlan": {"priceSets": [{"id": 14}]}}


def test_delete_refusal_is_reported(sdk, run_module, monkeypatch):
    """The API soft-deletes the plan and saves it; a failed save answers HTTP
    200 with success: false and the domain errors. The typed response model drops the errors' keys, so
    the module reads the raw body and fails with them rather than reporting
    the plan as deleted."""
    sdk.service_plans.get_service_plans.return_value = payloads.get_service_plan()
    request_json = mock.Mock(return_value={"success": False, "errors": {"coresPerSocket": "Cores per socket must divide the cores"}})
    monkeypatch.setattr(morpheus_utils.MorpheusModule, "request_json", request_json)

    result = run_module(service_plan_module.main, {"id": 300, "state": "absent"})

    assert result["failed"] is True
    assert "deleting service plan 300" in result["msg"] and "coresPerSocket" in result["msg"]
    assert result["errors"] == {"coresPerSocket": "Cores per socket must divide the cores"}
    assert request_json.call_args.args[:2] == ("DELETE", "/api/service-plans/300")
    sdk.service_plans.remove_service_plans.assert_not_called()

    # The ordinary answer, and a plan already gone when the DELETE lands, are deletions.
    request_json.return_value = {"success": True}
    assert run_module(service_plan_module.main, {"id": 300, "state": "absent"})["changed"] is True

    request_json.side_effect = payloads.api_error("remove_service_plans", 404, msg="Service Plan not found", method="DELETE", path="/api/service-plans/300")
    gone = run_module(service_plan_module.main, {"id": 300, "state": "absent"})
    assert gone.get("failed") is not True and gone["changed"] is True


def test_max_disks_null_clears_the_limit_and_zero_is_refused(sdk, run_module):
    """max_disks: null clears the disk count limit, as the Morpheus UI does with
    a 0: omitted from the create request and an explicit null in the update.
    A literal 0 is stored as a limit that rejects every instance on the plan
    (MORPH-18341), so the module refuses it before any call. The SDK's update
    model carries the null itself since the specification marked maxDisks
    nullable; the last assertion pins that, so a regeneration from a
    specification without it is noticed."""
    assert desired(**REQUIRED_ARGS, max_disks=None).max_disks is None
    assert "maxDisks" not in create_wire(desired(**REQUIRED_ARGS, max_disks=None))
    assert json.loads(json.dumps(update_wire({"max_disks": None}))) == {"maxDisks": None}
    assert update_wire({"max_disks": 5}) == {"maxDisks": 5}

    refused = run_module(service_plan_module.main, {**REQUIRED_ARGS, "max_disks": 0})

    assert refused["failed"] is True
    assert refused["msg"] == "max_disks cannot be 0: Morpheus would store 0, not clear it; set it to null to clear it"
    assert sdk.service_plans.method_calls == []

    kept = models.UpdateServicePlansServicePlan.model_validate({"max_disks": None}).model_dump(mode="json", by_alias=True, exclude_unset=True)
    assert kept == {"maxDisks": None}, "the update model drops an explicit null maxDisks: the SDK was generated from a specification without the nullable field"


def test_ranges_cannot_be_added_to_a_plan_without_a_ranges_object(sdk, run_module, monkeypatch):
    """The update handler merges ranges into the stored config's ranges map
    and silently drops them when a non-empty stored config has none (plans
    created without a range in the UI); only an empty
    config gets a fresh map. The module refuses such a change before the PUT
    instead of letting the read-back report an unstored value."""
    cannot = service_plan_module.ranges_cannot_be_added

    assert cannot(api_plan(config={"storageSizeType": "gb", "memorySizeType": "mb"})) is True
    assert cannot(api_plan(config={"storageSizeType": "gb", "ranges": None})) is True
    assert cannot(api_plan(config={})) is False
    assert cannot(api_plan(config={"storageSizeType": "gb", "ranges": {}})) is False
    assert cannot(api_plan()) is False

    sdk.service_plans.get_service_plans.return_value = payloads.get_service_plan(config={"storageSizeType": "gb", "memorySizeType": "mb"})
    request_json = mock.Mock()
    monkeypatch.setattr(morpheus_utils.MorpheusModule, "request_json", request_json)

    result = run_module(service_plan_module.main, {"id": 300, "custom_max_storage": True, "config_ranges": {"min_storage": 1, "max_storage": 2}})

    assert result["failed"] is True
    assert "no ranges object" in result["msg"] and "recreate the plan" in result["msg"]
    request_json.assert_not_called()

    # A plan with the object (as the module creates them) takes the ranges.
    sdk.service_plans.get_service_plans.side_effect = [
        payloads.get_service_plan(),
        payloads.get_service_plan(
            customMaxStorage=True, config={"storageSizeType": "gb", "memorySizeType": "mb", "ranges": {"minStorage": 1, "maxStorage": 2}}
        ),
    ]
    request_json.return_value = {"success": True}

    applied = run_module(service_plan_module.main, {"id": 300, "custom_max_storage": True, "config_ranges": {"min_storage": 1, "max_storage": 2}})

    assert applied.get("failed") is not True and applied["changed"] is True
    assert applied["service_plan"]["config_ranges"]["min_storage"] == 1


def test_code_change_to_a_code_in_use_is_refused(sdk, run_module, monkeypatch):
    """The create handler refuses a code carried by a plan that is not
    deleted; the update handler does not check and the domain has no
    uniqueness constraint, so the module applies the create-time rule to a
    code change itself: the inactive listing by code (exact, by collation,
    hence the exact comparison here), with the deleted candidates dropped by
    their 404."""
    sdk.service_plans.get_service_plans.side_effect = [
        payloads.get_service_plan(id=300),
        payloads.get_service_plan(id=301, name="other", code="taken"),
        payloads.api_error("get_service_plans", 404, msg="Service Plan not found with id 303"),
    ]
    request_json = mock.Mock(
        return_value={
            "servicePlans": [{"id": 301, "code": "taken"}, {"id": 302, "code": "Taken"}, {"id": 303, "code": "taken"}],
            "meta": {"size": 3, "total": 3, "offset": 0, "max": 100},
        }
    )
    monkeypatch.setattr(morpheus_utils.MorpheusModule, "request_json", request_json)

    result = run_module(service_plan_module.main, {"id": 300, "code": "taken"})

    assert result["failed"] is True
    assert "code 'taken' is already carried by service plan 301" in result["msg"]
    assert result["ids"] == [301]
    request_json.assert_called_once()
    assert request_json.call_args.args[:2] == ("GET", "/api/service-plans")
    assert request_json.call_args.kwargs["query"] == {"code": "taken", "includeInactive": "true", "max": 100, "offset": 0}
    assert [call.kwargs["id"] for call in sdk.service_plans.get_service_plans.call_args_list] == [300, 301, 303]


def test_cores_per_socket_zero_compares_as_the_api_reports_it():
    """The domain accepts a cores-per-socket of 0 and the API reports it as 1
    (`coresPerSocket ?: 1`), so 0 and 1 are the same plan to the comparison
    and to the read-back check."""
    assert service_plan_module.same_value("cores_per_socket", 0, 1) is True
    assert service_plan_module.same_value("cores_per_socket", 1, None) is True
    assert service_plan_module.same_value("cores_per_socket", 2, 1) is False


def test_name_lookup_includes_inactive_plans_and_drops_deleted_candidates(sdk, run_module):
    """Deactivated plans are managed like active ones, so the lookup asks for
    them; deleted plans come back in that listing too and are only told apart
    by the 404 their GET answers, so each candidate is fetched."""
    sdk.service_plans.list_service_plans.return_value = payloads.list_service_plans(
        payloads.service_plan(id=300, active=False),
        payloads.service_plan(id=301),
    )
    sdk.service_plans.get_service_plans.side_effect = [
        payloads.get_service_plan(id=300, active=False),
        payloads.api_error("get_service_plans", 404, msg="Service Plan not found with id 301"),
    ]

    result = run_module(service_plan_module.main, {"name": "ansible-test-plan"})

    assert result.get("failed") is not True
    assert result["changed"] is False
    assert result["service_plan"]["id"] == 300
    sdk.service_plans.list_service_plans.assert_called_once_with(name="ansible-test-plan", include_inactive=True, max=100, offset=0)
    assert [call.kwargs["id"] for call in sdk.service_plans.get_service_plans.call_args_list] == [300, 301]


def test_range_set_with_its_flag_false_is_refused(sdk, run_module):
    """A range only takes effect with its flag enabled, so setting one while
    the task disables the flag is refused before any API call."""
    result = run_module(service_plan_module.main, {**REQUIRED_ARGS, "custom_max_memory": False, "config_ranges": {"min_memory": 1048576}})

    assert result["failed"] is True
    assert "config_ranges.min_memory is set but custom_max_memory is false" in result["msg"]
    assert sdk.service_plans.method_calls == []
    assert service_plan_module.check_range_flags({"config_ranges": {"min_memory": 1}, "custom_max_memory": None}) == []


def test_memory_ranges_go_on_the_wire_in_the_appliance_unit():
    """Morpheus 9.1 and later multiply a request's memory ranges from
    memory_size_type units into bytes before storing them (MORPH-21130), so
    the module divides its byte values into whole units for the wire; the
    other ranges, and every value on an older appliance, go as configured."""
    ranges = {"min_memory": 1 << 30, "max_memory": 2 << 30, "min_cores": 1}

    wired, problems = service_plan_module.wire_memory_ranges(ranges, service_plan_module.ONE_GIB, "gb")
    assert (wired, problems) == ({"min_memory": 1, "max_memory": 2, "min_cores": 1}, [])
    assert ranges["min_memory"] == 1 << 30  # the configured bytes are kept for the read-back check

    wired, problems = service_plan_module.wire_memory_ranges(ranges, service_plan_module.ONE_MIB, "mb")
    assert (wired, problems) == ({"min_memory": 1024, "max_memory": 2048, "min_cores": 1}, [])

    assert service_plan_module.wire_memory_ranges(ranges, 1, "mb") == (ranges, [])


def test_memory_range_that_is_not_a_whole_unit_is_refused():
    """A byte value a converting appliance cannot store exactly is refused
    rather than silently rounded."""
    wired, problems = service_plan_module.wire_memory_ranges(
        {"min_memory": service_plan_module.ONE_MIB + 1}, service_plan_module.ONE_MIB, "mb"
    )

    assert len(problems) == 1
    assert "config_ranges.min_memory" in problems[0]
    assert "whole number of MB" in problems[0]
    assert wired["min_memory"] == service_plan_module.ONE_MIB + 1  # left as configured; nothing is sent


def test_memory_range_divisor_follows_the_appliance_version_and_unit():
    """Appliances before 9.1 store the bytes as sent; 9.1 and later store
    whole memory_size_type units; an unreadable version is refused rather
    than guessed, since either wrong guess corrupts the stored range."""
    module = mock.Mock()
    module.fail_json.side_effect = SystemExit

    with mock.patch.object(service_plan_module.version_check, "appliance_version", return_value=((9, 0, 2, 18), "9.0.2.18", None)):
        assert service_plan_module.memory_range_divisor(module, "mb") == 1
        assert service_plan_module.memory_range_divisor(module, "gb") == 1

    with mock.patch.object(service_plan_module.version_check, "appliance_version", return_value=((9, 1, 0, 2), "9.1.0.2", None)):
        assert service_plan_module.memory_range_divisor(module, "mb") == service_plan_module.ONE_MIB
        assert service_plan_module.memory_range_divisor(module, "gb") == service_plan_module.ONE_GIB
        assert service_plan_module.memory_range_divisor(module, None) == service_plan_module.ONE_MIB

    with mock.patch.object(service_plan_module.version_check, "appliance_version", return_value=(None, None, "the whoami endpoint failed")):
        try:
            service_plan_module.memory_range_divisor(module, "mb")
            raise AssertionError("an unreadable version must be refused, not guessed")
        except SystemExit:
            pass

    assert "the whoami endpoint failed" in module.fail_json.call_args.kwargs["msg"]


def test_check_mode_refuses_memory_ranges_a_91_appliance_cannot_store(sdk, run_module, monkeypatch):
    """The ranges are wired before the check-mode return, so check mode
    predicts the refusal a real run makes (MORPH-21130) without touching
    the appliance."""
    sdk.service_plans.list_service_plans.return_value = payloads.list_service_plans()
    request_json = mock.Mock()
    monkeypatch.setattr(morpheus_utils.MorpheusModule, "request_json", request_json)

    with mock.patch.object(service_plan_module.version_check, "appliance_version", return_value=((9, 1, 0, 2), "9.1.0.2", None)):
        result = run_module(
            service_plan_module.main,
            {**REQUIRED_ARGS, "custom_max_memory": True, "memory_size_type": "gb", "config_ranges": {"min_memory": service_plan_module.ONE_MIB}},
            check_mode=True,
        )

    assert result["failed"] is True
    assert "not a whole number of GB" in result["msg"]
    request_json.assert_not_called()
    sdk.provisioning.list_provision_types.assert_not_called()


def test_create_read_back_reports_memory_ranges_stored_differently(sdk, run_module, monkeypatch):
    """A version that stores the memory ranges in a way the module does not
    know fails loudly after create instead of corrupting them silently, and
    the failure says the plan was created and left in place."""
    sdk.service_plans.list_service_plans.return_value = payloads.list_service_plans()
    sdk.provisioning.list_provision_types.return_value = payloads.list_provision_types("arm")
    sdk.service_plans.get_service_plans.return_value = payloads.get_service_plan()  # its ranges object is empty
    request_json = mock.Mock(return_value={"success": True, "id": 300})
    monkeypatch.setattr(morpheus_utils.MorpheusModule, "request_json", request_json)

    with mock.patch.object(service_plan_module.version_check, "appliance_version", return_value=((9, 0, 0), "9.0.0", None)):
        result = run_module(
            service_plan_module.main,
            {**REQUIRED_ARGS, "custom_max_memory": True, "config_ranges": {"min_memory": service_plan_module.ONE_MIB}},
        )

    assert result["failed"] is True
    assert "did not store the requested value of config_ranges.min_memory" in result["msg"]
    assert "created and is left as stored" in result["msg"]
    assert result["service_plan"]["id"] is not None
