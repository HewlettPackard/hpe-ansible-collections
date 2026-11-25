# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the hand-written network_pool_server module.

The module's behaviour (lookups, idempotency, check/diff mode, clears,
password handling) is covered by the integration target
(tests/integration/targets/network_pool_server/) against a live appliance,
not here.

What is here: the module against its generated schema (every argument
classified), the type rules as pure decision logic, and the update body the
module builds by hand (see its request_json() notes).
"""

from __future__ import annotations

from openapi import models

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import network_pool_server_gen as schema
from ansible_collections.hpe.morpheus.plugins.modules import network_pool_server as server_module
from ansible_collections.hpe.morpheus.tests.unit import payloads


def test_return_doc_matches_generated_schema():
    assert server_module.RETURN.strip() == schema.RETURN_DOC.strip()


def test_every_argument_is_classified():
    """Every generated argument is updatable or not-updatable with a reason,
    and every updatable one clearable or not-clearable with a reason."""
    options = set(schema.ARGUMENT_SPEC) - {"id", "state"}
    buckets = {
        "UPDATABLE_FIELDS": set(server_module.UPDATABLE_FIELDS),
        "NOT_UPDATABLE": set(server_module.NOT_UPDATABLE),
    }

    for name in sorted(options):
        holders = [bucket for bucket, names in buckets.items() if name in names]
        assert len(holders) == 1, "%s is classified by %s; classify it exactly once" % (name, holders or "nothing")

    for bucket, names in buckets.items():
        assert not names - options, "%s entries not in the generated schema: %s" % (bucket, sorted(names - options))

    clear = set(server_module.CLEARABLE_STRINGS)
    not_clear = set(server_module.NOT_CLEARABLE)
    assert not clear & not_clear
    assert clear | not_clear == set(server_module.UPDATABLE_FIELDS)


def test_write_only_and_computed_fields_are_handled():
    """The password is the only write-only field and is never returned; every
    other returned attribute is mapped from the GET body."""
    assert schema.WRITE_ONLY_FIELDS == ["service_password"]
    result = server_module.server_result(server_module.server_from_api({"id": 1, "type": {"id": 2, "code": "infoblox"}}))
    assert "service_password" not in result
    assert set(schema.COMPUTED_FIELDS) <= set(result)


def test_config_is_read_from_the_free_form_map():
    """inventoryExisting is stored as "on"/"off" (or a bool) and omitted when
    unchecked; appId is read for phpIPAM only; a stored credential is reported
    by id, the local one ({"type": "local"}) is not."""
    php = server_module.server_from_api(
        {"type": {"code": "phpipam"}, "config": {"inventoryExisting": "on", "appId": "app"}, "credential": {"type": "local"}}
    )
    assert php.inventory_existing is True and php.app_id == "app" and php.credential_id is None

    other = server_module.server_from_api({"type": {"code": "infoblox"}, "config": {"appId": "x"}, "credential": {"id": 7, "type": "username-password"}})
    assert other.inventory_existing is False and other.app_id is None and other.credential_id == 7


def test_update_body_wire_shape():
    """Clears are explicit nulls, the credential goes as {"id": N} (the API
    maps it to the service's credential.type), config keys are merged."""
    body = server_module.body_for(
        {"name": "n", "network_filter": None, "credential_id": 5, "inventory_existing": False, "app_id": "a", "service_throttle_rate": 0},
        password="pw",
    )
    assert body == {
        "name": "n",
        "networkFilter": None,
        "credential": {"id": 5},
        "serviceThrottleRate": 0,
        "config": {"inventoryExisting": "off", "appId": "a"},
        "servicePassword": "pw",
    }


def test_update_body_never_carries_enabled_unasked():
    """The reason the PUT bypasses the SDK: its update variants default
    enabled=true into every partial body; the hand-built one does not."""
    assert "enabled" not in server_module.body_for({"name": "n"})


def test_type_rules():
    """The type rules: phpIPAM needs app_id on create, other types refuse
    it; Infoblox-only attributes refused for other typed variants; plugin
    types take everything."""
    assert server_module.type_violations("phpipam", {}, creating=True)
    assert not server_module.type_violations("phpipam", {}, creating=False)
    assert server_module.type_violations("infoblox", {"app_id": "a"}, creating=False)
    assert server_module.type_violations("bluecat", {"zone_filter": "z"}, creating=True)
    assert not server_module.type_violations("bluecat", {"network_filter": "10.0.0.0/8"}, creating=True)
    assert server_module.type_violations("solarwindsipam", {"network_filter": "10.0.0.0/8"}, creating=True)
    assert not server_module.type_violations("efficientip", {"zone_filter": "z", "service_mode": "static"}, creating=True)
    assert not server_module.type_violations(None, {"app_id": "a"}, creating=True)


def test_more_name_matches_than_one_page_fail(sdk, run_module):
    """The API's name filter is an ilike (``_`` and ``%`` are wildcards), so it
    can match more than the one page the module reads; the exact match may
    then be on a page not read. The lookup fails rather than let ``absent``
    report nothing to do (or ``present`` create a duplicate)."""
    sdk.networks.list_network_pool_servers.return_value = models.ListNetworkPoolServersResponse.model_validate(
        {"networkPoolServers": [{"id": 7, "name": "lab_ipam"}], "meta": {"size": 1, "total": 101, "offset": 0, "max": 100}}
    )

    result = run_module(server_module.main, {"name": "lab_ipam", "state": "absent"})

    assert result["failed"]
    assert "more than one page; use id to select one" in result["msg"]
    sdk.networks.delete_network_pool_server.assert_not_called()


def test_a_null_clears_through_the_put_and_an_omitted_filter_is_left_alone(request_json, run_module):
    """null on a clearable attribute goes out as an explicit JSON null in the
    PUT (the empty string too); an attribute the task omits is not sent."""
    server = {
        "id": 7,
        "name": "lab-ipam",
        "enabled": True,
        "type": {"id": 1, "code": "infoblox"},
        "serviceUrl": "https://ipam.example.com",
        "networkFilter": "10.",
        "zoneFilter": "dc1",
        "config": {},
    }
    cleared = {**server, "networkFilter": None, "zoneFilter": None}
    request_json.responses = [{"networkPoolServer": server}, {"success": True}, {"networkPoolServer": cleared}]

    result = run_module(server_module.main, {"id": 7, "network_filter": None, "zone_filter": ""})

    assert result["changed"], result
    method, path, body, query = request_json.calls[1]
    assert (method, path) == ("PUT", "/api/networks/pool-servers/7")
    assert body["networkPoolServer"]["networkFilter"] is None
    assert body["networkPoolServer"]["zoneFilter"] is None
    assert "serviceUrl" not in body["networkPoolServer"]
    assert result["network_pool_server"]["network_filter"] is None


def test_a_resent_password_is_shown_as_updated_in_the_diff(request_json, run_module):
    """A password-only ``update_password: always`` run: the API never returns
    the password, so the re-read cannot carry it; the diff shows the
    ``<unknown>`` → ``<updated>`` markers rather than the password removed."""
    server = {"id": 7, "name": "lab-ipam", "enabled": True, "type": {"id": 1, "code": "infoblox"}, "serviceUrl": "https://ipam.example.com", "config": {}}
    request_json.responses = [{"networkPoolServer": server}, {"success": True}, {"networkPoolServer": server}]

    result = run_module(server_module.main, {"id": 7, "service_password": "s3cret", "update_password": "always"})

    assert result["changed"], result
    assert result["diff"]["before"]["service_password"] == "<unknown>"
    assert result["diff"]["after"]["service_password"] == "<updated>"
    assert "service_password" not in result["network_pool_server"]
    method, path, body, query = request_json.calls[1]
    assert (method, path, query) == ("PUT", "/api/networks/pool-servers/7", None)
    assert body["networkPoolServer"]["servicePassword"] == "s3cret"
    assert "credential" not in body["networkPoolServer"]


def test_local_credentials_switch_a_credential_backed_server(request_json, run_module):
    """A server authenticating with a stored credential, given a username and
    password: without an explicit switch the appliance re-attaches the stored
    credential and reports success, a false change. {"type": "local"} is the
    switch, passed through by the API as given."""
    server = {
        "id": 7,
        "name": "lab-ipam",
        "enabled": True,
        "type": {"id": 1, "code": "infoblox"},
        "serviceUrl": "https://ipam.example.com",
        "credential": {"id": 42, "type": "username-password"},
        "config": {},
    }
    request_json.responses = [{"networkPoolServer": server}, {"success": True}, {"networkPoolServer": server}]

    result = run_module(server_module.main, {"id": 7, "service_username": "admin", "service_password": "s3cret", "update_password": "always"})

    assert result["changed"], result
    method, path, body, _query = request_json.calls[1]
    assert (method, path) == ("PUT", "/api/networks/pool-servers/7")
    assert body["networkPoolServer"]["credential"] == {"type": "local"}
    assert body["networkPoolServer"]["serviceUsername"] == "admin"
    assert body["networkPoolServer"]["servicePassword"] == "s3cret"
    assert result["diff"]["before"]["credential_id"] == 42
    assert result["diff"]["after"]["credential_id"] is None


def test_check_mode_predicts_the_switch_to_local_credentials(request_json, run_module):
    """The prediction shows the stored credential gone, as the real run leaves it."""
    server = {
        "id": 7,
        "name": "lab-ipam",
        "enabled": True,
        "type": {"id": 1, "code": "infoblox"},
        "serviceUrl": "https://ipam.example.com",
        "credential": {"id": 42, "type": "username-password"},
        "config": {},
    }
    request_json.responses = [{"networkPoolServer": server}]

    result = run_module(server_module.main, {"id": 7, "service_username": "admin", "service_password": "s3cret", "update_password": "always"}, check_mode=True)

    assert result["changed"], result
    assert result["network_pool_server"]["credential_id"] is None
    assert result["diff"]["after"]["credential_id"] is None
    assert [c for c in request_json.calls if c[0] == "PUT"] == []


def test_a_password_switches_a_credential_backed_server_under_on_create_too(request_json, run_module):
    """The password given to a credential-backed server is new, not rotated:
    it is sent whatever update_password says, and switches the server, even
    when the username given is the one already reported (no other change)."""
    server = {
        "id": 7,
        "name": "lab-ipam",
        "enabled": True,
        "type": {"id": 1, "code": "infoblox"},
        "serviceUrl": "https://ipam.example.com",
        "serviceUsername": "admin",
        "credential": {"id": 42, "type": "username-password"},
        "config": {},
    }
    request_json.responses = [{"networkPoolServer": server}, {"success": True}, {"networkPoolServer": server}]

    result = run_module(server_module.main, {"id": 7, "service_username": "admin", "service_password": "s3cret"})

    assert result["changed"], result
    method, path, body, _query = request_json.calls[1]
    assert (method, path) == ("PUT", "/api/networks/pool-servers/7")
    assert body["networkPoolServer"]["credential"] == {"type": "local"}
    assert body["networkPoolServer"]["servicePassword"] == "s3cret"


def test_a_username_alone_cannot_switch_a_credential_backed_server(request_json, run_module):
    """No password would be set, so the switch is refused before any call."""
    server = {
        "id": 7,
        "name": "lab-ipam",
        "enabled": True,
        "type": {"id": 1, "code": "infoblox"},
        "serviceUrl": "https://ipam.example.com",
        "credential": {"id": 42, "type": "username-password"},
        "config": {},
    }
    request_json.responses = [{"networkPoolServer": server}]

    result = run_module(server_module.main, {"id": 7, "service_username": "admin"})

    assert result["failed"]
    assert "needs service_password" in result["msg"]
    assert [c for c in request_json.calls if c[0] == "PUT"] == []


EXISTING = {"id": 7, "name": "lab-ipam", "enabled": True, "type": {"id": 1, "code": "infoblox"}, "serviceUrl": "https://ipam.example.com", "config": {}}


def test_a_put_answered_success_false_fails_with_the_reason(request_json, run_module):
    """The controller answers a failed update with HTTP 400 (which raises); a
    200 saying success false is read all the same, not reported as a change."""
    request_json.responses = [{"networkPoolServer": EXISTING}, {"success": False, "msg": "IPAM service unreachable"}]

    result = run_module(server_module.main, {"id": 7, "service_url": "https://other.example.com"})

    assert result["failed"]
    assert "IPAM service unreachable" in result["msg"]


def test_a_full_page_without_a_total_fails_the_lookup(sdk, run_module):
    """No total to compare against and a full page: the exact match may be on
    a page not read, the same fault the total-based guard prevents."""
    servers = [{"id": i, "name": "lab-ipam-%d" % i} for i in range(1, server_module.PAGE_SIZE + 1)]
    sdk.networks.list_network_pool_servers.return_value = models.ListNetworkPoolServersResponse.model_validate({"networkPoolServers": servers})

    result = run_module(server_module.main, {"name": "lab-ipam", "state": "absent"})

    assert result["failed"]
    assert "reported no total; use id to select one" in result["msg"]
    sdk.networks.delete_network_pool_server.assert_not_called()


def test_a_delete_is_proven_by_the_read_back(sdk, request_json, run_module):
    """The read-back after the delete, not the answer's flag, is what reports the removal."""
    sdk.networks.delete_network_pool_server.return_value = models.DeleteNetworkPoolServerResponse(success=True)
    request_json.responses = [{"networkPoolServer": EXISTING}, payloads.http_error(404, "/api/networks/pool-servers/7")]

    result = run_module(server_module.main, {"id": 7, "state": "absent"})

    assert result["changed"], result
    assert result["network_pool_server"]["id"] == 7
    sdk.networks.delete_network_pool_server.assert_called_once_with(id=7)


def test_a_delete_the_api_answered_but_did_not_do_fails(sdk, request_json, run_module):
    sdk.networks.delete_network_pool_server.return_value = models.DeleteNetworkPoolServerResponse(success=True)
    request_json.responses = [{"networkPoolServer": EXISTING}, {"networkPoolServer": EXISTING}]

    result = run_module(server_module.main, {"id": 7, "state": "absent"})

    assert result["failed"]
    assert "still exists" in result["msg"]


def test_a_padded_name_is_stripped_as_the_appliance_stores_it(sdk, request_json, run_module):
    """Grails trims every bound string, so the appliance stores " lab-ipam " as
    "lab-ipam". The module strips the same way: the padded name would never
    find what the first run created, and the rerun would fail on the unique name."""
    sdk.networks.list_network_pool_servers.return_value = models.ListNetworkPoolServersResponse.model_validate(
        {"networkPoolServers": [{"id": 7, "name": "lab-ipam"}], "meta": {"size": 1, "total": 1, "offset": 0, "max": 100}}
    )
    server = {"id": 7, "name": "lab-ipam", "enabled": True, "type": {"id": 1, "code": "infoblox"}, "serviceUrl": "https://ipam.example.com", "config": {}}
    request_json.responses = [{"networkPoolServer": server}]

    result = run_module(server_module.main, {"name": " lab-ipam "})

    assert not result["changed"], result
    assert result["network_pool_server"]["name"] == "lab-ipam"
    sdk.networks.list_network_pool_servers.assert_called_once_with(name="lab-ipam", max=100)
