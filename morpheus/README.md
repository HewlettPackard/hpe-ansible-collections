# hpe.morpheus

Ansible collection for managing HPE Morpheus resources from the Ansible
controller through the Morpheus REST API.

`ansible-doc -l hpe.morpheus` lists the modules;
`ansible-doc hpe.morpheus.<module>` documents each one's arguments and
return values.

## Requirements

- ansible-core >= 2.21
- Python >= 3.12 on the controller (what ansible-core 2.21 requires), with
  the Morpheus Python SDK that ships inside the collection installed into it
  (see below). The SDK depends on `httpx` and `pydantic` >= 2.

## Installation

Build and install the collection from this directory (the collection root),
then install the SDK it carries into the Python that runs your modules (see
"Dependencies" for why the SDK is a separate step):

```bash
ansible-galaxy collection build .
ansible-galaxy collection install hpe-morpheus-*.tar.gz
pip install ~/.ansible/collections/ansible_collections/hpe/morpheus/plugins/module_utils/sdk
```

## Dependencies

The modules use the Morpheus Python SDK in `plugins/module_utils/sdk`
(package name `openapi`, Python >= 3.10, depends on `httpx` and `pydantic`).
It must be installed into the Python that runs the modules -- normally the
controller, with `connection: local`:

```bash
pip install ./plugins/module_utils/sdk
```

It cannot be bundled into the module payload: Ansible only ships
`module_utils` that are imported through `ansible_collections.*` paths, and
the SDK uses absolute `openapi.*` imports and third-party dependencies. The
modules run on the controller (`connection: local` or `delegate_to:
localhost`).

The SDK is generated from the Morpheus OpenAPI specification and is
regenerated with the collection whenever the specification changes. It exists
for the modules: its operation and model names follow the specification's
schema names and are renamed, split or dropped as the specification evolves,
so they are not a stable interface for playbooks or other code. Pin the
collection version if you import `openapi` directly.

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
They never change anything and always report `changed: false`. A name is
matched case-insensitively, as the Morpheus API matches names. The task fails
when nothing matches (`no group found with name '…'`), and when more than one
object does (the same name in several tenants, or objects whose names are not
unique) — that failure also lists the candidates' `ids`, so select by `id` to
disambiguate, or narrow the lookup where a module offers that (`datastore_info`
takes `cluster_id`, since every HVM cluster has a `local`, and its failure names
it). It fails too, without `ids`, when the API's name filter matches
more than one page (100) of objects; `id` is again the way to select one. A
successful lookup has therefore always found exactly one object.

`instance_type_layout_info` is the one exception: layout names repeat by
design (one layout per version and provision type share a name), so several
matches do not fail it. It returns the match with the highest display order
(`sort_order`), narrowed to a `version` when one is given, over a page of
5000 layouts; `id` selects one exactly. It still fails when nothing matches,
and when more layouts share the name than that page holds.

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

## Tracing API calls

Setting `MORPHEUS_API_HTTPTRACE` (to any value -- its presence is the
switch, so `MORPHEUS_API_HTTPTRACE=false` turns tracing **on**) records every
API request and response a module makes: method, URL, headers, body and
status, plus any transport failure. The recording is returned in the module
result as `api_trace`, a list of request and response dumps, because nothing
a module writes to its own stdout or stderr reaches the play output. Ansible
shows a failed task's result in full, so a failure always comes with the
exchanges that led to it; with `-v` every task's result is shown.

The variable has to reach the process the module runs in -- the controller,
with `connection: local` -- so export it in the shell, or set it from the
play:

```yaml
- hosts: localhost
  connection: local
  environment:
    MORPHEUS_API_HTTPTRACE: "1"
```

How readable the traces are is then a matter of how Ansible renders the
result -- a display setting, not the module's -- in three steps:

- **Tracing alone** leaves the rendering as it is. Each dump is a multi-line
  string, and Ansible's default `json` result format prints a task result on
  one line, with every newline as `\n` and every quote as `\"`: complete,
  and what a registered variable, `ANSIBLE_LOG_PATH` or a `jq` pipeline
  wants, but not for reading.
- **`ANSIBLE_CALLBACK_RESULT_FORMAT=yaml`** (Ansible's own setting; or
  `callback_result_format = yaml` under `[defaults]` in `ansible.cfg`) prints
  multi-line strings as blocks: method, URL and headers on their own lines,
  the body as the appliance sent it -- one compact line of JSON.
- **`MORPHEUS_API_HTTPTRACE_PRETTY_PRINT`** (again by presence, to any
  value) indents the JSON bodies as `jq` does, two spaces per level with the
  keys in order, and lists the headers one per line. It also indents the
  failing request (`api_request`) and response `body` a failed module
  reports, so it is useful on its own, without tracing. It needs the yaml
  result format as much as the traces do -- in the json format the
  indentation only adds `\n`s to the blob -- so set both:

```bash
MORPHEUS_API_HTTPTRACE=1 MORPHEUS_API_HTTPTRACE_PRETTY_PRINT=1 \
  ANSIBLE_CALLBACK_RESULT_FORMAT=yaml ansible-playbook -v site.yml
```

Credentials are redacted from the traces and from the failing request a
failed module reports (`api_request`) alike: `Authorization` and cookie
headers, the password sent to `/oauth/token`, the token it returns, and any
password, secret or key material in a URL or JSON body are replaced with
`[REDACTED]`. Ansible's own `no_log` masking of the arguments a task was
given (`api_token`, `api_password`, resource passwords) applies on top. To
see them in clear when debugging an authentication problem, also set
`MORPHEUS_API_HTTPTRACE_SHOW_SECRETS` to a true value (`1`, `true`, `yes`;
unlike the main switch an empty or false value keeps redaction on); the
module then warns that the output must not be published.
