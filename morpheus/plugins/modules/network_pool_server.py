#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: network_pool_server
short_description: Manage Morpheus IPAM integrations (network pool servers)
version_added: 0.1.0
description:
  - Create, update or delete a network pool server in HPE Morpheus -- an IPAM
    integration such as Infoblox, Bluecat, phpIPAM or SolarWinds IPAM
    (Infrastructure > Network > Integrations).
  - An existing pool server is located by O(id) when given, otherwise by
    O(name) (matched exactly; the API's name filter is not an exact match).
    Surrounding whitespace in O(name) is removed, as the appliance removes it.
    Only the pool servers of the tenant the connection belongs to can be managed.
  - Creating a pool server requires O(name) and O(type_code) or O(type_id);
    updating or deleting one only needs O(id) or O(name). To rename a pool
    server select it by O(id); selecting it by the old O(name) creates a
    second one.
  - The appliance connects to the IPAM service on every create and update
    and refuses the change when the service is unreachable or refuses the
    credentials, so a reachable service is needed for both.
  - Arguments that are omitted leave the corresponding attribute unchanged,
    and only the attributes that differ are sent to the API.
  - Set O(service_url), O(service_username), O(network_filter),
    O(zone_filter) or O(tenant_match) to V(null) to clear it. An empty
    string clears it too.
  - Giving O(service_password) to a pool server that authenticates with a
    stored credential switches it to local credentials - the password is sent
    whatever O(update_password) says, since it is new rather than rotated -
    and O(service_username) alone is refused there, as no password would be
    set; giving O(credential_id) switches back to a stored credential.
  - O(type_code) and O(type_id) cannot be changed on an existing pool server;
    a different value fails the task rather than replacing the pool server,
    and with O(state=absent) it refuses to delete a pool server of another type.
  - O(app_id) is required to create a phpIPAM pool server and refused for
    every other type. O(zone_filter), O(tenant_match) and O(service_mode)
    apply to Infoblox only, and O(network_filter) to Infoblox, Bluecat and
    phpIPAM; giving one to a built-in type that does not carry it fails the
    task before any API call. Plugin-provided types (and the built-in
    Morpheus type) receive every attribute and are validated by the appliance.
  - The API never returns the service password, so O(service_password) is
    sent only when the pool server is created unless O(update_password=always).
author:
  - Hewlett Packard Enterprise (@HPE)
options:
  update_password:
    description:
      - V(on_create) sends O(service_password) only when the pool server is created,
        or when it switches a pool server from a stored credential to local
        credentials (the password is new there, not rotated).
      - V(always) also sends it on every run for an existing pool server, which
        always reports a change because the API cannot confirm the current value.
    type: str
    choices: [on_create, always]
    default: on_create
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.network_pool_server_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: full
notes:
  - The option documentation in the C(hpe.morpheus.network_pool_server_gen)
    fragment and the RETURN block are generated from the Morpheus OpenAPI specification.
  - The Terraform provider detects a service password changed outside
    Terraform by the hash the appliance reports; this module does not -- use
    O(update_password=always) to re-assert the password.
  - In check mode the predicted RV(network_pool_server.status) is the current
    one; the appliance sets it when it next syncs the service.
'''

EXAMPLES = r'''
- name: Ensure an Infoblox integration exists
  hpe.morpheus.network_pool_server:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: lab-infoblox
    type_code: infoblox
    service_url: https://infoblox.example.com/wapi/v2.12
    service_username: admin
    service_password: "{{ infoblox_password }}"
    network_filter: 10.0.0.0/8
    zone_filter: example.com

- name: Ensure a phpIPAM integration exists
  hpe.morpheus.network_pool_server:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: lab-phpipam
    type_code: phpipam
    app_id: morpheus
    service_url: https://phpipam.example.com
    service_username: morpheus
    service_password: "{{ phpipam_password }}"

- name: Rotate the service password and clear the network filter
  hpe.morpheus.network_pool_server:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: lab-infoblox
    service_password: "{{ new_infoblox_password }}"
    update_password: always
    network_filter: null

- name: Remove the integration
  hpe.morpheus.network_pool_server:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: lab-infoblox
    state: absent
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.network_pool_server_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the schema.
RETURN = r'''
network_pool_server:
  description:
    - The network_pool_server object.
  returned: success; null when state=absent and the object did not exist
  type: dict
  contains:
    app_id:
      description:
        - >-
          The phpIPAM application ID (API app). Required when `type_code` is `phpipam` and rejected
          for other pool server types.
      returned: success
      type: str
    credential_id:
      description:
        - >-
          The ID of a stored credential to use for authentication. Conflicts with service_username
          and service_password.
      returned: success
      type: int
    enabled:
      description:
        - Whether the network pool server is enabled.
      returned: success
      type: bool
    id:
      description:
        - The ID of the network pool server.
      returned: success
      type: int
    ignore_ssl:
      description:
        - Whether to ignore SSL certificate errors.
      returned: success
      type: bool
    inventory_existing:
      description:
        - >-
          Whether to inventory existing networks from the pool server. Applies to all pool server
          types.
      returned: success
      type: bool
    name:
      description:
        - The name of the network pool server.
      returned: success
      type: str
    network_filter:
      description:
        - Filter expression for which networks to sync from the pool server.
      returned: success
      type: str
    service_mode:
      description:
        - The service mode (e.g. "static" or "dhcp"). Applies to Infoblox.
      returned: success
      type: str
    service_throttle_rate:
      description:
        - Rate limit (in milliseconds) for API requests to the pool server.
      returned: success
      type: int
    service_url:
      description:
        - The service URL for the IPAM integration.
      returned: success
      type: str
    service_username:
      description:
        - The service username for authentication. Conflicts with credential_id.
      returned: success
      type: str
    status:
      description:
        - The current status of the network pool server.
      returned: success
      type: str
    tenant_match:
      description:
        - Tenant matching expression for multi-tenancy (Infoblox only).
      returned: success
      type: str
    type_code:
      description:
        - >-
          The network pool server type code (e.g. "infoblox", "bluecat", "phpipam",
          "solarwindsipam", "solidserver"). Mutually exclusive with type_id.
      returned: success
      type: str
    type_id:
      description:
        - The ID of the network pool server type. Mutually exclusive with type_code.
      returned: success
      type: int
    zone_filter:
      description:
        - Filter expression for which DNS zones to sync (Infoblox only).
      returned: success
      type: str
'''

from typing import TYPE_CHECKING, Any, Dict, List, Optional

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import network_pool_server_gen as schema

if TYPE_CHECKING:
    from openapi.networks import Networks

ServerModel = schema.NetworkPoolServerModel

API_PATH = "/api/networks/pool-servers"
# The one page a name lookup reads; more matches than this fail the lookup.
PAGE_SIZE = 100

# Attributes compared against the existing pool server and sent with
# PUT /api/networks/pool-servers/{id}, each with its key in the request body
# (config.* keys go into the config map). A unit test holds this against
# UPDATABLE_FIELDS.
WIRE_NAMES = {
    "name": "name",
    "enabled": "enabled",
    "service_url": "serviceUrl",
    "service_username": "serviceUsername",
    "ignore_ssl": "ignoreSsl",
    "network_filter": "networkFilter",
    "zone_filter": "zoneFilter",
    "tenant_match": "tenantMatch",
    "service_mode": "serviceMode",
    "service_throttle_rate": "serviceThrottleRate",
    "credential_id": "credential",
    "inventory_existing": "config.inventoryExisting",
    "app_id": "config.appId",
}
UPDATABLE_FIELDS = list(WIRE_NAMES)

# Why each remaining argument is never compared or sent in an update.
NOT_UPDATABLE = {
    "type_code": "immutable (the provider's RequiresReplace); a different value fails the task",
    "type_id": "immutable (the provider's RequiresReplace); a different value fails the task",
    "service_password": "write-only: sent on create, and on update only with update_password=always",
}

# Nullable attributes (the provider's clearable.go): a null in the playbook
# clears the value (an empty string does too: the API binds "" as null, so a
# literal "" could never read back), sent as an explicit JSON null as the
# provider sends it.
CLEARABLE_STRINGS = ["service_url", "service_username", "network_filter", "zone_filter", "tenant_match"]

# Why each remaining updatable attribute is not cleared by a null (the
# provider's notClearable). A unit test holds the two against UPDATABLE_FIELDS.
NOT_CLEARABLE = {
    "name": "the pool server's name; required by the API",
    "enabled": "boolean",
    "ignore_ssl": "boolean",
    "inventory_existing": "boolean",
    "service_throttle_rate": "has a default; set 0 for no throttling",
    "service_mode": "has a default on the API side",
    "credential_id": "a credential reference; the current credential is kept",
    "app_id": "required by phpIPAM, which refuses an empty value; unused by other types",
}

TYPE_PHPIPAM = "phpipam"

# Attributes only some built-in types carry in their request body (the
# provider's validate.go typeSpecificAttributes). Types outside
# TYPED_REQUEST_CODES (plugin-provided ones, the built-in Morpheus pool)
# receive every attribute.
TYPE_SPECIFIC = {
    "zone_filter": ["infoblox"],
    "tenant_match": ["infoblox"],
    "service_mode": ["infoblox"],
    "network_filter": ["infoblox", "bluecat", TYPE_PHPIPAM],
}
TYPED_REQUEST_CODES = ["infoblox", "bluecat", TYPE_PHPIPAM, "solarwindsipam"]


def nullable_str(value: Any) -> Optional[str]:
    """None and "" both mean "no value"."""
    return None if value in (None, "") else value


def config_bool(value: Any) -> bool:
    """config.inventoryExisting as stored: "on"/"true"/True. Absent (unchecked) is False."""
    if isinstance(value, bool):
        return value

    return str(value).strip().lower() in ("on", "true", "1", "yes")


def server_from_api(api: Dict[str, Any]) -> ServerModel:
    """Map the GET body's networkPoolServer to the generated model (the provider's mapReadResponseToModel)."""
    server_type = api.get("type") or {}
    config = api.get("config") or {}
    credential = api.get("credential") or {}
    credential_id = None

    if isinstance(credential, dict) and credential.get("type") not in (None, "local"):
        credential_id = credential.get("id")

    app_id = None
    if server_type.get("code") == TYPE_PHPIPAM and isinstance(config, dict):
        app_id = nullable_str(config.get("appId"))

    return ServerModel(
        id=api.get("id"),
        name=api.get("name"),
        type_id=server_type.get("id"),
        type_code=server_type.get("code"),
        enabled=api.get("enabled"),
        service_url=nullable_str(api.get("serviceUrl")),
        service_username=nullable_str(api.get("serviceUsername")),
        ignore_ssl=api.get("ignoreSsl"),
        status=api.get("status"),
        network_filter=nullable_str(api.get("networkFilter")),
        zone_filter=nullable_str(api.get("zoneFilter")),
        tenant_match=nullable_str(api.get("tenantMatch")),
        service_mode=nullable_str(api.get("serviceMode")),
        service_throttle_rate=api.get("serviceThrottleRate"),
        credential_id=credential_id,
        inventory_existing=config_bool(config.get("inventoryExisting")) if isinstance(config, dict) else False,
        app_id=app_id,
    )


def server_result(server: ServerModel) -> Dict[str, Any]:
    """The RETURN payload: every attribute the API reports, never the write-only ones."""
    data = server.to_dict(omit_none=False)

    for name in schema.WRITE_ONLY_FIELDS:
        data.pop(name, None)

    return data


def body_for(values: Dict[str, Any], password: Optional[str] = None) -> Dict[str, Any]:
    """The networkPoolServer body for the given attributes (create or update).

    A clear is the key present with None, sent as JSON null. The credential
    reference is sent as {"id": N}, which the API turns into the credential
    the service layer expects; the config keys go into the config map, which
    the appliance merges key by key, so a key not sent is left alone.
    """
    body: Dict[str, Any] = {}
    config: Dict[str, Any] = {}

    for name, value in values.items():
        wire = WIRE_NAMES.get(name)

        if wire is None:
            continue

        if name == "credential_id":
            if value is not None:
                body["credential"] = {"id": value}
        elif name == "inventory_existing":
            config["inventoryExisting"] = "on" if value else "off"
        elif name == "app_id":
            config["appId"] = value
        else:
            body[wire] = value

    if config:
        body["config"] = config

    if password is not None:
        body["servicePassword"] = password

    return body


def type_violations(type_code: Optional[str], values: Dict[str, Any], creating: bool) -> List[str]:
    """What the pool server's type refuses (the provider's ValidateConfig), as messages."""
    if type_code is None:
        return []

    problems: List[str] = []
    app_id = values.get("app_id")

    if type_code == TYPE_PHPIPAM and creating and app_id in (None, ""):
        problems.append('app_id (the phpIPAM application ID) is required when type_code is "phpipam"')
    elif type_code != TYPE_PHPIPAM and app_id is not None:
        problems.append("app_id is the phpIPAM application ID and is not accepted for type_code %r" % type_code)

    if type_code in TYPED_REQUEST_CODES:
        for name, codes in TYPE_SPECIFIC.items():
            if values.get(name) is not None and type_code not in codes:
                problems.append("%s applies to %s pool servers only, not type_code %r" % (name, "/".join(codes), type_code))

    return problems


class NetworkPoolServerManager:
    def __init__(self, module: MorpheusModule) -> None:
        self.module = module
        self.params = module.params

        # Grails trims every bound string (GrailsWebDataBinder.trimStrings is
        # on by default), so the appliance stores " lab-ipam " as "lab-ipam".
        # Strip the same way: the raw name would never find what the first
        # run created (the rerun then fails on the unique name), would miss
        # the server for absent, and would resend the padded name on every
        # update of a server selected by id.
        if self.params.get("name") is not None:
            self.params["name"] = self.params["name"].strip()

            if not self.params["name"]:
                module.fail_json(msg="name must not be empty")

        if self.params.get("app_id") == "" or module.clears("app_id"):
            module.fail_json(msg="app_id cannot be cleared: phpIPAM refuses an empty application ID")

        # Refused before any call when the type is given (the provider's ValidateConfig).
        self.refuse_type_violations(self.params.get("type_code"), creating=False)

    @property
    def networks(self) -> Networks:
        return self.module.sdk.networks

    def refuse_type_violations(self, type_code: Optional[str], creating: bool) -> None:
        problems = type_violations(type_code, self.params, creating)

        if problems:
            self.module.fail_json(msg="; ".join(problems))

    # -- lookup -------------------------------------------------------------

    # GET goes through request_json(): the SDK's response model declares the
    # free-form config map with no properties, so pydantic drops every key
    # in it -- config.inventoryExisting and config.appId among them.
    def find_by_id(self, server_id: int) -> Optional[Dict[str, Any]]:
        try:
            response = self.module.request_json("GET", "%s/%d" % (API_PATH, server_id))
        except Exception as err:  # noqa: BLE001 - anything but a 404 is re-raised through api_call
            if self.module.is_not_found(err):
                return None

            with self.module.api_call("reading network pool server %s" % server_id):
                raise

        return self.server_object(response, server_id)

    def get(self, server_id: int) -> Dict[str, Any]:
        with self.module.api_call("reading network pool server %s" % server_id):
            response = self.module.request_json("GET", "%s/%d" % (API_PATH, server_id))

        return self.server_object(response, server_id)

    def server_object(self, response: Any, server_id: int) -> Dict[str, Any]:
        server = response.get("networkPoolServer") if isinstance(response, dict) else None

        if not isinstance(server, dict):
            self.module.fail_json(msg="reading network pool server %s: the API returned no networkPoolServer object" % server_id)

        return server

    def find(self) -> Optional[Dict[str, Any]]:
        if self.params.get("id") is not None:
            return self.find_by_id(self.params["id"])

        name = self.params["name"]

        with self.module.api_call("looking up network pool server %r" % name):
            response = self.networks.list_network_pool_servers(name=name, max=PAGE_SIZE)

        servers = response.network_pool_servers or []

        # The API's name filter is an ilike with no wildcard wrapping: exact
        # but for case, except that `_` and `%` in the name (and `*`, which
        # the API turns into `%`) are wildcards, so such a name can match more
        # than one page. The exact match may then be on a
        # page not read: "absent" here would create a duplicate, and a
        # removal would report nothing to do. Fail instead, as cloud does.
        meta = unset_to_none(response.meta)
        total = unset_to_none(meta.total) if meta is not None else None
        if total is not None and total > len(servers):
            self.module.fail_json(
                msg="looking up network pool server %r: %d pool servers match the name filter, more than one page; use id to select one" % (name, total)
            )
        # No total to compare against: a full page may or may not be the whole
        # answer, and a truncated one is the duplicate-create / nothing-to-delete
        # fault above, so it is treated the same way.
        if total is None and len(servers) >= PAGE_SIZE:
            self.module.fail_json(
                msg="looking up network pool server %r: a full page of %d pool servers matched the name filter "
                "and the API reported no total; use id to select one" % (name, PAGE_SIZE)
            )

        # Match exactly client-side, as network_pool does.
        matches = [s for s in servers if s.name == name]

        if not matches:
            return None

        if len(matches) > 1:
            self.module.fail_json(
                msg="looking up network pool server %r: %d pool servers match; use id to select one" % (name, len(matches)),
                ids=[s.id for s in matches],
            )

        match_id = matches[0].id

        if match_id is None:
            self.module.fail_json(msg="looking up network pool server %r: the API returned a pool server without an id" % name)

        return self.get(match_id)

    def resolve_type_code(self) -> Optional[str]:
        """type_code as given, or the code of type_id (the provider's resolveNetworkPoolServerTypeCode)."""
        if self.params.get("type_code"):
            return self.params["type_code"]

        type_id = self.params.get("type_id")

        if type_id is None:
            return None

        with self.module.api_call("reading network pool server type %s" % type_id):
            response = self.networks.get_network_pool_server_type(id=type_id)

        server_type = response.network_pool_server_type
        code = unset_to_none(server_type.code) if server_type is not None else None

        if not code:
            self.module.fail_json(msg="network pool server type %s did not return a type code" % type_id)

        return code

    # -- desired state ------------------------------------------------------

    def desired_value(self, name: str) -> Any:
        """The value the task asks for; None, or "", on a clearable attribute is a clear."""
        value = self.params.get(name)

        if name in CLEARABLE_STRINGS and value == "":
            return None

        return value

    def changes(self, current: ServerModel) -> Dict[str, Any]:
        """Attributes the task sets to a value different from the appliance's; a null on a clearable one is the cleared form."""
        changed: Dict[str, Any] = {}

        for name in UPDATABLE_FIELDS:
            if not self.module.supplied(name, clearable=name in CLEARABLE_STRINGS):
                continue

            wanted = self.desired_value(name)

            if wanted != getattr(current, name):
                changed[name] = wanted

        return changed

    def check_immutable(self, current: ServerModel) -> None:
        for name in schema.IMMUTABLE_FIELDS:
            wanted = self.params.get(name)

            if wanted is not None and wanted != getattr(current, name):
                self.module.fail_json(
                    msg="network pool server %r (id %s): %s cannot be changed (%r -> %r); delete and recreate the pool server instead"
                    % (current.name, current.id, name, getattr(current, name), wanted),
                    network_pool_server=server_result(current),
                )

    def refuse_echo(self, echo: Any, what: str) -> None:
        """Fail on a 200 whose body says success false (the controller normally answers failures with HTTP 400 instead)."""
        if isinstance(echo, dict) and echo.get("success") is False:
            errors = echo.get("errors")
            reason = echo.get("msg") or (", ".join("%s: %s" % (k, v) for k, v in errors.items()) if isinstance(errors, dict) and errors else "success: false")
            self.module.fail_json(msg="%s: %s" % (what, reason), errors=errors)

    def password_update(self) -> Optional[str]:
        if self.params["update_password"] != "always":
            return None

        return self.params.get("service_password")

    # -- state handlers -----------------------------------------------------

    def ensure_present(self) -> Dict[str, Any]:
        api_server = self.find()

        if api_server is None:
            if self.params.get("id") is not None:
                self.module.fail_json(msg="network pool server %s not found; omit id to create a new network pool server" % self.params["id"])

            return self.create()

        current = server_from_api(api_server)
        self.check_immutable(current)
        self.refuse_type_violations(current.type_code, creating=False)

        changes = self.changes(current)
        password = self.password_update()

        # Local credentials given to a server that authenticates with a stored
        # credential switch it to them (the body below carries the switch); the
        # prediction and the diff show the credential gone. A password given
        # to such a server is new, not a rotation, so it is sent whatever
        # update_password says; a username alone cannot switch it, since no
        # password would be set.
        switch_to_local = False

        if current.credential_id is not None and "credential_id" not in changes:
            if self.params.get("service_password") is not None:
                password = self.params["service_password"]
                switch_to_local = True
            elif self.params.get("service_username") is not None:
                self.module.fail_json(
                    msg="network pool server %r (id %s) authenticates with a stored credential; switching it to local credentials needs service_password"
                    % (current.name, current.id),
                    network_pool_server=server_result(current),
                )

        if not changes and password is None:
            return {"changed": False, "network_pool_server": server_result(current)}

        after = ServerModel.from_dict({**current.to_dict(omit_none=False), **changes, **({"credential_id": None} if switch_to_local else {})})
        before_result = server_result(current)
        after_result = server_result(after)

        if password is not None:
            before_result["service_password"] = "<unknown>"
            after_result["service_password"] = "<updated>"

        diff = {"before": before_result, "after": after_result}

        if self.module.check_mode:
            return {"changed": True, "network_pool_server": server_result(after), "diff": diff}

        server_id = current.id

        if server_id is None or current.name is None:
            self.module.fail_json(msg="updating network pool server: the API returned a pool server without an id or name")

        # The name is sent on every update, as the provider does.
        body = body_for({"name": current.name, **changes}, password)
        # Without an explicit switch the appliance re-attaches the stored
        # credential and the username and password are stored unused (a
        # false change). {"type": "local"} is the switch; the API passes it
        # through as given.
        if switch_to_local:
            body["credential"] = {"type": "local"}

        # PUT through request_json(): every typed update variant in the SDK
        # defaults "enabled" to true and emits it into a partial PUT (which
        # would re-enable a disabled server), and the union cannot carry the
        # types without a variant (plugin types, the Morpheus pool).
        with self.module.api_call("updating network pool server %r" % current.name):
            echo = self.module.request_json("PUT", "%s/%d" % (API_PATH, server_id), {"networkPoolServer": body})
        # The controller answers a failed update with HTTP 400, which the call
        # above raises on; a 200 saying success false is read all the same.
        self.refuse_echo(echo, "updating network pool server %r" % current.name)

        updated = server_from_api(self.get(server_id))

        # The diff built above: its "after" carries the "<updated>" password
        # marker that the re-read (which never returns the password) cannot,
        # so a password-only run does not show the password as removed. The
        # user module does the same.
        return {"changed": True, "network_pool_server": server_result(updated), "diff": diff}

    def create(self) -> Dict[str, Any]:
        what = "creating network pool server %r" % self.params.get("name")
        desired = ServerModel.from_dict({name: self.desired_value(name) for name in schema.ARGUMENT_SPEC})
        self.module.validate_create(desired.to_dict(), what)

        type_code = self.resolve_type_code()
        self.refuse_type_violations(type_code, creating=True)

        self.module.apply_create_defaults(desired)
        predicted = ServerModel.from_dict(desired.to_dict())
        predicted.type_code = type_code
        result = server_result(predicted)

        if self.module.check_mode:
            return {"changed": True, "network_pool_server": result, "diff": {"before": None, "after": result}}

        values = {name: value for name, value in desired.to_dict().items() if name in WIRE_NAMES}
        body = body_for(values, desired.service_password)
        # The API selects the type by its code: NetworkPoolServersController
        # save() takes `type` as a string and resolves it with
        # NetworkPoolServerType.findByCode (a {"id": N} or {"code": "x"} map
        # is accepted too); an unknown code is a 400 "Pool Server Type not
        # found for: ...".
        body["type"] = type_code

        # POST through request_json(): the SDK's create union is discriminated
        # on four literal type codes, so it cannot carry a plugin-provided
        # type or the built-in Morpheus pool.
        with self.module.api_call(what):
            response = self.module.request_json("POST", API_PATH, {"networkPoolServer": body})

        self.refuse_echo(response, what)
        created = response.get("networkPoolServer") if isinstance(response, dict) else None
        created_id = created.get("id") if isinstance(created, dict) else None

        if created_id is None:
            self.module.fail_json(msg="%s: the API returned no network pool server id" % what, response=response)

        created_result = server_result(server_from_api(self.get(created_id)))

        return {"changed": True, "network_pool_server": created_result, "diff": {"before": None, "after": created_result}}

    def ensure_absent(self) -> Dict[str, Any]:
        api_server = self.find()

        if api_server is None:
            return {"changed": False, "network_pool_server": None}

        current = server_from_api(api_server)
        self.check_immutable(current)
        diff = {"before": server_result(current), "after": None}

        if self.module.check_mode:
            return {"changed": True, "network_pool_server": server_result(current), "diff": diff}

        server_id = current.id

        if server_id is None:
            self.module.fail_json(msg="deleting network pool server %r: the API returned a pool server without an id" % current.name)

        with self.module.api_call("deleting network pool server %s" % server_id):
            response = self.networks.delete_network_pool_server(id=server_id)

        if response.success is False:
            self.module.fail_json(msg="deleting network pool server %s: the API reported success=false" % server_id)

        # The delete is synchronous; the read-back is the proof, not the flag.
        if self.find_by_id(server_id) is not None:
            self.module.fail_json(msg="deleting network pool server %s: the API answered but the pool server still exists" % server_id)

        return {"changed": True, "network_pool_server": server_result(current), "diff": diff}


def main() -> None:
    module = MorpheusModule(
        schema,
        extra_argument_spec={
            # A mode, not a secret: no_log is set explicitly so Ansible's
            # "*password*" heuristic does not warn.
            "update_password": {"type": "str", "choices": ["on_create", "always"], "default": "on_create", "no_log": False},
        },
        required_one_of=[["id", "name"]],
        supports_check_mode=True,
    )

    manager = NetworkPoolServerManager(module)

    if module.params["state"] == "absent":
        result = manager.ensure_absent()
    else:
        result = manager.ensure_present()

    module.exit_json(**result)


if __name__ == "__main__":
    main()
