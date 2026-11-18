#!/usr/bin/env bash
# Render tests/integration/integration_config.yml from the environment.
#
# Mirrors the Terraform provider's acceptance-test configuration: the same
# appliance details are read from the environment and the tests run against
# them. ansible-test only passes a fixed set of variables through to the
# plays, so the environment is bridged into integration_config.yml instead
# of being read by the plays directly.
#
# Both spellings are accepted, the collection's first, so that one exported
# environment serves the Terraform provider and this collection:
#
#   MORPHEUS_API_URL               TF_VAR_testacc_morpheus_url
#   MORPHEUS_API_TOKEN             TF_VAR_testacc_morpheus_access_token
#   MORPHEUS_API_USERNAME          TF_VAR_testacc_morpheus_username
#   MORPHEUS_API_PASSWORD          TF_VAR_testacc_morpheus_password
#   MORPHEUS_API_TENANT_SUBDOMAIN  (no Terraform equivalent)
#   MORPHEUS_API_VALIDATE_CERTS    TF_VAR_testacc_morpheus_insecure (inverted)
#   MORPHEUS_TEST_CAPABILITIES     TF_ACC_CAPABILITIES   (default: all)
#   MORPHEUS_TEST_PHASES           comma-separated phases of a target to run (default: all)
#   MORPHEUS_TEST_KEEP             1/true leaves created objects on the appliance (default: clean up)
#   MORPHEUS_TEST_PREFIX           name prefix of the objects the tests create (default: ansible-test)
#   MORPHEUS_TEST_IMAGE_STORAGE_BUCKET  TF_VAR_testacc_morpheus_image_storage_bucket
#                                  storage bucket the image tests upload to (default: Local Storage)
#   MORPHEUS_TEST_LICENSE_KEY      TF_VAR_testacc_morpheus_license_key
#                                  the appliance's licence key, for the license target (which is
#                                  skipped without it; a secret, written only into the 0600 config)
#   MORPHEUS_TEST_HVM_<NAME>       TF_VAR_testacc_morpheus_hvm_<name>
#                                  the HVM fixture the instance tests provision against, by name
#                                  (testhelpers/hvm_fixture.go in the provider): CLOUD_NAME,
#                                  CLUSTER_NAME, NETWORK_NAME, DATASTORE_NAME, LAYOUT_NAME,
#                                  LAYOUT_VERSION, PLAN_NAME, IMAGE_NAME, AFFINITY_GROUP_NAME,
#                                  GROWING_IMAGE_NAME, NO_AGENT, OTHER_CLUSTER_NAME,
#                                  POOLLESS_NETWORK_NAME; plus RESIZE_PLAN_NAME (collection only,
#                                  default "1 CPU, 2GB Memory", the plan the provider hardcodes)
#                                  and DATA_FIRST (collection only; true also provisions an
#                                  instance whose task lists a data volume before the root volume,
#                                  which the appliance takes tens of minutes over)
#   MORPHEUS_TEST_CLUSTER_<NAME>   (no Terraform equivalent: the provider's cluster tests hardcode them)
#                                  what the cluster target builds an HVM cluster from, by name: HOSTS
#                                  (comma-separated IP addresses), CLOUD_NAME, GROUP_NAME, LAYOUT_NAME,
#                                  KEY_PAIR_NAME, SSH_USERNAME, PLAN_NAME, MANAGEMENT_INTERFACE,
#                                  COMPUTE_INTERFACE_NAME, OVERLAY_INTERFACE_NAME, SSH_PASSWORD (the
#                                  hosts' own; a secret, written only into the 0600 config), and
#                                  GENERIC=false to leave out its second build (the target's
#                                  defaults/main.yml says which are required)
#   MORPHEUS_TEST_AFFINITY_CLUSTER_NAME   (the provider takes TF_VAR_testacc_morpheus_affinity_cluster_id, an id)
#                                  the existing HVM cluster the cluster_affinity_group target puts its
#                                  groups on, by name (unset: the target skips)
#   MORPHEUS_TEST_AFFINITY_SERVER_NAMES   (the provider: TF_VAR_testacc_morpheus_affinity_member_server_id[_2])
#                                  comma-separated names of compute servers on that cluster for the
#                                  membership steps (optional before Morpheus 9.1, which refuses a group
#                                  with no members; see the target's defaults/main.yml)
#   MORPHEUS_TEST_AFFINITY_CLOUD_NAME, _POOL_NAME   (the provider: TF_VAR_testacc_morpheus_affinity_cloud_id, _pool_id)
#                                  the existing VMware cloud the cloud_affinity_group target puts its
#                                  groups on and a resource pool of type Cluster on it, by name (either
#                                  unset: the target skips)
#   MORPHEUS_TEST_AFFINITY_CLOUD_SERVER_NAMES   comma-separated names of compute servers on that cloud for
#                                  the membership steps (optional before Morpheus 9.1, as above)
#   MORPHEUS_TEST_IPAM_<NAME>      TF_ACC_IPAM_<NAME>
#                                  a reachable IPAM service the network_pool_server target creates
#                                  against: TYPE (type code), URL, USERNAME, PASSWORD (a secret),
#                                  APP_ID (phpIPAM only); unset: the target skips
#   MORPHEUS_TEST_PHPIPAM_<NAME>   TF_ACC_PHPIPAM_<NAME>
#                                  a reachable phpIPAM service for the target's phpIPAM steps: URL,
#                                  APP_ID, USERNAME, PASSWORD, and optionally APP_ID_2 (a second
#                                  application, for the app_id change); unset: those steps skip
#   MORPHEUS_API_HTTPTRACE         passed through to the modules as exported: API request/response
#   MORPHEUS_API_HTTPTRACE_SHOW_SECRETS   tracing (on whenever set, as the provider), its redaction
#   MORPHEUS_API_HTTPTRACE_PRETTY_PRINT   switch, and indented JSON bodies (on whenever set)
#
# A token takes precedence: when one is set, the username, password and
# tenant subdomain are left out of the configuration (the module treats a
# token and a username as mutually exclusive).
#
# Usage: integration-config.sh OUTPUT [FALLBACK]
#   Writes OUTPUT from the environment. When the environment is not
#   configured and FALLBACK exists (a hand-written integration_config.yml),
#   FALLBACK is copied instead, with the MORPHEUS_TEST_* knobs appended.
#   Otherwise prints the variables above and exits 1.

set -euo pipefail

# The output holds credentials: readable by the current user only.
umask 077

output=${1:?usage: integration-config.sh OUTPUT [FALLBACK]}
fallback=${2:-}

url=${MORPHEUS_API_URL:-${TF_VAR_testacc_morpheus_url:-}}
token=${MORPHEUS_API_TOKEN:-${TF_VAR_testacc_morpheus_access_token:-}}
username=${MORPHEUS_API_USERNAME:-${TF_VAR_testacc_morpheus_username:-}}
password=${MORPHEUS_API_PASSWORD:-${TF_VAR_testacc_morpheus_password:-}}
subdomain=${MORPHEUS_API_TENANT_SUBDOMAIN:-}
capabilities=${MORPHEUS_TEST_CAPABILITIES:-${TF_ACC_CAPABILITIES:-all}}
phases=${MORPHEUS_TEST_PHASES:-}
prefix=${MORPHEUS_TEST_PREFIX:-}
image_bucket=${MORPHEUS_TEST_IMAGE_STORAGE_BUCKET:-${TF_VAR_testacc_morpheus_image_storage_bucket:-}}
license_key=${MORPHEUS_TEST_LICENSE_KEY:-${TF_VAR_testacc_morpheus_license_key:-}}
keep=false
case "${MORPHEUS_TEST_KEEP:-}" in
  1|true|TRUE|True|yes|YES|Yes) keep=true ;;
esac

if [[ -n $token ]]; then
  username=""
  password=""
  subdomain=""
fi

# validate_certs: the collection variable wins; otherwise invert the
# provider's "insecure"; otherwise verify.
validate_certs=true
case "${MORPHEUS_API_VALIDATE_CERTS:-}" in
  "") case "${TF_VAR_testacc_morpheus_insecure:-}" in
        1|true|TRUE|True|yes|YES|Yes) validate_certs=false ;;
      esac ;;
  0|false|FALSE|False|no|NO|No) validate_certs=false ;;
esac

# Single-quoted YAML scalars; a literal ' is doubled.
yaml() {
  local value=$1
  value=${value//\'/\'\'}
  printf "'%s'" "$value"
}

# Comma-separated list -> YAML flow sequence of quoted scalars.
yaml_list() {
  local out="" item
  IFS=',' read -ra items <<< "$1"
  for item in "${items[@]}"; do
    item=${item// /}
    [[ -n $item ]] && out+="$( [[ -n $out ]] && printf ', ' )$(yaml "$item")"
  done
  printf '[%s]' "$out"
}

# The MORPHEUS_TEST_* knobs; appended to both the rendered and the copied config.
test_knobs() {
  echo "morpheus_test_keep: $keep"
  if [[ -n $phases ]]; then
    echo "morpheus_test_phases: $(yaml_list "$phases")"
  fi
  if [[ -n $prefix ]]; then
    echo "morpheus_test_prefix: $(yaml "$prefix")"
  fi
  if [[ -n $image_bucket ]]; then
    echo "morpheus_test_image_storage_bucket: $(yaml "$image_bucket")"
  fi
  if [[ -n $license_key ]]; then
    echo "morpheus_test_license_key: $(yaml "$license_key")"
  fi
  hvm_fixture
  cluster_fixture
  affinity_fixture
  ipam_fixture
  test_environment
}

# The reachable IPAM services of the network_pool_server target, as
# morpheus_test_ipam_<name> and morpheus_test_phpipam_<name>; only the
# variables that are set, so the target's defaults (unset: skip) apply to
# the rest. Fallbacks are the provider's TF_ACC_IPAM_* / TF_ACC_PHPIPAM_*
# (testhelpers/ipam_fixture.go, networkpoolserver/resource_test.go).
ipam_fixture() {
  local kind name upper collection terraform value
  for kind in ipam phpipam; do
    for name in type url username password app_id app_id_2; do
      [[ $kind == ipam && $name == app_id_2 ]] && continue
      [[ $kind == phpipam && $name == type ]] && continue
      upper=$(printf '%s_%s' "$kind" "$name" | tr '[:lower:]' '[:upper:]')
      collection=MORPHEUS_TEST_$upper
      terraform=TF_ACC_$upper
      value=${!collection:-${!terraform:-}}
      if [[ -n $value ]]; then
        echo "morpheus_test_${kind}_$name: $(yaml "$value")"
      fi
    done
  done
}

# The HVM fixture of the instance target, as morpheus_test_hvm_<name>; only
# the variables that are set, so the target's defaults (unset: skip) apply
# to the rest.
hvm_fixture() {
  local name upper collection terraform value
  for name in cloud_name cluster_name network_name datastore_name layout_name layout_version \
      plan_name image_name affinity_group_name growing_image_name no_agent other_cluster_name \
      poolless_network_name resize_plan_name data_first; do
    upper=$(printf '%s' "$name" | tr '[:lower:]' '[:upper:]')
    collection=MORPHEUS_TEST_HVM_$upper
    terraform=TF_VAR_testacc_morpheus_hvm_$name
    value=${!collection:-${!terraform:-}}
    if [[ -n $value ]]; then
      echo "morpheus_test_hvm_$name: $(yaml "$value")"
    fi
  done
}

# The fixture of the cluster target, as morpheus_test_cluster_<name>; only
# the variables that are set, so the target's defaults (unset: skip) apply
# to the rest.
cluster_fixture() {
  local name variable
  for name in hosts cloud_name group_name layout_name key_pair_name ssh_username plan_name \
      management_interface compute_interface_name overlay_interface_name ssh_password generic; do
    variable=MORPHEUS_TEST_CLUSTER_$(printf '%s' "$name" | tr '[:lower:]' '[:upper:]')
    if [[ -n ${!variable:-} ]]; then
      echo "morpheus_test_cluster_$name: $(yaml "${!variable}")"
    fi
  done
}

# The fixtures of the cluster_affinity_group and cloud_affinity_group
# targets, the same way. The provider's tests take the cluster, the cloud,
# the pool and the servers by id; names resolve on any appliance, so there
# is no fallback to its TF_VAR_* ids.
affinity_fixture() {
  local name variable
  for name in cluster_name server_names cloud_name pool_name cloud_server_names; do
    variable=MORPHEUS_TEST_AFFINITY_$(printf '%s' "$name" | tr '[:lower:]' '[:upper:]')
    if [[ -n ${!variable:-} ]]; then
      echo "morpheus_test_affinity_$name: $(yaml "${!variable}")"
    fi
  done
}

# Environment the targets set on their module tasks (ansible-test passes only
# a fixed set of variables through): the API tracing switches, exactly as
# exported. MORPHEUS_API_HTTPTRACE and the pretty-print flag turn on by their
# presence, even empty, so they are passed through whenever set at all.
test_environment() {
  local entries=""
  for name in MORPHEUS_API_HTTPTRACE MORPHEUS_API_HTTPTRACE_SHOW_SECRETS MORPHEUS_API_HTTPTRACE_PRETTY_PRINT; do
    if [[ -n ${!name+set} ]]; then
      entries+="$( [[ -n $entries ]] && printf ', ' )$name: $(yaml "${!name}")"
    fi
  done
  echo "morpheus_test_environment: {$entries}"
}

configured=1
if [[ -z $url ]] || { [[ -z $token ]] && { [[ -z $username ]] || [[ -z $password ]]; }; }; then
  configured=0
fi

if (( ! configured )); then
  if [[ -n $fallback && -f $fallback ]]; then
    knobs=$(test_knobs)
    {
      # The knobs appended below take precedence over the same keys in the
      # fallback, so those keys are dropped from the copy (with any
      # block-style continuation lines): the template carries
      # morpheus_test_environment, and a file this script rendered carries
      # them all, and yamllint (make sanity, which scans the build copy)
      # rejects duplicate keys. Knobs the environment does not set are not
      # emitted, so a hand-written value for them survives.
      #
      # Only a line that starts a new top-level entry ends a dropped block.
      # Indented lines and "- " items are its content; blank and
      # comment-only lines are not structure in YAML (a block scalar may
      # hold a blank line, a comment may sit at column 0 inside a block
      # mapping), so they cannot end it either -- were they to, the lines
      # after them would reach the copy without their key, where YAML
      # either rejects them or folds them into the preceding scalar.
      awk -v keys="$(printf '%s\n' "$knobs" | sed -nE 's/^([A-Za-z_]+):.*/\1/p' | paste -sd '|' -)" '
        BEGIN { re = "^(" keys "):" }
        $0 ~ re { skip = 1; next }
        skip && /^([[:space:]#-]|$)/ { next }
        { skip = 0; print }
      ' "$fallback"
      echo
      echo "# Appended by scripts/integration-config.sh from MORPHEUS_TEST_*."
      printf '%s\n' "$knobs"
    } > "$output"
    echo "integration config: using $fallback (environment not configured)" >&2
    exit 0
  fi

  cat >&2 <<'EOF'
The Morpheus appliance for the integration tests is not configured.

Export the collection's variables:

  export MORPHEUS_API_URL=https://morpheus.example.com
  export MORPHEUS_API_TOKEN=...                 # or MORPHEUS_API_USERNAME + MORPHEUS_API_PASSWORD
  export MORPHEUS_API_VALIDATE_CERTS=false      # optional
  export MORPHEUS_TEST_CAPABILITIES=all         # optional, default "all"

or the Terraform provider's acceptance-test variables, which are accepted as
fallbacks (TF_VAR_testacc_morpheus_url, TF_VAR_testacc_morpheus_access_token,
TF_VAR_testacc_morpheus_username, TF_VAR_testacc_morpheus_password,
TF_VAR_testacc_morpheus_insecure, TF_ACC_CAPABILITIES), or write
tests/integration/integration_config.yml (see integration_config.yml.template).
EOF
  exit 1
fi

{
  echo "# Generated by scripts/integration-config.sh from the environment; do not commit."
  echo "morpheus_api_url: $(yaml "$url")"
  echo "morpheus_api_token: $(yaml "$token")"
  echo "morpheus_api_username: $(yaml "$username")"
  echo "morpheus_api_password: $(yaml "$password")"
  echo "morpheus_api_tenant_subdomain: $(yaml "$subdomain")"
  echo "morpheus_validate_certs: $validate_certs"
  echo "morpheus_test_capabilities: $(yaml_list "$capabilities")"
  test_knobs
} > "$output"

echo "integration config: written to $output for $url" >&2
