# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the hand-written group module.

The module's behaviour (lookups, idempotency, check/diff mode, error
handling) is deliberately not unit-tested against a simulated Morpheus: that
only proves the module against its own model of the appliance. It is covered
by the integration target (tests/integration/targets/group/), which runs only
against a live appliance. See the testing policy in CONTRIBUTING.md.

What is here: the module against its generated schema, the wire shape of the
three requests it builds, one pin per API quirk the module codes around, and
the serialisation contracts of the SDK request models it relies on (the
provider's TestSDKContract style).

The provider has no TestUnit* tests for hpe_morpheus_group: its clearable
classification is exercised live, by TestAccMorpheusGroupRemovedAttributesAreCleared,
which the integration target's update.yml mirrors.
"""

from __future__ import annotations

from typing import Any, Dict
from unittest import mock

from openapi import models as sdk_models
from openapi.utils import marshal_json

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import group_gen
from ansible_collections.hpe.morpheus.plugins.modules import group as group_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

BASE_ARGS = {"name": "Production"}
ZONES = [{"id": 5, "name": "aws-east"}, {"id": 1, "name": "vmware"}]


def existing_group(sdk: mock.MagicMock, **fields: Any) -> None:
    """Make Production (with ``fields`` overridden) the group the lookup finds, by name or by id."""
    sdk.groups.list_groups.return_value = payloads.list_groups(payloads.group(**fields))
    sdk.groups.get_groups.return_value = payloads.get_group(**fields)


def updated_group(sdk: mock.MagicMock, **fields: Any) -> None:
    """Make the read-back after the update return Production with ``fields`` overridden; call after existing_group()."""
    sdk.groups.get_groups.side_effect = [sdk.groups.get_groups.return_value, payloads.get_group(**fields)]


def no_group(sdk: mock.MagicMock, **fields: Any) -> None:
    """Make the name lookup find nothing and the create answer with Production (``fields`` overridden)."""
    sdk.groups.list_groups.return_value = payloads.list_groups()
    sdk.groups.add_groups.return_value = payloads.add_group(**fields)
    sdk.groups.get_groups.return_value = payloads.get_group(**fields)


def post_body(sdk: mock.MagicMock) -> Dict[str, Any]:
    """The group payload the module handed to add_groups."""
    return sdk.groups.add_groups.call_args.kwargs["request"]["group"]


def put_body(sdk: mock.MagicMock) -> Dict[str, Any]:
    """The group payload the module handed to update_groups."""
    return sdk.groups.update_groups.call_args.kwargs["group"]


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert group_module.RETURN.strip() == group_gen.RETURN_DOC.strip()


def test_every_argument_is_classified():
    """Every generated argument is routed to exactly one request: the group
    PUT or the update-zones PUT.

    The analogue of the provider's clearable-classification tests: a
    regenerated schema with a new attribute fails here until a human decides
    how the module manages it.
    """
    # id selects the group and state what to do with it; neither is an attribute.
    options = set(group_gen.ARGUMENT_SPEC) - {"id", "state"}
    buckets = {
        "UPDATABLE_FIELDS": set(group_module.UPDATABLE_FIELDS),
        "CLOUD_FIELDS": set(group_module.CLOUD_FIELDS),
    }

    for name in sorted(options):
        holders = [bucket for bucket, names in buckets.items() if name in names]
        assert len(holders) == 1, "%s is classified by %s; classify it exactly once" % (name, holders or "nothing")

    for bucket, names in buckets.items():
        stale = names - options
        assert not stale, "%s entries not in the generated schema: %s" % (bucket, sorted(stale))

    # The clear and set conventions apply to attributes the module updates.
    assert set(group_module.CLEARABLE_STRINGS) <= set(group_module.UPDATABLE_FIELDS)
    assert set(group_module.SET_FIELDS) <= set(group_module.UPDATABLE_FIELDS) | set(group_module.CLOUD_FIELDS)

    # Nothing about a group is immutable, and only the name is needed to create one.
    assert group_gen.IMMUTABLE_FIELDS == []
    assert group_gen.CREATE_REQUIRED == ["name"]


def test_desired_and_current_state_are_normalised_alike():
    """"" means "no value" like the null the API returns, and the sets are
    compared in canonical order, so the comparison is between like and like."""
    desired = group_module.normalize_desired(
        group_gen.GroupModel.from_dict({"name": "g", "code": "", "location": "", "labels": ["b", "a", "b"], "cloud_ids": [5, 1, 5]})
    )
    assert (desired.code, desired.location) == (None, None)
    assert desired.labels == ["a", "b"]
    assert desired.cloud_ids == [1, 5]

    current = group_module.group_from_api(sdk_models.GetGroupsGroup.model_validate(payloads.group(code="", labels=["b", "a"], zones=ZONES)))
    assert (current.code, current.location) == (None, None)
    assert current.labels == ["a", "b"]
    assert current.cloud_ids == [1, 5]


# -- the wire shape of the requests ------------------------------------------


def test_create_sends_only_the_attributes_given(sdk, run_module):
    """A new group has nothing to clear: "" and [] are not sent, and the
    clouds are a second call that is skipped when there are none."""
    no_group(sdk)

    run_module(group_module.main, {**BASE_ARGS, "code": "", "location": "", "cloud_ids": []})

    assert post_body(sdk) == {"name": "Production"}
    sdk.groups.update_groups_zones.assert_not_called()

    no_group(sdk, code="prod", location="Dublin", labels=["a", "b"], zones=ZONES)
    sdk.groups.update_groups_zones.return_value = payloads.update_group_zones()

    run_module(group_module.main, {**BASE_ARGS, "code": "prod", "location": "Dublin", "labels": ["b", "a"], "cloud_ids": [5, 1]})

    assert post_body(sdk) == {"name": "Production", "code": "prod", "location": "Dublin", "labels": ["a", "b"]}
    sdk.groups.update_groups_zones.assert_called_once_with(id=200, group={"zones": [{"id": 1}, {"id": 5}]})


def test_update_sends_the_name_and_only_what_changes(sdk, run_module):
    """The API requires the name in every PUT and binds just the keys
    present, so unchanged attributes are left out; a nullable string is
    cleared with "" (the SDK drops a None, see TestSDKContract) and labels are
    sent as the complete list."""
    existing_group(sdk, code="prod", location="Dublin", labels=["a", "b"])
    updated_group(sdk, code=None, location="Dublin", labels=["b", "c"])
    sdk.groups.update_groups.return_value = payloads.update_group()

    run_module(group_module.main, {**BASE_ARGS, "code": "", "location": "Dublin", "labels": ["c", "b"]})

    assert put_body(sdk) == {"name": "Production", "code": "", "labels": ["b", "c"]}
    sdk.groups.update_groups_zones.assert_not_called()


def test_clouds_go_through_update_zones_as_the_complete_set(sdk, run_module):
    """The API replaces the group's clouds with the list it is given, so the
    whole set is sent -- an empty one detaches every cloud -- and nothing
    else goes to the group PUT."""
    existing_group(sdk, zones=ZONES[:1])
    updated_group(sdk, zones=ZONES)
    sdk.groups.update_groups_zones.return_value = payloads.update_group_zones()

    run_module(group_module.main, {**BASE_ARGS, "cloud_ids": [1, 5]})

    sdk.groups.update_groups.assert_not_called()
    sdk.groups.update_groups_zones.assert_called_once_with(id=200, group={"zones": [{"id": 1}, {"id": 5}]})

    existing_group(sdk, zones=ZONES)
    updated_group(sdk, zones=[])
    sdk.groups.update_groups_zones.reset_mock()

    run_module(group_module.main, {**BASE_ARGS, "cloud_ids": []})

    sdk.groups.update_groups_zones.assert_called_once_with(id=200, group={"zones": []})


# -- API quirks the module codes around ---------------------------------------


def test_name_lookup_is_case_insensitive_as_the_api_matches(sdk, run_module):
    """The API filters names by database collation, which is case-insensitive
    (as is the per-tenant uniqueness constraint), so the module compares the
    listing the same way rather than missing a group over its case."""
    existing_group(sdk, name="Production")

    result = run_module(group_module.main, {"name": "PRODUCTION", "state": "absent"})

    assert result["changed"] is True
    sdk.groups.list_groups.assert_called_once_with(name="PRODUCTION", max=100)
    sdk.groups.remove_groups.assert_called_once_with(id=200)


def test_zone_rejection_without_a_message_is_reported_from_its_errors(sdk, run_module):
    """update-zones answers an unknown cloud with validation errors and no
    msg; the failure message is built from the errors rather than echoing
    the raw body (the shared describe_sdk_error() fallback)."""
    existing_group(sdk)
    sdk.groups.update_groups_zones.side_effect = payloads.api_error(
        "update_groups_zones", 400, None, errors={"group.zones": "Unable to add these zones: [99]"}, method="PUT", path="/api/groups/200/update-zones"
    )

    result = run_module(group_module.main, {**BASE_ARGS, "cloud_ids": [99]})

    assert result["failed"] is True
    assert result["msg"] == "updating the clouds of group 200: group.zones: Unable to add these zones: [99] (HTTP 400 from PUT /api/groups/200/update-zones)"
    assert result["errors"] == {"group.zones": "Unable to add these zones: [99]"}


class TestSDKContract:
    """The SDK behaviours the module relies on: how the request models go on the wire."""

    def test_nullable_strings_on_the_wire(self):
        # None is dropped (so a clear has to be sent as ""), "" is kept.
        request = sdk_models.UpdateGroupsRequestBody(group=sdk_models.UpdateGroupsGroupRequest.model_validate({"name": "g", "code": None, "location": ""}))

        assert marshal_json(request, sdk_models.UpdateGroupsRequestBody) == '{"group":{"name":"g","location":""}}'

    def test_cloud_ids_survive_serialisation(self):
        # The update-zones model carries the ids; a model that dropped them
        # would detach every cloud (the API treats a list of {} as no clouds).
        request = sdk_models.UpdateGroupsZonesRequestBody(group=sdk_models.UpdateGroupsZonesGroup.model_validate({"zones": [{"id": 1}, {"id": 5}]}))

        assert marshal_json(request, sdk_models.UpdateGroupsZonesRequestBody) == '{"group":{"zones":[{"id":1},{"id":5}]}}'
