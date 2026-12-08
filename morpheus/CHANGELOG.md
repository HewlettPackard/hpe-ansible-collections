# v0.1.0 Release Notes

The first release of the `hpe.morpheus` collection: 41 modules that manage and
look up HPE Morpheus resources from the Ansible controller through the Morpheus
REST API.

## Requirements

- ansible-core 2.21 or later.
- Python 3.12 or later on the controller.
- The Morpheus Python SDK bundled in `plugins/module_utils/sdk`, installed with
  `pip` in the Python environment that runs the modules. Installing the
  collection does not install it. See "Installation" and "Dependencies" in the
  README.

## Modules that manage resources

| Module | Manages |
|---|---|
| `cloud` | Clouds |
| `cloud_affinity_group` | Cloud affinity groups |
| `cloud_affinity_group_member` | The members of a cloud affinity group |
| `cluster` | Clusters |
| `cluster_affinity_group` | Cluster affinity groups |
| `cluster_affinity_group_member` | The members of a cluster affinity group |
| `group` | Groups |
| `image` | Virtual images |
| `instance` | Instances, including their power state |
| `license` | The appliance licence |
| `network` | Networks |
| `network_pool` | IPv4 address pools |
| `network_pool_server` | IPAM integrations (network pool servers) |
| `plugin` | Plugins |
| `role` | Roles |
| `service_plan` | Service plans |
| `setting_appliance` | The appliance settings |
| `setting_backup` | The backup settings |
| `tenant` | Tenants |
| `user` | Users |

## Lookup modules

Each `*_info` module looks one object up by `id` or by `name`, never changes
anything, and fails when nothing matches or when several objects match.
Exceptions:

- `instances_info` lists the instances matching its filters.
- `whoami_info` takes no selector: it returns the authenticated user.
- `user_info` looks up by `id` or `username` (not `name`).
- `plugin_info` looks up by `id` or `code` (not `name`).
- `option_source_value_info` reads the option source named by `source`, which
  is required, and selects one of its values by `name` and/or `value`, not by
  `id`.
- `instance_type_layout_info` does not fail when several layouts share a name;
  it returns the one with the highest display order.

`cloud_affinity_group_info`, `cloud_info`, `cluster_affinity_group_info`,
`cluster_info`, `cluster_layout_info`, `compute_server_info`, `datastore_info`,
`group_info`, `image_info`, `instance_info`, `instance_type_layout_info`,
`instances_info`, `network_info`, `option_source_value_info`, `os_type_info`,
`plugin_info`, `role_info`, `service_plan_info`, `tenant_info`, `user_info` and
`whoami_info`.

## Common behaviour

- **One set of connection arguments.** Every module takes the same connection
  arguments, each except `timeout` with an environment variable fallback, and
  belongs to the `hpe.morpheus.morpheus` action group, so a play sets them once
  with `module_defaults`.
- **Check mode.** Every module supports check mode.
- **Clearing an attribute.** Set a clearable argument to `null` to clear the
  attribute on the appliance; omit the argument to leave it unchanged. `0` is
  never a clear.
- **Errors name the failing request.** An API failure reports the operation and
  the request that failed, as well as the appliance's message.
- **API tracing.** Setting `MORPHEUS_API_HTTPTRACE` returns every API request
  and response in `api_trace`; `MORPHEUS_API_HTTPTRACE_PRETTY_PRINT` formats the
  traced bodies. See "Tracing API calls" in the README.
- **Appliance version checks.** A module that needs a minimum Morpheus version
  for an argument checks the appliance's version and says so, rather than
  sending a request the appliance would reject.

## Notes on individual modules

- `instance`: `state` takes `running`, `stopped` and `suspended` as well as
  `present` and `absent`. Volumes that are named or flagged with `root_volume`
  are matched by name or root flag regardless of their order in the task
  (MORPH-20900); unnamed, unflagged volumes still match by position.
- `cloud_affinity_group` and `cluster_affinity_group`: `servers` sets the
  group's exact membership. `affinity_type` is optional on create; Morpheus
  then applies its default, `KEEP_SEPARATE`. Morpheus 9.1 and later refuse a
  group with no servers, so there the modules fail a create that names no
  server, and an update that would empty the group, before sending anything.
- `instance_type_layout_info`: layouts for different versions and provision
  types can share a name, so the module returns the match with the highest
  display order. `version` only narrows the matches by name, and layouts of
  different provision types can still share both name and version. Use `id` to
  select one exactly.

## Known limitations

- The Morpheus Python SDK is installed separately from the collection (see
  Requirements). Its operation and model names follow the Morpheus API
  specification and are not a stable interface for playbooks or other code.
- Most option and return descriptions are generated from the Morpheus API
  specification, so a few Terraform terms, such as "replacement", remain in
  them. The module notes explain them where they occur.
