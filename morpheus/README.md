# hpe.morpheus

Ansible collection for managing HPE Morpheus resources from the Ansible
controller through the Morpheus REST API.

| Module | Purpose |
|---|---|
| `hpe.morpheus.cloud` | Create, update or delete a Morpheus cloud |
| `hpe.morpheus.group` | Create, update or delete a Morpheus group, including the clouds it holds |
| `hpe.morpheus.image` | Create, update or delete a Morpheus virtual image |
| `hpe.morpheus.user` | Create, update or delete a Morpheus user |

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

`ansible-doc hpe.morpheus.<module>` documents each module's arguments and
return values.

## Regenerating the schemas

The `user`, `cloud`, `image` and `group` schemas are generated; the remaining
resources and data sources are added one at a time as their modules are
written (`--name <new> --resources`, without `--prune`, generates the new
schema alongside the existing ones). The generated
`module_kwargs()` composes other schemas' `module_kwargs()`
(`cloud_gen.module_kwargs(<connection schema>.module_kwargs())`), which is
how `MorpheusModule` merges the connection arguments in.

From a `terraform-provider-ai` workspace checkout - the code-generation
workspace, a separate repository from the `terraform-provider-hpe` provider
the integration tests reference (see its `tools/README.md`,
section "Generating the Ansible collection schemas"). `COLLECTION` must point
at **this directory** (the collection root), not the repository root:

```bash
task generate-ansible                                                        # repo checked out as a sibling: ../hpe-ansible-collection/morpheus
task generate-ansible COLLECTION=/path/to/hpe-ansible-collection/morpheus    # any other checkout (absolute path)

# add one resource's schema, leaving the existing ones in place (how modules are added):
task generate-ansible COLLECTION=... ANSIBLE_GEN_ARGS="--name image --resources"

# only the schemas named, removing every other generated one (pass the full list):
task generate-ansible COLLECTION=... ANSIBLE_GEN_ARGS="--name user,cloud,image,group --resources --prune"
```

## Writing a module

`plugins/modules/user.py` is the reference implementation of a flat
resource; `plugins/modules/group.py` of one whose lists are the complete set
the object holds and whose clouds go through a second endpoint;
`plugins/modules/cloud.py` of one with nested configuration blocks,
write-only secrets and a request body the generated SDK models cannot carry.
Generate the new resource's schema first (e.g.
`ANSIBLE_GEN_ARGS="--name os_type --resources"` to add `os_type` alongside
the existing ones); a module then combines three
generated/shared pieces:

- `module_utils/schemas/<name>_gen.py` -- `ARGUMENT_SPEC`, relationship rules,
  `CREATE_REQUIRED`, `IMMUTABLE_FIELDS`, `RETURN_DOC` and the `<Name>Model`
  dataclass (generated).
- `doc_fragments/<name>_gen.py` -- the option documentation for those
  arguments (generated).
- `module_utils/morpheus.py` -- `MorpheusModule` (an `AnsibleModule` that
  merges the schema with the `api_*` connection arguments, builds the SDK
  client, translates SDK errors and enforces create-time requirements) and
  `doc_fragments/morpheus.py` for the connection options (hand-written).
  Beyond the SDK client it offers `request_json()` for operations whose
  generated request models cannot carry the payload (it uses the SDK's own
  transport, auth and error reporting) and `given()`, the arguments as the
  task supplied them, for telling an omitted sub-option from one Ansible
  filled in with its default.

```python
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import os_type_gen as schema

DOCUMENTATION = r'''
module: os_type
short_description: Manage Morpheus OS types
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.os_type_gen
...
'''
RETURN = r'''...'''  # paste schema.RETURN_DOC: ansible-doc only reads string literals

module = MorpheusModule(schema, required_one_of=[["id", "name"]], supports_check_mode=True)
desired = schema.OsTypeModel.from_dict(module.params)

with module.api_call("looking up OS type %r" % desired.name):
    found = module.sdk.library.list_os_types(name=desired.name)

module.validate_create(desired.to_dict(), "creating OS type %r" % desired.name)  # before a create
```

Conventions the user module establishes:

- Terraform `required` becomes `CREATE_REQUIRED`, enforced only when creating,
  so updates and deletes need just a selector (`id` or the natural key).
- Spec defaults become `CREATE_DEFAULTS`, applied only when creating
  (`module.apply_create_defaults(desired)`); an argument_spec default would be
  filled in for omitted arguments and turn every partial update into a change.
- Omitted arguments leave the attribute alone; an empty string (or `0` for
  integer references) clears a nullable attribute.
- Passwords (`*_password`, generated from the provider's write-only `*_wo`
  attributes) are sent on create, and on update only with
  `update_password: always`.
- `IMMUTABLE_FIELDS` are checked against the existing object and the module
  fails rather than recreating it.

The cloud module adds the conventions for nested configuration:

- A typed block (`config_vmware`, `config_azure`, `config_aws`, `config_hvm`)
  selects the cloud type and is compared sub-option by sub-option; the
  free-form `config` needs `cloud_type_code` and is compared key by key. On
  an update only the sub-options the task gave are managed -- the generated
  schema keeps spec defaults on sub-options (`config_vmware.cluster` is
  `all`), which Ansible fills in whenever the block is given, so the module
  reads the task's own arguments (`module.given()`) to tell them apart.
- Booleans the appliance stores as `"on"`/`"off"` strings in the
  configuration map are translated both ways; a cleared configuration key is
  sent as `""`, which Morpheus stores and reads back as unset.
- Secrets the appliance masks on read (`config_vmware.password`,
  `config_azure.client_secret`, `config_aws.secret_key`,
  `config_aws.costing_secret`, and any free-form key it masks) are never
  reported, never compared, sent on create and, on update, only with
  `update_secrets: always`; `write_only_revision` in the result marks the
  runs that sent one.
- The zone request body is sent through `module.request_json()`: the SDK's
  typed config union serialises an unrecognised map as `{}`, its create
  model drops `costingMode`/`guidanceMode`, and its update model requires
  fields the API does not and emits spec defaults into a partial PUT.

## Dependencies

The modules use the Speakeasy-generated Python SDK in
`plugins/module_utils/sdk` (package name `openapi`, Python >= 3.10, depends on
`httpx` and `pydantic`). It must be installed into the Python that runs the
modules -- normally the controller, with `connection: local`:

```bash
pip install ./plugins/module_utils/sdk
```

It cannot be bundled into the module payload: Ansible only ships
`module_utils` that are imported through `ansible_collections.*` paths, and
the SDK uses absolute `openapi.*` imports and third-party dependencies. The
modules run on the controller (`connection: local` or `delegate_to:
localhost`).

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

    - name: Ensure an operator user exists
      hpe.morpheus.user:
        username: jdoe
        email: jdoe@example.com
        password: "{{ jdoe_initial_password }}"
        require_password_change: true
        role_ids:
          - 3
```

**Inspecting what a test creates.** Each target is split into phases (for
`user`, `cloud`, `image` and `group`: `create`, `check_mode`, `update`, `errors`, `absent`, see
their `defaults/main.yml`). `PHASES=` runs a subset in canonical order and `KEEP=1`
skips the end-of-run cleanup and prints the names and ids left behind, so you
can look at them in the Morpheus UI or API; `make sweep` removes them
afterwards. The `absent` phase deletes the objects its target created itself, so pair `KEEP=1` with
phases that stop before it. Both knobs travel through `integration_config.yml`
(`morpheus_test_phases`, `morpheus_test_keep`) like the connection settings.

**What the appliance needs.** Nothing beyond the credentials: each target
creates or discovers its own fixtures. The `user` target creates two roles
per run (`ansible-test-role-<run>-a`/`-b`, as the provider's tests do since
MORPH-16460) and removes them after its users, so the test account needs
`admin-roles` as well as `admin-users`; `make sweep` removes leftover roles
too. The `cloud` target assigns its clouds to the first group it finds and
creates them unassigned when there is none; the `user` target exercises
`linux_key_pair_id` only when the appliance has at least two SSH key pairs.

The Makefile manages its own toolchain in `.venv/`
(ansible-core 2.21, the vendored SDK, the test requirements; created on first
use, `make deps` refreshes it) and runs everything through it. That is
deliberate: `ansible-test` always runs pytest and the modules with the
interpreter it was installed into, so a globally installed ansible (Homebrew,
pipx, ...) would need the SDK and pytest installed into *its* Python.
`PYTHON=python3.13 make deps` picks the interpreter the venv is built from
(ansible-core 2.21 needs >= 3.12; `make deps` refuses an older venv and says
so); `make distclean` removes it. The venv also carries an
`ansible_collections/hpe/morpheus` symlink layout on its path, so
`.venv/bin/pytest tests/unit` and pyright resolve the collection's own imports
without `ansible-test`.

`ansible-test` only passes a fixed set of environment variables through to
the plays, so `make integration` renders the environment into
`integration_config.yml` (`scripts/integration-config.sh`) inside a build copy
of the collection under `$TMPDIR` -- the `ansible_collections/hpe/morpheus`
layout ansible-test requires -- and credentials never land in the source
tree. A hand-written `tests/integration/integration_config.yml` (copy the
`.template`; git-ignored) is used when the environment is not set.

**Capabilities**: as with the provider's `TF_ACC_CAPABILITIES`, a target
declares the infrastructure it needs (`morpheus_test_required_capabilities`
in its `vars/main.yml`, default `[all]`) and is skipped unless every entry is
in `MORPHEUS_TEST_CAPABILITIES`. Unlike the provider the default grants `all`
(running `make integration` is already an explicit opt-in); set
`MORPHEUS_TEST_CAPABILITIES=vmware` (etc.) on shared hardware to exclude the
`all` tests.

**Unit tests** (`tests/unit/`) come in two shapes. The cloud module's are
consistency checks only: they pin the hand-written module (its RETURN block
and its wire-mapping/classification tables) against the generated schema, so
a regenerated schema with a new attribute fails until the module classifies
it. Its behaviour is deliberately not unit-tested against a simulated
Morpheus - that only proves the module against its own model of the
appliance - and is covered by the integration target instead. Accepted gaps,
by design: the vSphere/Azure/AWS typed-block wire mappings, the secret-send
contract (`update_secrets`), the visibility-guard fail-open paths and
pre-9.0.2 `backup_provider_ids` handling are exercised only against a live
appliance with the matching credentials and tenancy. (The `force=false`
delete refusal is asserted live by the absent phase.) The user module's unit tests mock the SDK's Python surface and
assert the calls the module makes; see the testing policy in CONTRIBUTING.md.

**Integration tests** (`tests/integration/targets/<module>/`) are harvested
from the Terraform provider's acceptance tests for the matching resource
(`terraform-provider-hpe/morpheus/framework/resources/<name>/`, e.g.
`cloud_test.go` for the cloud).
`setup_morpheus` validates the connection and discovers the roles, key
pairs, groups, clouds and tenant the tests need instead of hardcoding ids. The
`cloud` target only creates HVM (standard) clouds, which need no external
credentials. Every run uses unique
`ansible-test-*` names and removes what it created in an `always:` block;
`make sweep` cleans up after an aborted run.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) for the layout of the collection, how
the schemas are generated, how to write a module and how to run the tests.
