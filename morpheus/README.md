# hpe.morpheus

Ansible collection for managing HPE Morpheus resources from the Ansible
controller through the Morpheus REST API.

| Module | Purpose |
|---|---|
| `hpe.morpheus.user` | Create, update or delete a Morpheus user |

## Requirements

- ansible-core >= 2.17
- Python >= 3.10 on the controller, with the Morpheus Python SDK that ships
  inside the collection installed into it (see below). The SDK depends on
  `httpx` and `pydantic` >= 2.

## Installation

Build and install the collection from this directory (the collection root),
then install the SDK it carries into the Python that runs your modules:

```bash
ansible-galaxy collection build .
ansible-galaxy collection install hpe-morpheus-*.tar.gz
pip install ~/.ansible/collections/ansible_collections/hpe/morpheus/plugins/module_utils/sdk
```

The SDK cannot be bundled into the module payload: Ansible only ships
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
    - name: Ensure an operator user exists
      hpe.morpheus.user:
        username: jdoe
        email: jdoe@example.com
        password: "{{ jdoe_initial_password }}"
        require_password_change: true
        role_ids:
          - 3
```

`ansible-doc hpe.morpheus.user` documents the module's arguments and return
values.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) for the layout of the collection, how
the schemas are generated, how to write a module and how to run the tests.
