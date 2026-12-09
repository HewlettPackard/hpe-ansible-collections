# hpe.morpheus

Ansible collection for managing HPE Morpheus resources from the Ansible
controller through the Morpheus REST API.

`ansible-doc -l hpe.morpheus` lists the modules;
`ansible-doc hpe.morpheus.<module>` documents each one's arguments and
return values.

Most option and return descriptions are generated from the Morpheus OpenAPI
specification, with the refinements the HPE Terraform provider adds to it. A
few Terraform terms remain in those descriptions, such as "replacement";
the module notes explain them where they occur.

## Requirements

- ansible-core >= 2.21
- Python >= 3.12 on the controller, with the bundled Morpheus Python SDK
  installed in that Python environment (see below). The SDK depends on
  `httpx` and `pydantic` >= 2.

## Installation

After a version is published to Ansible Galaxy, install it by name and install
its bundled SDK in the controller's Python environment. Replace the version
with the release you intend to use:

```bash
COLLECTIONS_DIR=~/.ansible/collections
ansible-galaxy collection install 'hpe.morpheus:==0.1.0' -p "$COLLECTIONS_DIR"
pip install "$COLLECTIONS_DIR/ansible_collections/hpe/morpheus/plugins/module_utils/sdk"
```

The SDK is installed separately and uses the Python package name `openapi`.
Check for a conflicting package in the controller environment when upgrading.

To test an unpublished version, build and install the collection from this directory (the collection root),
then install its SDK in the Python environment that runs your modules.
See "Dependencies" for why this is a separate step.

```bash
COLLECTIONS_DIR=~/.ansible/collections
ansible-galaxy collection build .
ansible-galaxy collection install hpe-morpheus-*.tar.gz -p "$COLLECTIONS_DIR"
pip install "$COLLECTIONS_DIR/ansible_collections/hpe/morpheus/plugins/module_utils/sdk"
```

## Dependencies

The modules use the Morpheus Python SDK in `plugins/module_utils/sdk`
(package name `openapi`, Python >= 3.10, depends on `httpx` and `pydantic`).
Install it in the Python environment that runs the modules, normally on the
controller with `connection: local`:

```bash
pip install ./plugins/module_utils/sdk
```

It cannot be bundled into the module payload: Ansible only ships
`module_utils` that are imported through `ansible_collections.*` paths, and
the SDK uses absolute `openapi.*` imports and third-party dependencies. The
modules run on the controller (`connection: local` or `delegate_to:
localhost`).

The SDK is generated from the Morpheus OpenAPI specification and is
regenerated with the collection whenever the specification changes. It is
intended for use by the modules. Its operation and model names can change as
the specification evolves, so they are not a stable interface for playbooks
or other code. Pin the collection version if you import `openapi` directly.

## Connecting to Morpheus

Every module takes the same connection arguments; each also falls back to an
environment variable on the controller.

| Argument | Environment variable | Notes |
|---|---|---|
| `api_url` | `MORPHEUS_API_URL` | Required, for example `https://morpheus.example.com` |
| `api_token` | `MORPHEUS_API_TOKEN` | Access token, used as a bearer token |
| `api_username`, `api_password` | `MORPHEUS_API_USERNAME`, `MORPHEUS_API_PASSWORD` | Alternative to a token (OAuth password grant) |
| `api_tenant_subdomain` | `MORPHEUS_API_TENANT_SUBDOMAIN` | With `api_username`, for sub-tenant logins |
| `validate_certs` | `MORPHEUS_API_VALIDATE_CERTS` | Default `true` |
| `timeout` | -- | HTTP timeout in seconds, default 30 |

Set them once for a play with the collection's action group:

```yaml
- hosts: localhost
  connection: local
  module_defaults:
    group/hpe.morpheus.morpheus:
      api_url: https://morpheus.example.com
      api_token: "{{ morpheus_token }}"
  tasks:
    - name: Ensure a group exists with a cloud attached
      hpe.morpheus.group:
        name: Production
        code: prod
        cloud_ids:
          - 1

    - name: Look up the operators role
      hpe.morpheus.role_info:
        name: operators
      register: operators

    - name: Ensure an operator user exists
      hpe.morpheus.user:
        username: jdoe
        email: jdoe@example.com
        password: "{{ jdoe_initial_password }}"
        require_password_change: true
        role_ids:
          - "{{ operators.role.id }}"
```

## Looking things up

The `*_info` modules (`group_info`, `cloud_info`, …) look one object up by
`id` or by `name` and return it under its singular key (`group`, `cloud`).
They never change anything and always report `changed: false`, including in
check mode. A name is matched case-insensitively, as the Morpheus API matches
names. The task fails
when nothing matches (`no group found with name '…'`). It also fails when
several objects match, for example when different tenants have objects with
the same name. That failure lists the matching `ids`. Select by `id` or
narrow the lookup where the module supports it. For example, `datastore_info`
accepts `cluster_id` because every HVM cluster has a datastore named `local`.
Its failure message includes the cluster.

It fails too, without `ids`, when the API's name filter matches
more than one page (100) of objects; `id` is again the way to select one. A
successful lookup has therefore always found exactly one object.

`instance_type_layout_info` is the one exception. Layouts for different
versions and provision types can share a name. The module returns the match
with the highest display order (`sort_order`) from a page of up to 5000
layouts. Use `version` to narrow the matches or `id` to select one exactly.
The task still fails when nothing matches or when the matches exceed one page.

```yaml
    - name: Find the cloud to build in
      hpe.morpheus.cloud_info:
        name: vmware-dublin
      register: lab_cloud

    - name: Ensure the group has it attached
      hpe.morpheus.group:
        name: Production
        cloud_ids:
          - "{{ lab_cloud.cloud.id }}"
```

## Clearing an attribute

Set an argument to `null` (`~` in YAML) to clear the attribute on the
appliance; omit the argument to leave the attribute unchanged. This is how
every module clears a string, a numeric reference or a list that the module
documents as clearable; the attribute reads back as `null` (a list as `[]`).

```yaml
    - name: Drop the group's code and location, and detach every cloud
      hpe.morpheus.group:
        name: Production
        code: null
        location: ~
        cloud_ids: null
```

An empty string clears a text attribute too, and an empty list clears a
list, so either form converges on the same state. A choice that can be
cleared (the role's `default_persona_code`) takes only `null`: an empty
string is not one of its choices and is refused like any other value
outside them. `0` is never a clear: on
an id reference, a port or a limit the module refuses it before any API
call, since Morpheus would store the `0` rather than clear the attribute
(a proxy port of `0`, a disk limit of `0` that rejects every instance);
where `0` is a value in its own right (a VLAN id, a policy setting) it is
sent as given. A `null` on an attribute that cannot be cleared -- a flag or
a required name -- leaves it unchanged; on a choice the module does not
list as clearable it is refused by the argument's choices.

Each module's documentation says which of its arguments can be cleared and
what the appliance does with a cleared value; the per-module notes cover the
few places where Morpheus stores or reports a cleared attribute in its own
way.

## Tracing API calls

Set `MORPHEUS_API_HTTPTRACE` to record every API request and response,
including the method, URL, headers, body, status and any transport failure.
**Any value enables tracing**, even `MORPHEUS_API_HTTPTRACE=false`. Unset the
variable to turn tracing off.

The module returns the traces in `api_trace`, a list of request and response
dumps. Ansible shows them when a task fails. Use `ansible-playbook -v` to
show them for successful tasks too.

Set the variable where the module runs, normally on the controller with
`connection: local`. Export it in the shell or set it in the play:

```yaml
- hosts: localhost
  connection: local
  environment:
    MORPHEUS_API_HTTPTRACE: "1"
```

For readable traces, choose Ansible's YAML result format and enable pretty
printing:

- **Tracing alone** keeps Ansible's current result format. The default `json`
  format escapes newlines as `\n` and quotes as `\"`. It keeps all the data
  for registered variables, `ANSIBLE_LOG_PATH` or a `jq` pipeline, but is
  difficult to read.
- **`ANSIBLE_CALLBACK_RESULT_FORMAT=yaml`** (Ansible's own setting; or
  `callback_result_format = yaml` under `[defaults]` in `ansible.cfg`) prints
  multi-line strings as blocks: method, URL and headers on their own lines,
  the body as the appliance sent it -- one compact line of JSON.
- **`MORPHEUS_API_HTTPTRACE_PRETTY_PRINT`**, set to any value, indents JSON
  bodies by two spaces per level, keeps the keys in order and puts each header
  on its own line. It also formats the `api_request` and response `body`
  returned on failure, even without tracing. Use it with the YAML result
  format; JSON output escapes the extra newlines.

```bash
MORPHEUS_API_HTTPTRACE=1 MORPHEUS_API_HTTPTRACE_PRETTY_PRINT=1 \
  ANSIBLE_CALLBACK_RESULT_FORMAT=yaml ansible-playbook -v site.yml
```

Credentials are replaced with `[REDACTED]` in both traces and `api_request`.
This includes `Authorization` and cookie headers, the OAuth password and
token, and passwords, secrets and key material in URLs or JSON bodies.
Ansible's `no_log` masking also applies to sensitive task arguments.

To show credentials while debugging authentication, set
`MORPHEUS_API_HTTPTRACE_SHOW_SECRETS` to `1`, `true` or `yes`. Unlike the
tracing switch, an empty or false value keeps redaction on. **Do not publish
output with secrets visible.** The module warns when this setting is enabled.
