# Developer entry points for the hpe.morpheus collection, mirroring the
# Terraform provider's Makefile: `make test` runs everything against the
# appliance configured in the environment, `make sweep` removes leftovers.
#
# Toolchain: all targets run through a virtualenv this Makefile manages
# (VENV, default .venv) holding ansible-core, the vendored Morpheus SDK and
# the test requirements, so results do not depend on whatever ansible or
# python happens to be installed globally -- ansible-test always runs pytest
# and the modules with the interpreter it was installed into. `make deps`
# (re)creates it; it is created automatically when missing.
#
# Layout: ansible-test needs the collection at
# <root>/ansible_collections/hpe/morpheus and only passes a fixed set of
# environment variables through to the plays. `layout` rsyncs the source into
# BUILD_DIR in that structure and `integration` renders the environment into
# integration_config.yml there (scripts/integration-config.sh lists the
# variables), so credentials never land in the source tree. BUILD_DIR lives
# outside the repository: inside it ansible-test would list files with
# `git ls-files` and see nothing in an ignored directory. Results (junit,
# coverage) are written below it under tests/output/.
#
#   make deps                 create VENV with the SDK and test requirements
#   make sanity               ansible-test sanity
#   make units                ansible-test units
#   make integration          ansible-test integration (TARGETS=user ...)
#                             PHASES=create,update runs only those phases of a target;
#                             KEEP=1 leaves the created objects on the appliance for
#                             manual inspection (then `make sweep` to remove them)
#   make test                 all of the above
#   make pyright / make lint  static type checking (pyright) of the collection's code
#   make sweep                delete ansible-test-* objects left on the appliance
#   make clean                remove BUILD_DIR and caches (VENV is kept; make distclean removes it)
#
# Variables: PYTHON (interpreter used to create VENV, default python3; the
# SDK needs >= 3.10), VENV, TARGETS (integration targets, default: every
# target), PHASES, KEEP, MORPHEUS_TEST_PREFIX (name prefix of the objects the
# tests create and `sweep` removes, default ansible-test), ANSIBLE_TEST_ARGS
# (extra flags), BUILD_DIR.
#
# The collection supports ansible-core >= 2.17 (meta/runtime.yml); the
# developer toolchain installed here needs >= 2.19, whose
# ansible.module_utils.testing the unit tests use.

PYTHON            ?= python3
VENV              ?= .venv
# Absolute: the ansible-test targets cd into BUILD_DIR.
VENV_ABS          := $(abspath $(VENV))
# Relative to the collection root when VENV lives inside it (rsync and find
# anchor their patterns there); unchanged when it lives elsewhere.
VENV_REL          := $(patsubst $(abspath .)/%,%,$(VENV_ABS))
VENV_BIN          := $(VENV_ABS)/bin
VENV_PYTHON       := $(VENV_BIN)/python
ANSIBLE_TEST      ?= $(VENV_BIN)/ansible-test
ANSIBLE_PLAYBOOK  ?= $(VENV_BIN)/ansible-playbook
ANSIBLE_TEST_ARGS ?=
PHASES            ?=
KEEP              ?=
MORPHEUS_TEST_PREFIX ?=
# Evaluated when used, i.e. after VENV exists.
PYTHON_VERSION     = $(shell $(VENV_PYTHON) -c 'import sys; print("%d.%d" % sys.version_info[:2])')

CHECKOUT_ID       := $(shell pwd | shasum | cut -c1-8)
BUILD_DIR         ?= $(patsubst %/,%,$(or $(TMPDIR),/tmp))/hpe-morpheus-ansible-test-$(CHECKOUT_ID)
COLLECTION_DIR    := $(BUILD_DIR)/ansible_collections/hpe/morpheus
CONFIG            := tests/integration/integration_config.yml
TARGETS           ?= $(filter-out setup_morpheus,$(notdir $(wildcard tests/integration/targets/*)))

VENV_STAMP        := $(VENV)/.hpe-morpheus-deps
SDK_SOURCES       := $(shell find plugins/module_utils/sdk/src -name '*.py' 2>/dev/null) plugins/module_utils/sdk/pyproject.toml

.PHONY: deps layout sanity units integration test pyright lint sweep clean distclean where

deps: $(VENV_STAMP)

# Rebuilt when the SDK sources or the requirements change. Besides the
# packages, an ansible_collections/hpe/morpheus symlink layout is created
# under VENV and added to the interpreter's path (.pth), so that pyright and
# a plain `pytest tests/unit` resolve the collection's own imports.
$(VENV_STAMP): $(SDK_SOURCES) tests/unit/requirements.txt tests/integration/requirements.txt pyrightconfig.json
	test -x $(VENV_PYTHON) || $(PYTHON) -m venv $(VENV)
	$(VENV_PYTHON) -m pip install --quiet --disable-pip-version-check --upgrade pip
	$(VENV_PYTHON) -m pip install --quiet --disable-pip-version-check \
		'ansible-core>=2.19' 'pytest>=8' pyright ./plugins/module_utils/sdk \
		-r tests/unit/requirements.txt -r tests/integration/requirements.txt
	mkdir -p $(VENV_ABS)/collections/ansible_collections/hpe
	ln -sfn $(abspath .) $(VENV_ABS)/collections/ansible_collections/hpe/morpheus
	echo "$(VENV_ABS)/collections" > "$$($(VENV_PYTHON) -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')/hpe_morpheus_collection.pth"
	@touch $@

layout:
	@mkdir -p $(COLLECTION_DIR)
	@rsync -a --delete \
		--exclude '.git' --exclude '/$(VENV_REL)' --exclude '__pycache__' --exclude '*.pyc' \
		--exclude '/tests/output' --exclude '/$(CONFIG)' \
		--exclude '/plugins/module_utils/sdk/.speakeasy' \
		./ $(COLLECTION_DIR)/

# --requirements lets ansible-test install its own tooling (pylint, pytest,
# pytest-xdist, ...) into VENV on first use. The vendored Speakeasy SDK
# (plugins/module_utils/sdk) is a standalone Python package -- absolute
# imports, asserts, its own style -- and is excluded from sanity; the
# collection's own code is what the checks apply to.
sanity: deps layout
	cd $(COLLECTION_DIR) && $(ANSIBLE_TEST) sanity --requirements --python $(PYTHON_VERSION) \
		--exclude plugins/module_utils/sdk/ $(ANSIBLE_TEST_ARGS)

units: deps layout
	cd $(COLLECTION_DIR) && $(ANSIBLE_TEST) units --requirements --python $(PYTHON_VERSION) $(ANSIBLE_TEST_ARGS)

# Renders the environment (or copies a hand-written integration_config.yml)
# into the build copy, then runs the targets against the appliance.
integration: deps layout
	@MORPHEUS_TEST_PHASES="$(PHASES)" MORPHEUS_TEST_KEEP="$(KEEP)" MORPHEUS_TEST_PREFIX="$(MORPHEUS_TEST_PREFIX)" \
		scripts/integration-config.sh $(COLLECTION_DIR)/$(CONFIG) $(CONFIG)
	cd $(COLLECTION_DIR) && $(ANSIBLE_TEST) integration --requirements --local --python $(PYTHON_VERSION) \
		$(ANSIBLE_TEST_ARGS) $(TARGETS)

test: sanity units integration

# Static type checking of the collection's own Python (pyrightconfig.json
# excludes the vendored SDK). Not part of `make test`; run it as `make lint`.
pyright: deps
	$(VENV_BIN)/pyright

lint: pyright

# Deletes objects named with the test prefix that a failed run left behind
# (the Terraform provider's `make sweep`). Runs outside ansible-test, so the
# module interpreter is pinned to VENV explicitly (ansible-test does that
# itself for the integration targets). Collection, roles and playbook all
# come from the build copy, the same snapshot `integration` runs.
sweep: deps layout
	@MORPHEUS_TEST_PREFIX="$(MORPHEUS_TEST_PREFIX)" scripts/integration-config.sh $(BUILD_DIR)/sweep_config.yml $(CONFIG)
	ANSIBLE_COLLECTIONS_PATH=$(BUILD_DIR) ANSIBLE_ROLES_PATH=$(COLLECTION_DIR)/tests/integration/targets \
		$(ANSIBLE_PLAYBOOK) -i localhost, -c local -e ansible_python_interpreter=$(VENV_PYTHON) \
		-e @$(BUILD_DIR)/sweep_config.yml $(COLLECTION_DIR)/tests/integration/sweep.yml

clean:
	rm -rf "$(BUILD_DIR)" tests/output
	find . -path ./$(VENV_REL) -prune -o -name __pycache__ -type d -print -prune | xargs rm -rf

distclean: clean
	rm -rf $(VENV)

# Print where the build copy and results live.
where:
	@echo "$(COLLECTION_DIR)"
