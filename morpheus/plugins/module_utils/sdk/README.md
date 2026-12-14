# openapi

Developer-friendly & type-safe Python SDK specifically catered to leverage *openapi* API.

[![Built by Speakeasy](https://img.shields.io/badge/Built_by-SPEAKEASY-374151?style=for-the-badge&labelColor=f3f4f6)](https://www.speakeasy.com/?utm_source=openapi&utm_campaign=python)
[![License: AGPL-3.0-only](https://img.shields.io/badge/LICENSE_//_AGPL--3.0--only-3b5bdb?style=for-the-badge&labelColor=eff6ff)](https://www.gnu.org/licenses/agpl-3.0.html)


<br /><br />
> [!IMPORTANT]
> This SDK is not yet ready for production use. Delete this section before > publishing to a package manager.

<!-- Start Summary [summary] -->
## Summary

Morpheus API: Morpheus is a powerful cloud management tool that provides provisioning, monitoring, logging, backups, and application deployment strategies.

This document describes the Morpheus API protocol and the available endpoints. Sections are organized in the same manner as they appear in the Morpheus UI.

More information about the API can be found at https://docs.morpheusdata.com
<!-- End Summary [summary] -->

<!-- Start Table of Contents [toc] -->
## Table of Contents
<!-- $toc-max-depth=2 -->
* [openapi](#openapi)
  * [SDK Installation](#sdk-installation)
  * [IDE Support](#ide-support)
  * [SDK Example Usage](#sdk-example-usage)
  * [Authentication](#authentication)
  * [Available Resources and Operations](#available-resources-and-operations)
  * [File uploads](#file-uploads)
  * [Retries](#retries)
  * [Error Handling](#error-handling)
  * [Server Selection](#server-selection)
  * [Custom HTTP Client](#custom-http-client)
  * [Resource Management](#resource-management)
  * [Debugging](#debugging)
* [Development](#development)
  * [Maturity](#maturity)
  * [Contributions](#contributions)

<!-- End Table of Contents [toc] -->

<!-- Start SDK Installation [installation] -->
## SDK Installation

> [!TIP]
> To finish publishing your SDK to PyPI you must [run your first generation action](https://www.speakeasy.com/docs/github-setup#step-by-step-guide).


> [!NOTE]
> **Python version upgrade policy**
>
> Once a Python version reaches its [official end of life date](https://devguide.python.org/versions/), a 3-month grace period is provided for users to upgrade. Following this grace period, the minimum python version supported in the SDK will be updated.

The SDK can be installed with *uv*, *pip*, or *poetry* package managers.

### uv

*uv* is a fast Python package installer and resolver, designed as a drop-in replacement for pip and pip-tools. It's recommended for its speed and modern Python tooling capabilities.

```bash
uv add git+<UNSET>.git
```

### PIP

*PIP* is the default package installer for Python, enabling easy installation and management of packages from PyPI via the command line.

```bash
pip install git+<UNSET>.git
```

### Poetry

*Poetry* is a modern tool that simplifies dependency management and package publishing by using a single `pyproject.toml` file to handle project metadata and dependencies.

```bash
poetry add git+<UNSET>.git
```

### Shell and script usage with `uv`

You can use this SDK in a Python shell with [uv](https://docs.astral.sh/uv/) and the `uvx` command that comes with it like so:

```shell
uvx --from openapi python
```

It's also possible to write a standalone Python script without needing to set up a whole project like so:

```python
#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "openapi",
# ]
# ///

from openapi import SDK

sdk = SDK(
  # SDK arguments
)

# Rest of script here...
```

Once that is saved to a file, you can run it with `uv run script.py` where
`script.py` can be replaced with the actual file name.
<!-- End SDK Installation [installation] -->

<!-- Start IDE Support [idesupport] -->
## IDE Support

### PyCharm

Generally, the SDK will work well with most IDEs out of the box. However, when using PyCharm, you can enjoy much better integration with Pydantic by installing an additional plugin.

- [PyCharm Pydantic Plugin](https://docs.pydantic.dev/latest/integrations/pycharm/)
<!-- End IDE Support [idesupport] -->

<!-- Start SDK Example Usage [usage] -->
## SDK Example Usage

### Example

```python
# Synchronous Example
from openapi import SDK


with SDK(
    bearer_auth="<YOUR_BEARER_TOKEN_HERE>",
) as sdk:

    res = sdk.activity.list_activity(max=25, offset=0, sort="name", order="asc", name="example", user_id=6, tenant_id=3, timeframe="month")

    # Handle response
    print(res)
```

</br>

The same SDK client can also be used to make asynchronous requests by importing asyncio.

```python
# Asynchronous Example
import asyncio
from openapi import SDK

async def main():

    async with SDK(
        bearer_auth="<YOUR_BEARER_TOKEN_HERE>",
    ) as sdk:

        res = await sdk.activity.list_activity_async(max=25, offset=0, sort="name", order="asc", name="example", user_id=6, tenant_id=3, timeframe="month")

        # Handle response
        print(res)

asyncio.run(main())
```
<!-- End SDK Example Usage [usage] -->

<!-- Start Authentication [security] -->
## Authentication

### Per-Client Security Schemes

This SDK supports the following security scheme globally:

| Name          | Type | Scheme      |
| ------------- | ---- | ----------- |
| `bearer_auth` | http | HTTP Bearer |

To authenticate with the API the `bearer_auth` parameter must be set when initializing the SDK client instance. For example:
```python
from openapi import SDK


with SDK(
    bearer_auth="<YOUR_BEARER_TOKEN_HERE>",
) as sdk:

    res = sdk.activity.list_activity(max=25, offset=0, sort="name", order="asc", name="example", user_id=6, tenant_id=3, timeframe="month")

    # Handle response
    print(res)

```

### Per-Operation Security Schemes

Some operations in this SDK require the security scheme to be specified at the request level. For example:
```python
from openapi import SDK, models


with SDK() as sdk:

    res = sdk.cypher.list_cypher_keys(security=models.ListCypherKeysSecurity(

    ), lease_token="5bd808dc-82bb-4974-b699-5f1cdd3cc503", list=False, key="secret/test", max=25, offset=0, sort="name", direction="asc")

    # Handle response
    print(res)

```
<!-- End Authentication [security] -->

<!-- Start Available Resources and Operations [operations] -->
## Available Resources and Operations

<details open>
<summary>Available methods</summary>

### [Activity](docs/sdks/activitysdk/README.md)

* [list_activity](docs/sdks/activitysdk/README.md#list_activity) - Retrieves Activity

### [AffinityGroups](docs/sdks/affinitygroups/README.md)

* [get_affinity_group](docs/sdks/affinitygroups/README.md#get_affinity_group) - Get a Specific Affinity Group
* [update_affinity_group](docs/sdks/affinitygroups/README.md#update_affinity_group) - Update an Affinity Group
* [delete_affinity_group](docs/sdks/affinitygroups/README.md#delete_affinity_group) - Delete an Affinity Group
* [list_affinity_group_violations](docs/sdks/affinitygroups/README.md#list_affinity_group_violations) - Get Active Affinity Rule Violations
* [get_host_vm_group](docs/sdks/affinitygroups/README.md#get_host_vm_group) - Get a Specific Host / VM Group
* [update_host_vm_group](docs/sdks/affinitygroups/README.md#update_host_vm_group) - Update a Host / VM Group
* [delete_host_vm_group](docs/sdks/affinitygroups/README.md#delete_host_vm_group) - Delete a Host / VM Group

### [Alerts](docs/sdks/alerts/README.md)

* [list_alerts](docs/sdks/alerts/README.md#list_alerts) - List All Alerts
* [add_alerts](docs/sdks/alerts/README.md#add_alerts) - Create a New Alert
* [get_alerts](docs/sdks/alerts/README.md#get_alerts) - Get a Specific Alert
* [update_alerts](docs/sdks/alerts/README.md#update_alerts) - Update Alert
* [delete_alerts](docs/sdks/alerts/README.md#delete_alerts) - Delete a Specific Alert

### [ApplianceSettings](docs/sdks/appliancesettingssdk/README.md)

* [list_appliance_settings](docs/sdks/appliancesettingssdk/README.md#list_appliance_settings) - Get Appliance Settings
* [update_appliance_settings](docs/sdks/appliancesettingssdk/README.md#update_appliance_settings) - Update Appliance Settings
* [set_appliance_settings_maintenance_mode](docs/sdks/appliancesettingssdk/README.md#set_appliance_settings_maintenance_mode) - Toggle Maintenance Mode
* [reindex](docs/sdks/appliancesettingssdk/README.md#reindex) - Reindex Search
* [list_appliance_settings_zone_types](docs/sdks/appliancesettingssdk/README.md#list_appliance_settings_zone_types) - List Appliance Zone Types

### [Approvals](docs/sdks/approvals/README.md)

* [get_approvals_item](docs/sdks/approvals/README.md#get_approvals_item) - Retrieves a Specific Approval Item
* [update_approvals_item](docs/sdks/approvals/README.md#update_approvals_item) - Updates a Specific Approval Item
* [list_approvals](docs/sdks/approvals/README.md#list_approvals) - Retrieves all Approvals
* [get_approvals](docs/sdks/approvals/README.md#get_approvals) - Retrieves a Specific Approval

### [Apps](docs/sdks/apps/README.md)

* [list_apps](docs/sdks/apps/README.md#list_apps) - Get All Apps
* [add_apps](docs/sdks/apps/README.md#add_apps) - Create an App
* [get_app](docs/sdks/apps/README.md#get_app) - Get a Specific App
* [update_app](docs/sdks/apps/README.md#update_app) - Updating an App
* [delete_app](docs/sdks/apps/README.md#delete_app) - Delete an App
* [add_app_instance](docs/sdks/apps/README.md#add_app_instance) - Add Existing Instance to App
* [apply_app_state](docs/sdks/apps/README.md#apply_app_state) - Apply State of an App
* [add_app_undo_delete](docs/sdks/apps/README.md#add_app_undo_delete) - Undo Delete of an App
* [prepare_app_apply](docs/sdks/apps/README.md#prepare_app_apply) - Prepare To Apply an App
* [refresh_app_state](docs/sdks/apps/README.md#refresh_app_state) - Refresh State of an App
* [remove_app_instance](docs/sdks/apps/README.md#remove_app_instance) - Remove Instance from App
* [get_app_security_groups](docs/sdks/apps/README.md#get_app_security_groups) - Get Security Groups for an App
* [set_app_security_groups](docs/sdks/apps/README.md#set_app_security_groups) - Set Security Groups for an App
* [get_app_state](docs/sdks/apps/README.md#get_app_state) - Get State of an App
* [validate_app_state](docs/sdks/apps/README.md#validate_app_state) - Validate Apply State for an App

### [Archives](docs/sdks/archives/README.md)

* [list_archive_buckets](docs/sdks/archives/README.md#list_archive_buckets) - Get All Archive Buckets
* [add_archive_bucket](docs/sdks/archives/README.md#add_archive_bucket) - Create an Archive Bucket
* [get_archive_bucket](docs/sdks/archives/README.md#get_archive_bucket) - Get a Specific Archive Bucket
* [update_archive_bucket](docs/sdks/archives/README.md#update_archive_bucket) - Update an Archive Bucket
* [delete_archive_bucket](docs/sdks/archives/README.md#delete_archive_bucket) - Delete an Archive Bucket
* [list_archive_files](docs/sdks/archives/README.md#list_archive_files) - Get All Archive Files
* [add_archive_file](docs/sdks/archives/README.md#add_archive_file) - Upload Archive File
* [get_archive_file](docs/sdks/archives/README.md#get_archive_file) - Download an Archive File
* [get_archive_file_detail](docs/sdks/archives/README.md#get_archive_file_detail) - Get Archive File Details
* [delete_archive_file](docs/sdks/archives/README.md#delete_archive_file) - Delete Archive File
* [get_archive_file_links](docs/sdks/archives/README.md#get_archive_file_links) - Get Archive File Links
* [add_archive_file_link](docs/sdks/archives/README.md#add_archive_file_link) - Create an Archive File Link
* [delete_archive_file_link](docs/sdks/archives/README.md#delete_archive_file_link) - Delete an Archive File Link
* [get_archive_public_file](docs/sdks/archives/README.md#get_archive_public_file) - Download a Public Archive File
* [get_archive_public_file_link](docs/sdks/archives/README.md#get_archive_public_file_link) - Download an Archive File Link

### [Authentication](docs/sdks/authentication/README.md)

* [reset_password](docs/sdks/authentication/README.md#reset_password) - Reset user password
* [forgot_password](docs/sdks/authentication/README.md#forgot_password) - Request a reset password email
* [whoami](docs/sdks/authentication/README.md#whoami) - Whoami
* [get_access_token](docs/sdks/authentication/README.md#get_access_token) - Get Access Token

### [Automation](docs/sdks/automation/README.md)

* [list_execute_schedules](docs/sdks/automation/README.md#list_execute_schedules) - Retrieves all Execute Schedules
* [add_execute_schedules](docs/sdks/automation/README.md#add_execute_schedules) - Creates a Execute Schedule
* [get_execute_schedules](docs/sdks/automation/README.md#get_execute_schedules) - Retrieves a Specific Execute Schedule
* [update_execute_schedules](docs/sdks/automation/README.md#update_execute_schedules) - Updates a Execute Schedule
* [remove_execute_schedules](docs/sdks/automation/README.md#remove_execute_schedules) - Deletes a Execute Schedule
* [execute_execution_request](docs/sdks/automation/README.md#execute_execution_request) - Executes an Execution Request
* [get_execution_request](docs/sdks/automation/README.md#get_execution_request) - Retrieves a Specific Execution Request
* [list_power_schedules](docs/sdks/automation/README.md#list_power_schedules) - Retrieves all Power Schedules
* [add_power_schedules](docs/sdks/automation/README.md#add_power_schedules) - Creates a Power Schedule
* [get_power_schedules](docs/sdks/automation/README.md#get_power_schedules) - Retrieves a Specific Power Schedule
* [update_power_schedules](docs/sdks/automation/README.md#update_power_schedules) - Updates a Power Schedule
* [remove_power_schedules](docs/sdks/automation/README.md#remove_power_schedules) - Deletes a Power Schedule
* [add_power_schedule_instances](docs/sdks/automation/README.md#add_power_schedule_instances) - Add Instances to a Power Schedule
* [add_power_schedule_servers](docs/sdks/automation/README.md#add_power_schedule_servers) - Add Servers to a Power Schedule
* [delete_power_schedule_instances](docs/sdks/automation/README.md#delete_power_schedule_instances) - Remove Instances from a Power Schedule
* [delete_power_schedule_servers](docs/sdks/automation/README.md#delete_power_schedule_servers) - Remove Servers from a Power Schedule
* [list_scale_thresholds](docs/sdks/automation/README.md#list_scale_thresholds) - Retrieves all Scale Thresholds
* [add_scale_thresholds](docs/sdks/automation/README.md#add_scale_thresholds) - Creates a Scale Threshold
* [get_scale_thresholds](docs/sdks/automation/README.md#get_scale_thresholds) - Retrieves a Specific Scale Threshold
* [update_scale_thresholds](docs/sdks/automation/README.md#update_scale_thresholds) - Updates a Scale Threshold
* [remove_scale_thresholds](docs/sdks/automation/README.md#remove_scale_thresholds) - Deletes a Scale Threshold
* [list_tasks](docs/sdks/automation/README.md#list_tasks) - Retrieves all Tasks
* [add_tasks](docs/sdks/automation/README.md#add_tasks) - Creates a Task
* [get_tasks](docs/sdks/automation/README.md#get_tasks) - Retrieves a Specific Task
* [update_tasks](docs/sdks/automation/README.md#update_tasks) - Updates a Task
* [remove_tasks](docs/sdks/automation/README.md#remove_tasks) - Deletes a Task
* [execute_tasks](docs/sdks/automation/README.md#execute_tasks) - Executes a Task
* [list_workflows](docs/sdks/automation/README.md#list_workflows) - Retrieves all Workflows
* [add_workflows](docs/sdks/automation/README.md#add_workflows) - Creates a Workflow
* [get_workflows](docs/sdks/automation/README.md#get_workflows) - Retrieves a Specific Workflow
* [update_workflows](docs/sdks/automation/README.md#update_workflows) - Updates a Workflow
* [remove_workflows](docs/sdks/automation/README.md#remove_workflows) - Deletes a Workflow
* [execute_workflows](docs/sdks/automation/README.md#execute_workflows) - Executes a Workflow
* [list_task_types](docs/sdks/automation/README.md#list_task_types) - Retrieves all Task Types
* [get_task_types](docs/sdks/automation/README.md#get_task_types) - Retrieves a Specific Task Type

### [BackupSettings](docs/sdks/backupsettingssdk/README.md)

* [list_backup_settings](docs/sdks/backupsettingssdk/README.md#list_backup_settings) - Get Backup Settings
* [update_backup_settings](docs/sdks/backupsettingssdk/README.md#update_backup_settings) - Update Backup Settings

### [Backups](docs/sdks/backups/README.md)

* [list_backups](docs/sdks/backups/README.md#list_backups) - Retrieves all Backups
* [add_backups](docs/sdks/backups/README.md#add_backups) - Creates a Backup
* [validate_backup_create](docs/sdks/backups/README.md#validate_backup_create) - Validates a Backup Configuration
* [get_backups](docs/sdks/backups/README.md#get_backups) - Retrieves a Specific Backup
* [update_backups](docs/sdks/backups/README.md#update_backups) - Updates a Backup
* [remove_backups](docs/sdks/backups/README.md#remove_backups) - Deletes a Backup
* [execute_backups](docs/sdks/backups/README.md#execute_backups) - Executes a Backup
* [list_backup_jobs](docs/sdks/backups/README.md#list_backup_jobs) - Retrieves all Backup Jobs
* [add_backup_jobs](docs/sdks/backups/README.md#add_backup_jobs) - Creates a Backup Job
* [get_backup_jobs](docs/sdks/backups/README.md#get_backup_jobs) - Retrieves a Specific Backup Job
* [update_backup_jobs](docs/sdks/backups/README.md#update_backup_jobs) - Updates a Backup Job
* [remove_backup_jobs](docs/sdks/backups/README.md#remove_backup_jobs) - Deletes a Backup Job
* [execute_backup_jobs](docs/sdks/backups/README.md#execute_backup_jobs) - Executes a Backup Job
* [list_backup_results](docs/sdks/backups/README.md#list_backup_results) - Retrieves all Backup Results
* [get_backup_results](docs/sdks/backups/README.md#get_backup_results) - Retrieves a Specific Backup Result
* [remove_backup_results](docs/sdks/backups/README.md#remove_backup_results) - Deletes a Backup Result
* [list_backup_restores](docs/sdks/backups/README.md#list_backup_restores) - Retrieves all Backup Restores
* [execute_backup_restore](docs/sdks/backups/README.md#execute_backup_restore) - Executes a Backup Restore
* [get_backup_restores](docs/sdks/backups/README.md#get_backup_restores) - Retrieves a Specific Backup Restore
* [remove_backup_restores](docs/sdks/backups/README.md#remove_backup_restores) - Deletes a Backup Restore
* [list_backup_types](docs/sdks/backups/README.md#list_backup_types) - Retrieves all Backup Types
* [get_backup_type](docs/sdks/backups/README.md#get_backup_type) - Retrieves a Specific Backup Type

### [Billing](docs/sdks/billing/README.md)

* [list_billing_account](docs/sdks/billing/README.md#list_billing_account) - Retrieves billing information for the requesting user's account.
* [get_billing_account](docs/sdks/billing/README.md#get_billing_account) - This endpoint will retrieve a specific account by id if the user has permission to access it
* [list_billing_instances](docs/sdks/billing/README.md#list_billing_instances) - Retrieves billing information for all instances on the requestor's account.
* [get_billing_instances_identifier](docs/sdks/billing/README.md#get_billing_instances_identifier) - Retrieves billing information for an instance in the requestor's account. Use instanceUUID whenever possible.
* [list_billing_servers](docs/sdks/billing/README.md#list_billing_servers) - Retrieves billing information for all servers (container hosts) on the requestor's account.
* [get_billing_servers_identifier](docs/sdks/billing/README.md#get_billing_servers_identifier) - Retrieves billing information for a specific server (container host) in the requestor's account. Use refUUID whenever possible.
* [list_billing_zone](docs/sdks/billing/README.md#list_billing_zone) - Retrieves billing information for all zones on the requestor's account.
* [get_billing_zone_identifier](docs/sdks/billing/README.md#get_billing_zone_identifier) - Retrieves billing information for a specific zone in the requestor's account. Use zoneUUID whenever possible.

### [Blueprints](docs/sdks/blueprints/README.md)

* [list_blueprints](docs/sdks/blueprints/README.md#list_blueprints) - Get All Blueprints
* [add_blueprint](docs/sdks/blueprints/README.md#add_blueprint) - Create a Blueprint
* [get_blueprint](docs/sdks/blueprints/README.md#get_blueprint) - Get a Specific Blueprint
* [update_blueprint](docs/sdks/blueprints/README.md#update_blueprint) - Updating a Blueprint
* [delete_blueprint](docs/sdks/blueprints/README.md#delete_blueprint) - Delete a Blueprint
* [update_blueprint_image](docs/sdks/blueprints/README.md#update_blueprint_image) - Update Blueprint Image
* [update_blueprint_permissions](docs/sdks/blueprints/README.md#update_blueprint_permissions) - Update Blueprint Permissions

### [Budgets](docs/sdks/budgets/README.md)

* [list_budgets](docs/sdks/budgets/README.md#list_budgets) - Retrieves all Budgets
* [add_budgets](docs/sdks/budgets/README.md#add_budgets) - Creates a Budget
* [get_budgets](docs/sdks/budgets/README.md#get_budgets) - Retrieves a Specific Budget
* [update_budgets](docs/sdks/budgets/README.md#update_budgets) - Updates a Budget
* [remove_budgets](docs/sdks/budgets/README.md#remove_budgets) - Deletes a Budget

### [CatalogItems](docs/sdks/catalogitems/README.md)

* [list_catalog_item_types](docs/sdks/catalogitems/README.md#list_catalog_item_types) - Get All Catalog Item Types
* [add_catalog_item_type](docs/sdks/catalogitems/README.md#add_catalog_item_type) - Create a Catalog Item Type
* [add_catalog_item_type_multipart](docs/sdks/catalogitems/README.md#add_catalog_item_type_multipart) - Create a Catalog Item Type
* [get_catalog_item_type](docs/sdks/catalogitems/README.md#get_catalog_item_type) - Get a Specific Catalog Item Type
* [update_catalog_item_type](docs/sdks/catalogitems/README.md#update_catalog_item_type) - Update a Catalog Item Type
* [update_catalog_item_type_multipart](docs/sdks/catalogitems/README.md#update_catalog_item_type_multipart) - Update a Catalog Item Type
* [remove_catalog_item_type](docs/sdks/catalogitems/README.md#remove_catalog_item_type) - Delete a Catalog Item Type
* [update_catalog_item_type_logo](docs/sdks/catalogitems/README.md#update_catalog_item_type_logo) - Update Logo For Catalog Item Type

### [Checks](docs/sdks/checks/README.md)

* [list_check_apps](docs/sdks/checks/README.md#list_check_apps) - List All Check Apps
* [add_check_apps](docs/sdks/checks/README.md#add_check_apps) - Create a New Check App
* [update_mute_all_check_apps](docs/sdks/checks/README.md#update_mute_all_check_apps) - Mute All Check Apps
* [get_check_apps](docs/sdks/checks/README.md#get_check_apps) - Get a Specific Check App
* [update_check_apps](docs/sdks/checks/README.md#update_check_apps) - Update Check App
* [delete_check_apps](docs/sdks/checks/README.md#delete_check_apps) - Delete a Specific Check App
* [update_mute_check_apps](docs/sdks/checks/README.md#update_mute_check_apps) - Mute Check App
* [list_checks](docs/sdks/checks/README.md#list_checks) - List All Checks
* [add_checks](docs/sdks/checks/README.md#add_checks) - Create a New Check
* [update_mute_all_checks](docs/sdks/checks/README.md#update_mute_all_checks) - Mute All Checks
* [get_checks](docs/sdks/checks/README.md#get_checks) - Get a Specific Check
* [update_checks](docs/sdks/checks/README.md#update_checks) - Updates a Check
* [delete_checks](docs/sdks/checks/README.md#delete_checks) - Delete a Specific Check
* [update_mute_checks](docs/sdks/checks/README.md#update_mute_checks) - Mute Check
* [list_check_types](docs/sdks/checks/README.md#list_check_types) - List All Check Types
* [get_check_types](docs/sdks/checks/README.md#get_check_types) - Get a Specific Check Type
* [list_check_groups](docs/sdks/checks/README.md#list_check_groups) - List All Check Groups
* [add_check_groups](docs/sdks/checks/README.md#add_check_groups) - Create a New Check Group
* [get_check_groups](docs/sdks/checks/README.md#get_check_groups) - Get a Specific Check Group
* [update_check_groups](docs/sdks/checks/README.md#update_check_groups) - Update Check Group
* [delete_check_groups](docs/sdks/checks/README.md#delete_check_groups) - Delete a Specific Check Group
* [update_mute_check_groups](docs/sdks/checks/README.md#update_mute_check_groups) - Mute Check Group
* [update_mute_all_check_groups](docs/sdks/checks/README.md#update_mute_all_check_groups) - Mute All Check Groups

### [Clients](docs/sdks/clients/README.md)

* [list_clients](docs/sdks/clients/README.md#list_clients) - List OAuth clients
* [add_client](docs/sdks/clients/README.md#add_client) - Create an OAuth client
* [get_clients](docs/sdks/clients/README.md#get_clients) - Get an OAuth client
* [update_clients](docs/sdks/clients/README.md#update_clients) - Update an OAuth client
* [remove_clients](docs/sdks/clients/README.md#remove_clients) - Delete an OAuth client

### [Clouds](docs/sdks/clouds/README.md)

* [list_cloud_types](docs/sdks/clouds/README.md#list_cloud_types) - Retrieves all Cloud Types
* [get_cloud_types](docs/sdks/clouds/README.md#get_cloud_types) - Retrieves a Specific Cloud Type
* [list_clouds](docs/sdks/clouds/README.md#list_clouds) - Retrieves all Clouds
* [add_clouds](docs/sdks/clouds/README.md#add_clouds) - Creates a Cloud
* [get_clouds](docs/sdks/clouds/README.md#get_clouds) - Retrieves a Specific Cloud
* [update_clouds](docs/sdks/clouds/README.md#update_clouds) - Updates a Cloud
* [remove_clouds](docs/sdks/clouds/README.md#remove_clouds) - Deletes a Cloud
* [list_cloud_affinity_groups](docs/sdks/clouds/README.md#list_cloud_affinity_groups) - Get Cloud Affinity Groups
* [save_cloud_affinity_group](docs/sdks/clouds/README.md#save_cloud_affinity_group) - Create a Cloud Affinity Group
* [get_cloud_affinity_group](docs/sdks/clouds/README.md#get_cloud_affinity_group) - Get a Specific Cloud Affinity Group
* [update_cloud_affinity_group](docs/sdks/clouds/README.md#update_cloud_affinity_group) - Update Cloud Affinity Group
* [delete_cloud_affinity_group](docs/sdks/clouds/README.md#delete_cloud_affinity_group) - Delete a Cloud Affinity Group
* [get_cloud_affinity_group_form_options](docs/sdks/clouds/README.md#get_cloud_affinity_group_form_options) - Get Cloud Affinity Group Form Options
* [list_cloud_host_vm_groups](docs/sdks/clouds/README.md#list_cloud_host_vm_groups) - Get Cloud Host / VM Groups
* [save_cloud_host_vm_group](docs/sdks/clouds/README.md#save_cloud_host_vm_group) - Create a Cloud Host / VM Group
* [get_cloud_host_vm_group](docs/sdks/clouds/README.md#get_cloud_host_vm_group) - Get a Specific Cloud Host / VM Group
* [update_cloud_host_vm_group](docs/sdks/clouds/README.md#update_cloud_host_vm_group) - Update Cloud Host / VM Group
* [delete_cloud_host_vm_group](docs/sdks/clouds/README.md#delete_cloud_host_vm_group) - Delete a Cloud Host / VM Group
* [get_cloud_host_vm_group_form_options](docs/sdks/clouds/README.md#get_cloud_host_vm_group_form_options) - Get Cloud Host / VM Group Form Options
* [list_cloud_datastores](docs/sdks/clouds/README.md#list_cloud_datastores) - Retrieves all Datastores for Specified Cloud
* [save_cloud_datastore](docs/sdks/clouds/README.md#save_cloud_datastore) - Create a Datastore for Specified Cloud
* [get_cloud_datastores](docs/sdks/clouds/README.md#get_cloud_datastores) - Retrieves a Datastore for Specified Cloud
* [update_cloud_datastores](docs/sdks/clouds/README.md#update_cloud_datastores) - Updates a Specified Datastore for Specified Cloud
* [list_cloud_folders](docs/sdks/clouds/README.md#list_cloud_folders) - Retrieves all resource folders for Specified Cloud
* [get_cloud_folders](docs/sdks/clouds/README.md#get_cloud_folders) - Retrieves a Resource Folder for Specified Cloud
* [update_cloud_folders](docs/sdks/clouds/README.md#update_cloud_folders) - Updates a Resource Folder for Specified Cloud
* [list_cloud_resource_pools](docs/sdks/clouds/README.md#list_cloud_resource_pools) - Retrieves all Resource Pools for Specified Cloud
* [add_cloud_resource_pool](docs/sdks/clouds/README.md#add_cloud_resource_pool) - Creates a Specified Resource Pool for Specified Cloud
* [get_cloud_resource_pools](docs/sdks/clouds/README.md#get_cloud_resource_pools) - Retrieves a Resource Pool for Specified Cloud
* [update_cloud_resource_pool](docs/sdks/clouds/README.md#update_cloud_resource_pool) - Updates a Specified Resource Pool for Specified Cloud
* [remove_cloud_resource_pools](docs/sdks/clouds/README.md#remove_cloud_resource_pools) - Deletes a Resource Pool for Specified Cloud
* [refresh_clouds](docs/sdks/clouds/README.md#refresh_clouds) - Refreshes a Cloud
* [update_cloud_logo](docs/sdks/clouds/README.md#update_cloud_logo) - Update Logo For Cloud
* [list_cloud_security_groups](docs/sdks/clouds/README.md#list_cloud_security_groups) - Retrieves all Security Groups for a Cloud
* [update_cloud_security_groups](docs/sdks/clouds/README.md#update_cloud_security_groups) - Sets Security Groups for a Cloud

### [ClusterLayouts](docs/sdks/clusterlayouts/README.md)

* [list_cluster_layouts](docs/sdks/clusterlayouts/README.md#list_cluster_layouts) - Get All Cluster Layouts
* [add_cluster_layouts](docs/sdks/clusterlayouts/README.md#add_cluster_layouts) - Create a Cluster Layout
* [get_cluster_layout](docs/sdks/clusterlayouts/README.md#get_cluster_layout) - Get a Specific Cluster Layout
* [update_cluster_layout](docs/sdks/clusterlayouts/README.md#update_cluster_layout) - Update a Cluster Layout
* [delete_cluster_layout](docs/sdks/clusterlayouts/README.md#delete_cluster_layout) - Delete a Cluster Layout
* [add_cluster_layout_clone](docs/sdks/clusterlayouts/README.md#add_cluster_layout_clone) - Clone a Cluster Layout

### [ClusterPackages](docs/sdks/clusterpackages/README.md)

* [list_cluster_packages](docs/sdks/clusterpackages/README.md#list_cluster_packages) - Get All Cluster Packages
* [add_cluster_package](docs/sdks/clusterpackages/README.md#add_cluster_package) - Create a Cluster Package
* [get_cluster_package](docs/sdks/clusterpackages/README.md#get_cluster_package) - Get a Specific Cluster Package
* [update_cluster_package](docs/sdks/clusterpackages/README.md#update_cluster_package) - Update a Cluster Package
* [delete_cluster_package](docs/sdks/clusterpackages/README.md#delete_cluster_package) - Delete a Cluster Package

### [Clusters](docs/sdks/clusters/README.md)

* [list_cluster_types](docs/sdks/clusters/README.md#list_cluster_types) - Get All Cluster Types
* [list_clusters](docs/sdks/clusters/README.md#list_clusters) - Get All Clusters
* [add_cluster](docs/sdks/clusters/README.md#add_cluster) - Create a Cluster
* [get_cluster](docs/sdks/clusters/README.md#get_cluster) - Get a Specific Cluster
* [update_cluster](docs/sdks/clusters/README.md#update_cluster) - Update Cluster
* [delete_cluster](docs/sdks/clusters/README.md#delete_cluster) - Delete a Cluster
* [list_cluster_affinity_groups](docs/sdks/clusters/README.md#list_cluster_affinity_groups) - Get Cluster Affinity Groups
* [save_cluster_affinity_group](docs/sdks/clusters/README.md#save_cluster_affinity_group) - Create a Cluster Affinity Group
* [get_cluster_affinity_group](docs/sdks/clusters/README.md#get_cluster_affinity_group) - Get a Specific Cluster Affinity Group
* [update_cluster_affinity_group](docs/sdks/clusters/README.md#update_cluster_affinity_group) - Update Cluster Affinity Group
* [delete_cluster_affinity_group](docs/sdks/clusters/README.md#delete_cluster_affinity_group) - Delete a Cluster Affinity Group
* [get_cluster_affinity_group_form_options](docs/sdks/clusters/README.md#get_cluster_affinity_group_form_options) - Get Cluster Affinity Group Form Options
* [list_cluster_host_vm_groups](docs/sdks/clusters/README.md#list_cluster_host_vm_groups) - Get Cluster Host / VM Groups
* [save_cluster_host_vm_group](docs/sdks/clusters/README.md#save_cluster_host_vm_group) - Create a Cluster Host / VM Group
* [get_cluster_host_vm_group](docs/sdks/clusters/README.md#get_cluster_host_vm_group) - Get a Specific Cluster Host / VM Group
* [update_cluster_host_vm_group](docs/sdks/clusters/README.md#update_cluster_host_vm_group) - Update Cluster Host / VM Group
* [delete_cluster_host_vm_group](docs/sdks/clusters/README.md#delete_cluster_host_vm_group) - Delete a Cluster Host / VM Group
* [get_cluster_host_vm_group_form_options](docs/sdks/clusters/README.md#get_cluster_host_vm_group_form_options) - Get Cluster Host / VM Group Form Options
* [get_cluster_api_config](docs/sdks/clusters/README.md#get_cluster_api_config) - Get API Config
* [configure_cluster_autoscaler](docs/sdks/clusters/README.md#configure_cluster_autoscaler) - Configure Cluster Autoscaler
* [apply_template](docs/sdks/clusters/README.md#apply_template) - Apply Template to Cluster (Kubernetes)
* [list_cluster_containers](docs/sdks/clusters/README.md#list_cluster_containers) - Get Containers for a Cluster
* [get_cluster_container](docs/sdks/clusters/README.md#get_cluster_container) - Get a Specific Cluster Container
* [delete_cluster_container](docs/sdks/clusters/README.md#delete_cluster_container) - Delete Container
* [restart_cluster_container](docs/sdks/clusters/README.md#restart_cluster_container) - Restart a Container
* [list_cluster_datastores](docs/sdks/clusters/README.md#list_cluster_datastores) - Get Cluster Datastores
* [save_cluster_datastore](docs/sdks/clusters/README.md#save_cluster_datastore) - Create a Cluster Datastore
* [get_cluster_datastore](docs/sdks/clusters/README.md#get_cluster_datastore) - Get a Specific Cluster Datastore
* [update_cluster_datastore](docs/sdks/clusters/README.md#update_cluster_datastore) - Update Cluster Datastore
* [delete_cluster_datastore](docs/sdks/clusters/README.md#delete_cluster_datastore) - Delete a Cluster Datastore
* [list_cluster_deployments](docs/sdks/clusters/README.md#list_cluster_deployments) - Get Deployments
* [get_cluster_deployment](docs/sdks/clusters/README.md#get_cluster_deployment) - Get a Specific Cluster Deployment
* [delete_cluster_deployment](docs/sdks/clusters/README.md#delete_cluster_deployment) - Delete Deployment
* [restart_cluster_deployment](docs/sdks/clusters/README.md#restart_cluster_deployment) - Restart a Deployment
* [get_cluster_history](docs/sdks/clusters/README.md#get_cluster_history) - Get Cluster History
* [get_cluster_history_detail](docs/sdks/clusters/README.md#get_cluster_history_detail) - Get Cluster History Details
* [get_cluster_history_event_detail](docs/sdks/clusters/README.md#get_cluster_history_event_detail) - Get Cluster History Event
* [list_cluster_jobs](docs/sdks/clusters/README.md#list_cluster_jobs) - Get Jobs
* [get_cluster_job](docs/sdks/clusters/README.md#get_cluster_job) - Get a Specific Cluster Job
* [delete_cluster_job](docs/sdks/clusters/README.md#delete_cluster_job) - Delete a Job
* [update_cluster_assigned_layout](docs/sdks/clusters/README.md#update_cluster_assigned_layout) - Update Cluster Assigned Layout
* [list_cluster_available_updates](docs/sdks/clusters/README.md#list_cluster_available_updates) - List Cluster Available Updates
* [update_cluster_version](docs/sdks/clusters/README.md#update_cluster_version) - Update Cluster Version
* [list_cluster_update_executions](docs/sdks/clusters/README.md#list_cluster_update_executions) - List Cluster Update Executions
* [get_cluster_update_execution](docs/sdks/clusters/README.md#get_cluster_update_execution) - Get Cluster Update Execution
* [get_cluster_masters](docs/sdks/clusters/README.md#get_cluster_masters) - Get Masters (Kubernetes)
* [get_cluster_namespaces](docs/sdks/clusters/README.md#get_cluster_namespaces) - List Namespaces (Kubernetes)
* [add_cluster_namespace](docs/sdks/clusters/README.md#add_cluster_namespace) - Add Namespace (Kubernetes)
* [get_cluster_namespace](docs/sdks/clusters/README.md#get_cluster_namespace) - Get Namespace (Kubernetes)
* [update_cluster_namespace](docs/sdks/clusters/README.md#update_cluster_namespace) - Update Namespace (Kubernetes)
* [delete_cluster_namespace](docs/sdks/clusters/README.md#delete_cluster_namespace) - Delete a Namespace (Kubernetes)
* [update_cluster_permissions](docs/sdks/clusters/README.md#update_cluster_permissions) - Update Cluster Permissions
* [list_cluster_pods](docs/sdks/clusters/README.md#list_cluster_pods) - Get Pods
* [get_cluster_pod](docs/sdks/clusters/README.md#get_cluster_pod) - Get a Specific Pod for a Cluster
* [restart_cluster_pod](docs/sdks/clusters/README.md#restart_cluster_pod) - Restart a Pod
* [add_cluster_worker](docs/sdks/clusters/README.md#add_cluster_worker) - Add Worker
* [delete_cluster_worker](docs/sdks/clusters/README.md#delete_cluster_worker) - Delete a Worker
* [list_cluster_services](docs/sdks/clusters/README.md#list_cluster_services) - Get Services
* [get_cluster_service](docs/sdks/clusters/README.md#get_cluster_service) - Get a Specific Cluster Service
* [delete_cluster_service](docs/sdks/clusters/README.md#delete_cluster_service) - Delete a Service
* [list_cluster_stateful_sets](docs/sdks/clusters/README.md#list_cluster_stateful_sets) - Get Stateful Sets
* [get_cluster_statefulset](docs/sdks/clusters/README.md#get_cluster_statefulset) - Get a Specific Cluster Statefulset
* [delete_cluster_stateful_set](docs/sdks/clusters/README.md#delete_cluster_stateful_set) - Delete a Stateful Set
* [restart_cluster_stateful_set](docs/sdks/clusters/README.md#restart_cluster_stateful_set) - Restart a Stateful Set
* [get_cluster_upgrade_versions](docs/sdks/clusters/README.md#get_cluster_upgrade_versions) - Get Cluster Upgrade Versions (Kubernetes)
* [update_cluster_upgrade_versions](docs/sdks/clusters/README.md#update_cluster_upgrade_versions) - Upgrade a Cluster (Kubernetes)
* [list_cluster_volumes](docs/sdks/clusters/README.md#list_cluster_volumes) - Get Volumes
* [get_cluster_volume](docs/sdks/clusters/README.md#get_cluster_volume) - Get a Specific Cluster Volume
* [delete_cluster_volume](docs/sdks/clusters/README.md#delete_cluster_volume) - Delete a Volume
* [list_cluster_replicasets](docs/sdks/clusters/README.md#list_cluster_replicasets) - Get Replicasets
* [get_cluster_replicaset](docs/sdks/clusters/README.md#get_cluster_replicaset) - Get a Specific Cluster Replicaset
* [list_cluster_daemonsets](docs/sdks/clusters/README.md#list_cluster_daemonsets) - Get Daemonsets
* [get_cluster_daemonset](docs/sdks/clusters/README.md#get_cluster_daemonset) - Get a Specific Cluster Daemonset
* [list_cluster_network_endpoints](docs/sdks/clusters/README.md#list_cluster_network_endpoints) - Get Endpoints
* [get_cluster_network_endpoing](docs/sdks/clusters/README.md#get_cluster_network_endpoing) - Get a Specific Cluster Endpoint
* [list_cluster_ingresses](docs/sdks/clusters/README.md#list_cluster_ingresses) - Get Ingresses
* [get_cluster_ingress](docs/sdks/clusters/README.md#get_cluster_ingress) - Get a Specific Cluster Ingress
* [list_cluster_policies](docs/sdks/clusters/README.md#list_cluster_policies) - Get Policies
* [get_cluster_policy](docs/sdks/clusters/README.md#get_cluster_policy) - Get a Specific Cluster Policy
* [list_cluster_volumeclaims](docs/sdks/clusters/README.md#list_cluster_volumeclaims) - Get VolumeClaims
* [get_cluster_volumeclaim](docs/sdks/clusters/README.md#get_cluster_volumeclaim) - Get a Specific Cluster VolumeClaim
* [list_cluster_configmaps](docs/sdks/clusters/README.md#list_cluster_configmaps) - Get Configmaps
* [get_cluster_configmap](docs/sdks/clusters/README.md#get_cluster_configmap) - Get a Specific Cluster Configmap
* [list_cluster_secrets](docs/sdks/clusters/README.md#list_cluster_secrets) - Get Secrets
* [get_cluster_secret](docs/sdks/clusters/README.md#get_cluster_secret) - Get a Specific Cluster Secret
* [update_cluster_worker_count](docs/sdks/clusters/README.md#update_cluster_worker_count) - Update Worker Count
* [list_cluster_workers](docs/sdks/clusters/README.md#list_cluster_workers) - Get Workers
* [refresh_cluster](docs/sdks/clusters/README.md#refresh_cluster) - Refreshes a Cluster

### [Contacts](docs/sdks/contacts/README.md)

* [list_contacts](docs/sdks/contacts/README.md#list_contacts) - List All Contacts
* [add_contacts](docs/sdks/contacts/README.md#add_contacts) - Create a New Contact
* [get_contacts](docs/sdks/contacts/README.md#get_contacts) - Get a Specific Contact
* [update_contacts](docs/sdks/contacts/README.md#update_contacts) - Update Contact
* [delete_contacts](docs/sdks/contacts/README.md#delete_contacts) - Delete a Specific Contact

### [Containers](docs/sdks/containers/README.md)

* [get_container](docs/sdks/containers/README.md#get_container) - Get a Specific Container
* [execute_container_action](docs/sdks/containers/README.md#execute_container_action) - Execute Container Action
* [get_container_actions](docs/sdks/containers/README.md#get_container_actions) - List Container Actions
* [clone_image_container_action](docs/sdks/containers/README.md#clone_image_container_action) - Clone Specific Container to Image
* [eject_container_action](docs/sdks/containers/README.md#eject_container_action) - Eject a Specific Container
* [import_container_action](docs/sdks/containers/README.md#import_container_action) - Import a Specific Container
* [restart_container_action](docs/sdks/containers/README.md#restart_container_action) - Restart a Specific Container
* [start_container_action](docs/sdks/containers/README.md#start_container_action) - Start a Specific Container
* [stop_container_action](docs/sdks/containers/README.md#stop_container_action) - Stop a Specific Container
* [suspend_container_action](docs/sdks/containers/README.md#suspend_container_action) - Suspend a Specific Container
* [containers_attach_floating_ip](docs/sdks/containers/README.md#containers_attach_floating_ip) - Attach Floating IP to Container
* [containers_detach_floating_ip](docs/sdks/containers/README.md#containers_detach_floating_ip) - Detach Floating IP from Container

### [Credentials](docs/sdks/credentials/README.md)

* [list_credential_types](docs/sdks/credentials/README.md#list_credential_types) - Get All Credential Types
* [get_credential_type](docs/sdks/credentials/README.md#get_credential_type) - Get a Specific Credential Type
* [list_credentials](docs/sdks/credentials/README.md#list_credentials) - Retrieves all Credentials
* [add_credentials](docs/sdks/credentials/README.md#add_credentials) - Creates a Credential
* [get_credentials](docs/sdks/credentials/README.md#get_credentials) - Retrieves a Specific Credential
* [update_credentials](docs/sdks/credentials/README.md#update_credentials) - Updates a Credential
* [remove_credentials](docs/sdks/credentials/README.md#remove_credentials) - Deletes a Credential

### [Cypher](docs/sdks/cyphersdk/README.md)

* [list_cypher_keys](docs/sdks/cyphersdk/README.md#list_cypher_keys) - List Cypher Keys
* [get_cypher_key](docs/sdks/cyphersdk/README.md#get_cypher_key) - Read or Create a Cypher Key
* [add_cypher_key](docs/sdks/cyphersdk/README.md#add_cypher_key) - Write a Cypher
* [remove_cypher](docs/sdks/cyphersdk/README.md#remove_cypher) - Delete a Cypher

### [Datastores](docs/sdks/datastoressdk/README.md)

* [list_datastore_types](docs/sdks/datastoressdk/README.md#list_datastore_types) - Get All Datastore Types
* [list_datastores](docs/sdks/datastoressdk/README.md#list_datastores) - Retrieves all Datastores
* [save_datastore](docs/sdks/datastoressdk/README.md#save_datastore) - Create a Datastore
* [get_datastores](docs/sdks/datastoressdk/README.md#get_datastores) - Retrieves a Datastore
* [update_datastores](docs/sdks/datastoressdk/README.md#update_datastores) - Updates a Specified Datastore
* [delete_datastores](docs/sdks/datastoressdk/README.md#delete_datastores) - Delete a Datastore

### [Deployments](docs/sdks/deployments/README.md)

* [list_deployments](docs/sdks/deployments/README.md#list_deployments) - Get All Deployments
* [add_deployments](docs/sdks/deployments/README.md#add_deployments) - Create a new Deployment
* [get_deployment](docs/sdks/deployments/README.md#get_deployment) - Get a Specific Deployment
* [update_deployment](docs/sdks/deployments/README.md#update_deployment) - Updating a Deployment
* [delete_deployment](docs/sdks/deployments/README.md#delete_deployment) - Delete a Deployment
* [list_deployment_versions](docs/sdks/deployments/README.md#list_deployment_versions) - Get All Versions For a Deployment
* [add_deployment_version](docs/sdks/deployments/README.md#add_deployment_version) - Create a new Deployment Version
* [get_deployment_version](docs/sdks/deployments/README.md#get_deployment_version) - Get a Specific Deployment Version
* [update_deployment_version](docs/sdks/deployments/README.md#update_deployment_version) - Updating a Deployment Version
* [delete_deployment_version](docs/sdks/deployments/README.md#delete_deployment_version) - Delete a Deployment Version
* [list_deployment_files](docs/sdks/deployments/README.md#list_deployment_files) - List Deployment Files
* [add_deployment_file](docs/sdks/deployments/README.md#add_deployment_file) - Upload a Deployment File
* [delete_deployment_file](docs/sdks/deployments/README.md#delete_deployment_file) - Delete a Deployment File

### [Deploys](docs/sdks/deploys/README.md)

* [list_deploys](docs/sdks/deploys/README.md#list_deploys) - Get all Deploys
* [update_deploy](docs/sdks/deploys/README.md#update_deploy) - Update a Deploy
* [deletedeploy](docs/sdks/deploys/README.md#deletedeploy) - Delete a Deploy
* [run_deploy](docs/sdks/deploys/README.md#run_deploy) - Run a Deploy
* [get_instance_deploys](docs/sdks/deploys/README.md#get_instance_deploys) - Get all Deploys for an Instance
* [add_instance_deploy](docs/sdks/deploys/README.md#add_instance_deploy) - Deploy to an Instance

### [EmailTemplates](docs/sdks/emailtemplates/README.md)

* [list_email_templates](docs/sdks/emailtemplates/README.md#list_email_templates) - Retrieves all Email Templates
* [add_email_template](docs/sdks/emailtemplates/README.md#add_email_template) - Creates an Email Template
* [get_email_template](docs/sdks/emailtemplates/README.md#get_email_template) - Retrieves a Specific Email Template
* [update_email_template](docs/sdks/emailtemplates/README.md#update_email_template) - Updates an Email Template
* [delete_email_template](docs/sdks/emailtemplates/README.md#delete_email_template) - Deletes an Email Template
* [list_email_template_types](docs/sdks/emailtemplates/README.md#list_email_template_types) - List email template types

### [Environments](docs/sdks/environments/README.md)

* [list_environments](docs/sdks/environments/README.md#list_environments) - List All Environments
* [add_environments](docs/sdks/environments/README.md#add_environments) - Create a New Environment
* [get_environments](docs/sdks/environments/README.md#get_environments) - Get a Specific Environment
* [update_environments](docs/sdks/environments/README.md#update_environments) - Update Environment
* [delete_environments](docs/sdks/environments/README.md#delete_environments) - Delete a Specific Environment
* [update_environment_active_post](docs/sdks/environments/README.md#update_environment_active_post) - Toggle Active State of Environment
* [update_environments_active](docs/sdks/environments/README.md#update_environments_active) - Toggle Active State of Environment

### [Groups](docs/sdks/groups/README.md)

* [list_groups](docs/sdks/groups/README.md#list_groups) - Retrieves all Groups
* [add_groups](docs/sdks/groups/README.md#add_groups) - Creates a Group
* [get_groups](docs/sdks/groups/README.md#get_groups) - Retrieves a Specific Group
* [update_groups](docs/sdks/groups/README.md#update_groups) - Updates a Group
* [remove_groups](docs/sdks/groups/README.md#remove_groups) - Deletes a Group
* [update_groups_zones](docs/sdks/groups/README.md#update_groups_zones) - Updates a Group's Zones

### [Guidance](docs/sdks/guidancesdk/README.md)

* [list_guidances](docs/sdks/guidancesdk/README.md#list_guidances) - Retrieves all Guidance Recommendations
* [get_guidances](docs/sdks/guidancesdk/README.md#get_guidances) - Retrieves a Specific Guidance Recommendation
* [execute_guidances](docs/sdks/guidancesdk/README.md#execute_guidances) - Executes a Specific Guidance Recommendation
* [ignore_guidances](docs/sdks/guidancesdk/README.md#ignore_guidances) - Ignores a Specific Guidance Recommendation
* [get_guidance_stats](docs/sdks/guidancesdk/README.md#get_guidance_stats) - Retrieves Guidance Stats
* [get_guidance_types](docs/sdks/guidancesdk/README.md#get_guidance_types) - Retrieves Guidance Types

### [GuidanceSettings](docs/sdks/guidancesettingssdk/README.md)

* [get_guidance_settings](docs/sdks/guidancesettingssdk/README.md#get_guidance_settings) - Get Guidance Settings
* [update_guidance_settings](docs/sdks/guidancesettingssdk/README.md#update_guidance_settings) - Update Guidance Settings

### [Health](docs/sdks/healthsdk/README.md)

* [list_health](docs/sdks/healthsdk/README.md#list_health) - Retrieves Appliance Health
* [get_live_health](docs/sdks/healthsdk/README.md#get_live_health) - Retrieves Live Appliance Health
* [list_health_alarms](docs/sdks/healthsdk/README.md#list_health_alarms) - Retrieves Appliance Health Alarms
* [acknowledge_health_alarms](docs/sdks/healthsdk/README.md#acknowledge_health_alarms) - Acknowledge Many Health Alarms
* [get_health_alarms](docs/sdks/healthsdk/README.md#get_health_alarms) - Retrieves a Specific Appliance Health Alarm
* [acknowledge_health_alarm](docs/sdks/healthsdk/README.md#acknowledge_health_alarm) - Acknowledge a Health Alarm
* [list_health_logs](docs/sdks/healthsdk/README.md#list_health_logs) - Retrieves Appliance Health Logs
* [export_health_logs](docs/sdks/healthsdk/README.md#export_health_logs) - Export Appliance Health Logs

### [History](docs/sdks/history/README.md)

* [list_history](docs/sdks/history/README.md#list_history) - Retrieves Process History
* [get_history](docs/sdks/history/README.md#get_history) - Retrieves a Specific Process
* [retry_process](docs/sdks/history/README.md#retry_process) - Retry a Specific Process
* [cancel_process](docs/sdks/history/README.md#cancel_process) - Cancel a Specific Process

### [HostProfiles](docs/sdks/hostprofiles/README.md)

* [get_cluster_host_profile](docs/sdks/hostprofiles/README.md#get_cluster_host_profile) - Get Host Profile for a Cluster
* [attach_cluster_host_profile](docs/sdks/hostprofiles/README.md#attach_cluster_host_profile) - Attach Host Profile to Cluster
* [get_cluster_host_profile_compliance](docs/sdks/hostprofiles/README.md#get_cluster_host_profile_compliance) - Get Cluster Host Profile Compliance Status
* [check_cluster_host_profile_compliance](docs/sdks/hostprofiles/README.md#check_cluster_host_profile_compliance) - Trigger Compliance Check on All Cluster Hosts
* [remediate_cluster_host_profile](docs/sdks/hostprofiles/README.md#remediate_cluster_host_profile) - Trigger Remediation on All Cluster Hosts
* [detach_cluster_host_profile](docs/sdks/hostprofiles/README.md#detach_cluster_host_profile) - Detach Host Profile from Cluster
* [list_host_profiles](docs/sdks/hostprofiles/README.md#list_host_profiles) - List Host Profiles
* [create_host_profile](docs/sdks/hostprofiles/README.md#create_host_profile) - Create a Host Profile
* [get_host_profile](docs/sdks/hostprofiles/README.md#get_host_profile) - Get a Host Profile
* [update_host_profile](docs/sdks/hostprofiles/README.md#update_host_profile) - Update a Host Profile (full replace)
* [patch_host_profile](docs/sdks/hostprofiles/README.md#patch_host_profile) - Patch a Host Profile (partial update)
* [delete_host_profile](docs/sdks/hostprofiles/README.md#delete_host_profile) - Delete a Host Profile
* [get_server_host_profile](docs/sdks/hostprofiles/README.md#get_server_host_profile) - Get Host Profile for a Server
* [extract_server_host_profile](docs/sdks/hostprofiles/README.md#extract_server_host_profile) - Extract Host Profile from Server
* [get_server_host_profile_compliance](docs/sdks/hostprofiles/README.md#get_server_host_profile_compliance) - Get Server Host Profile Compliance Status
* [check_server_host_profile_compliance](docs/sdks/hostprofiles/README.md#check_server_host_profile_compliance) - Trigger Host Profile Compliance Check
* [remediate_server_host_profile](docs/sdks/hostprofiles/README.md#remediate_server_host_profile) - Trigger Host Profile Remediation

### [Hosts](docs/sdks/hosts/README.md)

* [list_host_types](docs/sdks/hosts/README.md#list_host_types) - Host Types
* [get_host_type](docs/sdks/hosts/README.md#get_host_type) - Get a Specific Host Type
* [list_hosts](docs/sdks/hosts/README.md#list_hosts) - Get All Hosts
* [add_baremetal_host](docs/sdks/hosts/README.md#add_baremetal_host) - Add a Baremetal Host
* [update_host_cloud](docs/sdks/hosts/README.md#update_host_cloud) - Change Server Cloud
* [list_server_service_plans](docs/sdks/hosts/README.md#list_server_service_plans) - Get Available Service Plans for a Host

### [IdentitySources](docs/sdks/identitysources/README.md)

* [list_identity_sources](docs/sdks/identitysources/README.md#list_identity_sources) - Retrieves all Identity Sources
* [add_identity_sources](docs/sdks/identitysources/README.md#add_identity_sources) - Creates an Identity Source
* [get_identity_sources](docs/sdks/identitysources/README.md#get_identity_sources) - Retrieves a Specific Identity Source
* [update_identity_sources](docs/sdks/identitysources/README.md#update_identity_sources) - Updates an Identity Source
* [remove_identity_sources](docs/sdks/identitysources/README.md#remove_identity_sources) - Deletes an Identity Source
* [update_identity_source_subdomains](docs/sdks/identitysources/README.md#update_identity_source_subdomains) - Updates an Identity Source Subdomain
* [activate_identity_source](docs/sdks/identitysources/README.md#activate_identity_source) - Activates an Identity Source
* [deactivate_identity_source](docs/sdks/identitysources/README.md#deactivate_identity_source) - Deactivates an Identity Source

### [ImageBuilds](docs/sdks/imagebuilds/README.md)

* [list_boot_scripts](docs/sdks/imagebuilds/README.md#list_boot_scripts) - Boot Scripts
* [add_boot_script](docs/sdks/imagebuilds/README.md#add_boot_script) - Create a Boot Script
* [get_boot_script](docs/sdks/imagebuilds/README.md#get_boot_script) - Get a Specific Boot Script
* [update_boot_script](docs/sdks/imagebuilds/README.md#update_boot_script) - Update a Boot Script
* [delete_boot_script](docs/sdks/imagebuilds/README.md#delete_boot_script) - Delete a Boot Script
* [list_image_builds](docs/sdks/imagebuilds/README.md#list_image_builds) - Get All Image Builds
* [add_image_build](docs/sdks/imagebuilds/README.md#add_image_build) - Create an Image Build
* [get_image_build](docs/sdks/imagebuilds/README.md#get_image_build) - Get a Specific Image Build
* [update_image_build](docs/sdks/imagebuilds/README.md#update_image_build) - Update an Image Build
* [delete_image_build](docs/sdks/imagebuilds/README.md#delete_image_build) - Delete an Image Build
* [get_image_build_executions](docs/sdks/imagebuilds/README.md#get_image_build_executions) - List Image Build Executions
* [execute_image_build](docs/sdks/imagebuilds/README.md#execute_image_build) - Run an Image Build
* [list_preseed_scripts](docs/sdks/imagebuilds/README.md#list_preseed_scripts) - Preseed Scripts
* [add_preseed_script](docs/sdks/imagebuilds/README.md#add_preseed_script) - Create a Preseed Script
* [get_preseed_script](docs/sdks/imagebuilds/README.md#get_preseed_script) - Get a Specific Preseed Script
* [update_preseed_script](docs/sdks/imagebuilds/README.md#update_preseed_script) - Update a Preseed Script
* [delete_preseed_script](docs/sdks/imagebuilds/README.md#delete_preseed_script) - Delete a Preseed Script

### [Incidents](docs/sdks/incidents/README.md)

* [list_incidents](docs/sdks/incidents/README.md#list_incidents) - List All Incidents
* [add_incident](docs/sdks/incidents/README.md#add_incident) - Create a New Incident
* [get_incidents](docs/sdks/incidents/README.md#get_incidents) - Get a Specific Incident
* [update_incidents](docs/sdks/incidents/README.md#update_incidents) - Update Incident
* [delete_incidents](docs/sdks/incidents/README.md#delete_incidents) - Close a Specific Incident
* [update_mute_incidents](docs/sdks/incidents/README.md#update_mute_incidents) - Mute Incident
* [update_incidents_reopen](docs/sdks/incidents/README.md#update_incidents_reopen) - Reopen a Specific Incident
* [update_mute_all_incidents](docs/sdks/incidents/README.md#update_mute_all_incidents) - Mute All Incidents

### [Instances](docs/sdks/instancessdk/README.md)

* [list_instance_types_provisioning](docs/sdks/instancessdk/README.md#list_instance_types_provisioning) - Get All Instance Types for Provisioning
* [get_instance_type_provisioning](docs/sdks/instancessdk/README.md#get_instance_type_provisioning) - Get Specific Instance Type for Provisioning
* [list_instances](docs/sdks/instancessdk/README.md#list_instances) - Get All Instances
* [add_instance](docs/sdks/instancessdk/README.md#add_instance) - Create an Instance
* [get_instance](docs/sdks/instancessdk/README.md#get_instance) - Retrieves a Specific Instance
* [update_instance](docs/sdks/instancessdk/README.md#update_instance) - Updating an Instance
* [delete_instance](docs/sdks/instancessdk/README.md#delete_instance) - Delete an instance
* [execute_instance_action](docs/sdks/instancessdk/README.md#execute_instance_action) - Execute Instance Action
* [get_instance_actions](docs/sdks/instancessdk/README.md#get_instance_actions) - List Instance Actions
* [set_apply_instance](docs/sdks/instancessdk/README.md#set_apply_instance) - Apply State of an Instance
* [backup_instance](docs/sdks/instancessdk/README.md#backup_instance) - Backup an instance
* [backups_instance](docs/sdks/instancessdk/README.md#backups_instance) - Get list of backups for an Instance
* [cancel_expiration_instance](docs/sdks/instancessdk/README.md#cancel_expiration_instance) - Cancel Expiration of an Instance
* [cancel_removal_instance](docs/sdks/instancessdk/README.md#cancel_removal_instance) - Cancel Removal of an Instance
* [cancel_shutdown_instance](docs/sdks/instancessdk/README.md#cancel_shutdown_instance) - Cancel Shutdown of an Instance
* [clone_image_instance](docs/sdks/instancessdk/README.md#clone_image_instance) - Clone to Image
* [clone_instance](docs/sdks/instancessdk/README.md#clone_instance) - Clone an Instance
* [get_instance_containers](docs/sdks/instancessdk/README.md#get_instance_containers) - Get Container Details
* [delete_all_snapshots_instance](docs/sdks/instancessdk/README.md#delete_all_snapshots_instance) - Delete All Snapshots of Instance
* [delete_all_snapshots_instance_container](docs/sdks/instancessdk/README.md#delete_all_snapshots_instance_container) - Delete All Snapshots of Instance Container
* [eject_instance](docs/sdks/instancessdk/README.md#eject_instance) - Eject an instance
* [get_env_variables](docs/sdks/instancessdk/README.md#get_env_variables) - Get Env Variables
* [add_env_variables](docs/sdks/instancessdk/README.md#add_env_variables) - Add or Update Env Variables
* [delete_env_variable](docs/sdks/instancessdk/README.md#delete_env_variable) - Delete Env Variable
* [extend_expiration_instance](docs/sdks/instancessdk/README.md#extend_expiration_instance) - Extend Expiration of an Instance
* [extend_shutdown_instance](docs/sdks/instancessdk/README.md#extend_shutdown_instance) - Extend Shutdown of an Instance
* [get_instance_history](docs/sdks/instancessdk/README.md#get_instance_history) - Get Instance History
* [import_snapshot_instance](docs/sdks/instancessdk/README.md#import_snapshot_instance) - Import Snapshot of an Instance
* [linked_clone_snapshot_instance](docs/sdks/instancessdk/README.md#linked_clone_snapshot_instance) - Create Linked Clone of Instance Snapshot
* [lock_instance](docs/sdks/instancessdk/README.md#lock_instance) - Lock an Instance
* [update_instance_network_interface](docs/sdks/instancessdk/README.md#update_instance_network_interface) - Updating a label for an Instance's Network
* [get_prepare_apply_instance](docs/sdks/instancessdk/README.md#get_prepare_apply_instance) - Prepare To Apply an Instance
* [refresh_state_instance](docs/sdks/instancessdk/README.md#refresh_state_instance) - Refresh State of an Instance
* [resize_instance](docs/sdks/instancessdk/README.md#resize_instance) - Resize an Instance
* [restart_instance](docs/sdks/instancessdk/README.md#restart_instance) - Restart an instance
* [revert_snapshot_instance](docs/sdks/instancessdk/README.md#revert_snapshot_instance) - Revert Instance to Snapshot
* [list_security_groups_instance](docs/sdks/instancessdk/README.md#list_security_groups_instance) - Get Security Groups for an Instance
* [set_instance_security_groups](docs/sdks/instancessdk/README.md#set_instance_security_groups) - Set Security Groups for an Instance
* [snapshot_instance](docs/sdks/instancessdk/README.md#snapshot_instance) - Snapshot an Instance
* [snapshots_instance](docs/sdks/instancessdk/README.md#snapshots_instance) - Get list of snapshots for an Instance
* [start_instance](docs/sdks/instancessdk/README.md#start_instance) - Start an instance
* [get_state_instance](docs/sdks/instancessdk/README.md#get_state_instance) - Get State of an Instance
* [stop_instance](docs/sdks/instancessdk/README.md#stop_instance) - Stop an instance
* [suspend_instance](docs/sdks/instancessdk/README.md#suspend_instance) - Suspend an instance
* [get_instance_threshold](docs/sdks/instancessdk/README.md#get_instance_threshold) - Get an Instance Scale Threshold
* [update_instance_threshold](docs/sdks/instancessdk/README.md#update_instance_threshold) - Updates an Instance Scale Threshold
* [get_instance_schedules](docs/sdks/instancessdk/README.md#get_instance_schedules) - Get all Instance Schedules
* [create_instance_schedule](docs/sdks/instancessdk/README.md#create_instance_schedule) - Create a new Instance Schedule
* [get_instance_schedule](docs/sdks/instancessdk/README.md#get_instance_schedule) - Get a Specific Instance Schedule
* [update_instance_schedule](docs/sdks/instancessdk/README.md#update_instance_schedule) - Updating an Instance Schedule
* [delete_instance_schedule](docs/sdks/instancessdk/README.md#delete_instance_schedule) - Deletes an Instance Schedule
* [unlock_instance](docs/sdks/instancessdk/README.md#unlock_instance) - Unlock an Instance
* [get_validate_apply_instance](docs/sdks/instancessdk/README.md#get_validate_apply_instance) - Validate Apply State for an Instance
* [run_workflow_instance](docs/sdks/instancessdk/README.md#run_workflow_instance) - Run Workflow on an Instance
* [remove_instances_from_control](docs/sdks/instancessdk/README.md#remove_instances_from_control) - Remove From Control
* [list_instance_service_plans](docs/sdks/instancessdk/README.md#list_instance_service_plans) - Get Available Service Plans for an Instance
* [get_instance_stats](docs/sdks/instancessdk/README.md#get_instance_stats) - Get Statistics for all Instances
* [get_snapshot_instance](docs/sdks/instancessdk/README.md#get_snapshot_instance) - Get a Specific Snapshot
* [delete_snapshot_instance](docs/sdks/instancessdk/README.md#delete_snapshot_instance) - Delete Snapshot of Instance

### [Integrations](docs/sdks/integrations/README.md)

* [list_integration_types](docs/sdks/integrations/README.md#list_integration_types) - Retrieves all Integration Types
* [get_integration_types](docs/sdks/integrations/README.md#get_integration_types) - Retrieves a Specific Integration Type
* [get_integration_type_option_types](docs/sdks/integrations/README.md#get_integration_type_option_types) - Retrieves a Option Types for a Specific Integration Type
* [list_integrations](docs/sdks/integrations/README.md#list_integrations) - Retrieves all Integrations
* [add_integrations](docs/sdks/integrations/README.md#add_integrations) - Creates an Integration
* [get_integrations](docs/sdks/integrations/README.md#get_integrations) - Retrieves a Specific Integration
* [update_integrations](docs/sdks/integrations/README.md#update_integrations) - Updates an Integration
* [remove_integrations](docs/sdks/integrations/README.md#remove_integrations) - Deletes an Integration
* [refresh_integrations](docs/sdks/integrations/README.md#refresh_integrations) - Refresh an Integration
* [list_integration_objects](docs/sdks/integrations/README.md#list_integration_objects) - Get ServiceNow Integration Objects
* [add_integration_snow_objects](docs/sdks/integrations/README.md#add_integration_snow_objects) - Creates an Exposed ServiceNow Catalog Item
* [get_integration_objects](docs/sdks/integrations/README.md#get_integration_objects) - Get a Specific ServiceNow Integration Object
* [remove_integration_objects](docs/sdks/integrations/README.md#remove_integration_objects) - Deletes a ServiceNow Integration object
* [list_integration_inventory](docs/sdks/integrations/README.md#list_integration_inventory) - Get All Integration Inventory
* [get_integration_inventory](docs/sdks/integrations/README.md#get_integration_inventory) - Get a Specific Integration Inventory
* [update_integration_inventory](docs/sdks/integrations/README.md#update_integration_inventory) - Updating an Integration Inventory

### [Invoices](docs/sdks/invoices/README.md)

* [list_invoice_line_items](docs/sdks/invoices/README.md#list_invoice_line_items) - List All Invoice Line Items
* [get_invoice_line_items](docs/sdks/invoices/README.md#get_invoice_line_items) - Get a Specific Invoice Line Item
* [list_invoices](docs/sdks/invoices/README.md#list_invoices) - List All Invoices
* [get_invoices](docs/sdks/invoices/README.md#get_invoices) - Get a Specific Invoice
* [update_invoices](docs/sdks/invoices/README.md#update_invoices) - Update Invoice Tags

### [Jobs](docs/sdks/jobs/README.md)

* [list_job_executions](docs/sdks/jobs/README.md#list_job_executions) - Retrieves all Job Executions
* [get_job_executions](docs/sdks/jobs/README.md#get_job_executions) - Retrieves a Specific Job Execution
* [get_job_execution_events](docs/sdks/jobs/README.md#get_job_execution_events) - Retrieves a Specific Job Execution Event
* [list_jobs](docs/sdks/jobs/README.md#list_jobs) - Retrieves all Jobs
* [add_jobs](docs/sdks/jobs/README.md#add_jobs) - Creates a Job
* [get_jobs](docs/sdks/jobs/README.md#get_jobs) - Retrieves a Specific Job
* [update_jobs](docs/sdks/jobs/README.md#update_jobs) - Updates a Job
* [remove_jobs](docs/sdks/jobs/README.md#remove_jobs) - Deletes a Job
* [execute_jobs](docs/sdks/jobs/README.md#execute_jobs) - Executes a Specific Job

### [KeyPairs](docs/sdks/keypairs/README.md)

* [add_key_pairs](docs/sdks/keypairs/README.md#add_key_pairs) - Creates a Key Pair
* [generate_key_pairs](docs/sdks/keypairs/README.md#generate_key_pairs) - Generates a Key Pair
* [get_key_pairs](docs/sdks/keypairs/README.md#get_key_pairs) - Retrieves a Specific Key Pair
* [remove_key_pairs](docs/sdks/keypairs/README.md#remove_key_pairs) - Deletes a Key Pair

### [Library](docs/sdks/library/README.md)

* [list_scripts](docs/sdks/library/README.md#list_scripts) - Get All Scripts
* [add_script](docs/sdks/library/README.md#add_script) - Create a Script
* [get_script](docs/sdks/library/README.md#get_script) - Get a Specific Script
* [update_script](docs/sdks/library/README.md#update_script) - Update a Script
* [delete_script](docs/sdks/library/README.md#delete_script) - Delete a Script
* [list_node_types](docs/sdks/library/README.md#list_node_types) - Get All Node Types
* [add_node_type](docs/sdks/library/README.md#add_node_type) - Create a Node Type
* [get_node_type](docs/sdks/library/README.md#get_node_type) - Get a Specific Node Type
* [update_node_type](docs/sdks/library/README.md#update_node_type) - Update a Node Type
* [delete_node_type](docs/sdks/library/README.md#delete_node_type) - Delete a Node Type
* [list_file_templates](docs/sdks/library/README.md#list_file_templates) - Get All File Templates
* [add_file_template](docs/sdks/library/README.md#add_file_template) - Create a File Template
* [get_file_template](docs/sdks/library/README.md#get_file_template) - Get a Specific File Template
* [update_file_template](docs/sdks/library/README.md#update_file_template) - Update a File Template
* [delete_file_template](docs/sdks/library/README.md#delete_file_template) - Delete a File Template
* [list_instance_types](docs/sdks/library/README.md#list_instance_types) - Get All Instance Types
* [add_instance_type](docs/sdks/library/README.md#add_instance_type) - Create an Instance Type
* [get_instance_type](docs/sdks/library/README.md#get_instance_type) - Get a Specific Instance Type
* [update_instance_type](docs/sdks/library/README.md#update_instance_type) - Update an Instance Type
* [delete_instance_type](docs/sdks/library/README.md#delete_instance_type) - Delete an Instance Type
* [list_layouts_for_instance_type](docs/sdks/library/README.md#list_layouts_for_instance_type) - Get All Layouts For an Instance Type
* [add_layout](docs/sdks/library/README.md#add_layout) - Create a Layout
* [set_instance_type_featured](docs/sdks/library/README.md#set_instance_type_featured) - Toggle Featured For Instance Type
* [update_instance_type_logo](docs/sdks/library/README.md#update_instance_type_logo) - Update Logo For Instance Type
* [list_layouts](docs/sdks/library/README.md#list_layouts) - Get All Layouts
* [get_layout](docs/sdks/library/README.md#get_layout) - Get a Specific Layout
* [update_layout](docs/sdks/library/README.md#update_layout) - Update a Layout
* [delete_layout](docs/sdks/library/README.md#delete_layout) - Delete a Layout
* [update_layout_permissions](docs/sdks/library/README.md#update_layout_permissions) - Update Layout Permissions
* [list_option_lists](docs/sdks/library/README.md#list_option_lists) - Get All Option Lists
* [add_option_list](docs/sdks/library/README.md#add_option_list) - Create an Option List
* [get_option_list](docs/sdks/library/README.md#get_option_list) - Get a Specific Option List
* [update_option_list](docs/sdks/library/README.md#update_option_list) - Update an Option List
* [delete_option_list](docs/sdks/library/README.md#delete_option_list) - Delete an Option List
* [get_option_list_items](docs/sdks/library/README.md#get_option_list_items) - List Items for a Specific Option List
* [list_inputs](docs/sdks/library/README.md#list_inputs) - Get All Inputs
* [add_option_type](docs/sdks/library/README.md#add_option_type) - Create an Input
* [get_input](docs/sdks/library/README.md#get_input) - Get A Specific Input
* [update_option_type](docs/sdks/library/README.md#update_option_type) - Update an Input
* [delete_option_type](docs/sdks/library/README.md#delete_option_type) - Delete an Input
* [list_option_forms](docs/sdks/library/README.md#list_option_forms) - Get All Option Forms
* [add_option_form](docs/sdks/library/README.md#add_option_form) - Create an Option Form
* [get_option_form](docs/sdks/library/README.md#get_option_form) - Get a Specific Option Form
* [update_option_form](docs/sdks/library/README.md#update_option_form) - Update an Option Form
* [delete_option_form](docs/sdks/library/README.md#delete_option_form) - Delete an Option Form
* [list_spec_templates](docs/sdks/library/README.md#list_spec_templates) - Get All Spec Templates
* [add_spec_template](docs/sdks/library/README.md#add_spec_template) - Create a Spec Template
* [get_spec_template](docs/sdks/library/README.md#get_spec_template) - Get a Specific Spec Template
* [update_spec_template](docs/sdks/library/README.md#update_spec_template) - Update a Spec Template
* [delete_spec_template](docs/sdks/library/README.md#delete_spec_template) - Delete a Spec Template
* [list_security_package_types](docs/sdks/library/README.md#list_security_package_types) - Retrieves all Security Package Types
* [get_security_package_type](docs/sdks/library/README.md#get_security_package_type) - Retrieves a Specific Security Package Type
* [remove_security_scans](docs/sdks/library/README.md#remove_security_scans) - Deletes a Security Scan
* [list_os_types](docs/sdks/library/README.md#list_os_types) - Retrieves all OsTypes
* [add_os_types](docs/sdks/library/README.md#add_os_types) - Create an OsType
* [get_os_type](docs/sdks/library/README.md#get_os_type) - Get an OsType
* [update_os_type](docs/sdks/library/README.md#update_os_type) - Update an OsType
* [delete_os_type](docs/sdks/library/README.md#delete_os_type) - Delete an OsType
* [get_os_type_image](docs/sdks/library/README.md#get_os_type_image) - Get an OsTypeImage
* [delete_os_type_image](docs/sdks/library/README.md#delete_os_type_image) - Delete an OsTypeImage
* [add_os_type_image](docs/sdks/library/README.md#add_os_type_image) - Create an OsTypeImage
* [list_virtual_images](docs/sdks/library/README.md#list_virtual_images) - Get List of Virtual Images
* [add_virtual_image](docs/sdks/library/README.md#add_virtual_image) - Create a Virtual Image
* [get_virtual_image](docs/sdks/library/README.md#get_virtual_image) - Get a Specific Virtual Image
* [update_virtual_image](docs/sdks/library/README.md#update_virtual_image) - Update a Virtual Image
* [remove_virtual_image](docs/sdks/library/README.md#remove_virtual_image) - Delete a Virtual Image
* [convert_image](docs/sdks/library/README.md#convert_image) - Convert Virtual Image File
* [remove_virtual_image_file](docs/sdks/library/README.md#remove_virtual_image_file) - Remove Virtual Image File
* [list_virtual_image_locations](docs/sdks/library/README.md#list_virtual_image_locations) - Get a List of Virtual Image Locations
* [remove_virtual_image_location](docs/sdks/library/README.md#remove_virtual_image_location) - Delete a Virtual Image Location
* [add_virtual_image_file](docs/sdks/library/README.md#add_virtual_image_file) - Upload Virtual Image File
* [download_virtual_image](docs/sdks/library/README.md#download_virtual_image) - Download Virtual Image

### [License](docs/sdks/licensesdk/README.md)

* [get_license](docs/sdks/licensesdk/README.md#get_license) - Get license
* [install_license](docs/sdks/licensesdk/README.md#install_license) - Install license key
* [uninstall_license](docs/sdks/licensesdk/README.md#uninstall_license) - Uninstall license key
* [test_license](docs/sdks/licensesdk/README.md#test_license) - Test license key

### [LoadBalancers](docs/sdks/loadbalancerssdk/README.md)

* [list_load_balancer_types](docs/sdks/loadbalancerssdk/README.md#list_load_balancer_types) - Get All Load Balancer Types
* [get_load_balancer_type](docs/sdks/loadbalancerssdk/README.md#get_load_balancer_type) - Get a Specific Load Balancer Type
* [list_load_balancers](docs/sdks/loadbalancerssdk/README.md#list_load_balancers) - Get All Load Balancers
* [create_load_balancer](docs/sdks/loadbalancerssdk/README.md#create_load_balancer) - Create a Load Balancer
* [get_load_balancer](docs/sdks/loadbalancerssdk/README.md#get_load_balancer) - Get a Specific Load Balancer
* [update_load_balancer](docs/sdks/loadbalancerssdk/README.md#update_load_balancer) - Update a Load Balancer
* [delete_load_balancer](docs/sdks/loadbalancerssdk/README.md#delete_load_balancer) - Delete a Load Balancer
* [list_load_balancer_monitors](docs/sdks/loadbalancerssdk/README.md#list_load_balancer_monitors) - Get All Load Balancer Monitors For Load Balancer
* [create_load_balancer_monitor](docs/sdks/loadbalancerssdk/README.md#create_load_balancer_monitor) - Create a Load Balancer Monitor
* [get_load_balancer_monitor](docs/sdks/loadbalancerssdk/README.md#get_load_balancer_monitor) - Get a Specific Load Balancer Monitor
* [update_load_balancer_monitor](docs/sdks/loadbalancerssdk/README.md#update_load_balancer_monitor) - Update a Load Balancer Monitor
* [delete_load_balancer_monitor](docs/sdks/loadbalancerssdk/README.md#delete_load_balancer_monitor) - Delete a Load Balancer Monitor
* [list_load_balancer_pools](docs/sdks/loadbalancerssdk/README.md#list_load_balancer_pools) - Get All Load Balancer Pools For Load Balancer
* [create_load_balancer_pool](docs/sdks/loadbalancerssdk/README.md#create_load_balancer_pool) - Create a Load Balancer Pool
* [get_load_balancer_pool](docs/sdks/loadbalancerssdk/README.md#get_load_balancer_pool) - Get a Specific Load Balancer Pool
* [update_load_balancer_pool](docs/sdks/loadbalancerssdk/README.md#update_load_balancer_pool) - Update a Load Balancer Pool
* [delete_load_balancer_pool](docs/sdks/loadbalancerssdk/README.md#delete_load_balancer_pool) - Delete a Load Balancer Pool
* [list_load_balancer_profiles](docs/sdks/loadbalancerssdk/README.md#list_load_balancer_profiles) - Get All Load Balancer Profiles For Load Balancer
* [create_load_balancer_profile](docs/sdks/loadbalancerssdk/README.md#create_load_balancer_profile) - Create a Load Balancer Profile
* [get_load_balancer_profile](docs/sdks/loadbalancerssdk/README.md#get_load_balancer_profile) - Get a Specific Load Balancer Profile
* [update_load_balancer_profile](docs/sdks/loadbalancerssdk/README.md#update_load_balancer_profile) - Update a Load Balancer Profile
* [delete_load_balancer_profile](docs/sdks/loadbalancerssdk/README.md#delete_load_balancer_profile) - Delete a Load Balancer Profile
* [refresh_load_balancer](docs/sdks/loadbalancerssdk/README.md#refresh_load_balancer) - Refresh a Load Balancer
* [list_load_balancer_virtual_servers](docs/sdks/loadbalancerssdk/README.md#list_load_balancer_virtual_servers) - Get All Load Balancer Virtual Servers For Load Balancer
* [create_load_balancer_virtual_server](docs/sdks/loadbalancerssdk/README.md#create_load_balancer_virtual_server) - Create a Load Balancer Virtual Server
* [get_load_balancer_virtual_server](docs/sdks/loadbalancerssdk/README.md#get_load_balancer_virtual_server) - Get a Specific Load Balancer Virtual Server
* [update_load_balancer_virtual_server](docs/sdks/loadbalancerssdk/README.md#update_load_balancer_virtual_server) - Update a Load Balancer Virtual Server
* [delete_load_balancer_virtual_server](docs/sdks/loadbalancerssdk/README.md#delete_load_balancer_virtual_server) - Delete a Load Balancer Virtual Server
* [list_load_balancer_pool_nodes](docs/sdks/loadbalancerssdk/README.md#list_load_balancer_pool_nodes) - Get All Load Balancer Pool Nodes For Load Balancer Pool
* [create_load_balancer_pool_node](docs/sdks/loadbalancerssdk/README.md#create_load_balancer_pool_node) - Create a Load Balancer Pool Node
* [get_load_balancer_pool_node](docs/sdks/loadbalancerssdk/README.md#get_load_balancer_pool_node) - Get a Specific Load Balancer Pool Node
* [update_load_balancer_pool_node](docs/sdks/loadbalancerssdk/README.md#update_load_balancer_pool_node) - Update a Load Balancer Pool Node
* [delete_load_balancer_pool_node](docs/sdks/loadbalancerssdk/README.md#delete_load_balancer_pool_node) - Delete a Load Balancer Pool Node

### [LogSettings](docs/sdks/logsettingssdk/README.md)

* [list_log_settings](docs/sdks/logsettingssdk/README.md#list_log_settings) - Get Log Settings
* [update_log_settings](docs/sdks/logsettingssdk/README.md#update_log_settings) - Update Log Settings
* [add_log_settings_syslog_rules](docs/sdks/logsettingssdk/README.md#add_log_settings_syslog_rules) - Create a New Syslog Rule
* [delete_log_settings_syslog_rules](docs/sdks/logsettingssdk/README.md#delete_log_settings_syslog_rules) - Delete a Specific Syslog Rule
* [update_log_settings_integration](docs/sdks/logsettingssdk/README.md#update_log_settings_integration) - Update a Log Settings Integration
* [delete_log_settings_integration](docs/sdks/logsettingssdk/README.md#delete_log_settings_integration) - Delete a Log Settings Integration

### [Logs](docs/sdks/logs/README.md)

* [list_logs](docs/sdks/logs/README.md#list_logs) - Retrieves Logs

### [Migrations](docs/sdks/migrations/README.md)

* [list_migrations](docs/sdks/migrations/README.md#list_migrations) - List Migrations
* [add_migration](docs/sdks/migrations/README.md#add_migration) - Create a Migration
* [get_migration](docs/sdks/migrations/README.md#get_migration) - Get a Specific Migration
* [update_migration](docs/sdks/migrations/README.md#update_migration) - Update a Migration
* [delete_migration](docs/sdks/migrations/README.md#delete_migration) - Delete a Migration
* [run_migration](docs/sdks/migrations/README.md#run_migration) - Run a Migration

### [MonitoringSettings](docs/sdks/monitoringsettingssdk/README.md)

* [get_monitoring_settings](docs/sdks/monitoringsettingssdk/README.md#get_monitoring_settings) - Get Monitoring Settings
* [update_monitoring_settings](docs/sdks/monitoringsettingssdk/README.md#update_monitoring_settings) - Update Monitoring Settings

### [Networks](docs/sdks/networks/README.md)

* [list_network_types](docs/sdks/networks/README.md#list_network_types) - Network Types
* [get_network_type](docs/sdks/networks/README.md#get_network_type) - Get a Specific Network Type
* [list_networks](docs/sdks/networks/README.md#list_networks) - Get All Networks
* [create_networks](docs/sdks/networks/README.md#create_networks) - Create a Network
* [get_network](docs/sdks/networks/README.md#get_network) - Get a Specific Network
* [update_network](docs/sdks/networks/README.md#update_network) - Update a Network
* [delete_network](docs/sdks/networks/README.md#delete_network) - Delete a Network
* [get_static_routes](docs/sdks/networks/README.md#get_static_routes) - Get all Static Routes for a Network
* [create_static_route](docs/sdks/networks/README.md#create_static_route) - Create a Network Static Route
* [get_static_route](docs/sdks/networks/README.md#get_static_route) - Get a Static Route for a Network
* [update_static_route](docs/sdks/networks/README.md#update_static_route) - Update a Network Static Route
* [delete_static_route](docs/sdks/networks/README.md#delete_static_route) - Delete a Network Static Route
* [get_network_subnets](docs/sdks/networks/README.md#get_network_subnets) - Get Subnets for a Network
* [get_network_groups](docs/sdks/networks/README.md#get_network_groups) - Get all Network Groups
* [create_network_group](docs/sdks/networks/README.md#create_network_group) - Create a Network Group
* [get_network_group](docs/sdks/networks/README.md#get_network_group) - Get a Specific Network Group
* [update_network_group](docs/sdks/networks/README.md#update_network_group) - Update a Network Group
* [delete_network_group](docs/sdks/networks/README.md#delete_network_group) - Delete a Network Group
* [list_network_router_types](docs/sdks/networks/README.md#list_network_router_types) - Get all Network Router Types
* [get_network_router_type](docs/sdks/networks/README.md#get_network_router_type) - Get a Specific Network Router Type
* [get_network_routers](docs/sdks/networks/README.md#get_network_routers) - Get all Network Routers
* [create_network_router](docs/sdks/networks/README.md#create_network_router) - Create a Network Router
* [get_network_router](docs/sdks/networks/README.md#get_network_router) - Get a Specific Network Router
* [update_network_router](docs/sdks/networks/README.md#update_network_router) - Update a Network Router
* [delete_network_router](docs/sdks/networks/README.md#delete_network_router) - Delete a Network Router
* [get_network_routers_bgp_neighbors](docs/sdks/networks/README.md#get_network_routers_bgp_neighbors) - Get all BGP Neighbors for Network Router
* [create_network_router_bgp_neighbor](docs/sdks/networks/README.md#create_network_router_bgp_neighbor) - Create a Network Router BGP Neighbor
* [get_network_router_bgp_neighbor](docs/sdks/networks/README.md#get_network_router_bgp_neighbor) - Get a Network Router BGP Neighbor
* [update_network_router_bgp_neighbor](docs/sdks/networks/README.md#update_network_router_bgp_neighbor) - Update Network Router BGP Neighbor
* [delete_network_router_bgp_neighbor](docs/sdks/networks/README.md#delete_network_router_bgp_neighbor) - Delete a Network Router BGP Neighbor
* [get_network_routers_firewall_rules](docs/sdks/networks/README.md#get_network_routers_firewall_rules) - Get all Firewall Rules for Network Router
* [create_network_router_firewall_rule](docs/sdks/networks/README.md#create_network_router_firewall_rule) - Create a Network Router Firewall Rule
* [get_network_router_firewall_rule](docs/sdks/networks/README.md#get_network_router_firewall_rule) - Get a Firewall Rule for Network Router
* [update_network_router_firewall_rule](docs/sdks/networks/README.md#update_network_router_firewall_rule) - Update a Network Router Firewall Rule
* [delete_network_router_firewall_rule](docs/sdks/networks/README.md#delete_network_router_firewall_rule) - Delete a Network Router Firewall Rule
* [get_network_router_firewall_rule_groups](docs/sdks/networks/README.md#get_network_router_firewall_rule_groups) - Get all Network Firewall Rule Groups for Network Router
* [create_network_router_firewall_rule_group](docs/sdks/networks/README.md#create_network_router_firewall_rule_group) - Create a Network Router Firewall Rule Group
* [get_network_router_firewall_rule_group](docs/sdks/networks/README.md#get_network_router_firewall_rule_group) - Get a Firewall Rule Group for Network Router
* [update_network_router_firewall_rule_group](docs/sdks/networks/README.md#update_network_router_firewall_rule_group) - Update a Network Router Firewall Rule Group
* [delete_network_router_firewall_rule_group](docs/sdks/networks/README.md#delete_network_router_firewall_rule_group) - Delete a Network Router firewall rule group
* [get_network_routers_nats](docs/sdks/networks/README.md#get_network_routers_nats) - Get all Network Router NATs for Network Router
* [create_network_router_nat](docs/sdks/networks/README.md#create_network_router_nat) - Create a Network Router NAT
* [get_network_router_nat](docs/sdks/networks/README.md#get_network_router_nat) - Get a Network Router NAT
* [update_network_router_nat](docs/sdks/networks/README.md#update_network_router_nat) - Update Network Router NAT
* [delete_network_router_nat](docs/sdks/networks/README.md#delete_network_router_nat) - Delete a Network Router NAT
* [update_network_router_permissions](docs/sdks/networks/README.md#update_network_router_permissions) - Update Network Router Permissions
* [get_network_routers_routes](docs/sdks/networks/README.md#get_network_routers_routes) - Get all Routes for Network Router
* [create_network_router_route](docs/sdks/networks/README.md#create_network_router_route) - Create a Network Router Route
* [get_network_router_route](docs/sdks/networks/README.md#get_network_router_route) - Get a Route for Network Router
* [delete_network_router_route](docs/sdks/networks/README.md#delete_network_router_route) - Delete a Network Router Route
* [get_network_pools](docs/sdks/networks/README.md#get_network_pools) - Get all Network Pools
* [create_network_pool](docs/sdks/networks/README.md#create_network_pool) - Create a Network Pool
* [get_network_pool](docs/sdks/networks/README.md#get_network_pool) - Get a Specific Network Pool
* [update_network_pool](docs/sdks/networks/README.md#update_network_pool) - Update a Network Pool
* [delete_network_pool](docs/sdks/networks/README.md#delete_network_pool) - Delete a Network Pool
* [get_network_pool_ips](docs/sdks/networks/README.md#get_network_pool_ips) - Get all IP Addresses for a Specific Network Pool
* [create_network_pool_ip](docs/sdks/networks/README.md#create_network_pool_ip) - Create a Network Pool IP Address
* [get_network_pool_ip](docs/sdks/networks/README.md#get_network_pool_ip) - Get a Specific IP Address for a Specific Network Pool
* [update_network_pool_ip](docs/sdks/networks/README.md#update_network_pool_ip) - Update a Network Pool IP Address
* [delete_network_pool_ip](docs/sdks/networks/README.md#delete_network_pool_ip) - Delete a host record associated with an IP Address for a Specific Network Pool
* [get_all_network_floating_ips](docs/sdks/networks/README.md#get_all_network_floating_ips) - Get All Floating IPs
* [allocate_network_floating_ip](docs/sdks/networks/README.md#allocate_network_floating_ip) - Allocate a Floating IP
* [get_network_floating_ip](docs/sdks/networks/README.md#get_network_floating_ip) - Get a Specific Floating IP
* [release_network_floating_ip](docs/sdks/networks/README.md#release_network_floating_ip) - Release a Floating IP
* [get_network_domains](docs/sdks/networks/README.md#get_network_domains) - Get all Network Domains
* [create_network_domain](docs/sdks/networks/README.md#create_network_domain) - Create a Network Domain
* [get_network_domain](docs/sdks/networks/README.md#get_network_domain) - Get a Specific Network Domain
* [update_network_domain](docs/sdks/networks/README.md#update_network_domain) - Update a Network Domain
* [delete_network_domain](docs/sdks/networks/README.md#delete_network_domain) - Delete a Network Domain
* [get_network_proxies](docs/sdks/networks/README.md#get_network_proxies) - Get all Network Proxies
* [create_network_proxy](docs/sdks/networks/README.md#create_network_proxy) - Create a Network Proxy
* [get_network_proxy](docs/sdks/networks/README.md#get_network_proxy) - Get a Specific Network Proxy
* [update_network_proxy](docs/sdks/networks/README.md#update_network_proxy) - Update a Network Proxy
* [delete_network_proxy](docs/sdks/networks/README.md#delete_network_proxy) - Delete a Network Proxy
* [list_network_servers](docs/sdks/networks/README.md#list_network_servers) - Get All Network Servers
* [create_network_server](docs/sdks/networks/README.md#create_network_server) - Create a Network Server
* [get_network_server](docs/sdks/networks/README.md#get_network_server) - Get a Specific Network Server
* [update_network_server](docs/sdks/networks/README.md#update_network_server) - Update a Network Server
* [delete_network_server](docs/sdks/networks/README.md#delete_network_server) - Delete a Network Server
* [refresh_network_server](docs/sdks/networks/README.md#refresh_network_server) - Refresh a Network Server/Integration
* [get_network_dhcp_relays](docs/sdks/networks/README.md#get_network_dhcp_relays) - Get all Network DHCP Relays for Network Relay
* [create_network_dhcp_relay](docs/sdks/networks/README.md#create_network_dhcp_relay) - Create a Network DHCP Relay
* [get_network_dhcp_relay](docs/sdks/networks/README.md#get_network_dhcp_relay) - Get a Specific Network DHCP Relay
* [update_network_dhcp_relay](docs/sdks/networks/README.md#update_network_dhcp_relay) - Update a Network DHCP Relay
* [delete_network_dhcp_relay](docs/sdks/networks/README.md#delete_network_dhcp_relay) - Delete a Network DHCP Relay
* [get_network_dhcp_servers](docs/sdks/networks/README.md#get_network_dhcp_servers) - Get all Network DHCP Servers for Network Server
* [create_network_dhcp_server](docs/sdks/networks/README.md#create_network_dhcp_server) - Create a Network DHCP Server
* [get_network_dhcp_server](docs/sdks/networks/README.md#get_network_dhcp_server) - Get a Specific Network DHCP Server
* [update_network_dhcp_server](docs/sdks/networks/README.md#update_network_dhcp_server) - Update a Network DHCP Server
* [delete_network_dhcp_server](docs/sdks/networks/README.md#delete_network_dhcp_server) - Delete a Network DHCP Server
* [get_network_edge_clusters](docs/sdks/networks/README.md#get_network_edge_clusters) - Get all Network Edge Clusters for Network Server
* [get_network_edge_cluster](docs/sdks/networks/README.md#get_network_edge_cluster) - Get a Specific Network Edge Cluster
* [update_network_edge_cluster](docs/sdks/networks/README.md#update_network_edge_cluster) - Update a Network Edge Cluster
* [get_network_firewall_rules](docs/sdks/networks/README.md#get_network_firewall_rules) - Get all Network Firewall Rules for Network Server
* [create_network_firewall_rule](docs/sdks/networks/README.md#create_network_firewall_rule) - Create a Network Firewall Rule
* [get_network_firewall_rule](docs/sdks/networks/README.md#get_network_firewall_rule) - Get a Specific Network Firewall Rule
* [update_network_firewall_rule](docs/sdks/networks/README.md#update_network_firewall_rule) - Update a Network Firewall Rule
* [delete_network_firewall_rule](docs/sdks/networks/README.md#delete_network_firewall_rule) - Delete a Network Firewall Rule
* [get_network_firewall_rule_groups](docs/sdks/networks/README.md#get_network_firewall_rule_groups) - Get all Network Firewall Rule Groups for Network Server
* [create_network_firewall_rule_group](docs/sdks/networks/README.md#create_network_firewall_rule_group) - Create a Network Firewall Rule Group
* [get_network_firewall_rule_group](docs/sdks/networks/README.md#get_network_firewall_rule_group) - Get a Specific Network Firewall Rule Group
* [update_network_firewall_rule_group](docs/sdks/networks/README.md#update_network_firewall_rule_group) - Update a Network Firewall Rule Group
* [delete_network_firewall_rule_group](docs/sdks/networks/README.md#delete_network_firewall_rule_group) - Delete a Network firewall rule group
* [list_network_server_groups](docs/sdks/networks/README.md#list_network_server_groups) - Get all Network Server Groups for Network Server
* [create_network_server_group](docs/sdks/networks/README.md#create_network_server_group) - Create a Network Server Group
* [get_network_server_group](docs/sdks/networks/README.md#get_network_server_group) - Get a specific Network Server Group
* [update_network_server_group](docs/sdks/networks/README.md#update_network_server_group) - Update a Network Server Group
* [delete_network_server_group](docs/sdks/networks/README.md#delete_network_server_group) - Delete a Network Server Group
* [get_network_transport_zones](docs/sdks/networks/README.md#get_network_transport_zones) - Get all Network Transport Zones for Network Server
* [create_network_transport_zone](docs/sdks/networks/README.md#create_network_transport_zone) - Create a Network Transport Zone
* [get_network_transport_zone](docs/sdks/networks/README.md#get_network_transport_zone) - Get a Specific Network Transport Zone
* [update_network_transport_zone](docs/sdks/networks/README.md#update_network_transport_zone) - Update a Network Transport Zone
* [delete_network_transport_zone](docs/sdks/networks/README.md#delete_network_transport_zone) - Delete a Network Transport Zone
* [list_network_services](docs/sdks/networks/README.md#list_network_services) - Get All Network Services
* [list_network_pool_servers](docs/sdks/networks/README.md#list_network_pool_servers) - Get All Network Pool Servers
* [create_network_pool_server](docs/sdks/networks/README.md#create_network_pool_server) - Create a Network Pool Server
* [get_network_pool_server](docs/sdks/networks/README.md#get_network_pool_server) - Get a Specific Network Pool Server
* [update_network_pool_server](docs/sdks/networks/README.md#update_network_pool_server) - Update a Network Pool Server
* [delete_network_pool_server](docs/sdks/networks/README.md#delete_network_pool_server) - Delete a Network Pool Server
* [list_network_pool_server_types](docs/sdks/networks/README.md#list_network_pool_server_types) - Get All Network Pool Server Types
* [get_network_pool_server_type](docs/sdks/networks/README.md#get_network_pool_server_type) - Retrieves a Specific Network Pool Server Type
* [list_subnet_types](docs/sdks/networks/README.md#list_subnet_types) - Get All Subnet Types
* [get_subnet_type](docs/sdks/networks/README.md#get_subnet_type) - Get a Specific Subnet Type
* [list_subnets](docs/sdks/networks/README.md#list_subnets) - Get All Subnets
* [create_subnet](docs/sdks/networks/README.md#create_subnet) - Create a Subnet
* [get_subnet](docs/sdks/networks/README.md#get_subnet) - Get a Specific Subnet
* [update_subnet](docs/sdks/networks/README.md#update_subnet) - Update a Subnet
* [delete_subnet](docs/sdks/networks/README.md#delete_subnet) - Delete a Subnet

### [Options](docs/sdks/options/README.md)

* [list_code_repositories](docs/sdks/options/README.md#list_code_repositories) - Retrieves a list of Code/GIT Repositories
* [get_option_source_data](docs/sdks/options/README.md#get_option_source_data) - Get Option Source Data
* [list_option_values](docs/sdks/options/README.md#list_option_values) - Retrieves input option values
* [list_option_network_options](docs/sdks/options/README.md#list_option_network_options) - Retrieves network options by zone/cloud
* [list_option_zone_types_options](docs/sdks/options/README.md#list_option_zone_types_options) - Retrieves enabled zones/clouds
* [list_option_ansible_tower_inventory_options](docs/sdks/options/README.md#list_option_ansible_tower_inventory_options) - Retrieves available Ansible Tower Inventories
* [list_option_ansible_tower_job_template_options](docs/sdks/options/README.md#list_option_ansible_tower_job_template_options) - Retrieves available Ansible Tower Job Templates
* [list_option_chef_server_options](docs/sdks/options/README.md#list_option_chef_server_options) - Retrieves available Chef Servers
* [list_option_service_now_workflows_options](docs/sdks/options/README.md#list_option_service_now_workflows_options) - Retrieves available ServiceNow workflows

### [Ping](docs/sdks/ping/README.md)

* [ping](docs/sdks/ping/README.md#ping) - Basic information about current Morpheus Installation

### [Plugins](docs/sdks/plugins/README.md)

* [list_plugins](docs/sdks/plugins/README.md#list_plugins) - Retrieves all Plugins
* [plugin_check_updates](docs/sdks/plugins/README.md#plugin_check_updates) - Check Plugins For Available Updates
* [upload_plugin](docs/sdks/plugins/README.md#upload_plugin) - Upload Plugin
* [get_plugin](docs/sdks/plugins/README.md#get_plugin) - Retrieves a Specific Plugin
* [update_plugin](docs/sdks/plugins/README.md#update_plugin) - Updates a Plugin
* [remove_plugin](docs/sdks/plugins/README.md#remove_plugin) - Deletes a Plugin
* [revert_plugin](docs/sdks/plugins/README.md#revert_plugin) - Reverts a Plugin
* [upgrade_plugin](docs/sdks/plugins/README.md#upgrade_plugin) - Upgrades a Plugin

### [Policies](docs/sdks/policies/README.md)

* [list_policies](docs/sdks/policies/README.md#list_policies) - Retrieves all Policies
* [add_policies](docs/sdks/policies/README.md#add_policies) - Creates a Policy
* [get_policies](docs/sdks/policies/README.md#get_policies) - Retrieves a Specific Policy
* [update_policies](docs/sdks/policies/README.md#update_policies) - Updates a Policy
* [remove_policies](docs/sdks/policies/README.md#remove_policies) - Deletes a Policy
* [list_policies_group](docs/sdks/policies/README.md#list_policies_group) - Retrieves Policies for a Group
* [add_policies_group](docs/sdks/policies/README.md#add_policies_group) - Creates a Policy for a Group
* [get_policies_group](docs/sdks/policies/README.md#get_policies_group) - Retrieves a Specific Policy for a Group
* [update_policies_group](docs/sdks/policies/README.md#update_policies_group) - Updates a Policy for a Group
* [remove_policies_group](docs/sdks/policies/README.md#remove_policies_group) - Deletes a Policy for a Group
* [list_policies_cloud](docs/sdks/policies/README.md#list_policies_cloud) - Retrieves Policies for a Cloud
* [add_policies_cloud](docs/sdks/policies/README.md#add_policies_cloud) - Creates a Policy for a Cloud
* [get_policies_cloud](docs/sdks/policies/README.md#get_policies_cloud) - Retrieves a Specific Policy for a Cloud
* [update_policies_cloud](docs/sdks/policies/README.md#update_policies_cloud) - Updates a Policy for a Cloud
* [remove_policies_cloud](docs/sdks/policies/README.md#remove_policies_cloud) - Deletes a Policy for a Cloud
* [list_policy_types](docs/sdks/policies/README.md#list_policy_types) - Retrieves all Policy Types
* [get_policy_type](docs/sdks/policies/README.md#get_policy_type) - Retrieves a Specific Policy Type

### [PriceSets](docs/sdks/pricesets/README.md)

* [list_price_sets](docs/sdks/pricesets/README.md#list_price_sets) - Retrieves all Price Sets
* [add_price_sets](docs/sdks/pricesets/README.md#add_price_sets) - Creates a Price Set
* [get_price_sets](docs/sdks/pricesets/README.md#get_price_sets) - Retrieves a Specific Price Set
* [update_price_sets](docs/sdks/pricesets/README.md#update_price_sets) - Updates a Price Set
* [deactivate_price_sets](docs/sdks/pricesets/README.md#deactivate_price_sets) - Deactivates a Price Set

### [Prices](docs/sdks/prices/README.md)

* [list_prices](docs/sdks/prices/README.md#list_prices) - Retrieves all Prices
* [add_prices](docs/sdks/prices/README.md#add_prices) - Creates a Price
* [list_price_currencies](docs/sdks/prices/README.md#list_price_currencies) - List price currencies
* [get_prices](docs/sdks/prices/README.md#get_prices) - Retrieves a Specific Price
* [update_prices](docs/sdks/prices/README.md#update_prices) - Updates a Price
* [deactivate_prices](docs/sdks/prices/README.md#deactivate_prices) - Deactivates a Price

### [Provisioning](docs/sdks/provisioning/README.md)

* [list_provision_types](docs/sdks/provisioning/README.md#list_provision_types) - Retrieves all Provision Types
* [get_provision_types](docs/sdks/provisioning/README.md#get_provision_types) - Retrieves a Specific Provision Type

### [ProvisioningLicenses](docs/sdks/provisioninglicenses/README.md)

* [list_provisioning_license_types](docs/sdks/provisioninglicenses/README.md#list_provisioning_license_types) - List provisioning license types
* [list_provisioning_licenses](docs/sdks/provisioninglicenses/README.md#list_provisioning_licenses) - Get All Licenses
* [add_provisioning_license](docs/sdks/provisioninglicenses/README.md#add_provisioning_license) - Create a License
* [get_provisioning_license](docs/sdks/provisioninglicenses/README.md#get_provisioning_license) - Get a Specific License
* [update_provisioning_license](docs/sdks/provisioninglicenses/README.md#update_provisioning_license) - Update a License
* [remove_provisioning_license](docs/sdks/provisioninglicenses/README.md#remove_provisioning_license) - Delete a License
* [get_provisioning_license_reservations](docs/sdks/provisioninglicenses/README.md#get_provisioning_license_reservations) - Get Reservations for Specific License

### [ProvisioningSettings](docs/sdks/provisioningsettingssdk/README.md)

* [list_provisioning_settings](docs/sdks/provisioningsettingssdk/README.md#list_provisioning_settings) - Get Provisioning Settings
* [update_provisioning_settings](docs/sdks/provisioningsettingssdk/README.md#update_provisioning_settings) - Update Provisioning Settings
* [list_provisioning_settings_template_types](docs/sdks/provisioningsettingssdk/README.md#list_provisioning_settings_template_types) - List Template Types

### [Reports](docs/sdks/reports/README.md)

* [get_report_types](docs/sdks/reports/README.md#get_report_types) - This endpoint retrieves all available report types
* [list_reports](docs/sdks/reports/README.md#list_reports) - Returns all reports
* [run_reports](docs/sdks/reports/README.md#run_reports) - Run specified report
* [get_reports](docs/sdks/reports/README.md#get_reports) - This endpoint returns a specific report result
* [remove_reports](docs/sdks/reports/README.md#remove_reports) - This endpoint will delete a report result
* [download_reports](docs/sdks/reports/README.md#download_reports) - Downloads a specific report result as a file attachment

### [ResourcePools](docs/sdks/resourcepools/README.md)

* [get_resource_pool_groups](docs/sdks/resourcepools/README.md#get_resource_pool_groups) - Get all Resource Pool Groups
* [create_resource_pool_group](docs/sdks/resourcepools/README.md#create_resource_pool_group) - Create a Resource Pool Group
* [getresource_pool_group](docs/sdks/resourcepools/README.md#getresource_pool_group) - Get a Specific Resource Pool Group
* [update_resource_pool_group](docs/sdks/resourcepools/README.md#update_resource_pool_group) - Update a Resource Pool Group
* [delete_resource_pool_group](docs/sdks/resourcepools/README.md#delete_resource_pool_group) - Delete a Resource Pool Group

### [Roles](docs/sdks/roles/README.md)

* [list_roles](docs/sdks/roles/README.md#list_roles) - List roles
* [add_roles](docs/sdks/roles/README.md#add_roles) - Create role
* [list_role_personas](docs/sdks/roles/README.md#list_role_personas) - List personas available for roles
* [validate_role](docs/sdks/roles/README.md#validate_role) - Validate role permissions
* [get_role](docs/sdks/roles/README.md#get_role) - Get role
* [update_role](docs/sdks/roles/README.md#update_role) - Update role
* [delete_role](docs/sdks/roles/README.md#delete_role) - Delete role
* [update_role_blueprint_access](docs/sdks/roles/README.md#update_role_blueprint_access) - Customizing Blueprint Access
* [update_role_app_template_access](docs/sdks/roles/README.md#update_role_app_template_access) - Customizing App Template Access
* [update_role_catalog_item_type_access](docs/sdks/roles/README.md#update_role_catalog_item_type_access) - Customizing Catalog Item Type Access
* [update_role_cloud_access](docs/sdks/roles/README.md#update_role_cloud_access) - Customizing Cloud Access
* [update_role_group_access](docs/sdks/roles/README.md#update_role_group_access) - Customizing Group Access
* [update_role_instance_type_access](docs/sdks/roles/README.md#update_role_instance_type_access) - Customizing Instance Type Access
* [update_role_cluster_type_access](docs/sdks/roles/README.md#update_role_cluster_type_access) - Customizing Cluster Type Access
* [update_role_permission](docs/sdks/roles/README.md#update_role_permission) - Updating Role Permissions
* [update_role_persona_access](docs/sdks/roles/README.md#update_role_persona_access) - Customizing Persona Access
* [update_role_report_type_access](docs/sdks/roles/README.md#update_role_report_type_access) - Customizing Report Type Access
* [update_role_task_access](docs/sdks/roles/README.md#update_role_task_access) - Customizing Task Access
* [update_role_workflow_access](docs/sdks/roles/README.md#update_role_workflow_access) - Customizing Workflow Access
* [update_role_vdi_pool_access](docs/sdks/roles/README.md#update_role_vdi_pool_access) - Customizing VDI Pool Access

### [Search](docs/sdks/search/README.md)

* [search](docs/sdks/search/README.md#search) - Provides global search for all types of objects

### [SecurityGroups](docs/sdks/securitygroups/README.md)

* [list_security_groups](docs/sdks/securitygroups/README.md#list_security_groups) - Retrieves all Security Groups
* [add_security_groups](docs/sdks/securitygroups/README.md#add_security_groups) - Creates a Security Group
* [get_security_groups](docs/sdks/securitygroups/README.md#get_security_groups) - Retrieves a Specific Security Group
* [update_security_groups](docs/sdks/securitygroups/README.md#update_security_groups) - Updating a Security Group
* [remove_security_groups](docs/sdks/securitygroups/README.md#remove_security_groups) - Deletes a Security Group
* [add_security_group_locations](docs/sdks/securitygroups/README.md#add_security_group_locations) - Creates a Security Group Location
* [remove_security_group_locations](docs/sdks/securitygroups/README.md#remove_security_group_locations) - Deletes a Security Group Location
* [list_security_group_rules](docs/sdks/securitygroups/README.md#list_security_group_rules) - Retrieves all Security Group Rules
* [add_security_group_rules](docs/sdks/securitygroups/README.md#add_security_group_rules) - Creates a Security Group Rule
* [get_security_group_rules](docs/sdks/securitygroups/README.md#get_security_group_rules) - Retrieves a Specific Security Group Rule
* [update_security_group_rules](docs/sdks/securitygroups/README.md#update_security_group_rules) - Updates a Security Group Rule
* [remove_security_group_rules](docs/sdks/securitygroups/README.md#remove_security_group_rules) - Deletes a Security Group Rule

### [SecurityPackages](docs/sdks/securitypackages/README.md)

* [list_security_packages](docs/sdks/securitypackages/README.md#list_security_packages) - Retrieves all Security Packages
* [add_security_packages](docs/sdks/securitypackages/README.md#add_security_packages) - Creates a Security Package
* [get_security_packages](docs/sdks/securitypackages/README.md#get_security_packages) - Retrieves a Specific Security Package
* [update_security_packages](docs/sdks/securitypackages/README.md#update_security_packages) - Updates a Security Package
* [remove_security_packages](docs/sdks/securitypackages/README.md#remove_security_packages) - Deletes a Security Package

### [SecurityScans](docs/sdks/securityscans/README.md)

* [list_security_scans](docs/sdks/securityscans/README.md#list_security_scans) - Retrieves all Security Scans
* [get_security_scans](docs/sdks/securityscans/README.md#get_security_scans) - Retrieves a Specific Security Scan

### [ServiceCatalog](docs/sdks/servicecatalog/README.md)

* [list_catalog_cart](docs/sdks/servicecatalog/README.md#list_catalog_cart) - Get Catalog Cart
* [delete_catalog_cart](docs/sdks/servicecatalog/README.md#delete_catalog_cart) - Clear Catalog Cart
* [add_catalog_cart_item](docs/sdks/servicecatalog/README.md#add_catalog_cart_item) - Add Catalog Item to Cart
* [delete_catalog_cart_item](docs/sdks/servicecatalog/README.md#delete_catalog_cart_item) - Remove a Catalog Item From Cart
* [add_catalog_cart](docs/sdks/servicecatalog/README.md#add_catalog_cart) - Checkout Catalog Cart
* [list_catalog_items](docs/sdks/servicecatalog/README.md#list_catalog_items) - List Catalog Inventory Items
* [get_catalog_item](docs/sdks/servicecatalog/README.md#get_catalog_item) - Get a Specific Catalog Inventory Item
* [delete_catalog_item](docs/sdks/servicecatalog/README.md#delete_catalog_item) - Delete a Catalog Inventory Item
* [add_catalog_order](docs/sdks/servicecatalog/README.md#add_catalog_order) - Place Catalog Order
* [list_catalog_types](docs/sdks/servicecatalog/README.md#list_catalog_types) - List Catalog Types
* [get_catalog_type](docs/sdks/servicecatalog/README.md#get_catalog_type) - Get a Specific Catalog Type

### [ServicePlans](docs/sdks/serviceplans/README.md)

* [list_service_plans](docs/sdks/serviceplans/README.md#list_service_plans) - Retrieves all Service Plans
* [add_service_plans](docs/sdks/serviceplans/README.md#add_service_plans) - Creates a Service Plan
* [get_service_plans](docs/sdks/serviceplans/README.md#get_service_plans) - Retrieves a Specific Service Plan
* [update_service_plans](docs/sdks/serviceplans/README.md#update_service_plans) - Updates a Service Plan
* [remove_service_plans](docs/sdks/serviceplans/README.md#remove_service_plans) - Deletes a Service Plan
* [activate_service_plans](docs/sdks/serviceplans/README.md#activate_service_plans) - Activates a Service Plan
* [deactivate_service_plans](docs/sdks/serviceplans/README.md#deactivate_service_plans) - Deactivates a Service Plan

### [Setup](docs/sdks/setup/README.md)

* [setup](docs/sdks/setup/README.md#setup) - Setup appliance

### [SSLCertificates](docs/sdks/sslcertificates/README.md)

* [list_certificates](docs/sdks/sslcertificates/README.md#list_certificates) - Get All SSL Certificates
* [add_certificate](docs/sdks/sslcertificates/README.md#add_certificate) - Create a Certificate
* [get_certificate](docs/sdks/sslcertificates/README.md#get_certificate) - Get a Specific Certificate
* [update_certificate](docs/sdks/sslcertificates/README.md#update_certificate) - Update a Certificate
* [delete_certificate](docs/sdks/sslcertificates/README.md#delete_certificate) - Delete a Certificate

### [Storage](docs/sdks/storagesdk/README.md)

* [list_storage_buckets](docs/sdks/storagesdk/README.md#list_storage_buckets) - Retrieves all Storage Buckets
* [add_storage_buckets](docs/sdks/storagesdk/README.md#add_storage_buckets) - Creates a Storage Bucket
* [get_storage_buckets](docs/sdks/storagesdk/README.md#get_storage_buckets) - Retrieves a Specific Storage Bucket
* [update_storage_buckets](docs/sdks/storagesdk/README.md#update_storage_buckets) - Updates a Storage Bucket
* [remove_storage_buckets](docs/sdks/storagesdk/README.md#remove_storage_buckets) - Deletes a Storage Bucket
* [list_storage_server_types](docs/sdks/storagesdk/README.md#list_storage_server_types) - Retrieves all Storage Server Types
* [get_storage_server_types](docs/sdks/storagesdk/README.md#get_storage_server_types) - Retrieves a Specific Storage Server Type
* [list_storage_servers](docs/sdks/storagesdk/README.md#list_storage_servers) - Retrieves all Storage Servers
* [add_storage_servers](docs/sdks/storagesdk/README.md#add_storage_servers) - Creates a Storage Server
* [get_storage_servers](docs/sdks/storagesdk/README.md#get_storage_servers) - Retrieves a Specific Storage Server
* [update_storage_servers](docs/sdks/storagesdk/README.md#update_storage_servers) - Updates a Storage Server
* [remove_storage_servers](docs/sdks/storagesdk/README.md#remove_storage_servers) - Deletes a Storage Server
* [list_storage_volume_types](docs/sdks/storagesdk/README.md#list_storage_volume_types) - Retrieves all Storage Volume Types
* [get_storage_volume_types](docs/sdks/storagesdk/README.md#get_storage_volume_types) - Retrieves a Specific Storage Volume Type
* [list_storage_volumes](docs/sdks/storagesdk/README.md#list_storage_volumes) - Retrieves all Storage Volumes
* [add_storage_volumes](docs/sdks/storagesdk/README.md#add_storage_volumes) - Creates a Storage Volume

### [SupportBundles](docs/sdks/supportbundles/README.md)

* [list_support_bundles](docs/sdks/supportbundles/README.md#list_support_bundles) - Retrieves all Support Bundles
* [generate_support_bundle](docs/sdks/supportbundles/README.md#generate_support_bundle) - Generates a Support Bundle
* [get_support_bundle](docs/sdks/supportbundles/README.md#get_support_bundle) - Retrieves a specific Support Bundle
* [remove_support_bundle](docs/sdks/supportbundles/README.md#remove_support_bundle) - Deletes a Support Bundle
* [download_support_bundle](docs/sdks/supportbundles/README.md#download_support_bundle) - Downloads a Support Bundle
* [cancel_support_bundle](docs/sdks/supportbundles/README.md#cancel_support_bundle) - Cancel a Support Bundle

### [Systems](docs/sdks/systems/README.md)

* [list_systems](docs/sdks/systems/README.md#list_systems) - List Systems
* [add_system](docs/sdks/systems/README.md#add_system) - Create a System
* [add_uninitialized_system](docs/sdks/systems/README.md#add_uninitialized_system) - Create an Uninitialized System
* [get_system](docs/sdks/systems/README.md#get_system) - Get a System
* [update_system](docs/sdks/systems/README.md#update_system) - Update a System
* [remove_system](docs/sdks/systems/README.md#remove_system) - Delete a System
* [validate_system](docs/sdks/systems/README.md#validate_system) - Validate a System
* [initialize_system](docs/sdks/systems/README.md#initialize_system) - Initialize a System
* [list_system_compute_server_updates](docs/sdks/systems/README.md#list_system_compute_server_updates) - List System Compute Server Available Updates
* [execute_system_compute_server_update](docs/sdks/systems/README.md#execute_system_compute_server_update) - Execute System Compute Server Update
* [list_system_storage_server_updates](docs/sdks/systems/README.md#list_system_storage_server_updates) - List System Storage Server Available Updates
* [execute_system_storage_server_update](docs/sdks/systems/README.md#execute_system_storage_server_update) - Execute System Storage Server Update
* [list_system_network_server_updates](docs/sdks/systems/README.md#list_system_network_server_updates) - List System Network Server Available Updates
* [execute_system_network_server_update](docs/sdks/systems/README.md#execute_system_network_server_update) - Execute System Network Server Update
* [list_system_cluster_updates](docs/sdks/systems/README.md#list_system_cluster_updates) - List System Cluster Available Updates
* [execute_system_cluster_update](docs/sdks/systems/README.md#execute_system_cluster_update) - Execute System Cluster Update
* [list_system_types](docs/sdks/systems/README.md#list_system_types) - List System Types
* [list_system_type_layouts](docs/sdks/systems/README.md#list_system_type_layouts) - List System Type Layouts

### [Tenants](docs/sdks/tenants/README.md)

* [list_tenants](docs/sdks/tenants/README.md#list_tenants) - List All Tenants
* [add_tenant](docs/sdks/tenants/README.md#add_tenant) - Create a Tenant
* [list_tenants_available_roles](docs/sdks/tenants/README.md#list_tenants_available_roles) - List available roles for a tenant
* [list_tenant_available_roles](docs/sdks/tenants/README.md#list_tenant_available_roles) - List available base roles for a tenant
* [get_tenant](docs/sdks/tenants/README.md#get_tenant) - Get tenant
* [update_tenant](docs/sdks/tenants/README.md#update_tenant) - Update tenant
* [remove_tenant](docs/sdks/tenants/README.md#remove_tenant) - Delete a Specific Tenant
* [list_tenant_subtenant_groups](docs/sdks/tenants/README.md#list_tenant_subtenant_groups) - Get Subtenant Groups
* [create_tenant_subtenant_group](docs/sdks/tenants/README.md#create_tenant_subtenant_group) - Create a Group for Subtenant
* [get_tenant_subtenant_group](docs/sdks/tenants/README.md#get_tenant_subtenant_group) - Get a Specific Group for Subtenant
* [update_tenant_subtenant_group](docs/sdks/tenants/README.md#update_tenant_subtenant_group) - Updating a Group for Subtenant
* [remove_tenant_subtenant_group](docs/sdks/tenants/README.md#remove_tenant_subtenant_group) - Delete a Group for Subtenant
* [update_tenant_subtenant_group_zones](docs/sdks/tenants/README.md#update_tenant_subtenant_group_zones) - Updating Group Zones for Subtenant
* [list_users_tenant](docs/sdks/tenants/README.md#list_users_tenant) - List Users For a Tenant
* [add_user_tenant](docs/sdks/tenants/README.md#add_user_tenant) - Create a User For a Tenant
* [get_user_tenant](docs/sdks/tenants/README.md#get_user_tenant) - Get a User For a Tenant
* [update_user_tenant](docs/sdks/tenants/README.md#update_user_tenant) - Update a User For a Tenant
* [delete_user_tenant](docs/sdks/tenants/README.md#delete_user_tenant) - Delete a User For a Tenant
* [list_tenant_users_available_roles](docs/sdks/tenants/README.md#list_tenant_users_available_roles) - List available roles for users in a tenant
* [list_tenant_user_available_roles](docs/sdks/tenants/README.md#list_tenant_user_available_roles) - List available roles for a tenant user
* [get_tenant_user_permissions](docs/sdks/tenants/README.md#get_tenant_user_permissions) - Get permissions for a tenant user
* [~~get_tenant_user_feature_permissions~~](docs/sdks/tenants/README.md#get_tenant_user_feature_permissions) - Get feature permissions for a tenant user (deprecated) :warning: **Deprecated**
* [list_tenant_subtenant_identity_sources](docs/sdks/tenants/README.md#list_tenant_subtenant_identity_sources) - Get Subtenant Identity Sources
* [add_subtenant_identity_sources](docs/sdks/tenants/README.md#add_subtenant_identity_sources) - Creates a Subtenant Identity Source

### [Tokens](docs/sdks/tokens/README.md)

* [list_tokens](docs/sdks/tokens/README.md#list_tokens) - Get All Tokens
* [add_token](docs/sdks/tokens/README.md#add_token) - Create Token
* [bulk_delete_tokens](docs/sdks/tokens/README.md#bulk_delete_tokens) - Delete Tokens in Bulk
* [get_token](docs/sdks/tokens/README.md#get_token) - Retrieves a Specific Token
* [delete_token](docs/sdks/tokens/README.md#delete_token) - Delete Token

### [Usage](docs/sdks/usagesdk/README.md)

* [list_usages](docs/sdks/usagesdk/README.md#list_usages) - Retrieves Usage Records

### [UserGroups](docs/sdks/usergroups/README.md)

* [list_user_groups](docs/sdks/usergroups/README.md#list_user_groups) - Retrieves all User Groups
* [add_user_group](docs/sdks/usergroups/README.md#add_user_group) - Creates a User Group
* [get_user_group](docs/sdks/usergroups/README.md#get_user_group) - Get a Specific User Group
* [update_user_group](docs/sdks/usergroups/README.md#update_user_group) - Update User Group
* [delete_user_group](docs/sdks/usergroups/README.md#delete_user_group) - Delete User Group

### [UserSettings](docs/sdks/usersettings/README.md)

* [list_user_settings](docs/sdks/usersettings/README.md#list_user_settings) - User Settings
* [update_user_settings](docs/sdks/usersettings/README.md#update_user_settings) - Update User Settings
* [update_user_settings_multipart](docs/sdks/usersettings/README.md#update_user_settings_multipart) - Update User Settings
* [get_user_settings_api_clients](docs/sdks/usersettings/README.md#get_user_settings_api_clients) - Get Available API Clients
* [update_user_settings_avatar](docs/sdks/usersettings/README.md#update_user_settings_avatar) - Update Avatar
* [delete_user_settings_avatar](docs/sdks/usersettings/README.md#delete_user_settings_avatar) - Delete Avatar
* [delete_user_settings_access_token](docs/sdks/usersettings/README.md#delete_user_settings_access_token) - Revoke API Access Token
* [update_user_settings_desktop_background](docs/sdks/usersettings/README.md#update_user_settings_desktop_background) - Update Desktop Background
* [delete_user_settings_desktop_background](docs/sdks/usersettings/README.md#delete_user_settings_desktop_background) - Delete Desktop Background
* [update_user_settings_access_token](docs/sdks/usersettings/README.md#update_user_settings_access_token) - Regenerate API Access Token

### [Users](docs/sdks/users/README.md)

* [list_users](docs/sdks/users/README.md#list_users) - List All Users
* [add_user](docs/sdks/users/README.md#add_user) - Create a New User
* [get_user](docs/sdks/users/README.md#get_user) - Get a Specific User
* [update_user](docs/sdks/users/README.md#update_user) - Update user
* [delete_user](docs/sdks/users/README.md#delete_user) - Delete a User
* [get_user_permissions](docs/sdks/users/README.md#get_user_permissions) - Get a Specific User Permissions
* [~~get_user_feature_permissions~~](docs/sdks/users/README.md#get_user_feature_permissions) - Get a Specific User Feature Permissions (deprecated) :warning: **Deprecated**
* [list_user_available_roles](docs/sdks/users/README.md#list_user_available_roles) - List available roles for an existing user
* [list_users_available_roles](docs/sdks/users/README.md#list_users_available_roles) - List available roles for a user

### [Vdi](docs/sdks/vdi/README.md)

* [list_vdi_apps](docs/sdks/vdi/README.md#list_vdi_apps) - Retrieves all VDI Apps
* [add_vdi_apps](docs/sdks/vdi/README.md#add_vdi_apps) - Creates a VDI App
* [add_vdi_apps_multipart](docs/sdks/vdi/README.md#add_vdi_apps_multipart) - Creates a VDI App
* [get_vdi_apps](docs/sdks/vdi/README.md#get_vdi_apps) - Retrieves a Specific VDI App
* [update_vdi_apps](docs/sdks/vdi/README.md#update_vdi_apps) - Updates a VDI App Configuration or Icon
* [update_vdi_apps_multipart](docs/sdks/vdi/README.md#update_vdi_apps_multipart) - Updates a VDI App Configuration or Icon
* [remove_vdi_apps](docs/sdks/vdi/README.md#remove_vdi_apps) - Deletes a VDI App
* [list_vdi_gateways](docs/sdks/vdi/README.md#list_vdi_gateways) - Retrieves all VDI Gateways
* [add_vdi_gateways](docs/sdks/vdi/README.md#add_vdi_gateways) - Creates a VDI Gateway
* [get_vdi_gateways](docs/sdks/vdi/README.md#get_vdi_gateways) - Retrieves a Specific VDI Gateway
* [update_vdi_gateways](docs/sdks/vdi/README.md#update_vdi_gateways) - Updates a VDI Gateway Configuration
* [remove_vdi_gateways](docs/sdks/vdi/README.md#remove_vdi_gateways) - Deletes a VDI Gateway
* [list_vdi_pools](docs/sdks/vdi/README.md#list_vdi_pools) - Retrieves all VDI Pools
* [add_vdi_pools](docs/sdks/vdi/README.md#add_vdi_pools) - Creates a VDI Pool
* [add_vdi_pools_multipart](docs/sdks/vdi/README.md#add_vdi_pools_multipart) - Creates a VDI Pool
* [get_vdi_pools](docs/sdks/vdi/README.md#get_vdi_pools) - Retrieves a Specific VDI Pool
* [update_vdi_pools](docs/sdks/vdi/README.md#update_vdi_pools) - Updates a VDI Pool Configuration or Icon
* [update_vdi_pools_multipart](docs/sdks/vdi/README.md#update_vdi_pools_multipart) - Updates a VDI Pool Configuration or Icon
* [remove_vdi_pools](docs/sdks/vdi/README.md#remove_vdi_pools) - Deletes a VDI Pool
* [list_vdi_allocations](docs/sdks/vdi/README.md#list_vdi_allocations) - Retrieves all VDI Allocations
* [get_vdi_allocations](docs/sdks/vdi/README.md#get_vdi_allocations) - Retrieves a Specific VDI Allocation
* [list_vdi](docs/sdks/vdi/README.md#list_vdi) - List Virtual Desktops
* [get_vdi](docs/sdks/vdi/README.md#get_vdi) - Get a Specific Virtual Desktop
* [add_vdi_allocation](docs/sdks/vdi/README.md#add_vdi_allocation) - Allocate Virtual Desktop

### [VirtualSwitches](docs/sdks/virtualswitches/README.md)

* [list_cluster_available_nics](docs/sdks/virtualswitches/README.md#list_cluster_available_nics) - List Available NICs
* [list_virtual_switches](docs/sdks/virtualswitches/README.md#list_virtual_switches) - List Virtual Switches
* [add_virtual_switch](docs/sdks/virtualswitches/README.md#add_virtual_switch) - Create a Virtual Switch
* [get_virtual_switch](docs/sdks/virtualswitches/README.md#get_virtual_switch) - Get a Specific Virtual Switch
* [update_virtual_switch](docs/sdks/virtualswitches/README.md#update_virtual_switch) - Update a Virtual Switch
* [delete_virtual_switch](docs/sdks/virtualswitches/README.md#delete_virtual_switch) - Delete a Virtual Switch
* [list_virtual_switch_segments](docs/sdks/virtualswitches/README.md#list_virtual_switch_segments) - List Virtual Switch Segments
* [add_virtual_switch_segment](docs/sdks/virtualswitches/README.md#add_virtual_switch_segment) - Add a Virtual Switch Segment
* [delete_virtual_switch_segment](docs/sdks/virtualswitches/README.md#delete_virtual_switch_segment) - Delete a Virtual Switch Segment
* [list_virtual_switch_uplinks](docs/sdks/virtualswitches/README.md#list_virtual_switch_uplinks) - List Virtual Switch Uplinks

### [WhitelabelSettings](docs/sdks/whitelabelsettingssdk/README.md)

* [list_whitelabel_settings](docs/sdks/whitelabelsettingssdk/README.md#list_whitelabel_settings) - Get Whitelabel Settings
* [update_whitelabel_settings](docs/sdks/whitelabelsettingssdk/README.md#update_whitelabel_settings) - Update Whitelabel Settings
* [update_whitelabel_images](docs/sdks/whitelabelsettingssdk/README.md#update_whitelabel_images) - Update Images
* [get_whitelabel_image](docs/sdks/whitelabelsettingssdk/README.md#get_whitelabel_image) - Download Image
* [remove_whitelabel_image](docs/sdks/whitelabelsettingssdk/README.md#remove_whitelabel_image) - Reset Image

### [Wiki](docs/sdks/wiki/README.md)

* [get_wiki_app](docs/sdks/wiki/README.md#get_wiki_app) - Retrieves an App Wiki Page
* [update_wiki_app](docs/sdks/wiki/README.md#update_wiki_app) - Update an App Wiki Page
* [get_wiki_cluster](docs/sdks/wiki/README.md#get_wiki_cluster) - Retrieves a Cluster Wiki Page
* [update_wiki_cluster](docs/sdks/wiki/README.md#update_wiki_cluster) - Update a Cluster Wiki Page
* [get_wiki_group](docs/sdks/wiki/README.md#get_wiki_group) - Retrieves a Group Wiki Page
* [update_wiki_group](docs/sdks/wiki/README.md#update_wiki_group) - Update a Group Wiki Page
* [get_wiki_instance](docs/sdks/wiki/README.md#get_wiki_instance) - Retrieves an Instance Wiki Page
* [update_wiki_instance](docs/sdks/wiki/README.md#update_wiki_instance) - Update an Instance Wiki Page
* [get_wiki_cloud](docs/sdks/wiki/README.md#get_wiki_cloud) - Retrieves a Cloud Wiki Page
* [update_wiki_cloud](docs/sdks/wiki/README.md#update_wiki_cloud) - Update a Cloud Wiki Page
* [get_wiki_categories](docs/sdks/wiki/README.md#get_wiki_categories) - Retrieves all Wiki categories associated with the account
* [list_wiki](docs/sdks/wiki/README.md#list_wiki) - Retrieves wiki pages associated with the account.
* [add_wiki](docs/sdks/wiki/README.md#add_wiki) - Create a Wiki Page
* [get_wiki](docs/sdks/wiki/README.md#get_wiki) - Retrieves a specific Wiki page
* [update_wiki](docs/sdks/wiki/README.md#update_wiki) - Updates a Wiki Page
* [remove_wiki](docs/sdks/wiki/README.md#remove_wiki) - Deletes a Wiki Page

</details>
<!-- End Available Resources and Operations [operations] -->

<!-- Start File uploads [file-upload] -->
## File uploads

Certain SDK methods accept file objects as part of a request body or multi-part request. It is possible and typically recommended to upload files as a stream rather than reading the entire contents into memory. This avoids excessive memory consumption and potentially crashing with out-of-memory errors when working with very large files. The following example demonstrates how to attach a file stream to a request.

> [!TIP]
>
> For endpoints that handle file uploads bytes arrays can also be used. However, using streams is recommended for large files.
>

```python
from openapi import SDK


with SDK(
    bearer_auth="<YOUR_BEARER_TOKEN_HERE>",
) as sdk:

    res = sdk.archives.add_archive_file(bucket="<value>", filepath="/config/environments/", filename="/path/to/file")

    # Handle response
    print(res)

```
<!-- End File uploads [file-upload] -->

<!-- Start Retries [retries] -->
## Retries

Some of the endpoints in this SDK support retries. If you use the SDK without any configuration, it will fall back to the default retry strategy provided by the API. However, the default retry strategy can be overridden on a per-operation basis, or across the entire SDK.

To change the default retry strategy for a single API call, simply provide a `RetryConfig` object to the call:
```python
from openapi import SDK
from openapi.utils import BackoffStrategy, RetryConfig


with SDK(
    bearer_auth="<YOUR_BEARER_TOKEN_HERE>",
) as sdk:

    res = sdk.activity.list_activity(max=25, offset=0, sort="name", order="asc", name="example", user_id=6, tenant_id=3, timeframe="month",
        RetryConfig("backoff", BackoffStrategy(1, 50, 1.1, 100), False))

    # Handle response
    print(res)

```

If you'd like to override the default retry strategy for all operations that support retries, you can use the `retry_config` optional parameter when initializing the SDK:
```python
from openapi import SDK
from openapi.utils import BackoffStrategy, RetryConfig


with SDK(
    retry_config=RetryConfig("backoff", BackoffStrategy(1, 50, 1.1, 100), False),
    bearer_auth="<YOUR_BEARER_TOKEN_HERE>",
) as sdk:

    res = sdk.activity.list_activity(max=25, offset=0, sort="name", order="asc", name="example", user_id=6, tenant_id=3, timeframe="month")

    # Handle response
    print(res)

```
<!-- End Retries [retries] -->

<!-- Start Error Handling [errors] -->
## Error Handling

[`SDKError`](./src/openapi/errors/sdkerror.py) is the base class for all HTTP error responses. It has the following properties:

| Property           | Type             | Description                                                                             |
| ------------------ | ---------------- | --------------------------------------------------------------------------------------- |
| `err.message`      | `str`            | Error message                                                                           |
| `err.status_code`  | `int`            | HTTP response status code eg `404`                                                      |
| `err.headers`      | `httpx.Headers`  | HTTP response headers                                                                   |
| `err.body`         | `str`            | HTTP body. Can be empty string if no body is returned.                                  |
| `err.raw_response` | `httpx.Response` | Raw HTTP response                                                                       |
| `err.data`         |                  | Optional. Some errors may contain structured data. [See Error Classes](#error-classes). |

### Example
```python
from openapi import SDK, errors


with SDK(
    bearer_auth="<YOUR_BEARER_TOKEN_HERE>",
) as sdk:
    res = None
    try:

        res = sdk.activity.list_activity(max=25, offset=0, sort="name", order="asc", name="example", user_id=6, tenant_id=3, timeframe="month")

        # Handle response
        print(res)


    except errors.SDKError as e:
        # The base class for HTTP error responses
        print(e.message)
        print(e.status_code)
        print(e.body)
        print(e.headers)
        print(e.raw_response)

        # Depending on the method different errors may be thrown
        if isinstance(e, errors.ListActivityClientError):
            print(e.data.success)  # Optional[bool]
            print(e.data.msg)  # OptionalNullable[str]
            print(e.data.errors)  # OptionalNullable[models.ListActivityErrors]
```

### Error Classes
**Primary error:**
* [`SDKError`](./src/openapi/errors/sdkerror.py): The base class for HTTP error responses.

<details><summary>Less common errors (2233)</summary>

<br />

**Network errors:**
* [`httpx.RequestError`](https://www.python-httpx.org/exceptions/#httpx.RequestError): Base class for request errors.
    * [`httpx.ConnectError`](https://www.python-httpx.org/exceptions/#httpx.ConnectError): HTTP client was unable to make a request to a server.
    * [`httpx.TimeoutException`](https://www.python-httpx.org/exceptions/#httpx.TimeoutException): HTTP request timed out.


**Inherit from [`SDKError`](./src/openapi/errors/sdkerror.py)**:
* [`UpdateAffinityGroupBadRequestError`](./src/openapi/errors/updateaffinitygroupbadrequesterror.py): Error response for affinity group create and update requests. Same shape as the standard error object, but with the validation codes that can appear in `errors` enumerated per field. Each key is the request field that failed and each value is a stable i18n message code; `msg` carries the human-readable text for the same failure. Status code `400`. Applicable to 1 of 1080 methods.*
* [`UpdateHostVMGroupBadRequestError`](./src/openapi/errors/updatehostvmgroupbadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`DeleteHostVMGroupBadRequestError`](./src/openapi/errors/deletehostvmgroupbadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`SaveCloudAffinityGroupBadRequestError`](./src/openapi/errors/savecloudaffinitygroupbadrequesterror.py): Error response for affinity group create and update requests. Same shape as the standard error object, but with the validation codes that can appear in `errors` enumerated per field. Each key is the request field that failed and each value is a stable i18n message code; `msg` carries the human-readable text for the same failure. Status code `400`. Applicable to 1 of 1080 methods.*
* [`UpdateCloudAffinityGroupBadRequestError`](./src/openapi/errors/updatecloudaffinitygroupbadrequesterror.py): Error response for affinity group create and update requests. Same shape as the standard error object, but with the validation codes that can appear in `errors` enumerated per field. Each key is the request field that failed and each value is a stable i18n message code; `msg` carries the human-readable text for the same failure. Status code `400`. Applicable to 1 of 1080 methods.*
* [`SaveCloudHostVMGroupBadRequestError`](./src/openapi/errors/savecloudhostvmgroupbadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`UpdateCloudHostVMGroupBadRequestError`](./src/openapi/errors/updatecloudhostvmgroupbadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`DeleteCloudHostVMGroupBadRequestError`](./src/openapi/errors/deletecloudhostvmgroupbadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`SaveClusterAffinityGroupBadRequestError`](./src/openapi/errors/saveclusteraffinitygroupbadrequesterror.py): Error response for affinity group create and update requests. Same shape as the standard error object, but with the validation codes that can appear in `errors` enumerated per field. Each key is the request field that failed and each value is a stable i18n message code; `msg` carries the human-readable text for the same failure. Status code `400`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterAffinityGroupBadRequestError`](./src/openapi/errors/updateclusteraffinitygroupbadrequesterror.py): Error response for affinity group create and update requests. Same shape as the standard error object, but with the validation codes that can appear in `errors` enumerated per field. Each key is the request field that failed and each value is a stable i18n message code; `msg` carries the human-readable text for the same failure. Status code `400`. Applicable to 1 of 1080 methods.*
* [`SaveClusterHostVMGroupBadRequestError`](./src/openapi/errors/saveclusterhostvmgroupbadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterHostVMGroupBadRequestError`](./src/openapi/errors/updateclusterhostvmgroupbadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterHostVMGroupBadRequestError`](./src/openapi/errors/deleteclusterhostvmgroupbadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`AttachClusterHostProfileBadRequestError`](./src/openapi/errors/attachclusterhostprofilebadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`CheckClusterHostProfileComplianceBadRequestError`](./src/openapi/errors/checkclusterhostprofilecompliancebadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`RemediateClusterHostProfileBadRequestError`](./src/openapi/errors/remediateclusterhostprofilebadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`GetHostProfileBadRequestError`](./src/openapi/errors/gethostprofilebadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`ExtractServerHostProfileBadRequestError`](./src/openapi/errors/extractserverhostprofilebadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`GetServerHostProfileComplianceBadRequestError`](./src/openapi/errors/getserverhostprofilecompliancebadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`CheckServerHostProfileComplianceBadRequestError`](./src/openapi/errors/checkserverhostprofilecompliancebadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`RemediateServerHostProfileBadRequestError`](./src/openapi/errors/remediateserverhostprofilebadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIpsBadRequestError`](./src/openapi/errors/getnetworkpoolipsbadrequesterror.py): Bad Request. Status code `400`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkPoolIPBadRequestError`](./src/openapi/errors/createnetworkpoolipbadrequesterror.py): Bad Request. Status code `400`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIPBadRequestError`](./src/openapi/errors/getnetworkpoolipbadrequesterror.py): Bad Request. Status code `400`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkPoolIPBadRequestError`](./src/openapi/errors/updatenetworkpoolipbadrequesterror.py): Bad Request. Status code `400`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkPoolIPBadRequestError`](./src/openapi/errors/deletenetworkpoolipbadrequesterror.py): Bad Request. Status code `400`. Applicable to 1 of 1080 methods.*
* [`ValidateRoleBadRequestError`](./src/openapi/errors/validaterolebadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`DeleteRoleBadRequestError`](./src/openapi/errors/deleterolebadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`RemoveTenantBadRequestError`](./src/openapi/errors/removetenantbadrequesterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `400`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIpsUnauthorizedError`](./src/openapi/errors/getnetworkpoolipsunauthorizederror.py): Unauthorized. Status code `401`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkPoolIPUnauthorizedError`](./src/openapi/errors/createnetworkpoolipunauthorizederror.py): Unauthorized. Status code `401`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIPUnauthorizedError`](./src/openapi/errors/getnetworkpoolipunauthorizederror.py): Unauthorized. Status code `401`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkPoolIPUnauthorizedError`](./src/openapi/errors/updatenetworkpoolipunauthorizederror.py): Unauthorized. Status code `401`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkPoolIPUnauthorizedError`](./src/openapi/errors/deletenetworkpoolipunauthorizederror.py): Unauthorized. Status code `401`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIpsForbiddenError`](./src/openapi/errors/getnetworkpoolipsforbiddenerror.py): Forbidden. Status code `403`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkPoolIPForbiddenError`](./src/openapi/errors/createnetworkpoolipforbiddenerror.py): Forbidden. Status code `403`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIPForbiddenError`](./src/openapi/errors/getnetworkpoolipforbiddenerror.py): Forbidden. Status code `403`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkPoolIPForbiddenError`](./src/openapi/errors/updatenetworkpoolipforbiddenerror.py): Forbidden. Status code `403`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkPoolIPForbiddenError`](./src/openapi/errors/deletenetworkpoolipforbiddenerror.py): Forbidden. Status code `403`. Applicable to 1 of 1080 methods.*
* [`AttachClusterHostProfileNotFoundError`](./src/openapi/errors/attachclusterhostprofilenotfounderror.py): The standard response object that is returned when a request fails to complete successfully. Status code `404`. Applicable to 1 of 1080 methods.*
* [`GetHostProfileNotFoundError`](./src/openapi/errors/gethostprofilenotfounderror.py): The standard response object that is returned when a request fails to complete successfully. Status code `404`. Applicable to 1 of 1080 methods.*
* [`DeleteHostProfileNotFoundError`](./src/openapi/errors/deletehostprofilenotfounderror.py): The standard response object that is returned when a request fails to complete successfully. Status code `404`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIpsNotFoundError`](./src/openapi/errors/getnetworkpoolipsnotfounderror.py): Object Not Found. Status code `404`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkPoolIPNotFoundError`](./src/openapi/errors/createnetworkpoolipnotfounderror.py): Object Not Found. Status code `404`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIPNotFoundError`](./src/openapi/errors/getnetworkpoolipnotfounderror.py): Object Not Found. Status code `404`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkPoolIPNotFoundError`](./src/openapi/errors/updatenetworkpoolipnotfounderror.py): Object Not Found. Status code `404`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkPoolIPNotFoundError`](./src/openapi/errors/deletenetworkpoolipnotfounderror.py): Object Not Found. Status code `404`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIpsMethodNotAllowedError`](./src/openapi/errors/getnetworkpoolipsmethodnotallowederror.py): Method Not Allowed. Status code `405`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkPoolIPMethodNotAllowedError`](./src/openapi/errors/createnetworkpoolipmethodnotallowederror.py): Method Not Allowed. Status code `405`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIPMethodNotAllowedError`](./src/openapi/errors/getnetworkpoolipmethodnotallowederror.py): Method Not Allowed. Status code `405`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkPoolIPMethodNotAllowedError`](./src/openapi/errors/updatenetworkpoolipmethodnotallowederror.py): Method Not Allowed. Status code `405`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkPoolIPMethodNotAllowedError`](./src/openapi/errors/deletenetworkpoolipmethodnotallowederror.py): Method Not Allowed. Status code `405`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIpsNotAcceptableError`](./src/openapi/errors/getnetworkpoolipsnotacceptableerror.py): Not Acceptable. Status code `406`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkPoolIPNotAcceptableError`](./src/openapi/errors/createnetworkpoolipnotacceptableerror.py): Not Acceptable. Status code `406`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIPNotAcceptableError`](./src/openapi/errors/getnetworkpoolipnotacceptableerror.py): Not Acceptable. Status code `406`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkPoolIPNotAcceptableError`](./src/openapi/errors/updatenetworkpoolipnotacceptableerror.py): Not Acceptable. Status code `406`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkPoolIPNotAcceptableError`](./src/openapi/errors/deletenetworkpoolipnotacceptableerror.py): Not Acceptable. Status code `406`. Applicable to 1 of 1080 methods.*
* [`ConflictError`](./src/openapi/errors/conflicterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `409`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIpsGoneError`](./src/openapi/errors/getnetworkpoolipsgoneerror.py): Gone. Status code `410`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkPoolIPGoneError`](./src/openapi/errors/createnetworkpoolipgoneerror.py): Gone. Status code `410`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIPGoneError`](./src/openapi/errors/getnetworkpoolipgoneerror.py): Gone. Status code `410`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkPoolIPGoneError`](./src/openapi/errors/updatenetworkpoolipgoneerror.py): Gone. Status code `410`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkPoolIPGoneError`](./src/openapi/errors/deletenetworkpoolipgoneerror.py): Gone. Status code `410`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIpsTooManyRequestsError`](./src/openapi/errors/getnetworkpoolipstoomanyrequestserror.py): Too Many Requests. Status code `429`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkPoolIPTooManyRequestsError`](./src/openapi/errors/createnetworkpooliptoomanyrequestserror.py): Too Many Requests. Status code `429`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIPTooManyRequestsError`](./src/openapi/errors/getnetworkpooliptoomanyrequestserror.py): Too Many Requests. Status code `429`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkPoolIPTooManyRequestsError`](./src/openapi/errors/updatenetworkpooliptoomanyrequestserror.py): Too Many Requests. Status code `429`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkPoolIPTooManyRequestsError`](./src/openapi/errors/deletenetworkpooliptoomanyrequestserror.py): Too Many Requests. Status code `429`. Applicable to 1 of 1080 methods.*
* [`ListActivityClientError`](./src/openapi/errors/listactivityclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetAffinityGroupClientError`](./src/openapi/errors/getaffinitygroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateAffinityGroupClientError`](./src/openapi/errors/updateaffinitygroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteAffinityGroupClientError`](./src/openapi/errors/deleteaffinitygroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListAffinityGroupViolationsClientError`](./src/openapi/errors/listaffinitygroupviolationsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetHostVMGroupClientError`](./src/openapi/errors/gethostvmgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateHostVMGroupClientError`](./src/openapi/errors/updatehostvmgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteHostVMGroupClientError`](./src/openapi/errors/deletehostvmgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListApplianceSettingsClientError`](./src/openapi/errors/listappliancesettingsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateApplianceSettingsClientError`](./src/openapi/errors/updateappliancesettingsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`SetApplianceSettingsMaintenanceModeClientError`](./src/openapi/errors/setappliancesettingsmaintenancemodeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ReindexClientError`](./src/openapi/errors/reindexclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListApplianceSettingsZoneTypesClientError`](./src/openapi/errors/listappliancesettingszonetypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetApprovalsItemClientError`](./src/openapi/errors/getapprovalsitemclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateApprovalsItemClientError`](./src/openapi/errors/updateapprovalsitemclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListApprovalsClientError`](./src/openapi/errors/listapprovalsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetApprovalsClientError`](./src/openapi/errors/getapprovalsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListAppsClientError`](./src/openapi/errors/listappsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddAppsClientError`](./src/openapi/errors/addappsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetAppClientError`](./src/openapi/errors/getappclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateAppClientError`](./src/openapi/errors/updateappclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteAppClientError`](./src/openapi/errors/deleteappclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddAppInstanceClientError`](./src/openapi/errors/addappinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ApplyAppStateClientError`](./src/openapi/errors/applyappstateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddAppUndoDeleteClientError`](./src/openapi/errors/addappundodeleteclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`PrepareAppApplyClientError`](./src/openapi/errors/prepareappapplyclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RefreshAppStateClientError`](./src/openapi/errors/refreshappstateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveAppInstanceClientError`](./src/openapi/errors/removeappinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetAppSecurityGroupsClientError`](./src/openapi/errors/getappsecuritygroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`SetAppSecurityGroupsClientError`](./src/openapi/errors/setappsecuritygroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetAppStateClientError`](./src/openapi/errors/getappstateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ValidateAppStateClientError`](./src/openapi/errors/validateappstateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListArchiveBucketsClientError`](./src/openapi/errors/listarchivebucketsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddArchiveBucketClientError`](./src/openapi/errors/addarchivebucketclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetArchiveBucketClientError`](./src/openapi/errors/getarchivebucketclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateArchiveBucketClientError`](./src/openapi/errors/updatearchivebucketclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteArchiveBucketClientError`](./src/openapi/errors/deletearchivebucketclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListArchiveFilesClientError`](./src/openapi/errors/listarchivefilesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddArchiveFileClientError`](./src/openapi/errors/addarchivefileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetArchiveFileClientError`](./src/openapi/errors/getarchivefileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetArchiveFileDetailClientError`](./src/openapi/errors/getarchivefiledetailclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteArchiveFileClientError`](./src/openapi/errors/deletearchivefileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetArchiveFileLinksClientError`](./src/openapi/errors/getarchivefilelinksclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddArchiveFileLinkClientError`](./src/openapi/errors/addarchivefilelinkclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteArchiveFileLinkClientError`](./src/openapi/errors/deletearchivefilelinkclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetArchivePublicFileClientError`](./src/openapi/errors/getarchivepublicfileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetArchivePublicFileLinkClientError`](./src/openapi/errors/getarchivepublicfilelinkclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ResetPasswordClientError`](./src/openapi/errors/resetpasswordclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ForgotPasswordClientError`](./src/openapi/errors/forgotpasswordclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`WhoamiClientError`](./src/openapi/errors/whoamiclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetAccessTokenClientError`](./src/openapi/errors/getaccesstokenclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListExecuteSchedulesClientError`](./src/openapi/errors/listexecuteschedulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddExecuteSchedulesClientError`](./src/openapi/errors/addexecuteschedulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetExecuteSchedulesClientError`](./src/openapi/errors/getexecuteschedulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateExecuteSchedulesClientError`](./src/openapi/errors/updateexecuteschedulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveExecuteSchedulesClientError`](./src/openapi/errors/removeexecuteschedulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteExecutionRequestClientError`](./src/openapi/errors/executeexecutionrequestclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetExecutionRequestClientError`](./src/openapi/errors/getexecutionrequestclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListPowerSchedulesClientError`](./src/openapi/errors/listpowerschedulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddPowerSchedulesClientError`](./src/openapi/errors/addpowerschedulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetPowerSchedulesClientError`](./src/openapi/errors/getpowerschedulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdatePowerSchedulesClientError`](./src/openapi/errors/updatepowerschedulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemovePowerSchedulesClientError`](./src/openapi/errors/removepowerschedulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddPowerScheduleInstancesClientError`](./src/openapi/errors/addpowerscheduleinstancesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddPowerScheduleServersClientError`](./src/openapi/errors/addpowerscheduleserversclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeletePowerScheduleInstancesClientError`](./src/openapi/errors/deletepowerscheduleinstancesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeletePowerScheduleServersClientError`](./src/openapi/errors/deletepowerscheduleserversclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListScaleThresholdsClientError`](./src/openapi/errors/listscalethresholdsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddScaleThresholdsClientError`](./src/openapi/errors/addscalethresholdsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetScaleThresholdsClientError`](./src/openapi/errors/getscalethresholdsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateScaleThresholdsClientError`](./src/openapi/errors/updatescalethresholdsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveScaleThresholdsClientError`](./src/openapi/errors/removescalethresholdsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListTasksClientError`](./src/openapi/errors/listtasksclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddTasksClientError`](./src/openapi/errors/addtasksclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetTasksClientError`](./src/openapi/errors/gettasksclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateTasksClientError`](./src/openapi/errors/updatetasksclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveTasksClientError`](./src/openapi/errors/removetasksclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteTasksClientError`](./src/openapi/errors/executetasksclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListWorkflowsClientError`](./src/openapi/errors/listworkflowsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddWorkflowsClientError`](./src/openapi/errors/addworkflowsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetWorkflowsClientError`](./src/openapi/errors/getworkflowsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateWorkflowsClientError`](./src/openapi/errors/updateworkflowsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveWorkflowsClientError`](./src/openapi/errors/removeworkflowsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteWorkflowsClientError`](./src/openapi/errors/executeworkflowsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListTaskTypesClientError`](./src/openapi/errors/listtasktypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetTaskTypesClientError`](./src/openapi/errors/gettasktypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListBackupSettingsClientError`](./src/openapi/errors/listbackupsettingsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateBackupSettingsClientError`](./src/openapi/errors/updatebackupsettingsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListBackupsClientError`](./src/openapi/errors/listbackupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddBackupsClientError`](./src/openapi/errors/addbackupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ValidateBackupCreateClientError`](./src/openapi/errors/validatebackupcreateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetBackupsClientError`](./src/openapi/errors/getbackupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateBackupsClientError`](./src/openapi/errors/updatebackupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveBackupsClientError`](./src/openapi/errors/removebackupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteBackupsClientError`](./src/openapi/errors/executebackupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListBackupJobsClientError`](./src/openapi/errors/listbackupjobsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddBackupJobsClientError`](./src/openapi/errors/addbackupjobsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetBackupJobsClientError`](./src/openapi/errors/getbackupjobsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateBackupJobsClientError`](./src/openapi/errors/updatebackupjobsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveBackupJobsClientError`](./src/openapi/errors/removebackupjobsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteBackupJobsClientError`](./src/openapi/errors/executebackupjobsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListBackupResultsClientError`](./src/openapi/errors/listbackupresultsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetBackupResultsClientError`](./src/openapi/errors/getbackupresultsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveBackupResultsClientError`](./src/openapi/errors/removebackupresultsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListBackupRestoresClientError`](./src/openapi/errors/listbackuprestoresclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteBackupRestoreClientError`](./src/openapi/errors/executebackuprestoreclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetBackupRestoresClientError`](./src/openapi/errors/getbackuprestoresclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveBackupRestoresClientError`](./src/openapi/errors/removebackuprestoresclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListBackupTypesClientError`](./src/openapi/errors/listbackuptypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetBackupTypeClientError`](./src/openapi/errors/getbackuptypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListBillingAccountClientError`](./src/openapi/errors/listbillingaccountclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetBillingAccountClientError`](./src/openapi/errors/getbillingaccountclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListBillingInstancesClientError`](./src/openapi/errors/listbillinginstancesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetBillingInstancesIdentifierClientError`](./src/openapi/errors/getbillinginstancesidentifierclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListBillingServersClientError`](./src/openapi/errors/listbillingserversclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetBillingServersIdentifierClientError`](./src/openapi/errors/getbillingserversidentifierclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListBillingZoneClientError`](./src/openapi/errors/listbillingzoneclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetBillingZoneIdentifierClientError`](./src/openapi/errors/getbillingzoneidentifierclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListBlueprintsClientError`](./src/openapi/errors/listblueprintsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddBlueprintClientError`](./src/openapi/errors/addblueprintclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetBlueprintClientError`](./src/openapi/errors/getblueprintclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateBlueprintClientError`](./src/openapi/errors/updateblueprintclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteBlueprintClientError`](./src/openapi/errors/deleteblueprintclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateBlueprintImageClientError`](./src/openapi/errors/updateblueprintimageclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateBlueprintPermissionsClientError`](./src/openapi/errors/updateblueprintpermissionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListBudgetsClientError`](./src/openapi/errors/listbudgetsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddBudgetsClientError`](./src/openapi/errors/addbudgetsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetBudgetsClientError`](./src/openapi/errors/getbudgetsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateBudgetsClientError`](./src/openapi/errors/updatebudgetsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveBudgetsClientError`](./src/openapi/errors/removebudgetsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCatalogItemTypesClientError`](./src/openapi/errors/listcatalogitemtypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddCatalogItemTypeClientError`](./src/openapi/errors/addcatalogitemtypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddCatalogItemTypeMultipartClientError`](./src/openapi/errors/addcatalogitemtypemultipartclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCatalogItemTypeClientError`](./src/openapi/errors/getcatalogitemtypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCatalogItemTypeClientError`](./src/openapi/errors/updatecatalogitemtypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCatalogItemTypeMultipartClientError`](./src/openapi/errors/updatecatalogitemtypemultipartclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveCatalogItemTypeClientError`](./src/openapi/errors/removecatalogitemtypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCatalogItemTypeLogoClientError`](./src/openapi/errors/updatecatalogitemtypelogoclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClientsClientError`](./src/openapi/errors/listclientsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddClientClientError`](./src/openapi/errors/addclientclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClientsClientError`](./src/openapi/errors/getclientsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClientsClientError`](./src/openapi/errors/updateclientsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveClientsClientError`](./src/openapi/errors/removeclientsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListEmailTemplatesClientError`](./src/openapi/errors/listemailtemplatesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddEmailTemplateClientError`](./src/openapi/errors/addemailtemplateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetEmailTemplateClientError`](./src/openapi/errors/getemailtemplateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateEmailTemplateClientError`](./src/openapi/errors/updateemailtemplateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteEmailTemplateClientError`](./src/openapi/errors/deleteemailtemplateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListEmailTemplateTypesClientError`](./src/openapi/errors/listemailtemplatetypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListAlertsClientError`](./src/openapi/errors/listalertsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddAlertsClientError`](./src/openapi/errors/addalertsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetAlertsClientError`](./src/openapi/errors/getalertsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateAlertsClientError`](./src/openapi/errors/updatealertsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteAlertsClientError`](./src/openapi/errors/deletealertsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCheckAppsClientError`](./src/openapi/errors/listcheckappsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddCheckAppsClientError`](./src/openapi/errors/addcheckappsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMuteAllCheckAppsClientError`](./src/openapi/errors/updatemuteallcheckappsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCheckAppsClientError`](./src/openapi/errors/getcheckappsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCheckAppsClientError`](./src/openapi/errors/updatecheckappsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteCheckAppsClientError`](./src/openapi/errors/deletecheckappsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMuteCheckAppsClientError`](./src/openapi/errors/updatemutecheckappsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListChecksClientError`](./src/openapi/errors/listchecksclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddChecksClientError`](./src/openapi/errors/addchecksclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMuteAllChecksClientError`](./src/openapi/errors/updatemuteallchecksclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetChecksClientError`](./src/openapi/errors/getchecksclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateChecksClientError`](./src/openapi/errors/updatechecksclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteChecksClientError`](./src/openapi/errors/deletechecksclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMuteChecksClientError`](./src/openapi/errors/updatemutechecksclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCheckTypesClientError`](./src/openapi/errors/listchecktypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCheckTypesClientError`](./src/openapi/errors/getchecktypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCheckGroupsClientError`](./src/openapi/errors/listcheckgroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddCheckGroupsClientError`](./src/openapi/errors/addcheckgroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCheckGroupsClientError`](./src/openapi/errors/getcheckgroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCheckGroupsClientError`](./src/openapi/errors/updatecheckgroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteCheckGroupsClientError`](./src/openapi/errors/deletecheckgroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMuteCheckGroupsClientError`](./src/openapi/errors/updatemutecheckgroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMuteAllCheckGroupsClientError`](./src/openapi/errors/updatemuteallcheckgroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCloudTypesClientError`](./src/openapi/errors/listcloudtypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCloudTypesClientError`](./src/openapi/errors/getcloudtypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCloudsClientError`](./src/openapi/errors/listcloudsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddCloudsClientError`](./src/openapi/errors/addcloudsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCloudsClientError`](./src/openapi/errors/getcloudsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCloudsClientError`](./src/openapi/errors/updatecloudsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveCloudsClientError`](./src/openapi/errors/removecloudsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCloudAffinityGroupsClientError`](./src/openapi/errors/listcloudaffinitygroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`SaveCloudAffinityGroupClientError`](./src/openapi/errors/savecloudaffinitygroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCloudAffinityGroupClientError`](./src/openapi/errors/getcloudaffinitygroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCloudAffinityGroupClientError`](./src/openapi/errors/updatecloudaffinitygroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteCloudAffinityGroupClientError`](./src/openapi/errors/deletecloudaffinitygroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCloudAffinityGroupFormOptionsClientError`](./src/openapi/errors/getcloudaffinitygroupformoptionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCloudHostVMGroupsClientError`](./src/openapi/errors/listcloudhostvmgroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`SaveCloudHostVMGroupClientError`](./src/openapi/errors/savecloudhostvmgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCloudHostVMGroupClientError`](./src/openapi/errors/getcloudhostvmgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCloudHostVMGroupClientError`](./src/openapi/errors/updatecloudhostvmgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteCloudHostVMGroupClientError`](./src/openapi/errors/deletecloudhostvmgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCloudHostVMGroupFormOptionsClientError`](./src/openapi/errors/getcloudhostvmgroupformoptionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCloudDatastoresClientError`](./src/openapi/errors/listclouddatastoresclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`SaveCloudDatastoreClientError`](./src/openapi/errors/saveclouddatastoreclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCloudDatastoresClientError`](./src/openapi/errors/getclouddatastoresclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCloudDatastoresClientError`](./src/openapi/errors/updateclouddatastoresclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCloudFoldersClientError`](./src/openapi/errors/listcloudfoldersclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCloudFoldersClientError`](./src/openapi/errors/getcloudfoldersclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCloudFoldersClientError`](./src/openapi/errors/updatecloudfoldersclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCloudResourcePoolsClientError`](./src/openapi/errors/listcloudresourcepoolsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddCloudResourcePoolClientError`](./src/openapi/errors/addcloudresourcepoolclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCloudResourcePoolsClientError`](./src/openapi/errors/getcloudresourcepoolsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCloudResourcePoolClientError`](./src/openapi/errors/updatecloudresourcepoolclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveCloudResourcePoolsClientError`](./src/openapi/errors/removecloudresourcepoolsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RefreshCloudsClientError`](./src/openapi/errors/refreshcloudsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCloudLogoClientError`](./src/openapi/errors/updatecloudlogoclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCloudSecurityGroupsClientError`](./src/openapi/errors/listcloudsecuritygroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCloudSecurityGroupsClientError`](./src/openapi/errors/updatecloudsecuritygroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterLayoutsClientError`](./src/openapi/errors/listclusterlayoutsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddClusterLayoutsClientError`](./src/openapi/errors/addclusterlayoutsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterLayoutClientError`](./src/openapi/errors/getclusterlayoutclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterLayoutClientError`](./src/openapi/errors/updateclusterlayoutclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterLayoutClientError`](./src/openapi/errors/deleteclusterlayoutclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddClusterLayoutCloneClientError`](./src/openapi/errors/addclusterlayoutcloneclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterPackagesClientError`](./src/openapi/errors/listclusterpackagesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddClusterPackageClientError`](./src/openapi/errors/addclusterpackageclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterPackageClientError`](./src/openapi/errors/getclusterpackageclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterPackageClientError`](./src/openapi/errors/updateclusterpackageclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterPackageClientError`](./src/openapi/errors/deleteclusterpackageclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterTypesClientError`](./src/openapi/errors/listclustertypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClustersClientError`](./src/openapi/errors/listclustersclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddClusterClientError`](./src/openapi/errors/addclusterclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterClientError`](./src/openapi/errors/getclusterclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterClientError`](./src/openapi/errors/updateclusterclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterClientError`](./src/openapi/errors/deleteclusterclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterAffinityGroupsClientError`](./src/openapi/errors/listclusteraffinitygroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`SaveClusterAffinityGroupClientError`](./src/openapi/errors/saveclusteraffinitygroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterAffinityGroupClientError`](./src/openapi/errors/getclusteraffinitygroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterAffinityGroupClientError`](./src/openapi/errors/updateclusteraffinitygroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterAffinityGroupClientError`](./src/openapi/errors/deleteclusteraffinitygroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterAffinityGroupFormOptionsClientError`](./src/openapi/errors/getclusteraffinitygroupformoptionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterHostVMGroupsClientError`](./src/openapi/errors/listclusterhostvmgroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`SaveClusterHostVMGroupClientError`](./src/openapi/errors/saveclusterhostvmgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterHostVMGroupClientError`](./src/openapi/errors/getclusterhostvmgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterHostVMGroupClientError`](./src/openapi/errors/updateclusterhostvmgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterHostVMGroupClientError`](./src/openapi/errors/deleteclusterhostvmgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterHostVMGroupFormOptionsClientError`](./src/openapi/errors/getclusterhostvmgroupformoptionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterAPIConfigClientError`](./src/openapi/errors/getclusterapiconfigclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ConfigureClusterAutoscalerClientError`](./src/openapi/errors/configureclusterautoscalerclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ApplyTemplateClientError`](./src/openapi/errors/applytemplateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterContainersClientError`](./src/openapi/errors/listclustercontainersclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterContainerClientError`](./src/openapi/errors/getclustercontainerclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterContainerClientError`](./src/openapi/errors/deleteclustercontainerclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RestartClusterContainerClientError`](./src/openapi/errors/restartclustercontainerclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterDatastoresClientError`](./src/openapi/errors/listclusterdatastoresclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`SaveClusterDatastoreClientError`](./src/openapi/errors/saveclusterdatastoreclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterDatastoreClientError`](./src/openapi/errors/getclusterdatastoreclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterDatastoreClientError`](./src/openapi/errors/updateclusterdatastoreclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterDatastoreClientError`](./src/openapi/errors/deleteclusterdatastoreclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterDeploymentsClientError`](./src/openapi/errors/listclusterdeploymentsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterDeploymentClientError`](./src/openapi/errors/getclusterdeploymentclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterDeploymentClientError`](./src/openapi/errors/deleteclusterdeploymentclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RestartClusterDeploymentClientError`](./src/openapi/errors/restartclusterdeploymentclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterHistoryClientError`](./src/openapi/errors/getclusterhistoryclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterHistoryDetailClientError`](./src/openapi/errors/getclusterhistorydetailclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterHistoryEventDetailClientError`](./src/openapi/errors/getclusterhistoryeventdetailclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterJobsClientError`](./src/openapi/errors/listclusterjobsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterJobClientError`](./src/openapi/errors/getclusterjobclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterJobClientError`](./src/openapi/errors/deleteclusterjobclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterAssignedLayoutClientError`](./src/openapi/errors/updateclusterassignedlayoutclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterAvailableUpdatesClientError`](./src/openapi/errors/listclusteravailableupdatesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterVersionClientError`](./src/openapi/errors/updateclusterversionclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterUpdateExecutionsClientError`](./src/openapi/errors/listclusterupdateexecutionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterUpdateExecutionClientError`](./src/openapi/errors/getclusterupdateexecutionclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterMastersClientError`](./src/openapi/errors/getclustermastersclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterNamespacesClientError`](./src/openapi/errors/getclusternamespacesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddClusterNamespaceClientError`](./src/openapi/errors/addclusternamespaceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterNamespaceClientError`](./src/openapi/errors/getclusternamespaceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterNamespaceClientError`](./src/openapi/errors/updateclusternamespaceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterNamespaceClientError`](./src/openapi/errors/deleteclusternamespaceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterPermissionsClientError`](./src/openapi/errors/updateclusterpermissionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterPodsClientError`](./src/openapi/errors/listclusterpodsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterPodClientError`](./src/openapi/errors/getclusterpodclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RestartClusterPodClientError`](./src/openapi/errors/restartclusterpodclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddClusterWorkerClientError`](./src/openapi/errors/addclusterworkerclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterWorkerClientError`](./src/openapi/errors/deleteclusterworkerclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterServicesClientError`](./src/openapi/errors/listclusterservicesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterServiceClientError`](./src/openapi/errors/getclusterserviceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterServiceClientError`](./src/openapi/errors/deleteclusterserviceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterStatefulSetsClientError`](./src/openapi/errors/listclusterstatefulsetsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterStatefulsetClientError`](./src/openapi/errors/getclusterstatefulsetclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterStatefulSetClientError`](./src/openapi/errors/deleteclusterstatefulsetclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RestartClusterStatefulSetClientError`](./src/openapi/errors/restartclusterstatefulsetclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterUpgradeVersionsClientError`](./src/openapi/errors/getclusterupgradeversionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterUpgradeVersionsClientError`](./src/openapi/errors/updateclusterupgradeversionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterVolumesClientError`](./src/openapi/errors/listclustervolumesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterVolumeClientError`](./src/openapi/errors/getclustervolumeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterVolumeClientError`](./src/openapi/errors/deleteclustervolumeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterReplicasetsClientError`](./src/openapi/errors/listclusterreplicasetsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterReplicasetClientError`](./src/openapi/errors/getclusterreplicasetclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterDaemonsetsClientError`](./src/openapi/errors/listclusterdaemonsetsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterDaemonsetClientError`](./src/openapi/errors/getclusterdaemonsetclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterNetworkEndpointsClientError`](./src/openapi/errors/listclusternetworkendpointsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterNetworkEndpoingClientError`](./src/openapi/errors/getclusternetworkendpoingclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterIngressesClientError`](./src/openapi/errors/listclusteringressesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterIngressClientError`](./src/openapi/errors/getclusteringressclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterPoliciesClientError`](./src/openapi/errors/listclusterpoliciesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterPolicyClientError`](./src/openapi/errors/getclusterpolicyclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterVolumeclaimsClientError`](./src/openapi/errors/listclustervolumeclaimsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterVolumeclaimClientError`](./src/openapi/errors/getclustervolumeclaimclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterConfigmapsClientError`](./src/openapi/errors/listclusterconfigmapsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterConfigmapClientError`](./src/openapi/errors/getclusterconfigmapclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterSecretsClientError`](./src/openapi/errors/listclustersecretsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterSecretClientError`](./src/openapi/errors/getclustersecretclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterWorkerCountClientError`](./src/openapi/errors/updateclusterworkercountclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterWorkersClientError`](./src/openapi/errors/listclusterworkersclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RefreshClusterClientError`](./src/openapi/errors/refreshclusterclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterAvailableNicsClientError`](./src/openapi/errors/listclusteravailablenicsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListVirtualSwitchesClientError`](./src/openapi/errors/listvirtualswitchesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddVirtualSwitchClientError`](./src/openapi/errors/addvirtualswitchclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetVirtualSwitchClientError`](./src/openapi/errors/getvirtualswitchclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateVirtualSwitchClientError`](./src/openapi/errors/updatevirtualswitchclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteVirtualSwitchClientError`](./src/openapi/errors/deletevirtualswitchclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListVirtualSwitchSegmentsClientError`](./src/openapi/errors/listvirtualswitchsegmentsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddVirtualSwitchSegmentClientError`](./src/openapi/errors/addvirtualswitchsegmentclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteVirtualSwitchSegmentClientError`](./src/openapi/errors/deletevirtualswitchsegmentclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListVirtualSwitchUplinksClientError`](./src/openapi/errors/listvirtualswitchuplinksclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterHostProfileClientError`](./src/openapi/errors/getclusterhostprofileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AttachClusterHostProfileClientError`](./src/openapi/errors/attachclusterhostprofileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterHostProfileComplianceClientError`](./src/openapi/errors/getclusterhostprofilecomplianceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CheckClusterHostProfileComplianceClientError`](./src/openapi/errors/checkclusterhostprofilecomplianceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemediateClusterHostProfileClientError`](./src/openapi/errors/remediateclusterhostprofileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DetachClusterHostProfileClientError`](./src/openapi/errors/detachclusterhostprofileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListHostProfilesClientError`](./src/openapi/errors/listhostprofilesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateHostProfileClientError`](./src/openapi/errors/createhostprofileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetHostProfileClientError`](./src/openapi/errors/gethostprofileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateHostProfileClientError`](./src/openapi/errors/updatehostprofileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`PatchHostProfileClientError`](./src/openapi/errors/patchhostprofileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteHostProfileClientError`](./src/openapi/errors/deletehostprofileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetServerHostProfileClientError`](./src/openapi/errors/getserverhostprofileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExtractServerHostProfileClientError`](./src/openapi/errors/extractserverhostprofileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetServerHostProfileComplianceClientError`](./src/openapi/errors/getserverhostprofilecomplianceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CheckServerHostProfileComplianceClientError`](./src/openapi/errors/checkserverhostprofilecomplianceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemediateServerHostProfileClientError`](./src/openapi/errors/remediateserverhostprofileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListContactsClientError`](./src/openapi/errors/listcontactsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddContactsClientError`](./src/openapi/errors/addcontactsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetContactsClientError`](./src/openapi/errors/getcontactsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateContactsClientError`](./src/openapi/errors/updatecontactsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteContactsClientError`](./src/openapi/errors/deletecontactsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetContainerClientError`](./src/openapi/errors/getcontainerclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteContainerActionClientError`](./src/openapi/errors/executecontaineractionclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetContainerActionsClientError`](./src/openapi/errors/getcontaineractionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CloneImageContainerActionClientError`](./src/openapi/errors/cloneimagecontaineractionclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`EjectContainerActionClientError`](./src/openapi/errors/ejectcontaineractionclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ImportContainerActionClientError`](./src/openapi/errors/importcontaineractionclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RestartContainerActionClientError`](./src/openapi/errors/restartcontaineractionclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`StartContainerActionClientError`](./src/openapi/errors/startcontaineractionclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`StopContainerActionClientError`](./src/openapi/errors/stopcontaineractionclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`SuspendContainerActionClientError`](./src/openapi/errors/suspendcontaineractionclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ContainersAttachFloatingIPClientError`](./src/openapi/errors/containersattachfloatingipclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ContainersDetachFloatingIPClientError`](./src/openapi/errors/containersdetachfloatingipclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCredentialTypesClientError`](./src/openapi/errors/listcredentialtypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCredentialTypeClientError`](./src/openapi/errors/getcredentialtypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCredentialsClientError`](./src/openapi/errors/listcredentialsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddCredentialsClientError`](./src/openapi/errors/addcredentialsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCredentialsClientError`](./src/openapi/errors/getcredentialsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCredentialsClientError`](./src/openapi/errors/updatecredentialsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveCredentialsClientError`](./src/openapi/errors/removecredentialsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCypherKeysClientError`](./src/openapi/errors/listcypherkeysclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCypherKeyClientError`](./src/openapi/errors/getcypherkeyclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddCypherKeyClientError`](./src/openapi/errors/addcypherkeyclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveCypherClientError`](./src/openapi/errors/removecypherclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListDatastoreTypesClientError`](./src/openapi/errors/listdatastoretypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListDatastoresClientError`](./src/openapi/errors/listdatastoresclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`SaveDatastoreClientError`](./src/openapi/errors/savedatastoreclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetDatastoresClientError`](./src/openapi/errors/getdatastoresclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateDatastoresClientError`](./src/openapi/errors/updatedatastoresclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteDatastoresClientError`](./src/openapi/errors/deletedatastoresclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListDeploymentsClientError`](./src/openapi/errors/listdeploymentsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddDeploymentsClientError`](./src/openapi/errors/adddeploymentsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetDeploymentClientError`](./src/openapi/errors/getdeploymentclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateDeploymentClientError`](./src/openapi/errors/updatedeploymentclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteDeploymentClientError`](./src/openapi/errors/deletedeploymentclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListDeploymentVersionsClientError`](./src/openapi/errors/listdeploymentversionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddDeploymentVersionClientError`](./src/openapi/errors/adddeploymentversionclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetDeploymentVersionClientError`](./src/openapi/errors/getdeploymentversionclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateDeploymentVersionClientError`](./src/openapi/errors/updatedeploymentversionclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteDeploymentVersionClientError`](./src/openapi/errors/deletedeploymentversionclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListDeploymentFilesClientError`](./src/openapi/errors/listdeploymentfilesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddDeploymentFileClientError`](./src/openapi/errors/adddeploymentfileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteDeploymentFileClientError`](./src/openapi/errors/deletedeploymentfileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListDeploysClientError`](./src/openapi/errors/listdeploysclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateDeployClientError`](./src/openapi/errors/updatedeployclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeletedeployClientError`](./src/openapi/errors/deletedeployclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RunDeployClientError`](./src/openapi/errors/rundeployclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceDeploysClientError`](./src/openapi/errors/getinstancedeploysclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddInstanceDeployClientError`](./src/openapi/errors/addinstancedeployclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListEnvironmentsClientError`](./src/openapi/errors/listenvironmentsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddEnvironmentsClientError`](./src/openapi/errors/addenvironmentsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetEnvironmentsClientError`](./src/openapi/errors/getenvironmentsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateEnvironmentsClientError`](./src/openapi/errors/updateenvironmentsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteEnvironmentsClientError`](./src/openapi/errors/deleteenvironmentsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateEnvironmentActivePostClientError`](./src/openapi/errors/updateenvironmentactivepostclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateEnvironmentsActiveClientError`](./src/openapi/errors/updateenvironmentsactiveclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListGroupsClientError`](./src/openapi/errors/listgroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddGroupsClientError`](./src/openapi/errors/addgroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetGroupsClientError`](./src/openapi/errors/getgroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateGroupsClientError`](./src/openapi/errors/updategroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveGroupsClientError`](./src/openapi/errors/removegroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateGroupsZonesClientError`](./src/openapi/errors/updategroupszonesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListGuidancesClientError`](./src/openapi/errors/listguidancesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetGuidancesClientError`](./src/openapi/errors/getguidancesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteGuidancesClientError`](./src/openapi/errors/executeguidancesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`IgnoreGuidancesClientError`](./src/openapi/errors/ignoreguidancesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetGuidanceStatsClientError`](./src/openapi/errors/getguidancestatsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetGuidanceTypesClientError`](./src/openapi/errors/getguidancetypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetGuidanceSettingsClientError`](./src/openapi/errors/getguidancesettingsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateGuidanceSettingsClientError`](./src/openapi/errors/updateguidancesettingsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListHealthClientError`](./src/openapi/errors/listhealthclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetLiveHealthClientError`](./src/openapi/errors/getlivehealthclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListHealthAlarmsClientError`](./src/openapi/errors/listhealthalarmsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AcknowledgeHealthAlarmsClientError`](./src/openapi/errors/acknowledgehealthalarmsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetHealthAlarmsClientError`](./src/openapi/errors/gethealthalarmsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AcknowledgeHealthAlarmClientError`](./src/openapi/errors/acknowledgehealthalarmclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListHealthLogsClientError`](./src/openapi/errors/listhealthlogsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExportHealthLogsClientError`](./src/openapi/errors/exporthealthlogsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListHistoryClientError`](./src/openapi/errors/listhistoryclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetHistoryClientError`](./src/openapi/errors/gethistoryclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RetryProcessClientError`](./src/openapi/errors/retryprocessclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CancelProcessClientError`](./src/openapi/errors/cancelprocessclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListHostTypesClientError`](./src/openapi/errors/listhosttypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetHostTypeClientError`](./src/openapi/errors/gethosttypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListHostsClientError`](./src/openapi/errors/listhostsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddBaremetalHostClientError`](./src/openapi/errors/addbaremetalhostclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateHostCloudClientError`](./src/openapi/errors/updatehostcloudclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListServerServicePlansClientError`](./src/openapi/errors/listserverserviceplansclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListIdentitySourcesClientError`](./src/openapi/errors/listidentitysourcesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddIdentitySourcesClientError`](./src/openapi/errors/addidentitysourcesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetIdentitySourcesClientError`](./src/openapi/errors/getidentitysourcesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateIdentitySourcesClientError`](./src/openapi/errors/updateidentitysourcesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveIdentitySourcesClientError`](./src/openapi/errors/removeidentitysourcesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateIdentitySourceSubdomainsClientError`](./src/openapi/errors/updateidentitysourcesubdomainsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ActivateIdentitySourceClientError`](./src/openapi/errors/activateidentitysourceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeactivateIdentitySourceClientError`](./src/openapi/errors/deactivateidentitysourceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListBootScriptsClientError`](./src/openapi/errors/listbootscriptsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddBootScriptClientError`](./src/openapi/errors/addbootscriptclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetBootScriptClientError`](./src/openapi/errors/getbootscriptclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateBootScriptClientError`](./src/openapi/errors/updatebootscriptclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteBootScriptClientError`](./src/openapi/errors/deletebootscriptclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListImageBuildsClientError`](./src/openapi/errors/listimagebuildsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddImageBuildClientError`](./src/openapi/errors/addimagebuildclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetImageBuildClientError`](./src/openapi/errors/getimagebuildclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateImageBuildClientError`](./src/openapi/errors/updateimagebuildclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteImageBuildClientError`](./src/openapi/errors/deleteimagebuildclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetImageBuildExecutionsClientError`](./src/openapi/errors/getimagebuildexecutionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteImageBuildClientError`](./src/openapi/errors/executeimagebuildclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListPreseedScriptsClientError`](./src/openapi/errors/listpreseedscriptsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddPreseedScriptClientError`](./src/openapi/errors/addpreseedscriptclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetPreseedScriptClientError`](./src/openapi/errors/getpreseedscriptclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdatePreseedScriptClientError`](./src/openapi/errors/updatepreseedscriptclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeletePreseedScriptClientError`](./src/openapi/errors/deletepreseedscriptclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListIncidentsClientError`](./src/openapi/errors/listincidentsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddIncidentClientError`](./src/openapi/errors/addincidentclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetIncidentsClientError`](./src/openapi/errors/getincidentsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateIncidentsClientError`](./src/openapi/errors/updateincidentsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteIncidentsClientError`](./src/openapi/errors/deleteincidentsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMuteIncidentsClientError`](./src/openapi/errors/updatemuteincidentsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateIncidentsReopenClientError`](./src/openapi/errors/updateincidentsreopenclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMuteAllIncidentsClientError`](./src/openapi/errors/updatemuteallincidentsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListInstanceTypesProvisioningClientError`](./src/openapi/errors/listinstancetypesprovisioningclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceTypeProvisioningClientError`](./src/openapi/errors/getinstancetypeprovisioningclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListInstancesClientError`](./src/openapi/errors/listinstancesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddInstanceClientError`](./src/openapi/errors/addinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceClientError`](./src/openapi/errors/getinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateInstanceClientError`](./src/openapi/errors/updateinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteInstanceClientError`](./src/openapi/errors/deleteinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteInstanceActionClientError`](./src/openapi/errors/executeinstanceactionclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceActionsClientError`](./src/openapi/errors/getinstanceactionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`SetApplyInstanceClientError`](./src/openapi/errors/setapplyinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`BackupInstanceClientError`](./src/openapi/errors/backupinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`BackupsInstanceClientError`](./src/openapi/errors/backupsinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CancelExpirationInstanceClientError`](./src/openapi/errors/cancelexpirationinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CancelRemovalInstanceClientError`](./src/openapi/errors/cancelremovalinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CancelShutdownInstanceClientError`](./src/openapi/errors/cancelshutdowninstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CloneImageInstanceClientError`](./src/openapi/errors/cloneimageinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CloneInstanceClientError`](./src/openapi/errors/cloneinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceContainersClientError`](./src/openapi/errors/getinstancecontainersclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteAllSnapshotsInstanceClientError`](./src/openapi/errors/deleteallsnapshotsinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteAllSnapshotsInstanceContainerClientError`](./src/openapi/errors/deleteallsnapshotsinstancecontainerclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`EjectInstanceClientError`](./src/openapi/errors/ejectinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetEnvVariablesClientError`](./src/openapi/errors/getenvvariablesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddEnvVariablesClientError`](./src/openapi/errors/addenvvariablesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteEnvVariableClientError`](./src/openapi/errors/deleteenvvariableclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExtendExpirationInstanceClientError`](./src/openapi/errors/extendexpirationinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExtendShutdownInstanceClientError`](./src/openapi/errors/extendshutdowninstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceHistoryClientError`](./src/openapi/errors/getinstancehistoryclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ImportSnapshotInstanceClientError`](./src/openapi/errors/importsnapshotinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`LinkedCloneSnapshotInstanceClientError`](./src/openapi/errors/linkedclonesnapshotinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`LockInstanceClientError`](./src/openapi/errors/lockinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateInstanceNetworkInterfaceClientError`](./src/openapi/errors/updateinstancenetworkinterfaceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetPrepareApplyInstanceClientError`](./src/openapi/errors/getprepareapplyinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RefreshStateInstanceClientError`](./src/openapi/errors/refreshstateinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ResizeInstanceClientError`](./src/openapi/errors/resizeinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RestartInstanceClientError`](./src/openapi/errors/restartinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RevertSnapshotInstanceClientError`](./src/openapi/errors/revertsnapshotinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListSecurityGroupsInstanceClientError`](./src/openapi/errors/listsecuritygroupsinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`SetInstanceSecurityGroupsClientError`](./src/openapi/errors/setinstancesecuritygroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`SnapshotInstanceClientError`](./src/openapi/errors/snapshotinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`SnapshotsInstanceClientError`](./src/openapi/errors/snapshotsinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`StartInstanceClientError`](./src/openapi/errors/startinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetStateInstanceClientError`](./src/openapi/errors/getstateinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`StopInstanceClientError`](./src/openapi/errors/stopinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`SuspendInstanceClientError`](./src/openapi/errors/suspendinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceThresholdClientError`](./src/openapi/errors/getinstancethresholdclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateInstanceThresholdClientError`](./src/openapi/errors/updateinstancethresholdclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceSchedulesClientError`](./src/openapi/errors/getinstanceschedulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateInstanceScheduleClientError`](./src/openapi/errors/createinstancescheduleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceScheduleClientError`](./src/openapi/errors/getinstancescheduleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateInstanceScheduleClientError`](./src/openapi/errors/updateinstancescheduleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteInstanceScheduleClientError`](./src/openapi/errors/deleteinstancescheduleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UnlockInstanceClientError`](./src/openapi/errors/unlockinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetValidateApplyInstanceClientError`](./src/openapi/errors/getvalidateapplyinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RunWorkflowInstanceClientError`](./src/openapi/errors/runworkflowinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveInstancesFromControlClientError`](./src/openapi/errors/removeinstancesfromcontrolclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListInstanceServicePlansClientError`](./src/openapi/errors/listinstanceserviceplansclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceStatsClientError`](./src/openapi/errors/getinstancestatsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetSnapshotInstanceClientError`](./src/openapi/errors/getsnapshotinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteSnapshotInstanceClientError`](./src/openapi/errors/deletesnapshotinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListIntegrationTypesClientError`](./src/openapi/errors/listintegrationtypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetIntegrationTypesClientError`](./src/openapi/errors/getintegrationtypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetIntegrationTypeOptionTypesClientError`](./src/openapi/errors/getintegrationtypeoptiontypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListIntegrationsClientError`](./src/openapi/errors/listintegrationsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddIntegrationsClientError`](./src/openapi/errors/addintegrationsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetIntegrationsClientError`](./src/openapi/errors/getintegrationsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateIntegrationsClientError`](./src/openapi/errors/updateintegrationsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveIntegrationsClientError`](./src/openapi/errors/removeintegrationsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RefreshIntegrationsClientError`](./src/openapi/errors/refreshintegrationsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListIntegrationObjectsClientError`](./src/openapi/errors/listintegrationobjectsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddIntegrationSnowObjectsClientError`](./src/openapi/errors/addintegrationsnowobjectsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetIntegrationObjectsClientError`](./src/openapi/errors/getintegrationobjectsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveIntegrationObjectsClientError`](./src/openapi/errors/removeintegrationobjectsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListIntegrationInventoryClientError`](./src/openapi/errors/listintegrationinventoryclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetIntegrationInventoryClientError`](./src/openapi/errors/getintegrationinventoryclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateIntegrationInventoryClientError`](./src/openapi/errors/updateintegrationinventoryclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListInvoiceLineItemsClientError`](./src/openapi/errors/listinvoicelineitemsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetInvoiceLineItemsClientError`](./src/openapi/errors/getinvoicelineitemsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListInvoicesClientError`](./src/openapi/errors/listinvoicesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetInvoicesClientError`](./src/openapi/errors/getinvoicesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateInvoicesClientError`](./src/openapi/errors/updateinvoicesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListJobExecutionsClientError`](./src/openapi/errors/listjobexecutionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetJobExecutionsClientError`](./src/openapi/errors/getjobexecutionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetJobExecutionEventsClientError`](./src/openapi/errors/getjobexecutioneventsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListJobsClientError`](./src/openapi/errors/listjobsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddJobsClientError`](./src/openapi/errors/addjobsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetJobsClientError`](./src/openapi/errors/getjobsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateJobsClientError`](./src/openapi/errors/updatejobsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveJobsClientError`](./src/openapi/errors/removejobsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteJobsClientError`](./src/openapi/errors/executejobsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddKeyPairsClientError`](./src/openapi/errors/addkeypairsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GenerateKeyPairsClientError`](./src/openapi/errors/generatekeypairsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetKeyPairsClientError`](./src/openapi/errors/getkeypairsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveKeyPairsClientError`](./src/openapi/errors/removekeypairsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListScriptsClientError`](./src/openapi/errors/listscriptsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddScriptClientError`](./src/openapi/errors/addscriptclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetScriptClientError`](./src/openapi/errors/getscriptclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateScriptClientError`](./src/openapi/errors/updatescriptclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteScriptClientError`](./src/openapi/errors/deletescriptclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListNodeTypesClientError`](./src/openapi/errors/listnodetypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddNodeTypeClientError`](./src/openapi/errors/addnodetypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNodeTypeClientError`](./src/openapi/errors/getnodetypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNodeTypeClientError`](./src/openapi/errors/updatenodetypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNodeTypeClientError`](./src/openapi/errors/deletenodetypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListFileTemplatesClientError`](./src/openapi/errors/listfiletemplatesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddFileTemplateClientError`](./src/openapi/errors/addfiletemplateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetFileTemplateClientError`](./src/openapi/errors/getfiletemplateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateFileTemplateClientError`](./src/openapi/errors/updatefiletemplateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteFileTemplateClientError`](./src/openapi/errors/deletefiletemplateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListInstanceTypesClientError`](./src/openapi/errors/listinstancetypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddInstanceTypeClientError`](./src/openapi/errors/addinstancetypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceTypeClientError`](./src/openapi/errors/getinstancetypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateInstanceTypeClientError`](./src/openapi/errors/updateinstancetypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteInstanceTypeClientError`](./src/openapi/errors/deleteinstancetypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListLayoutsForInstanceTypeClientError`](./src/openapi/errors/listlayoutsforinstancetypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddLayoutClientError`](./src/openapi/errors/addlayoutclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`SetInstanceTypeFeaturedClientError`](./src/openapi/errors/setinstancetypefeaturedclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateInstanceTypeLogoClientError`](./src/openapi/errors/updateinstancetypelogoclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListLayoutsClientError`](./src/openapi/errors/listlayoutsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetLayoutClientError`](./src/openapi/errors/getlayoutclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLayoutClientError`](./src/openapi/errors/updatelayoutclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteLayoutClientError`](./src/openapi/errors/deletelayoutclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLayoutPermissionsClientError`](./src/openapi/errors/updatelayoutpermissionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListOptionListsClientError`](./src/openapi/errors/listoptionlistsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddOptionListClientError`](./src/openapi/errors/addoptionlistclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetOptionListClientError`](./src/openapi/errors/getoptionlistclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateOptionListClientError`](./src/openapi/errors/updateoptionlistclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteOptionListClientError`](./src/openapi/errors/deleteoptionlistclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetOptionListItemsClientError`](./src/openapi/errors/getoptionlistitemsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListInputsClientError`](./src/openapi/errors/listinputsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddOptionTypeClientError`](./src/openapi/errors/addoptiontypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetInputClientError`](./src/openapi/errors/getinputclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateOptionTypeClientError`](./src/openapi/errors/updateoptiontypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteOptionTypeClientError`](./src/openapi/errors/deleteoptiontypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListOptionFormsClientError`](./src/openapi/errors/listoptionformsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddOptionFormClientError`](./src/openapi/errors/addoptionformclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetOptionFormClientError`](./src/openapi/errors/getoptionformclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateOptionFormClientError`](./src/openapi/errors/updateoptionformclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteOptionFormClientError`](./src/openapi/errors/deleteoptionformclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListSpecTemplatesClientError`](./src/openapi/errors/listspectemplatesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddSpecTemplateClientError`](./src/openapi/errors/addspectemplateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetSpecTemplateClientError`](./src/openapi/errors/getspectemplateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateSpecTemplateClientError`](./src/openapi/errors/updatespectemplateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteSpecTemplateClientError`](./src/openapi/errors/deletespectemplateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListSecurityPackageTypesClientError`](./src/openapi/errors/listsecuritypackagetypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetSecurityPackageTypeClientError`](./src/openapi/errors/getsecuritypackagetypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveSecurityScansClientError`](./src/openapi/errors/removesecurityscansclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListOsTypesClientError`](./src/openapi/errors/listostypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddOsTypesClientError`](./src/openapi/errors/addostypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetOsTypeClientError`](./src/openapi/errors/getostypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateOsTypeClientError`](./src/openapi/errors/updateostypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteOsTypeClientError`](./src/openapi/errors/deleteostypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetOsTypeImageClientError`](./src/openapi/errors/getostypeimageclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteOsTypeImageClientError`](./src/openapi/errors/deleteostypeimageclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddOsTypeImageClientError`](./src/openapi/errors/addostypeimageclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListVirtualImagesClientError`](./src/openapi/errors/listvirtualimagesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddVirtualImageClientError`](./src/openapi/errors/addvirtualimageclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetVirtualImageClientError`](./src/openapi/errors/getvirtualimageclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateVirtualImageClientError`](./src/openapi/errors/updatevirtualimageclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveVirtualImageClientError`](./src/openapi/errors/removevirtualimageclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ConvertImageClientError`](./src/openapi/errors/convertimageclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveVirtualImageFileClientError`](./src/openapi/errors/removevirtualimagefileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListVirtualImageLocationsClientError`](./src/openapi/errors/listvirtualimagelocationsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveVirtualImageLocationClientError`](./src/openapi/errors/removevirtualimagelocationclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddVirtualImageFileClientError`](./src/openapi/errors/addvirtualimagefileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DownloadVirtualImageClientError`](./src/openapi/errors/downloadvirtualimageclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetLicenseClientError`](./src/openapi/errors/getlicenseclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`InstallLicenseClientError`](./src/openapi/errors/installlicenseclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UninstallLicenseClientError`](./src/openapi/errors/uninstalllicenseclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`TestLicenseClientError`](./src/openapi/errors/testlicenseclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListLoadBalancerTypesClientError`](./src/openapi/errors/listloadbalancertypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetLoadBalancerTypeClientError`](./src/openapi/errors/getloadbalancertypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListLoadBalancersClientError`](./src/openapi/errors/listloadbalancersclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateLoadBalancerClientError`](./src/openapi/errors/createloadbalancerclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetLoadBalancerClientError`](./src/openapi/errors/getloadbalancerclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLoadBalancerClientError`](./src/openapi/errors/updateloadbalancerclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteLoadBalancerClientError`](./src/openapi/errors/deleteloadbalancerclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListLoadBalancerMonitorsClientError`](./src/openapi/errors/listloadbalancermonitorsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateLoadBalancerMonitorClientError`](./src/openapi/errors/createloadbalancermonitorclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetLoadBalancerMonitorClientError`](./src/openapi/errors/getloadbalancermonitorclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLoadBalancerMonitorClientError`](./src/openapi/errors/updateloadbalancermonitorclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteLoadBalancerMonitorClientError`](./src/openapi/errors/deleteloadbalancermonitorclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListLoadBalancerPoolsClientError`](./src/openapi/errors/listloadbalancerpoolsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateLoadBalancerPoolClientError`](./src/openapi/errors/createloadbalancerpoolclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetLoadBalancerPoolClientError`](./src/openapi/errors/getloadbalancerpoolclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLoadBalancerPoolClientError`](./src/openapi/errors/updateloadbalancerpoolclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteLoadBalancerPoolClientError`](./src/openapi/errors/deleteloadbalancerpoolclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListLoadBalancerProfilesClientError`](./src/openapi/errors/listloadbalancerprofilesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateLoadBalancerProfileClientError`](./src/openapi/errors/createloadbalancerprofileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetLoadBalancerProfileClientError`](./src/openapi/errors/getloadbalancerprofileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLoadBalancerProfileClientError`](./src/openapi/errors/updateloadbalancerprofileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteLoadBalancerProfileClientError`](./src/openapi/errors/deleteloadbalancerprofileclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RefreshLoadBalancerClientError`](./src/openapi/errors/refreshloadbalancerclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListLoadBalancerVirtualServersClientError`](./src/openapi/errors/listloadbalancervirtualserversclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateLoadBalancerVirtualServerClientError`](./src/openapi/errors/createloadbalancervirtualserverclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetLoadBalancerVirtualServerClientError`](./src/openapi/errors/getloadbalancervirtualserverclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLoadBalancerVirtualServerClientError`](./src/openapi/errors/updateloadbalancervirtualserverclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteLoadBalancerVirtualServerClientError`](./src/openapi/errors/deleteloadbalancervirtualserverclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListLoadBalancerPoolNodesClientError`](./src/openapi/errors/listloadbalancerpoolnodesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateLoadBalancerPoolNodeClientError`](./src/openapi/errors/createloadbalancerpoolnodeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetLoadBalancerPoolNodeClientError`](./src/openapi/errors/getloadbalancerpoolnodeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLoadBalancerPoolNodeClientError`](./src/openapi/errors/updateloadbalancerpoolnodeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteLoadBalancerPoolNodeClientError`](./src/openapi/errors/deleteloadbalancerpoolnodeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListLogSettingsClientError`](./src/openapi/errors/listlogsettingsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLogSettingsClientError`](./src/openapi/errors/updatelogsettingsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddLogSettingsSyslogRulesClientError`](./src/openapi/errors/addlogsettingssyslogrulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteLogSettingsSyslogRulesClientError`](./src/openapi/errors/deletelogsettingssyslogrulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLogSettingsIntegrationClientError`](./src/openapi/errors/updatelogsettingsintegrationclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteLogSettingsIntegrationClientError`](./src/openapi/errors/deletelogsettingsintegrationclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListLogsClientError`](./src/openapi/errors/listlogsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetMonitoringSettingsClientError`](./src/openapi/errors/getmonitoringsettingsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMonitoringSettingsClientError`](./src/openapi/errors/updatemonitoringsettingsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListMigrationsClientError`](./src/openapi/errors/listmigrationsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddMigrationClientError`](./src/openapi/errors/addmigrationclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetMigrationClientError`](./src/openapi/errors/getmigrationclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMigrationClientError`](./src/openapi/errors/updatemigrationclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteMigrationClientError`](./src/openapi/errors/deletemigrationclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RunMigrationClientError`](./src/openapi/errors/runmigrationclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListNetworkTypesClientError`](./src/openapi/errors/listnetworktypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkTypeClientError`](./src/openapi/errors/getnetworktypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListNetworksClientError`](./src/openapi/errors/listnetworksclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworksClientError`](./src/openapi/errors/createnetworksclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkClientError`](./src/openapi/errors/getnetworkclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkClientError`](./src/openapi/errors/updatenetworkclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkClientError`](./src/openapi/errors/deletenetworkclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetStaticRoutesClientError`](./src/openapi/errors/getstaticroutesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateStaticRouteClientError`](./src/openapi/errors/createstaticrouteclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetStaticRouteClientError`](./src/openapi/errors/getstaticrouteclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateStaticRouteClientError`](./src/openapi/errors/updatestaticrouteclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteStaticRouteClientError`](./src/openapi/errors/deletestaticrouteclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkSubnetsClientError`](./src/openapi/errors/getnetworksubnetsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkGroupsClientError`](./src/openapi/errors/getnetworkgroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkGroupClientError`](./src/openapi/errors/createnetworkgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkGroupClientError`](./src/openapi/errors/getnetworkgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkGroupClientError`](./src/openapi/errors/updatenetworkgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkGroupClientError`](./src/openapi/errors/deletenetworkgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListNetworkRouterTypesClientError`](./src/openapi/errors/listnetworkroutertypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRouterTypeClientError`](./src/openapi/errors/getnetworkroutertypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRoutersClientError`](./src/openapi/errors/getnetworkroutersclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkRouterClientError`](./src/openapi/errors/createnetworkrouterclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRouterClientError`](./src/openapi/errors/getnetworkrouterclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkRouterClientError`](./src/openapi/errors/updatenetworkrouterclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkRouterClientError`](./src/openapi/errors/deletenetworkrouterclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRoutersBgpNeighborsClientError`](./src/openapi/errors/getnetworkroutersbgpneighborsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkRouterBgpNeighborClientError`](./src/openapi/errors/createnetworkrouterbgpneighborclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRouterBgpNeighborClientError`](./src/openapi/errors/getnetworkrouterbgpneighborclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkRouterBgpNeighborClientError`](./src/openapi/errors/updatenetworkrouterbgpneighborclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkRouterBgpNeighborClientError`](./src/openapi/errors/deletenetworkrouterbgpneighborclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRoutersFirewallRulesClientError`](./src/openapi/errors/getnetworkroutersfirewallrulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkRouterFirewallRuleClientError`](./src/openapi/errors/createnetworkrouterfirewallruleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRouterFirewallRuleClientError`](./src/openapi/errors/getnetworkrouterfirewallruleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkRouterFirewallRuleClientError`](./src/openapi/errors/updatenetworkrouterfirewallruleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkRouterFirewallRuleClientError`](./src/openapi/errors/deletenetworkrouterfirewallruleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRouterFirewallRuleGroupsClientError`](./src/openapi/errors/getnetworkrouterfirewallrulegroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkRouterFirewallRuleGroupClientError`](./src/openapi/errors/createnetworkrouterfirewallrulegroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRouterFirewallRuleGroupClientError`](./src/openapi/errors/getnetworkrouterfirewallrulegroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkRouterFirewallRuleGroupClientError`](./src/openapi/errors/updatenetworkrouterfirewallrulegroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkRouterFirewallRuleGroupClientError`](./src/openapi/errors/deletenetworkrouterfirewallrulegroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRoutersNatsClientError`](./src/openapi/errors/getnetworkroutersnatsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkRouterNatClientError`](./src/openapi/errors/createnetworkrouternatclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRouterNatClientError`](./src/openapi/errors/getnetworkrouternatclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkRouterNatClientError`](./src/openapi/errors/updatenetworkrouternatclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkRouterNatClientError`](./src/openapi/errors/deletenetworkrouternatclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkRouterPermissionsClientError`](./src/openapi/errors/updatenetworkrouterpermissionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRoutersRoutesClientError`](./src/openapi/errors/getnetworkroutersroutesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkRouterRouteClientError`](./src/openapi/errors/createnetworkrouterrouteclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRouterRouteClientError`](./src/openapi/errors/getnetworkrouterrouteclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkRouterRouteClientError`](./src/openapi/errors/deletenetworkrouterrouteclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolsClientError`](./src/openapi/errors/getnetworkpoolsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkPoolClientError`](./src/openapi/errors/createnetworkpoolclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolClientError`](./src/openapi/errors/getnetworkpoolclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkPoolClientError`](./src/openapi/errors/updatenetworkpoolclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkPoolClientError`](./src/openapi/errors/deletenetworkpoolclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetAllNetworkFloatingIpsClientError`](./src/openapi/errors/getallnetworkfloatingipsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AllocateNetworkFloatingIPClientError`](./src/openapi/errors/allocatenetworkfloatingipclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkFloatingIPClientError`](./src/openapi/errors/getnetworkfloatingipclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ReleaseNetworkFloatingIPClientError`](./src/openapi/errors/releasenetworkfloatingipclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkDomainsClientError`](./src/openapi/errors/getnetworkdomainsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkDomainClientError`](./src/openapi/errors/createnetworkdomainclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkDomainClientError`](./src/openapi/errors/getnetworkdomainclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkDomainClientError`](./src/openapi/errors/updatenetworkdomainclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkDomainClientError`](./src/openapi/errors/deletenetworkdomainclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkProxiesClientError`](./src/openapi/errors/getnetworkproxiesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkProxyClientError`](./src/openapi/errors/createnetworkproxyclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkProxyClientError`](./src/openapi/errors/getnetworkproxyclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkProxyClientError`](./src/openapi/errors/updatenetworkproxyclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkProxyClientError`](./src/openapi/errors/deletenetworkproxyclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListNetworkServersClientError`](./src/openapi/errors/listnetworkserversclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkServerClientError`](./src/openapi/errors/createnetworkserverclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkServerClientError`](./src/openapi/errors/getnetworkserverclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkServerClientError`](./src/openapi/errors/updatenetworkserverclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkServerClientError`](./src/openapi/errors/deletenetworkserverclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RefreshNetworkServerClientError`](./src/openapi/errors/refreshnetworkserverclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkDhcpRelaysClientError`](./src/openapi/errors/getnetworkdhcprelaysclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkDhcpRelayClientError`](./src/openapi/errors/createnetworkdhcprelayclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkDhcpRelayClientError`](./src/openapi/errors/getnetworkdhcprelayclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkDhcpRelayClientError`](./src/openapi/errors/updatenetworkdhcprelayclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkDhcpRelayClientError`](./src/openapi/errors/deletenetworkdhcprelayclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkDhcpServersClientError`](./src/openapi/errors/getnetworkdhcpserversclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkDhcpServerClientError`](./src/openapi/errors/createnetworkdhcpserverclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkDhcpServerClientError`](./src/openapi/errors/getnetworkdhcpserverclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkDhcpServerClientError`](./src/openapi/errors/updatenetworkdhcpserverclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkDhcpServerClientError`](./src/openapi/errors/deletenetworkdhcpserverclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkEdgeClustersClientError`](./src/openapi/errors/getnetworkedgeclustersclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkEdgeClusterClientError`](./src/openapi/errors/getnetworkedgeclusterclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkEdgeClusterClientError`](./src/openapi/errors/updatenetworkedgeclusterclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkFirewallRulesClientError`](./src/openapi/errors/getnetworkfirewallrulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkFirewallRuleClientError`](./src/openapi/errors/createnetworkfirewallruleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkFirewallRuleClientError`](./src/openapi/errors/getnetworkfirewallruleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkFirewallRuleClientError`](./src/openapi/errors/updatenetworkfirewallruleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkFirewallRuleClientError`](./src/openapi/errors/deletenetworkfirewallruleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkFirewallRuleGroupsClientError`](./src/openapi/errors/getnetworkfirewallrulegroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkFirewallRuleGroupClientError`](./src/openapi/errors/createnetworkfirewallrulegroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkFirewallRuleGroupClientError`](./src/openapi/errors/getnetworkfirewallrulegroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkFirewallRuleGroupClientError`](./src/openapi/errors/updatenetworkfirewallrulegroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkFirewallRuleGroupClientError`](./src/openapi/errors/deletenetworkfirewallrulegroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListNetworkServerGroupsClientError`](./src/openapi/errors/listnetworkservergroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkServerGroupClientError`](./src/openapi/errors/createnetworkservergroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkServerGroupClientError`](./src/openapi/errors/getnetworkservergroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkServerGroupClientError`](./src/openapi/errors/updatenetworkservergroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkServerGroupClientError`](./src/openapi/errors/deletenetworkservergroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkTransportZonesClientError`](./src/openapi/errors/getnetworktransportzonesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkTransportZoneClientError`](./src/openapi/errors/createnetworktransportzoneclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkTransportZoneClientError`](./src/openapi/errors/getnetworktransportzoneclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkTransportZoneClientError`](./src/openapi/errors/updatenetworktransportzoneclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkTransportZoneClientError`](./src/openapi/errors/deletenetworktransportzoneclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListNetworkServicesClientError`](./src/openapi/errors/listnetworkservicesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListNetworkPoolServersClientError`](./src/openapi/errors/listnetworkpoolserversclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkPoolServerClientError`](./src/openapi/errors/createnetworkpoolserverclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolServerClientError`](./src/openapi/errors/getnetworkpoolserverclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkPoolServerClientError`](./src/openapi/errors/updatenetworkpoolserverclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkPoolServerClientError`](./src/openapi/errors/deletenetworkpoolserverclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListNetworkPoolServerTypesClientError`](./src/openapi/errors/listnetworkpoolservertypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolServerTypeClientError`](./src/openapi/errors/getnetworkpoolservertypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListSubnetTypesClientError`](./src/openapi/errors/listsubnettypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetSubnetTypeClientError`](./src/openapi/errors/getsubnettypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListSubnetsClientError`](./src/openapi/errors/listsubnetsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateSubnetClientError`](./src/openapi/errors/createsubnetclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetSubnetClientError`](./src/openapi/errors/getsubnetclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateSubnetClientError`](./src/openapi/errors/updatesubnetclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteSubnetClientError`](./src/openapi/errors/deletesubnetclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCodeRepositoriesClientError`](./src/openapi/errors/listcoderepositoriesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetOptionSourceDataClientError`](./src/openapi/errors/getoptionsourcedataclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListOptionValuesClientError`](./src/openapi/errors/listoptionvaluesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListOptionNetworkOptionsClientError`](./src/openapi/errors/listoptionnetworkoptionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListOptionZoneTypesOptionsClientError`](./src/openapi/errors/listoptionzonetypesoptionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListOptionAnsibleTowerInventoryOptionsClientError`](./src/openapi/errors/listoptionansibletowerinventoryoptionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListOptionAnsibleTowerJobTemplateOptionsClientError`](./src/openapi/errors/listoptionansibletowerjobtemplateoptionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListOptionChefServerOptionsClientError`](./src/openapi/errors/listoptionchefserveroptionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListOptionServiceNowWorkflowsOptionsClientError`](./src/openapi/errors/listoptionservicenowworkflowsoptionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`PingClientError`](./src/openapi/errors/pingclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListPluginsClientError`](./src/openapi/errors/listpluginsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`PluginCheckUpdatesClientError`](./src/openapi/errors/plugincheckupdatesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UploadPluginClientError`](./src/openapi/errors/uploadpluginclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetPluginClientError`](./src/openapi/errors/getpluginclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdatePluginClientError`](./src/openapi/errors/updatepluginclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemovePluginClientError`](./src/openapi/errors/removepluginclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RevertPluginClientError`](./src/openapi/errors/revertpluginclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpgradePluginClientError`](./src/openapi/errors/upgradepluginclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListPoliciesClientError`](./src/openapi/errors/listpoliciesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddPoliciesClientError`](./src/openapi/errors/addpoliciesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetPoliciesClientError`](./src/openapi/errors/getpoliciesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdatePoliciesClientError`](./src/openapi/errors/updatepoliciesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemovePoliciesClientError`](./src/openapi/errors/removepoliciesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListPoliciesGroupClientError`](./src/openapi/errors/listpoliciesgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddPoliciesGroupClientError`](./src/openapi/errors/addpoliciesgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetPoliciesGroupClientError`](./src/openapi/errors/getpoliciesgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdatePoliciesGroupClientError`](./src/openapi/errors/updatepoliciesgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemovePoliciesGroupClientError`](./src/openapi/errors/removepoliciesgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListPoliciesCloudClientError`](./src/openapi/errors/listpoliciescloudclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddPoliciesCloudClientError`](./src/openapi/errors/addpoliciescloudclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetPoliciesCloudClientError`](./src/openapi/errors/getpoliciescloudclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdatePoliciesCloudClientError`](./src/openapi/errors/updatepoliciescloudclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemovePoliciesCloudClientError`](./src/openapi/errors/removepoliciescloudclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListPolicyTypesClientError`](./src/openapi/errors/listpolicytypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetPolicyTypeClientError`](./src/openapi/errors/getpolicytypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListPriceSetsClientError`](./src/openapi/errors/listpricesetsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddPriceSetsClientError`](./src/openapi/errors/addpricesetsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetPriceSetsClientError`](./src/openapi/errors/getpricesetsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdatePriceSetsClientError`](./src/openapi/errors/updatepricesetsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeactivatePriceSetsClientError`](./src/openapi/errors/deactivatepricesetsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListPricesClientError`](./src/openapi/errors/listpricesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddPricesClientError`](./src/openapi/errors/addpricesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListPriceCurrenciesClientError`](./src/openapi/errors/listpricecurrenciesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetPricesClientError`](./src/openapi/errors/getpricesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdatePricesClientError`](./src/openapi/errors/updatepricesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeactivatePricesClientError`](./src/openapi/errors/deactivatepricesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListProvisionTypesClientError`](./src/openapi/errors/listprovisiontypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetProvisionTypesClientError`](./src/openapi/errors/getprovisiontypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListProvisioningLicenseTypesClientError`](./src/openapi/errors/listprovisioninglicensetypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListProvisioningLicensesClientError`](./src/openapi/errors/listprovisioninglicensesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddProvisioningLicenseClientError`](./src/openapi/errors/addprovisioninglicenseclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetProvisioningLicenseClientError`](./src/openapi/errors/getprovisioninglicenseclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateProvisioningLicenseClientError`](./src/openapi/errors/updateprovisioninglicenseclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveProvisioningLicenseClientError`](./src/openapi/errors/removeprovisioninglicenseclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetProvisioningLicenseReservationsClientError`](./src/openapi/errors/getprovisioninglicensereservationsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListProvisioningSettingsClientError`](./src/openapi/errors/listprovisioningsettingsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateProvisioningSettingsClientError`](./src/openapi/errors/updateprovisioningsettingsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListProvisioningSettingsTemplateTypesClientError`](./src/openapi/errors/listprovisioningsettingstemplatetypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetReportTypesClientError`](./src/openapi/errors/getreporttypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListReportsClientError`](./src/openapi/errors/listreportsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RunReportsClientError`](./src/openapi/errors/runreportsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetReportsClientError`](./src/openapi/errors/getreportsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveReportsClientError`](./src/openapi/errors/removereportsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DownloadReportsClientError`](./src/openapi/errors/downloadreportsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetResourcePoolGroupsClientError`](./src/openapi/errors/getresourcepoolgroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateResourcePoolGroupClientError`](./src/openapi/errors/createresourcepoolgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetresourcePoolGroupClientError`](./src/openapi/errors/getresourcepoolgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateResourcePoolGroupClientError`](./src/openapi/errors/updateresourcepoolgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteResourcePoolGroupClientError`](./src/openapi/errors/deleteresourcepoolgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListRolesClientError`](./src/openapi/errors/listrolesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddRolesClientError`](./src/openapi/errors/addrolesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListRolePersonasClientError`](./src/openapi/errors/listrolepersonasclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ValidateRoleClientError`](./src/openapi/errors/validateroleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetRoleClientError`](./src/openapi/errors/getroleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleClientError`](./src/openapi/errors/updateroleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteRoleClientError`](./src/openapi/errors/deleteroleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleBlueprintAccessClientError`](./src/openapi/errors/updateroleblueprintaccessclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleAppTemplateAccessClientError`](./src/openapi/errors/updateroleapptemplateaccessclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleCatalogItemTypeAccessClientError`](./src/openapi/errors/updaterolecatalogitemtypeaccessclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleCloudAccessClientError`](./src/openapi/errors/updaterolecloudaccessclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleGroupAccessClientError`](./src/openapi/errors/updaterolegroupaccessclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleInstanceTypeAccessClientError`](./src/openapi/errors/updateroleinstancetypeaccessclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleClusterTypeAccessClientError`](./src/openapi/errors/updateroleclustertypeaccessclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRolePermissionClientError`](./src/openapi/errors/updaterolepermissionclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRolePersonaAccessClientError`](./src/openapi/errors/updaterolepersonaaccessclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleReportTypeAccessClientError`](./src/openapi/errors/updaterolereporttypeaccessclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleTaskAccessClientError`](./src/openapi/errors/updateroletaskaccessclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleWorkflowAccessClientError`](./src/openapi/errors/updateroleworkflowaccessclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleVDIPoolAccessClientError`](./src/openapi/errors/updaterolevdipoolaccessclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`SearchClientError`](./src/openapi/errors/searchclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListSecurityGroupsClientError`](./src/openapi/errors/listsecuritygroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddSecurityGroupsClientError`](./src/openapi/errors/addsecuritygroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetSecurityGroupsClientError`](./src/openapi/errors/getsecuritygroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateSecurityGroupsClientError`](./src/openapi/errors/updatesecuritygroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveSecurityGroupsClientError`](./src/openapi/errors/removesecuritygroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddSecurityGroupLocationsClientError`](./src/openapi/errors/addsecuritygrouplocationsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveSecurityGroupLocationsClientError`](./src/openapi/errors/removesecuritygrouplocationsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListSecurityGroupRulesClientError`](./src/openapi/errors/listsecuritygrouprulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddSecurityGroupRulesClientError`](./src/openapi/errors/addsecuritygrouprulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetSecurityGroupRulesClientError`](./src/openapi/errors/getsecuritygrouprulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateSecurityGroupRulesClientError`](./src/openapi/errors/updatesecuritygrouprulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveSecurityGroupRulesClientError`](./src/openapi/errors/removesecuritygrouprulesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListSecurityPackagesClientError`](./src/openapi/errors/listsecuritypackagesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddSecurityPackagesClientError`](./src/openapi/errors/addsecuritypackagesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetSecurityPackagesClientError`](./src/openapi/errors/getsecuritypackagesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateSecurityPackagesClientError`](./src/openapi/errors/updatesecuritypackagesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveSecurityPackagesClientError`](./src/openapi/errors/removesecuritypackagesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListSecurityScansClientError`](./src/openapi/errors/listsecurityscansclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetSecurityScansClientError`](./src/openapi/errors/getsecurityscansclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCatalogCartClientError`](./src/openapi/errors/listcatalogcartclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteCatalogCartClientError`](./src/openapi/errors/deletecatalogcartclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddCatalogCartItemClientError`](./src/openapi/errors/addcatalogcartitemclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteCatalogCartItemClientError`](./src/openapi/errors/deletecatalogcartitemclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddCatalogCartClientError`](./src/openapi/errors/addcatalogcartclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCatalogItemsClientError`](./src/openapi/errors/listcatalogitemsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCatalogItemClientError`](./src/openapi/errors/getcatalogitemclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteCatalogItemClientError`](./src/openapi/errors/deletecatalogitemclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddCatalogOrderClientError`](./src/openapi/errors/addcatalogorderclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCatalogTypesClientError`](./src/openapi/errors/listcatalogtypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCatalogTypeClientError`](./src/openapi/errors/getcatalogtypeclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListServicePlansClientError`](./src/openapi/errors/listserviceplansclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddServicePlansClientError`](./src/openapi/errors/addserviceplansclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetServicePlansClientError`](./src/openapi/errors/getserviceplansclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateServicePlansClientError`](./src/openapi/errors/updateserviceplansclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveServicePlansClientError`](./src/openapi/errors/removeserviceplansclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ActivateServicePlansClientError`](./src/openapi/errors/activateserviceplansclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeactivateServicePlansClientError`](./src/openapi/errors/deactivateserviceplansclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`SetupClientError`](./src/openapi/errors/setupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListCertificatesClientError`](./src/openapi/errors/listcertificatesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddCertificateClientError`](./src/openapi/errors/addcertificateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetCertificateClientError`](./src/openapi/errors/getcertificateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCertificateClientError`](./src/openapi/errors/updatecertificateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteCertificateClientError`](./src/openapi/errors/deletecertificateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListStorageBucketsClientError`](./src/openapi/errors/liststoragebucketsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddStorageBucketsClientError`](./src/openapi/errors/addstoragebucketsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetStorageBucketsClientError`](./src/openapi/errors/getstoragebucketsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateStorageBucketsClientError`](./src/openapi/errors/updatestoragebucketsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveStorageBucketsClientError`](./src/openapi/errors/removestoragebucketsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListStorageServerTypesClientError`](./src/openapi/errors/liststorageservertypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetStorageServerTypesClientError`](./src/openapi/errors/getstorageservertypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListStorageServersClientError`](./src/openapi/errors/liststorageserversclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddStorageServersClientError`](./src/openapi/errors/addstorageserversclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetStorageServersClientError`](./src/openapi/errors/getstorageserversclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateStorageServersClientError`](./src/openapi/errors/updatestorageserversclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveStorageServersClientError`](./src/openapi/errors/removestorageserversclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListStorageVolumeTypesClientError`](./src/openapi/errors/liststoragevolumetypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetStorageVolumeTypesClientError`](./src/openapi/errors/getstoragevolumetypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListStorageVolumesClientError`](./src/openapi/errors/liststoragevolumesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddStorageVolumesClientError`](./src/openapi/errors/addstoragevolumesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListTenantsClientError`](./src/openapi/errors/listtenantsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddTenantClientError`](./src/openapi/errors/addtenantclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListTenantsAvailableRolesClientError`](./src/openapi/errors/listtenantsavailablerolesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListTenantAvailableRolesClientError`](./src/openapi/errors/listtenantavailablerolesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetTenantClientError`](./src/openapi/errors/gettenantclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateTenantClientError`](./src/openapi/errors/updatetenantclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveTenantClientError`](./src/openapi/errors/removetenantclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListTenantSubtenantGroupsClientError`](./src/openapi/errors/listtenantsubtenantgroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CreateTenantSubtenantGroupClientError`](./src/openapi/errors/createtenantsubtenantgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetTenantSubtenantGroupClientError`](./src/openapi/errors/gettenantsubtenantgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateTenantSubtenantGroupClientError`](./src/openapi/errors/updatetenantsubtenantgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveTenantSubtenantGroupClientError`](./src/openapi/errors/removetenantsubtenantgroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateTenantSubtenantGroupZonesClientError`](./src/openapi/errors/updatetenantsubtenantgroupzonesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListUsersTenantClientError`](./src/openapi/errors/listuserstenantclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddUserTenantClientError`](./src/openapi/errors/addusertenantclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetUserTenantClientError`](./src/openapi/errors/getusertenantclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateUserTenantClientError`](./src/openapi/errors/updateusertenantclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteUserTenantClientError`](./src/openapi/errors/deleteusertenantclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListTenantUsersAvailableRolesClientError`](./src/openapi/errors/listtenantusersavailablerolesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListTenantUserAvailableRolesClientError`](./src/openapi/errors/listtenantuseravailablerolesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetTenantUserPermissionsClientError`](./src/openapi/errors/gettenantuserpermissionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetTenantUserFeaturePermissionsClientError`](./src/openapi/errors/gettenantuserfeaturepermissionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListTenantSubtenantIdentitySourcesClientError`](./src/openapi/errors/listtenantsubtenantidentitysourcesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddSubtenantIdentitySourcesClientError`](./src/openapi/errors/addsubtenantidentitysourcesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListSupportBundlesClientError`](./src/openapi/errors/listsupportbundlesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GenerateSupportBundleClientError`](./src/openapi/errors/generatesupportbundleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetSupportBundleClientError`](./src/openapi/errors/getsupportbundleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveSupportBundleClientError`](./src/openapi/errors/removesupportbundleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DownloadSupportBundleClientError`](./src/openapi/errors/downloadsupportbundleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`CancelSupportBundleClientError`](./src/openapi/errors/cancelsupportbundleclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListSystemsClientError`](./src/openapi/errors/listsystemsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddSystemClientError`](./src/openapi/errors/addsystemclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddUninitializedSystemClientError`](./src/openapi/errors/adduninitializedsystemclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetSystemClientError`](./src/openapi/errors/getsystemclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateSystemClientError`](./src/openapi/errors/updatesystemclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveSystemClientError`](./src/openapi/errors/removesystemclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ValidateSystemClientError`](./src/openapi/errors/validatesystemclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`InitializeSystemClientError`](./src/openapi/errors/initializesystemclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListSystemComputeServerUpdatesClientError`](./src/openapi/errors/listsystemcomputeserverupdatesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteSystemComputeServerUpdateClientError`](./src/openapi/errors/executesystemcomputeserverupdateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListSystemStorageServerUpdatesClientError`](./src/openapi/errors/listsystemstorageserverupdatesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteSystemStorageServerUpdateClientError`](./src/openapi/errors/executesystemstorageserverupdateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListSystemNetworkServerUpdatesClientError`](./src/openapi/errors/listsystemnetworkserverupdatesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteSystemNetworkServerUpdateClientError`](./src/openapi/errors/executesystemnetworkserverupdateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListSystemClusterUpdatesClientError`](./src/openapi/errors/listsystemclusterupdatesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteSystemClusterUpdateClientError`](./src/openapi/errors/executesystemclusterupdateclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListSystemTypesClientError`](./src/openapi/errors/listsystemtypesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListSystemTypeLayoutsClientError`](./src/openapi/errors/listsystemtypelayoutsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListTokensClientError`](./src/openapi/errors/listtokensclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddTokenClientError`](./src/openapi/errors/addtokenclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`BulkDeleteTokensClientError`](./src/openapi/errors/bulkdeletetokensclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetTokenClientError`](./src/openapi/errors/gettokenclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteTokenClientError`](./src/openapi/errors/deletetokenclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListUsagesClientError`](./src/openapi/errors/listusagesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListUserGroupsClientError`](./src/openapi/errors/listusergroupsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddUserGroupClientError`](./src/openapi/errors/addusergroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetUserGroupClientError`](./src/openapi/errors/getusergroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateUserGroupClientError`](./src/openapi/errors/updateusergroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteUserGroupClientError`](./src/openapi/errors/deleteusergroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListUserSettingsClientError`](./src/openapi/errors/listusersettingsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateUserSettingsClientError`](./src/openapi/errors/updateusersettingsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateUserSettingsMultipartClientError`](./src/openapi/errors/updateusersettingsmultipartclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetUserSettingsAPIClientsClientError`](./src/openapi/errors/getusersettingsapiclientsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateUserSettingsAvatarClientError`](./src/openapi/errors/updateusersettingsavatarclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteUserSettingsAvatarClientError`](./src/openapi/errors/deleteusersettingsavatarclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteUserSettingsAccessTokenClientError`](./src/openapi/errors/deleteusersettingsaccesstokenclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateUserSettingsDesktopBackgroundClientError`](./src/openapi/errors/updateusersettingsdesktopbackgroundclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteUserSettingsDesktopBackgroundClientError`](./src/openapi/errors/deleteusersettingsdesktopbackgroundclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateUserSettingsAccessTokenClientError`](./src/openapi/errors/updateusersettingsaccesstokenclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListUsersClientError`](./src/openapi/errors/listusersclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddUserClientError`](./src/openapi/errors/adduserclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetUserClientError`](./src/openapi/errors/getuserclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateUserClientError`](./src/openapi/errors/updateuserclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`DeleteUserClientError`](./src/openapi/errors/deleteuserclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetUserPermissionsClientError`](./src/openapi/errors/getuserpermissionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetUserFeaturePermissionsClientError`](./src/openapi/errors/getuserfeaturepermissionsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListUserAvailableRolesClientError`](./src/openapi/errors/listuseravailablerolesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListUsersAvailableRolesClientError`](./src/openapi/errors/listusersavailablerolesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListVDIAppsClientError`](./src/openapi/errors/listvdiappsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddVDIAppsClientError`](./src/openapi/errors/addvdiappsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddVDIAppsMultipartClientError`](./src/openapi/errors/addvdiappsmultipartclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetVDIAppsClientError`](./src/openapi/errors/getvdiappsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateVDIAppsClientError`](./src/openapi/errors/updatevdiappsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateVDIAppsMultipartClientError`](./src/openapi/errors/updatevdiappsmultipartclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveVDIAppsClientError`](./src/openapi/errors/removevdiappsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListVDIGatewaysClientError`](./src/openapi/errors/listvdigatewaysclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddVDIGatewaysClientError`](./src/openapi/errors/addvdigatewaysclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetVDIGatewaysClientError`](./src/openapi/errors/getvdigatewaysclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateVDIGatewaysClientError`](./src/openapi/errors/updatevdigatewaysclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveVDIGatewaysClientError`](./src/openapi/errors/removevdigatewaysclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListVDIPoolsClientError`](./src/openapi/errors/listvdipoolsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddVDIPoolsClientError`](./src/openapi/errors/addvdipoolsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddVDIPoolsMultipartClientError`](./src/openapi/errors/addvdipoolsmultipartclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetVDIPoolsClientError`](./src/openapi/errors/getvdipoolsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateVDIPoolsClientError`](./src/openapi/errors/updatevdipoolsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateVDIPoolsMultipartClientError`](./src/openapi/errors/updatevdipoolsmultipartclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveVDIPoolsClientError`](./src/openapi/errors/removevdipoolsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListVDIAllocationsClientError`](./src/openapi/errors/listvdiallocationsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetVDIAllocationsClientError`](./src/openapi/errors/getvdiallocationsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListVdiClientError`](./src/openapi/errors/listvdiclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetVdiClientError`](./src/openapi/errors/getvdiclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddVdiAllocationClientError`](./src/openapi/errors/addvdiallocationclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListWhitelabelSettingsClientError`](./src/openapi/errors/listwhitelabelsettingsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateWhitelabelSettingsClientError`](./src/openapi/errors/updatewhitelabelsettingsclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateWhitelabelImagesClientError`](./src/openapi/errors/updatewhitelabelimagesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetWhitelabelImageClientError`](./src/openapi/errors/getwhitelabelimageclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveWhitelabelImageClientError`](./src/openapi/errors/removewhitelabelimageclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetWikiAppClientError`](./src/openapi/errors/getwikiappclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateWikiAppClientError`](./src/openapi/errors/updatewikiappclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetWikiClusterClientError`](./src/openapi/errors/getwikiclusterclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateWikiClusterClientError`](./src/openapi/errors/updatewikiclusterclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetWikiGroupClientError`](./src/openapi/errors/getwikigroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateWikiGroupClientError`](./src/openapi/errors/updatewikigroupclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetWikiInstanceClientError`](./src/openapi/errors/getwikiinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateWikiInstanceClientError`](./src/openapi/errors/updatewikiinstanceclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetWikiCloudClientError`](./src/openapi/errors/getwikicloudclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateWikiCloudClientError`](./src/openapi/errors/updatewikicloudclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetWikiCategoriesClientError`](./src/openapi/errors/getwikicategoriesclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`ListWikiClientError`](./src/openapi/errors/listwikiclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`AddWikiClientError`](./src/openapi/errors/addwikiclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetWikiClientError`](./src/openapi/errors/getwikiclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`UpdateWikiClientError`](./src/openapi/errors/updatewikiclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`RemoveWikiClientError`](./src/openapi/errors/removewikiclienterror.py): The standard response object that is returned when a request fails to complete successfully. Status code `4XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIpsInternalServerError`](./src/openapi/errors/getnetworkpoolipsinternalservererror.py): Internal Server Error. Status code `500`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkPoolIPInternalServerError`](./src/openapi/errors/createnetworkpoolipinternalservererror.py): Internal Server Error. Status code `500`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIPInternalServerError`](./src/openapi/errors/getnetworkpoolipinternalservererror.py): Internal Server Error. Status code `500`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkPoolIPInternalServerError`](./src/openapi/errors/updatenetworkpoolipinternalservererror.py): Internal Server Error. Status code `500`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkPoolIPInternalServerError`](./src/openapi/errors/deletenetworkpoolipinternalservererror.py): Internal Server Error. Status code `500`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIpsServiceUnavailableError`](./src/openapi/errors/getnetworkpoolipsserviceunavailableerror.py): Service Unavailable. Status code `503`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkPoolIPServiceUnavailableError`](./src/openapi/errors/createnetworkpoolipserviceunavailableerror.py): Service Unavailable. Status code `503`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolIPServiceUnavailableError`](./src/openapi/errors/getnetworkpoolipserviceunavailableerror.py): Service Unavailable. Status code `503`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkPoolIPServiceUnavailableError`](./src/openapi/errors/updatenetworkpoolipserviceunavailableerror.py): Service Unavailable. Status code `503`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkPoolIPServiceUnavailableError`](./src/openapi/errors/deletenetworkpoolipserviceunavailableerror.py): Service Unavailable. Status code `503`. Applicable to 1 of 1080 methods.*
* [`ListActivityServerError`](./src/openapi/errors/listactivityservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetAffinityGroupServerError`](./src/openapi/errors/getaffinitygroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateAffinityGroupServerError`](./src/openapi/errors/updateaffinitygroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteAffinityGroupServerError`](./src/openapi/errors/deleteaffinitygroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListAffinityGroupViolationsServerError`](./src/openapi/errors/listaffinitygroupviolationsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetHostVMGroupServerError`](./src/openapi/errors/gethostvmgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateHostVMGroupServerError`](./src/openapi/errors/updatehostvmgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteHostVMGroupServerError`](./src/openapi/errors/deletehostvmgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListApplianceSettingsServerError`](./src/openapi/errors/listappliancesettingsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateApplianceSettingsServerError`](./src/openapi/errors/updateappliancesettingsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`SetApplianceSettingsMaintenanceModeServerError`](./src/openapi/errors/setappliancesettingsmaintenancemodeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ReindexServerError`](./src/openapi/errors/reindexservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListApplianceSettingsZoneTypesServerError`](./src/openapi/errors/listappliancesettingszonetypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetApprovalsItemServerError`](./src/openapi/errors/getapprovalsitemservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateApprovalsItemServerError`](./src/openapi/errors/updateapprovalsitemservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListApprovalsServerError`](./src/openapi/errors/listapprovalsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetApprovalsServerError`](./src/openapi/errors/getapprovalsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListAppsServerError`](./src/openapi/errors/listappsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddAppsServerError`](./src/openapi/errors/addappsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetAppServerError`](./src/openapi/errors/getappservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateAppServerError`](./src/openapi/errors/updateappservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteAppServerError`](./src/openapi/errors/deleteappservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddAppInstanceServerError`](./src/openapi/errors/addappinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ApplyAppStateServerError`](./src/openapi/errors/applyappstateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddAppUndoDeleteServerError`](./src/openapi/errors/addappundodeleteservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`PrepareAppApplyServerError`](./src/openapi/errors/prepareappapplyservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RefreshAppStateServerError`](./src/openapi/errors/refreshappstateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveAppInstanceServerError`](./src/openapi/errors/removeappinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetAppSecurityGroupsServerError`](./src/openapi/errors/getappsecuritygroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`SetAppSecurityGroupsServerError`](./src/openapi/errors/setappsecuritygroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetAppStateServerError`](./src/openapi/errors/getappstateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ValidateAppStateServerError`](./src/openapi/errors/validateappstateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListArchiveBucketsServerError`](./src/openapi/errors/listarchivebucketsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddArchiveBucketServerError`](./src/openapi/errors/addarchivebucketservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetArchiveBucketServerError`](./src/openapi/errors/getarchivebucketservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateArchiveBucketServerError`](./src/openapi/errors/updatearchivebucketservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteArchiveBucketServerError`](./src/openapi/errors/deletearchivebucketservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListArchiveFilesServerError`](./src/openapi/errors/listarchivefilesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddArchiveFileServerError`](./src/openapi/errors/addarchivefileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetArchiveFileServerError`](./src/openapi/errors/getarchivefileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetArchiveFileDetailServerError`](./src/openapi/errors/getarchivefiledetailservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteArchiveFileServerError`](./src/openapi/errors/deletearchivefileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetArchiveFileLinksServerError`](./src/openapi/errors/getarchivefilelinksservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddArchiveFileLinkServerError`](./src/openapi/errors/addarchivefilelinkservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteArchiveFileLinkServerError`](./src/openapi/errors/deletearchivefilelinkservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetArchivePublicFileServerError`](./src/openapi/errors/getarchivepublicfileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetArchivePublicFileLinkServerError`](./src/openapi/errors/getarchivepublicfilelinkservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ResetPasswordServerError`](./src/openapi/errors/resetpasswordservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ForgotPasswordServerError`](./src/openapi/errors/forgotpasswordservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`WhoamiServerError`](./src/openapi/errors/whoamiservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetAccessTokenServerError`](./src/openapi/errors/getaccesstokenservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListExecuteSchedulesServerError`](./src/openapi/errors/listexecuteschedulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddExecuteSchedulesServerError`](./src/openapi/errors/addexecuteschedulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetExecuteSchedulesServerError`](./src/openapi/errors/getexecuteschedulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateExecuteSchedulesServerError`](./src/openapi/errors/updateexecuteschedulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveExecuteSchedulesServerError`](./src/openapi/errors/removeexecuteschedulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteExecutionRequestServerError`](./src/openapi/errors/executeexecutionrequestservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetExecutionRequestServerError`](./src/openapi/errors/getexecutionrequestservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListPowerSchedulesServerError`](./src/openapi/errors/listpowerschedulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddPowerSchedulesServerError`](./src/openapi/errors/addpowerschedulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetPowerSchedulesServerError`](./src/openapi/errors/getpowerschedulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdatePowerSchedulesServerError`](./src/openapi/errors/updatepowerschedulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemovePowerSchedulesServerError`](./src/openapi/errors/removepowerschedulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddPowerScheduleInstancesServerError`](./src/openapi/errors/addpowerscheduleinstancesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddPowerScheduleServersServerError`](./src/openapi/errors/addpowerscheduleserversservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeletePowerScheduleInstancesServerError`](./src/openapi/errors/deletepowerscheduleinstancesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeletePowerScheduleServersServerError`](./src/openapi/errors/deletepowerscheduleserversservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListScaleThresholdsServerError`](./src/openapi/errors/listscalethresholdsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddScaleThresholdsServerError`](./src/openapi/errors/addscalethresholdsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetScaleThresholdsServerError`](./src/openapi/errors/getscalethresholdsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateScaleThresholdsServerError`](./src/openapi/errors/updatescalethresholdsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveScaleThresholdsServerError`](./src/openapi/errors/removescalethresholdsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListTasksServerError`](./src/openapi/errors/listtasksservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddTasksServerError`](./src/openapi/errors/addtasksservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetTasksServerError`](./src/openapi/errors/gettasksservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateTasksServerError`](./src/openapi/errors/updatetasksservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveTasksServerError`](./src/openapi/errors/removetasksservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteTasksServerError`](./src/openapi/errors/executetasksservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListWorkflowsServerError`](./src/openapi/errors/listworkflowsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddWorkflowsServerError`](./src/openapi/errors/addworkflowsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetWorkflowsServerError`](./src/openapi/errors/getworkflowsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateWorkflowsServerError`](./src/openapi/errors/updateworkflowsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveWorkflowsServerError`](./src/openapi/errors/removeworkflowsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteWorkflowsServerError`](./src/openapi/errors/executeworkflowsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListTaskTypesServerError`](./src/openapi/errors/listtasktypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetTaskTypesServerError`](./src/openapi/errors/gettasktypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListBackupSettingsServerError`](./src/openapi/errors/listbackupsettingsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateBackupSettingsServerError`](./src/openapi/errors/updatebackupsettingsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListBackupsServerError`](./src/openapi/errors/listbackupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddBackupsServerError`](./src/openapi/errors/addbackupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ValidateBackupCreateServerError`](./src/openapi/errors/validatebackupcreateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetBackupsServerError`](./src/openapi/errors/getbackupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateBackupsServerError`](./src/openapi/errors/updatebackupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveBackupsServerError`](./src/openapi/errors/removebackupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteBackupsServerError`](./src/openapi/errors/executebackupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListBackupJobsServerError`](./src/openapi/errors/listbackupjobsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddBackupJobsServerError`](./src/openapi/errors/addbackupjobsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetBackupJobsServerError`](./src/openapi/errors/getbackupjobsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateBackupJobsServerError`](./src/openapi/errors/updatebackupjobsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveBackupJobsServerError`](./src/openapi/errors/removebackupjobsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteBackupJobsServerError`](./src/openapi/errors/executebackupjobsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListBackupResultsServerError`](./src/openapi/errors/listbackupresultsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetBackupResultsServerError`](./src/openapi/errors/getbackupresultsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveBackupResultsServerError`](./src/openapi/errors/removebackupresultsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListBackupRestoresServerError`](./src/openapi/errors/listbackuprestoresservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteBackupRestoreServerError`](./src/openapi/errors/executebackuprestoreservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetBackupRestoresServerError`](./src/openapi/errors/getbackuprestoresservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveBackupRestoresServerError`](./src/openapi/errors/removebackuprestoresservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListBackupTypesServerError`](./src/openapi/errors/listbackuptypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetBackupTypeServerError`](./src/openapi/errors/getbackuptypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListBillingAccountServerError`](./src/openapi/errors/listbillingaccountservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetBillingAccountServerError`](./src/openapi/errors/getbillingaccountservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListBillingInstancesServerError`](./src/openapi/errors/listbillinginstancesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetBillingInstancesIdentifierServerError`](./src/openapi/errors/getbillinginstancesidentifierservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListBillingServersServerError`](./src/openapi/errors/listbillingserversservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetBillingServersIdentifierServerError`](./src/openapi/errors/getbillingserversidentifierservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListBillingZoneServerError`](./src/openapi/errors/listbillingzoneservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetBillingZoneIdentifierServerError`](./src/openapi/errors/getbillingzoneidentifierservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListBlueprintsServerError`](./src/openapi/errors/listblueprintsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddBlueprintServerError`](./src/openapi/errors/addblueprintservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetBlueprintServerError`](./src/openapi/errors/getblueprintservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateBlueprintServerError`](./src/openapi/errors/updateblueprintservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteBlueprintServerError`](./src/openapi/errors/deleteblueprintservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateBlueprintImageServerError`](./src/openapi/errors/updateblueprintimageservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateBlueprintPermissionsServerError`](./src/openapi/errors/updateblueprintpermissionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListBudgetsServerError`](./src/openapi/errors/listbudgetsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddBudgetsServerError`](./src/openapi/errors/addbudgetsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetBudgetsServerError`](./src/openapi/errors/getbudgetsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateBudgetsServerError`](./src/openapi/errors/updatebudgetsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveBudgetsServerError`](./src/openapi/errors/removebudgetsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCatalogItemTypesServerError`](./src/openapi/errors/listcatalogitemtypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddCatalogItemTypeServerError`](./src/openapi/errors/addcatalogitemtypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddCatalogItemTypeMultipartServerError`](./src/openapi/errors/addcatalogitemtypemultipartservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCatalogItemTypeServerError`](./src/openapi/errors/getcatalogitemtypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCatalogItemTypeServerError`](./src/openapi/errors/updatecatalogitemtypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCatalogItemTypeMultipartServerError`](./src/openapi/errors/updatecatalogitemtypemultipartservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveCatalogItemTypeServerError`](./src/openapi/errors/removecatalogitemtypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCatalogItemTypeLogoServerError`](./src/openapi/errors/updatecatalogitemtypelogoservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClientsServerError`](./src/openapi/errors/listclientsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddClientServerError`](./src/openapi/errors/addclientservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClientsServerError`](./src/openapi/errors/getclientsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClientsServerError`](./src/openapi/errors/updateclientsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveClientsServerError`](./src/openapi/errors/removeclientsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListEmailTemplatesServerError`](./src/openapi/errors/listemailtemplatesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddEmailTemplateServerError`](./src/openapi/errors/addemailtemplateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetEmailTemplateServerError`](./src/openapi/errors/getemailtemplateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateEmailTemplateServerError`](./src/openapi/errors/updateemailtemplateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteEmailTemplateServerError`](./src/openapi/errors/deleteemailtemplateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListEmailTemplateTypesServerError`](./src/openapi/errors/listemailtemplatetypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListAlertsServerError`](./src/openapi/errors/listalertsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddAlertsServerError`](./src/openapi/errors/addalertsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetAlertsServerError`](./src/openapi/errors/getalertsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateAlertsServerError`](./src/openapi/errors/updatealertsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteAlertsServerError`](./src/openapi/errors/deletealertsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCheckAppsServerError`](./src/openapi/errors/listcheckappsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddCheckAppsServerError`](./src/openapi/errors/addcheckappsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMuteAllCheckAppsServerError`](./src/openapi/errors/updatemuteallcheckappsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCheckAppsServerError`](./src/openapi/errors/getcheckappsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCheckAppsServerError`](./src/openapi/errors/updatecheckappsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteCheckAppsServerError`](./src/openapi/errors/deletecheckappsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMuteCheckAppsServerError`](./src/openapi/errors/updatemutecheckappsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListChecksServerError`](./src/openapi/errors/listchecksservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddChecksServerError`](./src/openapi/errors/addchecksservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMuteAllChecksServerError`](./src/openapi/errors/updatemuteallchecksservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetChecksServerError`](./src/openapi/errors/getchecksservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateChecksServerError`](./src/openapi/errors/updatechecksservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteChecksServerError`](./src/openapi/errors/deletechecksservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMuteChecksServerError`](./src/openapi/errors/updatemutechecksservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCheckTypesServerError`](./src/openapi/errors/listchecktypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCheckTypesServerError`](./src/openapi/errors/getchecktypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCheckGroupsServerError`](./src/openapi/errors/listcheckgroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddCheckGroupsServerError`](./src/openapi/errors/addcheckgroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCheckGroupsServerError`](./src/openapi/errors/getcheckgroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCheckGroupsServerError`](./src/openapi/errors/updatecheckgroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteCheckGroupsServerError`](./src/openapi/errors/deletecheckgroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMuteCheckGroupsServerError`](./src/openapi/errors/updatemutecheckgroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMuteAllCheckGroupsServerError`](./src/openapi/errors/updatemuteallcheckgroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCloudTypesServerError`](./src/openapi/errors/listcloudtypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCloudTypesServerError`](./src/openapi/errors/getcloudtypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCloudsServerError`](./src/openapi/errors/listcloudsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddCloudsServerError`](./src/openapi/errors/addcloudsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCloudsServerError`](./src/openapi/errors/getcloudsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCloudsServerError`](./src/openapi/errors/updatecloudsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveCloudsServerError`](./src/openapi/errors/removecloudsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCloudAffinityGroupsServerError`](./src/openapi/errors/listcloudaffinitygroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`SaveCloudAffinityGroupServerError`](./src/openapi/errors/savecloudaffinitygroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCloudAffinityGroupServerError`](./src/openapi/errors/getcloudaffinitygroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCloudAffinityGroupServerError`](./src/openapi/errors/updatecloudaffinitygroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteCloudAffinityGroupServerError`](./src/openapi/errors/deletecloudaffinitygroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCloudAffinityGroupFormOptionsServerError`](./src/openapi/errors/getcloudaffinitygroupformoptionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCloudHostVMGroupsServerError`](./src/openapi/errors/listcloudhostvmgroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`SaveCloudHostVMGroupServerError`](./src/openapi/errors/savecloudhostvmgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCloudHostVMGroupServerError`](./src/openapi/errors/getcloudhostvmgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCloudHostVMGroupServerError`](./src/openapi/errors/updatecloudhostvmgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteCloudHostVMGroupServerError`](./src/openapi/errors/deletecloudhostvmgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCloudHostVMGroupFormOptionsServerError`](./src/openapi/errors/getcloudhostvmgroupformoptionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCloudDatastoresServerError`](./src/openapi/errors/listclouddatastoresservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`SaveCloudDatastoreServerError`](./src/openapi/errors/saveclouddatastoreservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCloudDatastoresServerError`](./src/openapi/errors/getclouddatastoresservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCloudDatastoresServerError`](./src/openapi/errors/updateclouddatastoresservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCloudFoldersServerError`](./src/openapi/errors/listcloudfoldersservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCloudFoldersServerError`](./src/openapi/errors/getcloudfoldersservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCloudFoldersServerError`](./src/openapi/errors/updatecloudfoldersservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCloudResourcePoolsServerError`](./src/openapi/errors/listcloudresourcepoolsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddCloudResourcePoolServerError`](./src/openapi/errors/addcloudresourcepoolservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCloudResourcePoolsServerError`](./src/openapi/errors/getcloudresourcepoolsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCloudResourcePoolServerError`](./src/openapi/errors/updatecloudresourcepoolservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveCloudResourcePoolsServerError`](./src/openapi/errors/removecloudresourcepoolsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RefreshCloudsServerError`](./src/openapi/errors/refreshcloudsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCloudLogoServerError`](./src/openapi/errors/updatecloudlogoservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCloudSecurityGroupsServerError`](./src/openapi/errors/listcloudsecuritygroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCloudSecurityGroupsServerError`](./src/openapi/errors/updatecloudsecuritygroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterLayoutsServerError`](./src/openapi/errors/listclusterlayoutsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddClusterLayoutsServerError`](./src/openapi/errors/addclusterlayoutsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterLayoutServerError`](./src/openapi/errors/getclusterlayoutservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterLayoutServerError`](./src/openapi/errors/updateclusterlayoutservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterLayoutServerError`](./src/openapi/errors/deleteclusterlayoutservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddClusterLayoutCloneServerError`](./src/openapi/errors/addclusterlayoutcloneservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterPackagesServerError`](./src/openapi/errors/listclusterpackagesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddClusterPackageServerError`](./src/openapi/errors/addclusterpackageservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterPackageServerError`](./src/openapi/errors/getclusterpackageservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterPackageServerError`](./src/openapi/errors/updateclusterpackageservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterPackageServerError`](./src/openapi/errors/deleteclusterpackageservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterTypesServerError`](./src/openapi/errors/listclustertypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClustersServerError`](./src/openapi/errors/listclustersservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddClusterServerError`](./src/openapi/errors/addclusterservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterServerError`](./src/openapi/errors/getclusterservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterServerError`](./src/openapi/errors/updateclusterservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterServerError`](./src/openapi/errors/deleteclusterservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterAffinityGroupsServerError`](./src/openapi/errors/listclusteraffinitygroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`SaveClusterAffinityGroupServerError`](./src/openapi/errors/saveclusteraffinitygroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterAffinityGroupServerError`](./src/openapi/errors/getclusteraffinitygroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterAffinityGroupServerError`](./src/openapi/errors/updateclusteraffinitygroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterAffinityGroupServerError`](./src/openapi/errors/deleteclusteraffinitygroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterAffinityGroupFormOptionsServerError`](./src/openapi/errors/getclusteraffinitygroupformoptionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterHostVMGroupsServerError`](./src/openapi/errors/listclusterhostvmgroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`SaveClusterHostVMGroupServerError`](./src/openapi/errors/saveclusterhostvmgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterHostVMGroupServerError`](./src/openapi/errors/getclusterhostvmgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterHostVMGroupServerError`](./src/openapi/errors/updateclusterhostvmgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterHostVMGroupServerError`](./src/openapi/errors/deleteclusterhostvmgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterHostVMGroupFormOptionsServerError`](./src/openapi/errors/getclusterhostvmgroupformoptionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterAPIConfigServerError`](./src/openapi/errors/getclusterapiconfigservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ConfigureClusterAutoscalerServerError`](./src/openapi/errors/configureclusterautoscalerservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ApplyTemplateServerError`](./src/openapi/errors/applytemplateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterContainersServerError`](./src/openapi/errors/listclustercontainersservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterContainerServerError`](./src/openapi/errors/getclustercontainerservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterContainerServerError`](./src/openapi/errors/deleteclustercontainerservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RestartClusterContainerServerError`](./src/openapi/errors/restartclustercontainerservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterDatastoresServerError`](./src/openapi/errors/listclusterdatastoresservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`SaveClusterDatastoreServerError`](./src/openapi/errors/saveclusterdatastoreservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterDatastoreServerError`](./src/openapi/errors/getclusterdatastoreservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterDatastoreServerError`](./src/openapi/errors/updateclusterdatastoreservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterDatastoreServerError`](./src/openapi/errors/deleteclusterdatastoreservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterDeploymentsServerError`](./src/openapi/errors/listclusterdeploymentsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterDeploymentServerError`](./src/openapi/errors/getclusterdeploymentservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterDeploymentServerError`](./src/openapi/errors/deleteclusterdeploymentservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RestartClusterDeploymentServerError`](./src/openapi/errors/restartclusterdeploymentservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterHistoryServerError`](./src/openapi/errors/getclusterhistoryservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterHistoryDetailServerError`](./src/openapi/errors/getclusterhistorydetailservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterHistoryEventDetailServerError`](./src/openapi/errors/getclusterhistoryeventdetailservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterJobsServerError`](./src/openapi/errors/listclusterjobsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterJobServerError`](./src/openapi/errors/getclusterjobservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterJobServerError`](./src/openapi/errors/deleteclusterjobservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterAssignedLayoutServerError`](./src/openapi/errors/updateclusterassignedlayoutservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterAvailableUpdatesServerError`](./src/openapi/errors/listclusteravailableupdatesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterVersionServerError`](./src/openapi/errors/updateclusterversionservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterUpdateExecutionsServerError`](./src/openapi/errors/listclusterupdateexecutionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterUpdateExecutionServerError`](./src/openapi/errors/getclusterupdateexecutionservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterMastersServerError`](./src/openapi/errors/getclustermastersservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterNamespacesServerError`](./src/openapi/errors/getclusternamespacesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddClusterNamespaceServerError`](./src/openapi/errors/addclusternamespaceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterNamespaceServerError`](./src/openapi/errors/getclusternamespaceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterNamespaceServerError`](./src/openapi/errors/updateclusternamespaceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterNamespaceServerError`](./src/openapi/errors/deleteclusternamespaceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterPermissionsServerError`](./src/openapi/errors/updateclusterpermissionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterPodsServerError`](./src/openapi/errors/listclusterpodsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterPodServerError`](./src/openapi/errors/getclusterpodservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RestartClusterPodServerError`](./src/openapi/errors/restartclusterpodservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddClusterWorkerServerError`](./src/openapi/errors/addclusterworkerservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterWorkerServerError`](./src/openapi/errors/deleteclusterworkerservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterServicesServerError`](./src/openapi/errors/listclusterservicesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterServiceServerError`](./src/openapi/errors/getclusterserviceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterServiceServerError`](./src/openapi/errors/deleteclusterserviceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterStatefulSetsServerError`](./src/openapi/errors/listclusterstatefulsetsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterStatefulsetServerError`](./src/openapi/errors/getclusterstatefulsetservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterStatefulSetServerError`](./src/openapi/errors/deleteclusterstatefulsetservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RestartClusterStatefulSetServerError`](./src/openapi/errors/restartclusterstatefulsetservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterUpgradeVersionsServerError`](./src/openapi/errors/getclusterupgradeversionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterUpgradeVersionsServerError`](./src/openapi/errors/updateclusterupgradeversionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterVolumesServerError`](./src/openapi/errors/listclustervolumesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterVolumeServerError`](./src/openapi/errors/getclustervolumeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteClusterVolumeServerError`](./src/openapi/errors/deleteclustervolumeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterReplicasetsServerError`](./src/openapi/errors/listclusterreplicasetsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterReplicasetServerError`](./src/openapi/errors/getclusterreplicasetservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterDaemonsetsServerError`](./src/openapi/errors/listclusterdaemonsetsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterDaemonsetServerError`](./src/openapi/errors/getclusterdaemonsetservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterNetworkEndpointsServerError`](./src/openapi/errors/listclusternetworkendpointsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterNetworkEndpoingServerError`](./src/openapi/errors/getclusternetworkendpoingservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterIngressesServerError`](./src/openapi/errors/listclusteringressesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterIngressServerError`](./src/openapi/errors/getclusteringressservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterPoliciesServerError`](./src/openapi/errors/listclusterpoliciesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterPolicyServerError`](./src/openapi/errors/getclusterpolicyservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterVolumeclaimsServerError`](./src/openapi/errors/listclustervolumeclaimsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterVolumeclaimServerError`](./src/openapi/errors/getclustervolumeclaimservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterConfigmapsServerError`](./src/openapi/errors/listclusterconfigmapsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterConfigmapServerError`](./src/openapi/errors/getclusterconfigmapservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterSecretsServerError`](./src/openapi/errors/listclustersecretsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterSecretServerError`](./src/openapi/errors/getclustersecretservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateClusterWorkerCountServerError`](./src/openapi/errors/updateclusterworkercountservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterWorkersServerError`](./src/openapi/errors/listclusterworkersservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RefreshClusterServerError`](./src/openapi/errors/refreshclusterservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListClusterAvailableNicsServerError`](./src/openapi/errors/listclusteravailablenicsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListVirtualSwitchesServerError`](./src/openapi/errors/listvirtualswitchesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddVirtualSwitchServerError`](./src/openapi/errors/addvirtualswitchservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetVirtualSwitchServerError`](./src/openapi/errors/getvirtualswitchservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateVirtualSwitchServerError`](./src/openapi/errors/updatevirtualswitchservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteVirtualSwitchServerError`](./src/openapi/errors/deletevirtualswitchservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListVirtualSwitchSegmentsServerError`](./src/openapi/errors/listvirtualswitchsegmentsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddVirtualSwitchSegmentServerError`](./src/openapi/errors/addvirtualswitchsegmentservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteVirtualSwitchSegmentServerError`](./src/openapi/errors/deletevirtualswitchsegmentservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListVirtualSwitchUplinksServerError`](./src/openapi/errors/listvirtualswitchuplinksservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterHostProfileServerError`](./src/openapi/errors/getclusterhostprofileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AttachClusterHostProfileServerError`](./src/openapi/errors/attachclusterhostprofileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetClusterHostProfileComplianceServerError`](./src/openapi/errors/getclusterhostprofilecomplianceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CheckClusterHostProfileComplianceServerError`](./src/openapi/errors/checkclusterhostprofilecomplianceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemediateClusterHostProfileServerError`](./src/openapi/errors/remediateclusterhostprofileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DetachClusterHostProfileServerError`](./src/openapi/errors/detachclusterhostprofileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListHostProfilesServerError`](./src/openapi/errors/listhostprofilesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateHostProfileServerError`](./src/openapi/errors/createhostprofileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetHostProfileServerError`](./src/openapi/errors/gethostprofileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateHostProfileServerError`](./src/openapi/errors/updatehostprofileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`PatchHostProfileServerError`](./src/openapi/errors/patchhostprofileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteHostProfileServerError`](./src/openapi/errors/deletehostprofileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetServerHostProfileServerError`](./src/openapi/errors/getserverhostprofileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExtractServerHostProfileServerError`](./src/openapi/errors/extractserverhostprofileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetServerHostProfileComplianceServerError`](./src/openapi/errors/getserverhostprofilecomplianceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CheckServerHostProfileComplianceServerError`](./src/openapi/errors/checkserverhostprofilecomplianceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemediateServerHostProfileServerError`](./src/openapi/errors/remediateserverhostprofileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListContactsServerError`](./src/openapi/errors/listcontactsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddContactsServerError`](./src/openapi/errors/addcontactsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetContactsServerError`](./src/openapi/errors/getcontactsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateContactsServerError`](./src/openapi/errors/updatecontactsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteContactsServerError`](./src/openapi/errors/deletecontactsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetContainerServerError`](./src/openapi/errors/getcontainerservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteContainerActionServerError`](./src/openapi/errors/executecontaineractionservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetContainerActionsServerError`](./src/openapi/errors/getcontaineractionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CloneImageContainerActionServerError`](./src/openapi/errors/cloneimagecontaineractionservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`EjectContainerActionServerError`](./src/openapi/errors/ejectcontaineractionservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ImportContainerActionServerError`](./src/openapi/errors/importcontaineractionservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RestartContainerActionServerError`](./src/openapi/errors/restartcontaineractionservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`StartContainerActionServerError`](./src/openapi/errors/startcontaineractionservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`StopContainerActionServerError`](./src/openapi/errors/stopcontaineractionservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`SuspendContainerActionServerError`](./src/openapi/errors/suspendcontaineractionservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ContainersAttachFloatingIPServerError`](./src/openapi/errors/containersattachfloatingipservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ContainersDetachFloatingIPServerError`](./src/openapi/errors/containersdetachfloatingipservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCredentialTypesServerError`](./src/openapi/errors/listcredentialtypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCredentialTypeServerError`](./src/openapi/errors/getcredentialtypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCredentialsServerError`](./src/openapi/errors/listcredentialsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddCredentialsServerError`](./src/openapi/errors/addcredentialsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCredentialsServerError`](./src/openapi/errors/getcredentialsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCredentialsServerError`](./src/openapi/errors/updatecredentialsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveCredentialsServerError`](./src/openapi/errors/removecredentialsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCypherKeysServerError`](./src/openapi/errors/listcypherkeysservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCypherKeyServerError`](./src/openapi/errors/getcypherkeyservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddCypherKeyServerError`](./src/openapi/errors/addcypherkeyservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveCypherServerError`](./src/openapi/errors/removecypherservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListDatastoreTypesServerError`](./src/openapi/errors/listdatastoretypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListDatastoresServerError`](./src/openapi/errors/listdatastoresservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`SaveDatastoreServerError`](./src/openapi/errors/savedatastoreservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetDatastoresServerError`](./src/openapi/errors/getdatastoresservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateDatastoresServerError`](./src/openapi/errors/updatedatastoresservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteDatastoresServerError`](./src/openapi/errors/deletedatastoresservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListDeploymentsServerError`](./src/openapi/errors/listdeploymentsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddDeploymentsServerError`](./src/openapi/errors/adddeploymentsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetDeploymentServerError`](./src/openapi/errors/getdeploymentservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateDeploymentServerError`](./src/openapi/errors/updatedeploymentservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteDeploymentServerError`](./src/openapi/errors/deletedeploymentservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListDeploymentVersionsServerError`](./src/openapi/errors/listdeploymentversionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddDeploymentVersionServerError`](./src/openapi/errors/adddeploymentversionservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetDeploymentVersionServerError`](./src/openapi/errors/getdeploymentversionservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateDeploymentVersionServerError`](./src/openapi/errors/updatedeploymentversionservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteDeploymentVersionServerError`](./src/openapi/errors/deletedeploymentversionservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListDeploymentFilesServerError`](./src/openapi/errors/listdeploymentfilesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddDeploymentFileServerError`](./src/openapi/errors/adddeploymentfileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteDeploymentFileServerError`](./src/openapi/errors/deletedeploymentfileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListDeploysServerError`](./src/openapi/errors/listdeploysservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateDeployServerError`](./src/openapi/errors/updatedeployservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeletedeployServerError`](./src/openapi/errors/deletedeployservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RunDeployServerError`](./src/openapi/errors/rundeployservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceDeploysServerError`](./src/openapi/errors/getinstancedeploysservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddInstanceDeployServerError`](./src/openapi/errors/addinstancedeployservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListEnvironmentsServerError`](./src/openapi/errors/listenvironmentsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddEnvironmentsServerError`](./src/openapi/errors/addenvironmentsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetEnvironmentsServerError`](./src/openapi/errors/getenvironmentsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateEnvironmentsServerError`](./src/openapi/errors/updateenvironmentsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteEnvironmentsServerError`](./src/openapi/errors/deleteenvironmentsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateEnvironmentActivePostServerError`](./src/openapi/errors/updateenvironmentactivepostservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateEnvironmentsActiveServerError`](./src/openapi/errors/updateenvironmentsactiveservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListGroupsServerError`](./src/openapi/errors/listgroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddGroupsServerError`](./src/openapi/errors/addgroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetGroupsServerError`](./src/openapi/errors/getgroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateGroupsServerError`](./src/openapi/errors/updategroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveGroupsServerError`](./src/openapi/errors/removegroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateGroupsZonesServerError`](./src/openapi/errors/updategroupszonesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListGuidancesServerError`](./src/openapi/errors/listguidancesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetGuidancesServerError`](./src/openapi/errors/getguidancesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteGuidancesServerError`](./src/openapi/errors/executeguidancesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`IgnoreGuidancesServerError`](./src/openapi/errors/ignoreguidancesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetGuidanceStatsServerError`](./src/openapi/errors/getguidancestatsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetGuidanceTypesServerError`](./src/openapi/errors/getguidancetypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetGuidanceSettingsServerError`](./src/openapi/errors/getguidancesettingsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateGuidanceSettingsServerError`](./src/openapi/errors/updateguidancesettingsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListHealthServerError`](./src/openapi/errors/listhealthservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetLiveHealthServerError`](./src/openapi/errors/getlivehealthservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListHealthAlarmsServerError`](./src/openapi/errors/listhealthalarmsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AcknowledgeHealthAlarmsServerError`](./src/openapi/errors/acknowledgehealthalarmsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetHealthAlarmsServerError`](./src/openapi/errors/gethealthalarmsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AcknowledgeHealthAlarmServerError`](./src/openapi/errors/acknowledgehealthalarmservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListHealthLogsServerError`](./src/openapi/errors/listhealthlogsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExportHealthLogsServerError`](./src/openapi/errors/exporthealthlogsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListHistoryServerError`](./src/openapi/errors/listhistoryservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetHistoryServerError`](./src/openapi/errors/gethistoryservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RetryProcessServerError`](./src/openapi/errors/retryprocessservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CancelProcessServerError`](./src/openapi/errors/cancelprocessservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListHostTypesServerError`](./src/openapi/errors/listhosttypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetHostTypeServerError`](./src/openapi/errors/gethosttypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListHostsServerError`](./src/openapi/errors/listhostsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddBaremetalHostServerError`](./src/openapi/errors/addbaremetalhostservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateHostCloudServerError`](./src/openapi/errors/updatehostcloudservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListServerServicePlansServerError`](./src/openapi/errors/listserverserviceplansservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListIdentitySourcesServerError`](./src/openapi/errors/listidentitysourcesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddIdentitySourcesServerError`](./src/openapi/errors/addidentitysourcesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetIdentitySourcesServerError`](./src/openapi/errors/getidentitysourcesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateIdentitySourcesServerError`](./src/openapi/errors/updateidentitysourcesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveIdentitySourcesServerError`](./src/openapi/errors/removeidentitysourcesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateIdentitySourceSubdomainsServerError`](./src/openapi/errors/updateidentitysourcesubdomainsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ActivateIdentitySourceServerError`](./src/openapi/errors/activateidentitysourceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeactivateIdentitySourceServerError`](./src/openapi/errors/deactivateidentitysourceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListBootScriptsServerError`](./src/openapi/errors/listbootscriptsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddBootScriptServerError`](./src/openapi/errors/addbootscriptservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetBootScriptServerError`](./src/openapi/errors/getbootscriptservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateBootScriptServerError`](./src/openapi/errors/updatebootscriptservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteBootScriptServerError`](./src/openapi/errors/deletebootscriptservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListImageBuildsServerError`](./src/openapi/errors/listimagebuildsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddImageBuildServerError`](./src/openapi/errors/addimagebuildservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetImageBuildServerError`](./src/openapi/errors/getimagebuildservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateImageBuildServerError`](./src/openapi/errors/updateimagebuildservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteImageBuildServerError`](./src/openapi/errors/deleteimagebuildservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetImageBuildExecutionsServerError`](./src/openapi/errors/getimagebuildexecutionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteImageBuildServerError`](./src/openapi/errors/executeimagebuildservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListPreseedScriptsServerError`](./src/openapi/errors/listpreseedscriptsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddPreseedScriptServerError`](./src/openapi/errors/addpreseedscriptservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetPreseedScriptServerError`](./src/openapi/errors/getpreseedscriptservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdatePreseedScriptServerError`](./src/openapi/errors/updatepreseedscriptservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeletePreseedScriptServerError`](./src/openapi/errors/deletepreseedscriptservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListIncidentsServerError`](./src/openapi/errors/listincidentsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddIncidentServerError`](./src/openapi/errors/addincidentservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetIncidentsServerError`](./src/openapi/errors/getincidentsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateIncidentsServerError`](./src/openapi/errors/updateincidentsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteIncidentsServerError`](./src/openapi/errors/deleteincidentsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMuteIncidentsServerError`](./src/openapi/errors/updatemuteincidentsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateIncidentsReopenServerError`](./src/openapi/errors/updateincidentsreopenservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMuteAllIncidentsServerError`](./src/openapi/errors/updatemuteallincidentsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListInstanceTypesProvisioningServerError`](./src/openapi/errors/listinstancetypesprovisioningservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceTypeProvisioningServerError`](./src/openapi/errors/getinstancetypeprovisioningservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListInstancesServerError`](./src/openapi/errors/listinstancesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddInstanceServerError`](./src/openapi/errors/addinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceServerError`](./src/openapi/errors/getinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateInstanceServerError`](./src/openapi/errors/updateinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteInstanceServerError`](./src/openapi/errors/deleteinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteInstanceActionServerError`](./src/openapi/errors/executeinstanceactionservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceActionsServerError`](./src/openapi/errors/getinstanceactionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`SetApplyInstanceServerError`](./src/openapi/errors/setapplyinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`BackupInstanceServerError`](./src/openapi/errors/backupinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`BackupsInstanceServerError`](./src/openapi/errors/backupsinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CancelExpirationInstanceServerError`](./src/openapi/errors/cancelexpirationinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CancelRemovalInstanceServerError`](./src/openapi/errors/cancelremovalinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CancelShutdownInstanceServerError`](./src/openapi/errors/cancelshutdowninstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CloneImageInstanceServerError`](./src/openapi/errors/cloneimageinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CloneInstanceServerError`](./src/openapi/errors/cloneinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceContainersServerError`](./src/openapi/errors/getinstancecontainersservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteAllSnapshotsInstanceServerError`](./src/openapi/errors/deleteallsnapshotsinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteAllSnapshotsInstanceContainerServerError`](./src/openapi/errors/deleteallsnapshotsinstancecontainerservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`EjectInstanceServerError`](./src/openapi/errors/ejectinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetEnvVariablesServerError`](./src/openapi/errors/getenvvariablesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddEnvVariablesServerError`](./src/openapi/errors/addenvvariablesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteEnvVariableServerError`](./src/openapi/errors/deleteenvvariableservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExtendExpirationInstanceServerError`](./src/openapi/errors/extendexpirationinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExtendShutdownInstanceServerError`](./src/openapi/errors/extendshutdowninstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceHistoryServerError`](./src/openapi/errors/getinstancehistoryservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ImportSnapshotInstanceServerError`](./src/openapi/errors/importsnapshotinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`LinkedCloneSnapshotInstanceServerError`](./src/openapi/errors/linkedclonesnapshotinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`LockInstanceServerError`](./src/openapi/errors/lockinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateInstanceNetworkInterfaceServerError`](./src/openapi/errors/updateinstancenetworkinterfaceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetPrepareApplyInstanceServerError`](./src/openapi/errors/getprepareapplyinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RefreshStateInstanceServerError`](./src/openapi/errors/refreshstateinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ResizeInstanceServerError`](./src/openapi/errors/resizeinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RestartInstanceServerError`](./src/openapi/errors/restartinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RevertSnapshotInstanceServerError`](./src/openapi/errors/revertsnapshotinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListSecurityGroupsInstanceServerError`](./src/openapi/errors/listsecuritygroupsinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`SetInstanceSecurityGroupsServerError`](./src/openapi/errors/setinstancesecuritygroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`SnapshotInstanceServerError`](./src/openapi/errors/snapshotinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`SnapshotsInstanceServerError`](./src/openapi/errors/snapshotsinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`StartInstanceServerError`](./src/openapi/errors/startinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetStateInstanceServerError`](./src/openapi/errors/getstateinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`StopInstanceServerError`](./src/openapi/errors/stopinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`SuspendInstanceServerError`](./src/openapi/errors/suspendinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceThresholdServerError`](./src/openapi/errors/getinstancethresholdservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateInstanceThresholdServerError`](./src/openapi/errors/updateinstancethresholdservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceSchedulesServerError`](./src/openapi/errors/getinstanceschedulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateInstanceScheduleServerError`](./src/openapi/errors/createinstancescheduleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceScheduleServerError`](./src/openapi/errors/getinstancescheduleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateInstanceScheduleServerError`](./src/openapi/errors/updateinstancescheduleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteInstanceScheduleServerError`](./src/openapi/errors/deleteinstancescheduleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UnlockInstanceServerError`](./src/openapi/errors/unlockinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetValidateApplyInstanceServerError`](./src/openapi/errors/getvalidateapplyinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RunWorkflowInstanceServerError`](./src/openapi/errors/runworkflowinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveInstancesFromControlServerError`](./src/openapi/errors/removeinstancesfromcontrolservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListInstanceServicePlansServerError`](./src/openapi/errors/listinstanceserviceplansservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceStatsServerError`](./src/openapi/errors/getinstancestatsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetSnapshotInstanceServerError`](./src/openapi/errors/getsnapshotinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteSnapshotInstanceServerError`](./src/openapi/errors/deletesnapshotinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListIntegrationTypesServerError`](./src/openapi/errors/listintegrationtypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetIntegrationTypesServerError`](./src/openapi/errors/getintegrationtypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetIntegrationTypeOptionTypesServerError`](./src/openapi/errors/getintegrationtypeoptiontypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListIntegrationsServerError`](./src/openapi/errors/listintegrationsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddIntegrationsServerError`](./src/openapi/errors/addintegrationsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetIntegrationsServerError`](./src/openapi/errors/getintegrationsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateIntegrationsServerError`](./src/openapi/errors/updateintegrationsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveIntegrationsServerError`](./src/openapi/errors/removeintegrationsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RefreshIntegrationsServerError`](./src/openapi/errors/refreshintegrationsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListIntegrationObjectsServerError`](./src/openapi/errors/listintegrationobjectsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddIntegrationSnowObjectsServerError`](./src/openapi/errors/addintegrationsnowobjectsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetIntegrationObjectsServerError`](./src/openapi/errors/getintegrationobjectsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveIntegrationObjectsServerError`](./src/openapi/errors/removeintegrationobjectsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListIntegrationInventoryServerError`](./src/openapi/errors/listintegrationinventoryservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetIntegrationInventoryServerError`](./src/openapi/errors/getintegrationinventoryservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateIntegrationInventoryServerError`](./src/openapi/errors/updateintegrationinventoryservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListInvoiceLineItemsServerError`](./src/openapi/errors/listinvoicelineitemsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetInvoiceLineItemsServerError`](./src/openapi/errors/getinvoicelineitemsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListInvoicesServerError`](./src/openapi/errors/listinvoicesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetInvoicesServerError`](./src/openapi/errors/getinvoicesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateInvoicesServerError`](./src/openapi/errors/updateinvoicesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListJobExecutionsServerError`](./src/openapi/errors/listjobexecutionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetJobExecutionsServerError`](./src/openapi/errors/getjobexecutionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetJobExecutionEventsServerError`](./src/openapi/errors/getjobexecutioneventsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListJobsServerError`](./src/openapi/errors/listjobsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddJobsServerError`](./src/openapi/errors/addjobsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetJobsServerError`](./src/openapi/errors/getjobsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateJobsServerError`](./src/openapi/errors/updatejobsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveJobsServerError`](./src/openapi/errors/removejobsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteJobsServerError`](./src/openapi/errors/executejobsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddKeyPairsServerError`](./src/openapi/errors/addkeypairsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GenerateKeyPairsServerError`](./src/openapi/errors/generatekeypairsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetKeyPairsServerError`](./src/openapi/errors/getkeypairsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveKeyPairsServerError`](./src/openapi/errors/removekeypairsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListScriptsServerError`](./src/openapi/errors/listscriptsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddScriptServerError`](./src/openapi/errors/addscriptservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetScriptServerError`](./src/openapi/errors/getscriptservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateScriptServerError`](./src/openapi/errors/updatescriptservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteScriptServerError`](./src/openapi/errors/deletescriptservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListNodeTypesServerError`](./src/openapi/errors/listnodetypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddNodeTypeServerError`](./src/openapi/errors/addnodetypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNodeTypeServerError`](./src/openapi/errors/getnodetypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNodeTypeServerError`](./src/openapi/errors/updatenodetypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNodeTypeServerError`](./src/openapi/errors/deletenodetypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListFileTemplatesServerError`](./src/openapi/errors/listfiletemplatesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddFileTemplateServerError`](./src/openapi/errors/addfiletemplateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetFileTemplateServerError`](./src/openapi/errors/getfiletemplateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateFileTemplateServerError`](./src/openapi/errors/updatefiletemplateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteFileTemplateServerError`](./src/openapi/errors/deletefiletemplateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListInstanceTypesServerError`](./src/openapi/errors/listinstancetypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddInstanceTypeServerError`](./src/openapi/errors/addinstancetypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetInstanceTypeServerError`](./src/openapi/errors/getinstancetypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateInstanceTypeServerError`](./src/openapi/errors/updateinstancetypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteInstanceTypeServerError`](./src/openapi/errors/deleteinstancetypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListLayoutsForInstanceTypeServerError`](./src/openapi/errors/listlayoutsforinstancetypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddLayoutServerError`](./src/openapi/errors/addlayoutservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`SetInstanceTypeFeaturedServerError`](./src/openapi/errors/setinstancetypefeaturedservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateInstanceTypeLogoServerError`](./src/openapi/errors/updateinstancetypelogoservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListLayoutsServerError`](./src/openapi/errors/listlayoutsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetLayoutServerError`](./src/openapi/errors/getlayoutservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLayoutServerError`](./src/openapi/errors/updatelayoutservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteLayoutServerError`](./src/openapi/errors/deletelayoutservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLayoutPermissionsServerError`](./src/openapi/errors/updatelayoutpermissionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListOptionListsServerError`](./src/openapi/errors/listoptionlistsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddOptionListServerError`](./src/openapi/errors/addoptionlistservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetOptionListServerError`](./src/openapi/errors/getoptionlistservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateOptionListServerError`](./src/openapi/errors/updateoptionlistservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteOptionListServerError`](./src/openapi/errors/deleteoptionlistservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetOptionListItemsServerError`](./src/openapi/errors/getoptionlistitemsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListInputsServerError`](./src/openapi/errors/listinputsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddOptionTypeServerError`](./src/openapi/errors/addoptiontypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetInputServerError`](./src/openapi/errors/getinputservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateOptionTypeServerError`](./src/openapi/errors/updateoptiontypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteOptionTypeServerError`](./src/openapi/errors/deleteoptiontypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListOptionFormsServerError`](./src/openapi/errors/listoptionformsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddOptionFormServerError`](./src/openapi/errors/addoptionformservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetOptionFormServerError`](./src/openapi/errors/getoptionformservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateOptionFormServerError`](./src/openapi/errors/updateoptionformservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteOptionFormServerError`](./src/openapi/errors/deleteoptionformservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListSpecTemplatesServerError`](./src/openapi/errors/listspectemplatesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddSpecTemplateServerError`](./src/openapi/errors/addspectemplateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetSpecTemplateServerError`](./src/openapi/errors/getspectemplateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateSpecTemplateServerError`](./src/openapi/errors/updatespectemplateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteSpecTemplateServerError`](./src/openapi/errors/deletespectemplateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListSecurityPackageTypesServerError`](./src/openapi/errors/listsecuritypackagetypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetSecurityPackageTypeServerError`](./src/openapi/errors/getsecuritypackagetypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveSecurityScansServerError`](./src/openapi/errors/removesecurityscansservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListOsTypesServerError`](./src/openapi/errors/listostypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddOsTypesServerError`](./src/openapi/errors/addostypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetOsTypeServerError`](./src/openapi/errors/getostypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateOsTypeServerError`](./src/openapi/errors/updateostypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteOsTypeServerError`](./src/openapi/errors/deleteostypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetOsTypeImageServerError`](./src/openapi/errors/getostypeimageservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteOsTypeImageServerError`](./src/openapi/errors/deleteostypeimageservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddOsTypeImageServerError`](./src/openapi/errors/addostypeimageservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListVirtualImagesServerError`](./src/openapi/errors/listvirtualimagesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddVirtualImageServerError`](./src/openapi/errors/addvirtualimageservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetVirtualImageServerError`](./src/openapi/errors/getvirtualimageservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateVirtualImageServerError`](./src/openapi/errors/updatevirtualimageservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveVirtualImageServerError`](./src/openapi/errors/removevirtualimageservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ConvertImageServerError`](./src/openapi/errors/convertimageservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveVirtualImageFileServerError`](./src/openapi/errors/removevirtualimagefileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListVirtualImageLocationsServerError`](./src/openapi/errors/listvirtualimagelocationsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveVirtualImageLocationServerError`](./src/openapi/errors/removevirtualimagelocationservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddVirtualImageFileServerError`](./src/openapi/errors/addvirtualimagefileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DownloadVirtualImageServerError`](./src/openapi/errors/downloadvirtualimageservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetLicenseServerError`](./src/openapi/errors/getlicenseservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`InstallLicenseServerError`](./src/openapi/errors/installlicenseservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UninstallLicenseServerError`](./src/openapi/errors/uninstalllicenseservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`TestLicenseServerError`](./src/openapi/errors/testlicenseservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListLoadBalancerTypesServerError`](./src/openapi/errors/listloadbalancertypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetLoadBalancerTypeServerError`](./src/openapi/errors/getloadbalancertypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListLoadBalancersServerError`](./src/openapi/errors/listloadbalancersservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateLoadBalancerServerError`](./src/openapi/errors/createloadbalancerservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetLoadBalancerServerError`](./src/openapi/errors/getloadbalancerservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLoadBalancerServerError`](./src/openapi/errors/updateloadbalancerservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteLoadBalancerServerError`](./src/openapi/errors/deleteloadbalancerservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListLoadBalancerMonitorsServerError`](./src/openapi/errors/listloadbalancermonitorsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateLoadBalancerMonitorServerError`](./src/openapi/errors/createloadbalancermonitorservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetLoadBalancerMonitorServerError`](./src/openapi/errors/getloadbalancermonitorservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLoadBalancerMonitorServerError`](./src/openapi/errors/updateloadbalancermonitorservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteLoadBalancerMonitorServerError`](./src/openapi/errors/deleteloadbalancermonitorservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListLoadBalancerPoolsServerError`](./src/openapi/errors/listloadbalancerpoolsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateLoadBalancerPoolServerError`](./src/openapi/errors/createloadbalancerpoolservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetLoadBalancerPoolServerError`](./src/openapi/errors/getloadbalancerpoolservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLoadBalancerPoolServerError`](./src/openapi/errors/updateloadbalancerpoolservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteLoadBalancerPoolServerError`](./src/openapi/errors/deleteloadbalancerpoolservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListLoadBalancerProfilesServerError`](./src/openapi/errors/listloadbalancerprofilesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateLoadBalancerProfileServerError`](./src/openapi/errors/createloadbalancerprofileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetLoadBalancerProfileServerError`](./src/openapi/errors/getloadbalancerprofileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLoadBalancerProfileServerError`](./src/openapi/errors/updateloadbalancerprofileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteLoadBalancerProfileServerError`](./src/openapi/errors/deleteloadbalancerprofileservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RefreshLoadBalancerServerError`](./src/openapi/errors/refreshloadbalancerservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListLoadBalancerVirtualServersServerError`](./src/openapi/errors/listloadbalancervirtualserversservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateLoadBalancerVirtualServerServerError`](./src/openapi/errors/createloadbalancervirtualserverservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetLoadBalancerVirtualServerServerError`](./src/openapi/errors/getloadbalancervirtualserverservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLoadBalancerVirtualServerServerError`](./src/openapi/errors/updateloadbalancervirtualserverservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteLoadBalancerVirtualServerServerError`](./src/openapi/errors/deleteloadbalancervirtualserverservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListLoadBalancerPoolNodesServerError`](./src/openapi/errors/listloadbalancerpoolnodesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateLoadBalancerPoolNodeServerError`](./src/openapi/errors/createloadbalancerpoolnodeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetLoadBalancerPoolNodeServerError`](./src/openapi/errors/getloadbalancerpoolnodeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLoadBalancerPoolNodeServerError`](./src/openapi/errors/updateloadbalancerpoolnodeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteLoadBalancerPoolNodeServerError`](./src/openapi/errors/deleteloadbalancerpoolnodeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListLogSettingsServerError`](./src/openapi/errors/listlogsettingsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLogSettingsServerError`](./src/openapi/errors/updatelogsettingsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddLogSettingsSyslogRulesServerError`](./src/openapi/errors/addlogsettingssyslogrulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteLogSettingsSyslogRulesServerError`](./src/openapi/errors/deletelogsettingssyslogrulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateLogSettingsIntegrationServerError`](./src/openapi/errors/updatelogsettingsintegrationservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteLogSettingsIntegrationServerError`](./src/openapi/errors/deletelogsettingsintegrationservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListLogsServerError`](./src/openapi/errors/listlogsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetMonitoringSettingsServerError`](./src/openapi/errors/getmonitoringsettingsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMonitoringSettingsServerError`](./src/openapi/errors/updatemonitoringsettingsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListMigrationsServerError`](./src/openapi/errors/listmigrationsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddMigrationServerError`](./src/openapi/errors/addmigrationservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetMigrationServerError`](./src/openapi/errors/getmigrationservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateMigrationServerError`](./src/openapi/errors/updatemigrationservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteMigrationServerError`](./src/openapi/errors/deletemigrationservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RunMigrationServerError`](./src/openapi/errors/runmigrationservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListNetworkTypesServerError`](./src/openapi/errors/listnetworktypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkTypeServerError`](./src/openapi/errors/getnetworktypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListNetworksServerError`](./src/openapi/errors/listnetworksservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworksServerError`](./src/openapi/errors/createnetworksservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkServerError`](./src/openapi/errors/getnetworkservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkServerError`](./src/openapi/errors/updatenetworkservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkServerError`](./src/openapi/errors/deletenetworkservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetStaticRoutesServerError`](./src/openapi/errors/getstaticroutesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateStaticRouteServerError`](./src/openapi/errors/createstaticrouteservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetStaticRouteServerError`](./src/openapi/errors/getstaticrouteservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateStaticRouteServerError`](./src/openapi/errors/updatestaticrouteservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteStaticRouteServerError`](./src/openapi/errors/deletestaticrouteservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkSubnetsServerError`](./src/openapi/errors/getnetworksubnetsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkGroupsServerError`](./src/openapi/errors/getnetworkgroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkGroupServerError`](./src/openapi/errors/createnetworkgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkGroupServerError`](./src/openapi/errors/getnetworkgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkGroupServerError`](./src/openapi/errors/updatenetworkgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkGroupServerError`](./src/openapi/errors/deletenetworkgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListNetworkRouterTypesServerError`](./src/openapi/errors/listnetworkroutertypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRouterTypeServerError`](./src/openapi/errors/getnetworkroutertypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRoutersServerError`](./src/openapi/errors/getnetworkroutersservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkRouterServerError`](./src/openapi/errors/createnetworkrouterservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRouterServerError`](./src/openapi/errors/getnetworkrouterservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkRouterServerError`](./src/openapi/errors/updatenetworkrouterservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkRouterServerError`](./src/openapi/errors/deletenetworkrouterservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRoutersBgpNeighborsServerError`](./src/openapi/errors/getnetworkroutersbgpneighborsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkRouterBgpNeighborServerError`](./src/openapi/errors/createnetworkrouterbgpneighborservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRouterBgpNeighborServerError`](./src/openapi/errors/getnetworkrouterbgpneighborservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkRouterBgpNeighborServerError`](./src/openapi/errors/updatenetworkrouterbgpneighborservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkRouterBgpNeighborServerError`](./src/openapi/errors/deletenetworkrouterbgpneighborservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRoutersFirewallRulesServerError`](./src/openapi/errors/getnetworkroutersfirewallrulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkRouterFirewallRuleServerError`](./src/openapi/errors/createnetworkrouterfirewallruleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRouterFirewallRuleServerError`](./src/openapi/errors/getnetworkrouterfirewallruleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkRouterFirewallRuleServerError`](./src/openapi/errors/updatenetworkrouterfirewallruleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkRouterFirewallRuleServerError`](./src/openapi/errors/deletenetworkrouterfirewallruleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRouterFirewallRuleGroupsServerError`](./src/openapi/errors/getnetworkrouterfirewallrulegroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkRouterFirewallRuleGroupServerError`](./src/openapi/errors/createnetworkrouterfirewallrulegroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRouterFirewallRuleGroupServerError`](./src/openapi/errors/getnetworkrouterfirewallrulegroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkRouterFirewallRuleGroupServerError`](./src/openapi/errors/updatenetworkrouterfirewallrulegroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkRouterFirewallRuleGroupServerError`](./src/openapi/errors/deletenetworkrouterfirewallrulegroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRoutersNatsServerError`](./src/openapi/errors/getnetworkroutersnatsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkRouterNatServerError`](./src/openapi/errors/createnetworkrouternatservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRouterNatServerError`](./src/openapi/errors/getnetworkrouternatservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkRouterNatServerError`](./src/openapi/errors/updatenetworkrouternatservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkRouterNatServerError`](./src/openapi/errors/deletenetworkrouternatservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkRouterPermissionsServerError`](./src/openapi/errors/updatenetworkrouterpermissionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRoutersRoutesServerError`](./src/openapi/errors/getnetworkroutersroutesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkRouterRouteServerError`](./src/openapi/errors/createnetworkrouterrouteservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkRouterRouteServerError`](./src/openapi/errors/getnetworkrouterrouteservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkRouterRouteServerError`](./src/openapi/errors/deletenetworkrouterrouteservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolsServerError`](./src/openapi/errors/getnetworkpoolsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkPoolServerError`](./src/openapi/errors/createnetworkpoolservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolServerError`](./src/openapi/errors/getnetworkpoolservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkPoolServerError`](./src/openapi/errors/updatenetworkpoolservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkPoolServerError`](./src/openapi/errors/deletenetworkpoolservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetAllNetworkFloatingIpsServerError`](./src/openapi/errors/getallnetworkfloatingipsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AllocateNetworkFloatingIPServerError`](./src/openapi/errors/allocatenetworkfloatingipservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkFloatingIPServerError`](./src/openapi/errors/getnetworkfloatingipservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ReleaseNetworkFloatingIPServerError`](./src/openapi/errors/releasenetworkfloatingipservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkDomainsServerError`](./src/openapi/errors/getnetworkdomainsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkDomainServerError`](./src/openapi/errors/createnetworkdomainservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkDomainServerError`](./src/openapi/errors/getnetworkdomainservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkDomainServerError`](./src/openapi/errors/updatenetworkdomainservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkDomainServerError`](./src/openapi/errors/deletenetworkdomainservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkProxiesServerError`](./src/openapi/errors/getnetworkproxiesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkProxyServerError`](./src/openapi/errors/createnetworkproxyservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkProxyServerError`](./src/openapi/errors/getnetworkproxyservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkProxyServerError`](./src/openapi/errors/updatenetworkproxyservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkProxyServerError`](./src/openapi/errors/deletenetworkproxyservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListNetworkServersServerError`](./src/openapi/errors/listnetworkserversservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkServerServerError`](./src/openapi/errors/createnetworkserverservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkServerServerError`](./src/openapi/errors/getnetworkserverservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkServerServerError`](./src/openapi/errors/updatenetworkserverservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkServerServerError`](./src/openapi/errors/deletenetworkserverservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RefreshNetworkServerServerError`](./src/openapi/errors/refreshnetworkserverservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkDhcpRelaysServerError`](./src/openapi/errors/getnetworkdhcprelaysservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkDhcpRelayServerError`](./src/openapi/errors/createnetworkdhcprelayservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkDhcpRelayServerError`](./src/openapi/errors/getnetworkdhcprelayservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkDhcpRelayServerError`](./src/openapi/errors/updatenetworkdhcprelayservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkDhcpRelayServerError`](./src/openapi/errors/deletenetworkdhcprelayservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkDhcpServersServerError`](./src/openapi/errors/getnetworkdhcpserversservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkDhcpServerServerError`](./src/openapi/errors/createnetworkdhcpserverservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkDhcpServerServerError`](./src/openapi/errors/getnetworkdhcpserverservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkDhcpServerServerError`](./src/openapi/errors/updatenetworkdhcpserverservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkDhcpServerServerError`](./src/openapi/errors/deletenetworkdhcpserverservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkEdgeClustersServerError`](./src/openapi/errors/getnetworkedgeclustersservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkEdgeClusterServerError`](./src/openapi/errors/getnetworkedgeclusterservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkEdgeClusterServerError`](./src/openapi/errors/updatenetworkedgeclusterservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkFirewallRulesServerError`](./src/openapi/errors/getnetworkfirewallrulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkFirewallRuleServerError`](./src/openapi/errors/createnetworkfirewallruleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkFirewallRuleServerError`](./src/openapi/errors/getnetworkfirewallruleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkFirewallRuleServerError`](./src/openapi/errors/updatenetworkfirewallruleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkFirewallRuleServerError`](./src/openapi/errors/deletenetworkfirewallruleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkFirewallRuleGroupsServerError`](./src/openapi/errors/getnetworkfirewallrulegroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkFirewallRuleGroupServerError`](./src/openapi/errors/createnetworkfirewallrulegroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkFirewallRuleGroupServerError`](./src/openapi/errors/getnetworkfirewallrulegroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkFirewallRuleGroupServerError`](./src/openapi/errors/updatenetworkfirewallrulegroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkFirewallRuleGroupServerError`](./src/openapi/errors/deletenetworkfirewallrulegroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListNetworkServerGroupsServerError`](./src/openapi/errors/listnetworkservergroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkServerGroupServerError`](./src/openapi/errors/createnetworkservergroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkServerGroupServerError`](./src/openapi/errors/getnetworkservergroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkServerGroupServerError`](./src/openapi/errors/updatenetworkservergroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkServerGroupServerError`](./src/openapi/errors/deletenetworkservergroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkTransportZonesServerError`](./src/openapi/errors/getnetworktransportzonesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkTransportZoneServerError`](./src/openapi/errors/createnetworktransportzoneservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkTransportZoneServerError`](./src/openapi/errors/getnetworktransportzoneservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkTransportZoneServerError`](./src/openapi/errors/updatenetworktransportzoneservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkTransportZoneServerError`](./src/openapi/errors/deletenetworktransportzoneservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListNetworkServicesServerError`](./src/openapi/errors/listnetworkservicesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListNetworkPoolServersServerError`](./src/openapi/errors/listnetworkpoolserversservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateNetworkPoolServerServerError`](./src/openapi/errors/createnetworkpoolserverservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolServerServerError`](./src/openapi/errors/getnetworkpoolserverservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateNetworkPoolServerServerError`](./src/openapi/errors/updatenetworkpoolserverservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteNetworkPoolServerServerError`](./src/openapi/errors/deletenetworkpoolserverservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListNetworkPoolServerTypesServerError`](./src/openapi/errors/listnetworkpoolservertypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetNetworkPoolServerTypeServerError`](./src/openapi/errors/getnetworkpoolservertypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListSubnetTypesServerError`](./src/openapi/errors/listsubnettypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetSubnetTypeServerError`](./src/openapi/errors/getsubnettypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListSubnetsServerError`](./src/openapi/errors/listsubnetsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateSubnetServerError`](./src/openapi/errors/createsubnetservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetSubnetServerError`](./src/openapi/errors/getsubnetservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateSubnetServerError`](./src/openapi/errors/updatesubnetservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteSubnetServerError`](./src/openapi/errors/deletesubnetservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCodeRepositoriesServerError`](./src/openapi/errors/listcoderepositoriesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetOptionSourceDataServerError`](./src/openapi/errors/getoptionsourcedataservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListOptionValuesServerError`](./src/openapi/errors/listoptionvaluesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListOptionNetworkOptionsServerError`](./src/openapi/errors/listoptionnetworkoptionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListOptionZoneTypesOptionsServerError`](./src/openapi/errors/listoptionzonetypesoptionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListOptionAnsibleTowerInventoryOptionsServerError`](./src/openapi/errors/listoptionansibletowerinventoryoptionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListOptionAnsibleTowerJobTemplateOptionsServerError`](./src/openapi/errors/listoptionansibletowerjobtemplateoptionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListOptionChefServerOptionsServerError`](./src/openapi/errors/listoptionchefserveroptionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListOptionServiceNowWorkflowsOptionsServerError`](./src/openapi/errors/listoptionservicenowworkflowsoptionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`PingServerError`](./src/openapi/errors/pingservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListPluginsServerError`](./src/openapi/errors/listpluginsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`PluginCheckUpdatesServerError`](./src/openapi/errors/plugincheckupdatesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UploadPluginServerError`](./src/openapi/errors/uploadpluginservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetPluginServerError`](./src/openapi/errors/getpluginservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdatePluginServerError`](./src/openapi/errors/updatepluginservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemovePluginServerError`](./src/openapi/errors/removepluginservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RevertPluginServerError`](./src/openapi/errors/revertpluginservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpgradePluginServerError`](./src/openapi/errors/upgradepluginservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListPoliciesServerError`](./src/openapi/errors/listpoliciesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddPoliciesServerError`](./src/openapi/errors/addpoliciesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetPoliciesServerError`](./src/openapi/errors/getpoliciesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdatePoliciesServerError`](./src/openapi/errors/updatepoliciesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemovePoliciesServerError`](./src/openapi/errors/removepoliciesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListPoliciesGroupServerError`](./src/openapi/errors/listpoliciesgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddPoliciesGroupServerError`](./src/openapi/errors/addpoliciesgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetPoliciesGroupServerError`](./src/openapi/errors/getpoliciesgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdatePoliciesGroupServerError`](./src/openapi/errors/updatepoliciesgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemovePoliciesGroupServerError`](./src/openapi/errors/removepoliciesgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListPoliciesCloudServerError`](./src/openapi/errors/listpoliciescloudservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddPoliciesCloudServerError`](./src/openapi/errors/addpoliciescloudservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetPoliciesCloudServerError`](./src/openapi/errors/getpoliciescloudservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdatePoliciesCloudServerError`](./src/openapi/errors/updatepoliciescloudservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemovePoliciesCloudServerError`](./src/openapi/errors/removepoliciescloudservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListPolicyTypesServerError`](./src/openapi/errors/listpolicytypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetPolicyTypeServerError`](./src/openapi/errors/getpolicytypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListPriceSetsServerError`](./src/openapi/errors/listpricesetsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddPriceSetsServerError`](./src/openapi/errors/addpricesetsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetPriceSetsServerError`](./src/openapi/errors/getpricesetsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdatePriceSetsServerError`](./src/openapi/errors/updatepricesetsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeactivatePriceSetsServerError`](./src/openapi/errors/deactivatepricesetsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListPricesServerError`](./src/openapi/errors/listpricesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddPricesServerError`](./src/openapi/errors/addpricesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListPriceCurrenciesServerError`](./src/openapi/errors/listpricecurrenciesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetPricesServerError`](./src/openapi/errors/getpricesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdatePricesServerError`](./src/openapi/errors/updatepricesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeactivatePricesServerError`](./src/openapi/errors/deactivatepricesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListProvisionTypesServerError`](./src/openapi/errors/listprovisiontypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetProvisionTypesServerError`](./src/openapi/errors/getprovisiontypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListProvisioningLicenseTypesServerError`](./src/openapi/errors/listprovisioninglicensetypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListProvisioningLicensesServerError`](./src/openapi/errors/listprovisioninglicensesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddProvisioningLicenseServerError`](./src/openapi/errors/addprovisioninglicenseservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetProvisioningLicenseServerError`](./src/openapi/errors/getprovisioninglicenseservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateProvisioningLicenseServerError`](./src/openapi/errors/updateprovisioninglicenseservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveProvisioningLicenseServerError`](./src/openapi/errors/removeprovisioninglicenseservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetProvisioningLicenseReservationsServerError`](./src/openapi/errors/getprovisioninglicensereservationsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListProvisioningSettingsServerError`](./src/openapi/errors/listprovisioningsettingsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateProvisioningSettingsServerError`](./src/openapi/errors/updateprovisioningsettingsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListProvisioningSettingsTemplateTypesServerError`](./src/openapi/errors/listprovisioningsettingstemplatetypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetReportTypesServerError`](./src/openapi/errors/getreporttypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListReportsServerError`](./src/openapi/errors/listreportsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RunReportsServerError`](./src/openapi/errors/runreportsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetReportsServerError`](./src/openapi/errors/getreportsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveReportsServerError`](./src/openapi/errors/removereportsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DownloadReportsServerError`](./src/openapi/errors/downloadreportsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetResourcePoolGroupsServerError`](./src/openapi/errors/getresourcepoolgroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateResourcePoolGroupServerError`](./src/openapi/errors/createresourcepoolgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetresourcePoolGroupServerError`](./src/openapi/errors/getresourcepoolgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateResourcePoolGroupServerError`](./src/openapi/errors/updateresourcepoolgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteResourcePoolGroupServerError`](./src/openapi/errors/deleteresourcepoolgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListRolesServerError`](./src/openapi/errors/listrolesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddRolesServerError`](./src/openapi/errors/addrolesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListRolePersonasServerError`](./src/openapi/errors/listrolepersonasservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ValidateRoleServerError`](./src/openapi/errors/validateroleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetRoleServerError`](./src/openapi/errors/getroleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleServerError`](./src/openapi/errors/updateroleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteRoleServerError`](./src/openapi/errors/deleteroleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleBlueprintAccessServerError`](./src/openapi/errors/updateroleblueprintaccessservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleAppTemplateAccessServerError`](./src/openapi/errors/updateroleapptemplateaccessservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleCatalogItemTypeAccessServerError`](./src/openapi/errors/updaterolecatalogitemtypeaccessservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleCloudAccessServerError`](./src/openapi/errors/updaterolecloudaccessservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleGroupAccessServerError`](./src/openapi/errors/updaterolegroupaccessservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleInstanceTypeAccessServerError`](./src/openapi/errors/updateroleinstancetypeaccessservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleClusterTypeAccessServerError`](./src/openapi/errors/updateroleclustertypeaccessservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRolePermissionServerError`](./src/openapi/errors/updaterolepermissionservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRolePersonaAccessServerError`](./src/openapi/errors/updaterolepersonaaccessservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleReportTypeAccessServerError`](./src/openapi/errors/updaterolereporttypeaccessservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleTaskAccessServerError`](./src/openapi/errors/updateroletaskaccessservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleWorkflowAccessServerError`](./src/openapi/errors/updateroleworkflowaccessservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateRoleVDIPoolAccessServerError`](./src/openapi/errors/updaterolevdipoolaccessservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`SearchServerError`](./src/openapi/errors/searchservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListSecurityGroupsServerError`](./src/openapi/errors/listsecuritygroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddSecurityGroupsServerError`](./src/openapi/errors/addsecuritygroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetSecurityGroupsServerError`](./src/openapi/errors/getsecuritygroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateSecurityGroupsServerError`](./src/openapi/errors/updatesecuritygroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveSecurityGroupsServerError`](./src/openapi/errors/removesecuritygroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddSecurityGroupLocationsServerError`](./src/openapi/errors/addsecuritygrouplocationsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveSecurityGroupLocationsServerError`](./src/openapi/errors/removesecuritygrouplocationsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListSecurityGroupRulesServerError`](./src/openapi/errors/listsecuritygrouprulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddSecurityGroupRulesServerError`](./src/openapi/errors/addsecuritygrouprulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetSecurityGroupRulesServerError`](./src/openapi/errors/getsecuritygrouprulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateSecurityGroupRulesServerError`](./src/openapi/errors/updatesecuritygrouprulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveSecurityGroupRulesServerError`](./src/openapi/errors/removesecuritygrouprulesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListSecurityPackagesServerError`](./src/openapi/errors/listsecuritypackagesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddSecurityPackagesServerError`](./src/openapi/errors/addsecuritypackagesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetSecurityPackagesServerError`](./src/openapi/errors/getsecuritypackagesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateSecurityPackagesServerError`](./src/openapi/errors/updatesecuritypackagesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveSecurityPackagesServerError`](./src/openapi/errors/removesecuritypackagesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListSecurityScansServerError`](./src/openapi/errors/listsecurityscansservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetSecurityScansServerError`](./src/openapi/errors/getsecurityscansservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCatalogCartServerError`](./src/openapi/errors/listcatalogcartservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteCatalogCartServerError`](./src/openapi/errors/deletecatalogcartservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddCatalogCartItemServerError`](./src/openapi/errors/addcatalogcartitemservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteCatalogCartItemServerError`](./src/openapi/errors/deletecatalogcartitemservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddCatalogCartServerError`](./src/openapi/errors/addcatalogcartservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCatalogItemsServerError`](./src/openapi/errors/listcatalogitemsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCatalogItemServerError`](./src/openapi/errors/getcatalogitemservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteCatalogItemServerError`](./src/openapi/errors/deletecatalogitemservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddCatalogOrderServerError`](./src/openapi/errors/addcatalogorderservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCatalogTypesServerError`](./src/openapi/errors/listcatalogtypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCatalogTypeServerError`](./src/openapi/errors/getcatalogtypeservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListServicePlansServerError`](./src/openapi/errors/listserviceplansservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddServicePlansServerError`](./src/openapi/errors/addserviceplansservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetServicePlansServerError`](./src/openapi/errors/getserviceplansservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateServicePlansServerError`](./src/openapi/errors/updateserviceplansservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveServicePlansServerError`](./src/openapi/errors/removeserviceplansservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ActivateServicePlansServerError`](./src/openapi/errors/activateserviceplansservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeactivateServicePlansServerError`](./src/openapi/errors/deactivateserviceplansservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`SetupServerError`](./src/openapi/errors/setupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListCertificatesServerError`](./src/openapi/errors/listcertificatesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddCertificateServerError`](./src/openapi/errors/addcertificateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetCertificateServerError`](./src/openapi/errors/getcertificateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateCertificateServerError`](./src/openapi/errors/updatecertificateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteCertificateServerError`](./src/openapi/errors/deletecertificateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListStorageBucketsServerError`](./src/openapi/errors/liststoragebucketsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddStorageBucketsServerError`](./src/openapi/errors/addstoragebucketsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetStorageBucketsServerError`](./src/openapi/errors/getstoragebucketsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateStorageBucketsServerError`](./src/openapi/errors/updatestoragebucketsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveStorageBucketsServerError`](./src/openapi/errors/removestoragebucketsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListStorageServerTypesServerError`](./src/openapi/errors/liststorageservertypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetStorageServerTypesServerError`](./src/openapi/errors/getstorageservertypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListStorageServersServerError`](./src/openapi/errors/liststorageserversservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddStorageServersServerError`](./src/openapi/errors/addstorageserversservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetStorageServersServerError`](./src/openapi/errors/getstorageserversservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateStorageServersServerError`](./src/openapi/errors/updatestorageserversservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveStorageServersServerError`](./src/openapi/errors/removestorageserversservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListStorageVolumeTypesServerError`](./src/openapi/errors/liststoragevolumetypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetStorageVolumeTypesServerError`](./src/openapi/errors/getstoragevolumetypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListStorageVolumesServerError`](./src/openapi/errors/liststoragevolumesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddStorageVolumesServerError`](./src/openapi/errors/addstoragevolumesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListTenantsServerError`](./src/openapi/errors/listtenantsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddTenantServerError`](./src/openapi/errors/addtenantservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListTenantsAvailableRolesServerError`](./src/openapi/errors/listtenantsavailablerolesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListTenantAvailableRolesServerError`](./src/openapi/errors/listtenantavailablerolesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetTenantServerError`](./src/openapi/errors/gettenantservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateTenantServerError`](./src/openapi/errors/updatetenantservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveTenantServerError`](./src/openapi/errors/removetenantservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListTenantSubtenantGroupsServerError`](./src/openapi/errors/listtenantsubtenantgroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CreateTenantSubtenantGroupServerError`](./src/openapi/errors/createtenantsubtenantgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetTenantSubtenantGroupServerError`](./src/openapi/errors/gettenantsubtenantgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateTenantSubtenantGroupServerError`](./src/openapi/errors/updatetenantsubtenantgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveTenantSubtenantGroupServerError`](./src/openapi/errors/removetenantsubtenantgroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateTenantSubtenantGroupZonesServerError`](./src/openapi/errors/updatetenantsubtenantgroupzonesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListUsersTenantServerError`](./src/openapi/errors/listuserstenantservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddUserTenantServerError`](./src/openapi/errors/addusertenantservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetUserTenantServerError`](./src/openapi/errors/getusertenantservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateUserTenantServerError`](./src/openapi/errors/updateusertenantservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteUserTenantServerError`](./src/openapi/errors/deleteusertenantservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListTenantUsersAvailableRolesServerError`](./src/openapi/errors/listtenantusersavailablerolesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListTenantUserAvailableRolesServerError`](./src/openapi/errors/listtenantuseravailablerolesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetTenantUserPermissionsServerError`](./src/openapi/errors/gettenantuserpermissionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetTenantUserFeaturePermissionsServerError`](./src/openapi/errors/gettenantuserfeaturepermissionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListTenantSubtenantIdentitySourcesServerError`](./src/openapi/errors/listtenantsubtenantidentitysourcesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddSubtenantIdentitySourcesServerError`](./src/openapi/errors/addsubtenantidentitysourcesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListSupportBundlesServerError`](./src/openapi/errors/listsupportbundlesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GenerateSupportBundleServerError`](./src/openapi/errors/generatesupportbundleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetSupportBundleServerError`](./src/openapi/errors/getsupportbundleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveSupportBundleServerError`](./src/openapi/errors/removesupportbundleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DownloadSupportBundleServerError`](./src/openapi/errors/downloadsupportbundleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`CancelSupportBundleServerError`](./src/openapi/errors/cancelsupportbundleservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListSystemsServerError`](./src/openapi/errors/listsystemsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddSystemServerError`](./src/openapi/errors/addsystemservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddUninitializedSystemServerError`](./src/openapi/errors/adduninitializedsystemservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetSystemServerError`](./src/openapi/errors/getsystemservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateSystemServerError`](./src/openapi/errors/updatesystemservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveSystemServerError`](./src/openapi/errors/removesystemservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ValidateSystemServerError`](./src/openapi/errors/validatesystemservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`InitializeSystemServerError`](./src/openapi/errors/initializesystemservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListSystemComputeServerUpdatesServerError`](./src/openapi/errors/listsystemcomputeserverupdatesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteSystemComputeServerUpdateServerError`](./src/openapi/errors/executesystemcomputeserverupdateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListSystemStorageServerUpdatesServerError`](./src/openapi/errors/listsystemstorageserverupdatesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteSystemStorageServerUpdateServerError`](./src/openapi/errors/executesystemstorageserverupdateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListSystemNetworkServerUpdatesServerError`](./src/openapi/errors/listsystemnetworkserverupdatesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteSystemNetworkServerUpdateServerError`](./src/openapi/errors/executesystemnetworkserverupdateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListSystemClusterUpdatesServerError`](./src/openapi/errors/listsystemclusterupdatesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ExecuteSystemClusterUpdateServerError`](./src/openapi/errors/executesystemclusterupdateservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListSystemTypesServerError`](./src/openapi/errors/listsystemtypesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListSystemTypeLayoutsServerError`](./src/openapi/errors/listsystemtypelayoutsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListTokensServerError`](./src/openapi/errors/listtokensservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddTokenServerError`](./src/openapi/errors/addtokenservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`BulkDeleteTokensServerError`](./src/openapi/errors/bulkdeletetokensservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetTokenServerError`](./src/openapi/errors/gettokenservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteTokenServerError`](./src/openapi/errors/deletetokenservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListUsagesServerError`](./src/openapi/errors/listusagesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListUserGroupsServerError`](./src/openapi/errors/listusergroupsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddUserGroupServerError`](./src/openapi/errors/addusergroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetUserGroupServerError`](./src/openapi/errors/getusergroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateUserGroupServerError`](./src/openapi/errors/updateusergroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteUserGroupServerError`](./src/openapi/errors/deleteusergroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListUserSettingsServerError`](./src/openapi/errors/listusersettingsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateUserSettingsServerError`](./src/openapi/errors/updateusersettingsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateUserSettingsMultipartServerError`](./src/openapi/errors/updateusersettingsmultipartservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetUserSettingsAPIClientsServerError`](./src/openapi/errors/getusersettingsapiclientsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateUserSettingsAvatarServerError`](./src/openapi/errors/updateusersettingsavatarservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteUserSettingsAvatarServerError`](./src/openapi/errors/deleteusersettingsavatarservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteUserSettingsAccessTokenServerError`](./src/openapi/errors/deleteusersettingsaccesstokenservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateUserSettingsDesktopBackgroundServerError`](./src/openapi/errors/updateusersettingsdesktopbackgroundservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteUserSettingsDesktopBackgroundServerError`](./src/openapi/errors/deleteusersettingsdesktopbackgroundservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateUserSettingsAccessTokenServerError`](./src/openapi/errors/updateusersettingsaccesstokenservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListUsersServerError`](./src/openapi/errors/listusersservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddUserServerError`](./src/openapi/errors/adduserservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetUserServerError`](./src/openapi/errors/getuserservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateUserServerError`](./src/openapi/errors/updateuserservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`DeleteUserServerError`](./src/openapi/errors/deleteuserservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetUserPermissionsServerError`](./src/openapi/errors/getuserpermissionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetUserFeaturePermissionsServerError`](./src/openapi/errors/getuserfeaturepermissionsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListUserAvailableRolesServerError`](./src/openapi/errors/listuseravailablerolesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListUsersAvailableRolesServerError`](./src/openapi/errors/listusersavailablerolesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListVDIAppsServerError`](./src/openapi/errors/listvdiappsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddVDIAppsServerError`](./src/openapi/errors/addvdiappsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddVDIAppsMultipartServerError`](./src/openapi/errors/addvdiappsmultipartservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetVDIAppsServerError`](./src/openapi/errors/getvdiappsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateVDIAppsServerError`](./src/openapi/errors/updatevdiappsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateVDIAppsMultipartServerError`](./src/openapi/errors/updatevdiappsmultipartservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveVDIAppsServerError`](./src/openapi/errors/removevdiappsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListVDIGatewaysServerError`](./src/openapi/errors/listvdigatewaysservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddVDIGatewaysServerError`](./src/openapi/errors/addvdigatewaysservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetVDIGatewaysServerError`](./src/openapi/errors/getvdigatewaysservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateVDIGatewaysServerError`](./src/openapi/errors/updatevdigatewaysservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveVDIGatewaysServerError`](./src/openapi/errors/removevdigatewaysservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListVDIPoolsServerError`](./src/openapi/errors/listvdipoolsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddVDIPoolsServerError`](./src/openapi/errors/addvdipoolsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddVDIPoolsMultipartServerError`](./src/openapi/errors/addvdipoolsmultipartservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetVDIPoolsServerError`](./src/openapi/errors/getvdipoolsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateVDIPoolsServerError`](./src/openapi/errors/updatevdipoolsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateVDIPoolsMultipartServerError`](./src/openapi/errors/updatevdipoolsmultipartservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveVDIPoolsServerError`](./src/openapi/errors/removevdipoolsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListVDIAllocationsServerError`](./src/openapi/errors/listvdiallocationsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetVDIAllocationsServerError`](./src/openapi/errors/getvdiallocationsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListVdiServerError`](./src/openapi/errors/listvdiservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetVdiServerError`](./src/openapi/errors/getvdiservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddVdiAllocationServerError`](./src/openapi/errors/addvdiallocationservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListWhitelabelSettingsServerError`](./src/openapi/errors/listwhitelabelsettingsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateWhitelabelSettingsServerError`](./src/openapi/errors/updatewhitelabelsettingsservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateWhitelabelImagesServerError`](./src/openapi/errors/updatewhitelabelimagesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetWhitelabelImageServerError`](./src/openapi/errors/getwhitelabelimageservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveWhitelabelImageServerError`](./src/openapi/errors/removewhitelabelimageservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetWikiAppServerError`](./src/openapi/errors/getwikiappservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateWikiAppServerError`](./src/openapi/errors/updatewikiappservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetWikiClusterServerError`](./src/openapi/errors/getwikiclusterservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateWikiClusterServerError`](./src/openapi/errors/updatewikiclusterservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetWikiGroupServerError`](./src/openapi/errors/getwikigroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateWikiGroupServerError`](./src/openapi/errors/updatewikigroupservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetWikiInstanceServerError`](./src/openapi/errors/getwikiinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateWikiInstanceServerError`](./src/openapi/errors/updatewikiinstanceservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetWikiCloudServerError`](./src/openapi/errors/getwikicloudservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateWikiCloudServerError`](./src/openapi/errors/updatewikicloudservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetWikiCategoriesServerError`](./src/openapi/errors/getwikicategoriesservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ListWikiServerError`](./src/openapi/errors/listwikiservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`AddWikiServerError`](./src/openapi/errors/addwikiservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`GetWikiServerError`](./src/openapi/errors/getwikiservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`UpdateWikiServerError`](./src/openapi/errors/updatewikiservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`RemoveWikiServerError`](./src/openapi/errors/removewikiservererror.py): Error Codes. Status code `5XX`. Applicable to 1 of 1080 methods.*
* [`ResponseValidationError`](./src/openapi/errors/responsevalidationerror.py): Type mismatch between the response data and the expected Pydantic model. Provides access to the Pydantic validation error via the `cause` attribute.

</details>

\* Check [the method documentation](#available-resources-and-operations) to see if the error is applicable.
<!-- End Error Handling [errors] -->

<!-- Start Server Selection [server] -->
## Server Selection

### Server Variables

The default server `https://{serverURL}` contains variables and is set to `https://CHANGEME` by default. To override default values, the following parameters are available when initializing the SDK client instance:

| Variable    | Parameter                | Default      | Description |
| ----------- | ------------------------ | ------------ | ----------- |
| `serverURL` | `server_url_global: str` | `"CHANGEME"` |             |

#### Example

```python
from openapi import SDK


with SDK(
    server_idx=0,
    server_url_global="CHANGEME",
    bearer_auth="<YOUR_BEARER_TOKEN_HERE>",
) as sdk:

    res = sdk.activity.list_activity(max=25, offset=0, sort="name", order="asc", name="example", user_id=6, tenant_id=3, timeframe="month")

    # Handle response
    print(res)

```

### Override Server URL Per-Client

The default server can be overridden globally by passing a URL to the `server_url: str` optional parameter when initializing the SDK client instance. For example:
```python
from openapi import SDK


with SDK(
    server_url="https://CHANGEME",
    bearer_auth="<YOUR_BEARER_TOKEN_HERE>",
) as sdk:

    res = sdk.activity.list_activity(max=25, offset=0, sort="name", order="asc", name="example", user_id=6, tenant_id=3, timeframe="month")

    # Handle response
    print(res)

```
<!-- End Server Selection [server] -->

<!-- Start Custom HTTP Client [http-client] -->
## Custom HTTP Client

The Python SDK makes API calls using the [httpx](https://www.python-httpx.org/) HTTP library.  In order to provide a convenient way to configure timeouts, cookies, proxies, custom headers, and other low-level configuration, you can initialize the SDK client with your own HTTP client instance.
Depending on whether you are using the sync or async version of the SDK, you can pass an instance of `HttpClient` or `AsyncHttpClient` respectively, which are Protocol's ensuring that the client has the necessary methods to make API calls.
This allows you to wrap the client with your own custom logic, such as adding custom headers, logging, or error handling, or you can just pass an instance of `httpx.Client` or `httpx.AsyncClient` directly.

For example, you could specify a header for every request that this sdk makes as follows:
```python
from openapi import SDK
import httpx

http_client = httpx.Client(headers={"x-custom-header": "someValue"})
s = SDK(client=http_client)
```

or you could wrap the client with your own custom logic:
```python
from openapi import SDK
from openapi.httpclient import AsyncHttpClient
import httpx

class CustomClient(AsyncHttpClient):
    client: AsyncHttpClient

    def __init__(self, client: AsyncHttpClient):
        self.client = client

    async def send(
        self,
        request: httpx.Request,
        *,
        stream: bool = False,
        auth: Union[
            httpx._types.AuthTypes, httpx._client.UseClientDefault, None
        ] = httpx.USE_CLIENT_DEFAULT,
        follow_redirects: Union[
            bool, httpx._client.UseClientDefault
        ] = httpx.USE_CLIENT_DEFAULT,
    ) -> httpx.Response:
        request.headers["Client-Level-Header"] = "added by client"

        return await self.client.send(
            request, stream=stream, auth=auth, follow_redirects=follow_redirects
        )

    def build_request(
        self,
        method: str,
        url: httpx._types.URLTypes,
        *,
        content: Optional[httpx._types.RequestContent] = None,
        data: Optional[httpx._types.RequestData] = None,
        files: Optional[httpx._types.RequestFiles] = None,
        json: Optional[Any] = None,
        params: Optional[httpx._types.QueryParamTypes] = None,
        headers: Optional[httpx._types.HeaderTypes] = None,
        cookies: Optional[httpx._types.CookieTypes] = None,
        timeout: Union[
            httpx._types.TimeoutTypes, httpx._client.UseClientDefault
        ] = httpx.USE_CLIENT_DEFAULT,
        extensions: Optional[httpx._types.RequestExtensions] = None,
    ) -> httpx.Request:
        return self.client.build_request(
            method,
            url,
            content=content,
            data=data,
            files=files,
            json=json,
            params=params,
            headers=headers,
            cookies=cookies,
            timeout=timeout,
            extensions=extensions,
        )

s = SDK(async_client=CustomClient(httpx.AsyncClient()))
```
### httpx2 (Pydantic's httpx fork)

[httpx2](https://httpx2.pydantic.dev/) is Pydantic's maintained fork of `httpx`. To run this SDK on httpx2, call `alias_httpx()` at your program's entry point, before importing the SDK, so every `import httpx` — including the ones inside the SDK — resolves to `httpx2`:
```python
import httpx2

httpx2.alias_httpx()

from openapi import SDK

s = SDK()
```

An SDK can also be generated against httpx2 directly, so it depends on the fork instead of `httpx`, by setting `python.httpClientLibrary: httpx2` in `gen.yaml`.
<!-- End Custom HTTP Client [http-client] -->

<!-- Start Resource Management [resource-management] -->
## Resource Management

The `SDK` class implements the context manager protocol and registers a finalizer function to close the underlying sync and async HTTPX clients it uses under the hood. This will close HTTP connections, release memory and free up other resources held by the SDK. In short-lived Python programs and notebooks that make a few SDK method calls, resource management may not be a concern. However, in longer-lived programs, it is beneficial to create a single SDK instance via a [context manager][context-manager] and reuse it across the application.

[context-manager]: https://docs.python.org/3/reference/datamodel.html#context-managers

```python
from openapi import SDK
def main():

    with SDK(
        bearer_auth="<YOUR_BEARER_TOKEN_HERE>",
    ) as sdk:
        # Rest of application here...


# Or when using async:
async def amain():

    async with SDK(
        bearer_auth="<YOUR_BEARER_TOKEN_HERE>",
    ) as sdk:
        # Rest of application here...
```
<!-- End Resource Management [resource-management] -->

<!-- Start Debugging [debug] -->
## Debugging

You can setup your SDK to emit debug logs for SDK requests and responses.

You can pass your own logger class directly into your SDK.
```python
from openapi import SDK
import logging

logging.basicConfig(level=logging.DEBUG)
s = SDK(debug_logger=logging.getLogger("openapi"))
```
<!-- End Debugging [debug] -->

<!-- Placeholder for Future Speakeasy SDK Sections -->

# Development

## Maturity

This SDK is in beta, and there may be breaking changes between versions without a major version update. Therefore, we recommend pinning usage
to a specific package version. This way, you can install the same version each time without breaking changes unless you are intentionally
looking for the latest version.

## Contributions

While we value open-source contributions to this SDK, this library is generated programmatically. Any manual changes added to internal files will be overwritten on the next generation. 
We look forward to hearing your feedback. Feel free to open a PR or an issue with a proof of concept and we'll do our best to include it in a future release. 

### SDK Created by [Speakeasy](https://www.speakeasy.com/?utm_source=openapi&utm_campaign=python)
