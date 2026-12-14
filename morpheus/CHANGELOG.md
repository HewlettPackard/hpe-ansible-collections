# v0.1.0 Release Notes

This is the first release of the `hpe.morpheus` collection. It has 41 modules:
20 that manage HPE Morpheus resources and 21 that look them up. The modules run
on the Ansible controller and talk to the Morpheus REST API.

## Requirements

- ansible-core 2.21 or later.
- Python 3.12 or later on the controller.
- The Morpheus Python SDK, which ships inside the collection in
  `plugins/module_utils/sdk` but is installed separately with `pip`. Installing
  the collection does not install it. See "Installation" in the README.

## Modules that manage resources

Each module creates, updates and deletes one kind of resource.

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

## Modules that look things up

A lookup module returns one object and never changes anything. It fails when
nothing matches, and when more than one object matches. The exceptions are in
the last column.

| Module | Returns | Select by | Exception |
|---|---|---|---|
| `cloud_affinity_group_info` | A cloud affinity group | `id` or `name` | |
| `cloud_info` | A cloud | `id` or `name` | |
| `cluster_affinity_group_info` | A cluster affinity group | `id` or `name` | |
| `cluster_info` | A cluster | `id` or `name` | |
| `cluster_layout_info` | A cluster layout | `id` or `name` | |
| `compute_server_info` | A compute server | `id` or `name` | |
| `datastore_info` | A datastore | `id` or `name` | `cluster_id` narrows a name to one cluster |
| `group_info` | A group | `id` or `name` | |
| `image_info` | A virtual image | `id` or `name` | |
| `instance_info` | An instance | `id` or `name` | |
| `instance_type_layout_info` | An instance type layout | `id` or `name` | Several matches do not fail; see below |
| `instances_info` | A list of instances | Filters | Returns every match; no match is an empty list |
| `network_info` | A network | `id` or `name` | |
| `option_source_value_info` | One value of an option source | `source`, with `name` or `value` | `source` is required |
| `os_type_info` | An OS type | `id` or `name` | |
| `plugin_info` | An installed plugin | `id` or `code` | |
| `role_info` | A role | `id` or `name` | |
| `service_plan_info` | A service plan | `id` or `name` | |
| `tenant_info` | A tenant | `id` or `name` | |
| `user_info` | A user | `id` or `username` | |
| `whoami_info` | The user the connection logs in as | Nothing | Takes no selector |

## What every module does

- **Connection arguments.** Every module takes the same connection arguments
  (`api_url`, `api_token` and so on). Each except `timeout` can also come from
  an environment variable. Every module is in the `hpe.morpheus.morpheus`
  action group, so a play can set them once with `module_defaults`.
- **Check mode.** Every module supports it.
- **Names ignore case in lookups.** The lookup modules match a name without
  regard to case, as the Morpheus API does.
- **Clearing a value.** Set an argument to `null` to clear it on the appliance.
  Leave the argument out to keep the current value. An empty string also
  clears text; `0` never clears.
- **Errors.** A failed API call reports which request failed, the appliance's
  message and any validation errors it returned.
- **Tracing.** Set `MORPHEUS_API_HTTPTRACE` to get every API request and
  response back in `api_trace`. See "Tracing API calls" in the README.
- **Morpheus version.** When an argument needs a minimum Morpheus version, the
  module checks the appliance first and says so, without sending a request
  the appliance would refuse.

## Notes on individual modules

- **`instance`:** `state` takes `running`, `stopped` and `suspended` as well as
  `present` and `absent`. Volumes with a name or the `root_volume` flag are
  matched to the existing ones by those, in any order; a volume with neither
  is matched by its position.
- **`cloud_affinity_group` and `cluster_affinity_group`:** `servers` sets the
  group's exact members. `affinity_type` is optional on create; Morpheus then
  applies its default, `KEEP_SEPARATE`.
- **All four affinity group modules:** Morpheus 9.1 and later refuse a group
  with no servers. The modules fail before sending such a create, and before
  removing a group's last member.
- **`instance_type_layout_info`:** layouts of different versions and provision
  types can share a name. When several match, the module returns the one with
  the highest display order. `version` narrows the matches; only `id` selects
  one layout exactly.

## Known limitations

- The Morpheus Python SDK is installed separately from the collection. Its
  operation and model names follow the Morpheus API specification and can
  change, so do not rely on them in playbooks or other code.
