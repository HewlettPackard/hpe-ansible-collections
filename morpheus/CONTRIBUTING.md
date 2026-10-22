# Contributing to hpe.morpheus

This document covers the layout of the collection, how its schemas are
generated, how to write a module and how to run the tests. The user-facing
documentation is in `README.md` and in the modules themselves
(`ansible-doc hpe.morpheus.<module>`).

## Layout

```text
galaxy.yml                         collection metadata (hpe.morpheus)
meta/runtime.yml                   ansible-core floor and the `morpheus` action group
plugins/modules/                   hand-written modules
plugins/module_utils/morpheus.py   MorpheusModule: connection arguments, SDK client, error handling
plugins/module_utils/sdk/          Speakeasy-generated Python client for the Morpheus API
plugins/module_utils/schemas/      GENERATED *_gen.py: ARGUMENT_SPEC, rules, RETURN_DOC, dataclass models
plugins/doc_fragments/             hand-written connection options (morpheus.py) and GENERATED *_gen.py option docs
scripts/integration-config.sh      renders the appliance settings into integration_config.yml
tests/unit/                        limited unit tests: schema consistency + API-quirk pinning (see Testing)
tests/integration/                 integration tests (live appliance only)
```

Files named `*_gen.py` are generated from the Morpheus OpenAPI specification
through the `terraform-provider-ai` codegen pipeline
(`tfplugingen-framework generate ansible`) and are overwritten on every run --
do not hand-edit them. The `sdk/` tree is generated separately by Speakeasy
(see "Regenerating the SDK"). Everything else is hand-written.

The schemas are generated for the resources that have a module -- currently
`user`, `cloud`, `image`, `group` and `role` -- and are added one at a time, as each module is
written: `--name <new> --resources` without `--prune` generates the new
schema alongside the existing ones (see "Regenerating the schemas").

## Regenerating the schemas

From a `terraform-provider-ai` workspace checkout (see its `tools/README.md`,
section "Generating the Ansible collection schemas"). The generator reads the
Terraform provider's `specs/` (the provider checkout the workspace points at),
so regenerate from the provider branch whose schema you want: the committed
schemas come from the provider's default branch, the reference for the
collection's modules. `COLLECTION` must point at **this directory** (the
collection root), not the repository root:

```bash
task generate-ansible                                                        # repo checked out as a sibling: ../hpe-ansible-collections/morpheus
task generate-ansible COLLECTION=/path/to/hpe-ansible-collections/morpheus    # any other checkout (absolute path)

# add one resource's schema, leaving the existing ones in place (how modules are added):
task generate-ansible COLLECTION=... ANSIBLE_GEN_ARGS="--name image --resources"

# only the schemas named, removing every other generated one (pass the full list):
task generate-ansible COLLECTION=... ANSIBLE_GEN_ARGS="--name user,cloud,image,group,role --resources --prune"
```

After regenerating, paste the schema's `RETURN_DOC` into the module's
`RETURN` block (a unit test checks they are identical) and review the
header notes of the generated file: they list every attribute the generator
renamed, dropped or decided about (write-only values, `no_log`, attributes
that are never read back). An optional attribute the provider does not mark
computed is returned only when the data source of the same name declares it
-- that is what the API returns (a group's `code`); otherwise it is accepted
but not returned, like the user's `require_password_change`.

## Regenerating the SDK

`plugins/module_utils/sdk/` is Speakeasy output -- every file carries
`DO NOT EDIT`, and `.speakeasy/gen.lock` records the checksum of the
specification it was generated from. It is regenerated from a
`terraform-provider-ai` workspace checkout, which bundles the Morpheus
OpenAPI specification, runs the generator and delivers the result here:

```bash
task update-sdk-python                                                 # spec from morpheus-openapi tf-dev; collection checked out as a sibling: ../hpe-ansible-collections
task update-sdk-python ANSIBLE=/path/to/hpe-ansible-collections        # any other checkout (absolute path)
task update-spec-local GITREF=<branch> && task generate-sdk-python && task sdk-to-ansible ANSIBLE=...   # spec from a branch of the sibling morpheus-openapi checkout
```

The delivery leaves out the SDK's `docs/` tree and other non-runtime files,
so `gen.lock` lists files that are not in this repository; that is expected.

Never fix a generated model by hand: the next regeneration overwrites the
edit, and the module that relied on it silently sends a different request.
Fix the specification (`morpheus-openapi`, branch `tf-dev`) and regenerate.
Until such a fix is merged, a regeneration from `tf-dev` reverts the SDK to
the unfixed shape -- regenerate with the pending fixes applied in the
meantime (the entries below).

### Pending specification fixes

Fixes the committed SDK was generated with that have not yet merged into
`morpheus-openapi` `tf-dev`. Until they have, regenerate from a local branch
of the sibling `morpheus-openapi` checkout that applies every entry on top
of `tf-dev` (`git cherry-pick` each commit, then
`task update-spec-local GITREF=<that branch>`); remove an entry once its
pull request has merged. The committed SDK is `tf-dev` at `ae50afe5` plus:

- `image-module` (commit `14879f44`, "Fix types in the virtualImage
  response schema"; https://github.com/HewlettPackard/morpheus-openapi/pull/397):
  response types the image module's strict response validation requires.
- `ansible-group` (commit `e28879c8`, "Type the cloud ids in the group
  update-zones request";
  https://github.com/HewlettPackard/morpheus-openapi/pull/399):
  the zone items of `PUT /api/groups/{id}/update-zones` carry a required
  integer `id`, as the tenant-scoped twin endpoint already declares. Pinned
  by `test_group.py::TestSDKContract::test_cloud_ids_survive_serialisation`.

After regenerating, run `make units`. The modules depend on the exact wire
shape of a few request models, and each module's `TestSDKContract` pins the
ones it relies on: for the user's and the group's nullable strings a `None`
is omitted and `""` is sent; for the group's `update-zones` request the zone
items carry their `id` (a zone typed as a bare object in the specification
serialises as `{}`, a request that detaches every cloud). A failure there
means the specification the SDK was generated from lacks a fix the module
depends on, not that the test is stale.

## Writing a module

`plugins/modules/user.py` is the reference implementation of a flat
resource; `plugins/modules/group.py` of one whose lists are the complete set
the object holds and whose clouds go through a second endpoint;
`plugins/modules/cloud.py` of one with nested configuration blocks,
write-only secrets and a request body the generated SDK models cannot carry.
Generate the new resource's schema first (e.g.
`ANSIBLE_GEN_ARGS="--name os_type --resources"` to add `os_type` alongside
the existing schemas); a module then combines three
generated/shared pieces:

- `module_utils/schemas/<name>_gen.py` -- `ARGUMENT_SPEC`, relationship rules,
  `CREATE_REQUIRED`, `CREATE_DEFAULTS`, `IMMUTABLE_FIELDS`, `WRITE_ONLY_FIELDS`,
  `RETURN_DOC` and the `<Name>Model` dataclass (generated).
- `doc_fragments/<name>_gen.py` -- the option documentation for those
  arguments (generated).
- `module_utils/morpheus.py` -- `MorpheusModule` (an `AnsibleModule` that
  composes the schema with the `api_*` connection arguments, builds the SDK
  client, translates SDK errors and enforces create-time requirements) and
  `doc_fragments/morpheus.py` for the connection options (hand-written).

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

Add the module to the `morpheus` action group in `meta/runtime.yml`.

Conventions the user module establishes:

- Terraform `required` becomes `CREATE_REQUIRED`, enforced only when creating,
  so updates and deletes need just a selector (`id` or the natural key).
- Spec defaults become `CREATE_DEFAULTS`, applied only when creating
  (`module.apply_create_defaults(desired)`); an argument_spec default would be
  filled in for omitted arguments and turn every partial update into a change.
- Omitted arguments leave the attribute alone, and an update sends only the
  attributes that differ: the API binds just the keys present in the payload.
- An empty string (or `0` for integer references) clears a nullable
  attribute. Check how the API takes the clear: for the user's Linux and
  Windows usernames an explicit `null` is answered with HTTP 500 and `""` is
  what clears them.
- Which attributes clear, and how, is Morpheus behaviour. It is declared in
  the module after the schema is generated (`CLEARABLE_STRINGS` and a
  `NOT_CLEARABLE` reason for every other updatable attribute, held against
  the schema by a unit test -- the provider's `clearable.go`), never derived
  by the generator: the Terraform spec has no notion of clearing (Terraform
  clears by removing the attribute), and an `optional` attribute with
  choices is not clearable just for having them. Ansible validates `choices`
  before the module runs, so a clearable choice-typed attribute
  (`role.default_persona_code`) is overridden in `main()` with the generated
  spec plus `""`, re-documented in the module's `options` (a module option
  replaces the fragment's), and a unit test pins the override to the schema.
- Lists of references the API may extend on its own (`role_ids`) are the set
  the object must hold: missing entries are added, entries the API added on
  its own are left in place. Lists the object owns outright (a group's
  `labels` and `cloud_ids`) are the complete set, as in the Terraform
  provider: compared as sorted sets, sent whole, and an empty list clears
  them.
- Passwords (`*_password`, generated from the provider's write-only `*_wo`
  attributes) are sent on create, and on update only with
  `update_password: always`. Everything in `WRITE_ONLY_FIELDS` is removed
  from the returned object (`user_result()`), passwords and trigger
  arguments the API never reports alike.
- `IMMUTABLE_FIELDS` are checked against the existing object and the module
  fails rather than recreating it; with `state: absent` the same check keeps
  a mismatched selector from deleting an object in another tenant.
- A failed API call is reported as a failure (`module.api_call(...)`), never
  second-guessed by re-reading the object.
- The returned object is `null` when `state: absent` found nothing to delete
  (the generated RETURN documentation says so).

Cross-check the OpenAPI specification against the Morpheus implementation
for the resource: the specification is a contract that drifts, and the
appliance's behaviour is what the module has to match.

## Testing

### Policy

- **Integration tests run only against a live Morpheus appliance**, the one
  configured through `tests/integration/integration_config.yml`. There is no
  fake or mock service; a passing integration run means the appliance
  accepted what the module sent.
- **Unit tests are limited.** They cover what integration cannot: consistency
  with the generated schema, and API quirks the module deliberately codes
  around. They do not re-prove module behaviour against a simulated appliance.
  - **Required:** the module's `RETURN` equals the generated `RETURN_DOC`;
    classification-completeness tests when the module keeps classification
    tables (every generated argument classified exactly once, so a
    regenerated schema with a new attribute fails until a human decides how
    the module manages it); wire-mapping consistency tests where the module
    routes arguments.
  - **Allowed:** one pinning test per API quirk the module codes around
    (for the user's OS usernames an explicit `null` is answered with HTTP
    500, so `""` is what clears them), and direct SDK
    serialisation-contract tests (marshal a request model, assert the wire
    JSON) for the SDK behaviour a module relies on.
  - **Prohibited:** mocked-SDK simulation of normal module behaviour -- CRUD
    happy paths, generic idempotency, generic check/diff mode, auth
    plumbing. A mocked-SDK pass only proves the module against its own model
    of the appliance; that coverage belongs to the integration target.
- **Mocks and fakes are the mechanism, not the licence.** The shared
  `create_autospec` fixtures (`tests/unit/conftest.py`) and canned payload
  builders (`tests/unit/payloads.py`) exist to write the pinning tests above,
  not to simulate the appliance.

### Running the tests

The workflow mirrors the Terraform provider's: export the appliance details
and run `make`. The same variables as the provider's acceptance tests are
accepted, so one exported environment serves both projects.

| Purpose | Collection variable | Terraform provider variable (accepted as fallback) |
|---|---|---|
| Appliance URL | `MORPHEUS_API_URL` | `TF_VAR_testacc_morpheus_url` |
| Access token | `MORPHEUS_API_TOKEN` | `TF_VAR_testacc_morpheus_access_token` |
| Username / password | `MORPHEUS_API_USERNAME`, `MORPHEUS_API_PASSWORD` | `TF_VAR_testacc_morpheus_username`, `TF_VAR_testacc_morpheus_password` |
| Sub-tenant login | `MORPHEUS_API_TENANT_SUBDOMAIN` | -- |
| TLS verification | `MORPHEUS_API_VALIDATE_CERTS=false` | `TF_VAR_testacc_morpheus_insecure=true` |
| Capabilities | `MORPHEUS_TEST_CAPABILITIES` (default `all`) | `TF_ACC_CAPABILITIES` |
| API tracing | `MORPHEUS_API_HTTPTRACE` (on whenever set), `MORPHEUS_API_HTTPTRACE_SHOW_SECRETS`, `MORPHEUS_API_HTTPTRACE_PRETTY_PRINT` | the same variables |

A token takes precedence: when one is set the username, password and
tenant subdomain are not written into the configuration.

```bash
export MORPHEUS_API_URL=https://morpheus.example.com MORPHEUS_API_TOKEN=...
make test                                   # sanity + units + integration
make integration TARGETS=user               # one target
make integration PHASES=create KEEP=1       # only the create phase, leave the users on the appliance
MORPHEUS_API_HTTPTRACE=1 make integration ANSIBLE_TEST_ARGS=-v   # trace every API exchange (see below)
MORPHEUS_API_HTTPTRACE=1 MORPHEUS_API_HTTPTRACE_PRETTY_PRINT=1 make integration ANSIBLE_TEST_ARGS=-v   # ... readable: indented bodies, yaml results
make sweep                                  # delete ansible-test-* leftovers (the provider's `make sweep`)
make pyright                                # static type checking of the collection's Python (pyrightconfig.json)
```

**Tracing the API calls a test makes.** `MORPHEUS_API_HTTPTRACE` (the
provider's switch; see "Tracing API calls" in the README) is passed through
to the module tasks exactly as exported -- `ansible-test` drops it, so
`scripts/integration-config.sh` writes it, with
`MORPHEUS_API_HTTPTRACE_SHOW_SECRETS` and `MORPHEUS_API_HTTPTRACE_PRETTY_PRINT`,
into `morpheus_test_environment` in `integration_config.yml` and each target
sets that as the `environment:` of its module tasks. The exchanges come back
as `api_trace` in every result: shown whenever a task fails, and for every
task with `ANSIBLE_TEST_ARGS=-v` (`ansible-test` forwards its verbosity to
`ansible-playbook`).

The dumps are multi-line strings, which only the **yaml result format**
prints as blocks (the default json format prints each result on one escaped
line); see "Tracing API calls" in the README for the three steps. The same
variables drive `make integration`, but `ansible-test` drops
`ANSIBLE_CALLBACK_RESULT_FORMAT` along with the rest of the `ANSIBLE_*`
environment, so `scripts/ansible-cfg.py` keeps the `ansible.cfg` ansible-test
reads from the build copy (`tests/integration/integration.cfg`; a committed
one would be copied and only gain the setting) in step with the environment:
the exported `ANSIBLE_CALLBACK_RESULT_FORMAT` when there is one, otherwise
`yaml` when `MORPHEUS_API_HTTPTRACE_PRETTY_PRINT` is set, otherwise Ansible's
json -- in which case a setting written for an earlier run is removed again,
so nothing carries over in the build copy (`make layout` clears the file
before every run as well). Tracing on its own leaves the rendering alone, as
it does for `ansible-playbook`. `make sweep` runs `ansible-playbook`
directly, so the exported variables reach it as they are.
The unit tests pin the recorder against the real SDK, its redaction and the
pretty-print form (`tests/unit/plugins/module_utils/test_httptrace.py`), the
script's handling of the result format (`tests/unit/scripts/test_ansible_cfg.py`), and
the failure description -- reason, failing request, hints -- in
`tests/unit/plugins/module_utils/test_morpheus.py`.

**Inspecting what a test creates.** Each target is split into phases (for
`user`: `create`, `check_mode`, `update`, `errors`, `absent`, see its
`defaults/main.yml`). `PHASES=` runs a subset in canonical order -- `create`
is always needed, the other phases depend only on the user it makes -- and
`KEEP=1` skips the end-of-run cleanup and prints the names and ids left
behind, so you can look at them in the Morpheus UI or API; `make sweep`
removes them afterwards. The `absent` phase deletes the users itself, so pair
`KEEP=1` with phases that stop before it. Both knobs, and
`MORPHEUS_TEST_PREFIX` (the name prefix of everything the tests create),
travel through `integration_config.yml` like the connection settings.

The Makefile manages its own toolchain in `.venv/` (ansible-core, the vendored
SDK, the test requirements; created on first use, `make deps` refreshes it)
and runs everything through it. That is deliberate: `ansible-test` always
runs pytest and the modules with the interpreter it was installed into, so a
globally installed ansible (Homebrew, pipx, ...) would need the SDK and
pytest installed into *its* Python. The collection supports ansible-core
>= 2.17; the developer toolchain needs >= 2.19, whose
`ansible.module_utils.testing` the unit tests use. `PYTHON=python3.12 make deps`
picks the interpreter the venv is built from (the SDK needs >= 3.10);
`make distclean` removes it. The venv also carries an
`ansible_collections/hpe/morpheus` symlink layout on its path, so
`.venv/bin/pytest tests/unit` and pyright resolve the collection's own imports
without `ansible-test`.

`ansible-test` only passes a fixed set of environment variables through to
the plays, so `make integration` renders the environment into
`integration_config.yml` (`scripts/integration-config.sh`, readable by you
only) inside a build copy of the collection under `$TMPDIR` -- the
`ansible_collections/hpe/morpheus` layout ansible-test requires -- and
credentials never land in the source tree. A hand-written
`tests/integration/integration_config.yml` (copy the `.template`; git-ignored)
is used when the environment is not set.

**Capabilities**: as with the provider's `TF_ACC_CAPABILITIES`, a target
declares the infrastructure it needs (`morpheus_test_required_capabilities`
in its `vars/main.yml`, default `[all]`) and is skipped unless every entry is
in `MORPHEUS_TEST_CAPABILITIES`. Unlike the provider the default grants `all`
(running `make integration` is already an explicit opt-in); set
`MORPHEUS_TEST_CAPABILITIES=vmware` (etc.) on shared hardware to exclude the
`all` tests.

**Unit tests** (`tests/unit/`) are limited to the policy above;
`tests/unit/plugins/modules/test_cloud.py` is the reference implementation --
consistency checks pinning the hand-written module against its generated
schema (`RETURN` vs `RETURN_DOC`, classification completeness, wire mapping)
plus pinning tests for the API quirks the module codes around. A pinning test
wires the mocked SDK's responses and asserts the one call that encodes the
quirk -- here, that `""` (not `null`, which the API answers with HTTP 500) is
what clears the OS usernames:

```python
def test_clears_os_usernames_with_empty_strings(sdk, run_module):
    existing_user(sdk, linuxUsername="lin", windowsUsername="win")   # list_users/get_user return this user
    updated_user(sdk)                                                # the read-back after the PUT

    result = run_module(user_module.main, {**BASE_ARGS, "linux_username": "", "windows_username": ""})

    sdk.users.update_user.assert_called_once_with(id=100, user={"linux_username": "", "windows_username": ""})
```

`test_user.py` predates this policy and keeps its broader mocked-SDK
coverage; do not copy its breadth into new modules.

**Integration tests** (`tests/integration/targets/<module>/`) are harvested
from the Terraform provider's acceptance tests for the matching resource
(`terraform-provider-hpe/morpheus/framework/resources/<name>/resource_test.go`).
`setup_morpheus` validates the connection and discovers the roles/key pairs
the tests need instead of hardcoding ids. Every run uses unique
`ansible-test-*` names and removes what it created in an `always:` block;
`make sweep` cleans up after an aborted run.

A target runs as an Ansible role, so its facts must not collide with
Ansible's reserved variables, which win over `set_fact` silently:
`role_name`, `role_path`, `role_uuid`, `role_names`, `ansible_role_name`
and the other [magic variables](https://docs.ansible.com/ansible/latest/reference_appendices/special_variables.html).
The `role` target once set `role_name` and every step then ran against a
role literally named `role` -- and passed, because the checks compared
against the same variable. Name a target's facts `<module>_…` when that
cannot collide (`user_name`, `cloud_name`) and `test_<module>_…` when it can
(`test_role_name`).
