# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""scripts/ansible-cfg.py: the result format `make integration` writes for ansible-test.

The file it manages is the build copy's tests/integration/integration.cfg,
which outlives a run, so the one property that matters most is that a
setting written for one run does not carry over into the next: with nothing
asked for, the script removes what it wrote earlier -- and the file, when it
created it -- while a committed integration.cfg is only ever amended.
"""

from __future__ import annotations

import importlib.util
import pathlib
from typing import Any, List

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "ansible-cfg.py"
SPEC = importlib.util.spec_from_file_location("ansible_cfg", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
ansible_cfg: Any = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ansible_cfg)

RESULT_FORMAT_ENV = ansible_cfg.RESULT_FORMAT_ENV
PRETTY_PRINT_ENV = ansible_cfg.PRETTY_PRINT_ENV

COMMITTED = "[defaults]\nhost_key_checking = False\n\n[inventory]\nenable_plugins = yaml\n"


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(RESULT_FORMAT_ENV, raising=False)
    monkeypatch.delenv(PRETTY_PRINT_ENV, raising=False)


@pytest.fixture
def config(tmp_path: pathlib.Path) -> pathlib.Path:
    return tmp_path / "integration.cfg"


def run(config: pathlib.Path) -> int:
    return ansible_cfg.main(["ansible-cfg.py", str(config)])


def lines(config: pathlib.Path) -> List[str]:
    return config.read_text().splitlines()


class TestWantedFormat:
    def test_nothing_set_writes_nothing(self, config):
        assert run(config) == 0
        assert not config.exists()

    def test_tracing_alone_writes_nothing(self, config, monkeypatch):
        """MORPHEUS_API_HTTPTRACE does not change the rendering, as it does not for ansible-playbook."""
        monkeypatch.setenv("MORPHEUS_API_HTTPTRACE", "1")

        assert run(config) == 0
        assert not config.exists()

    @pytest.mark.parametrize("value", ["1", "", "false"])
    def test_pretty_print_by_presence_means_yaml(self, config, monkeypatch, capsys, value):
        monkeypatch.setenv(PRETTY_PRINT_ENV, value)

        assert run(config) == 0
        assert lines(config) == [ansible_cfg.GENERATED, "[defaults]", "callback_result_format = yaml", ""]
        assert "results in yaml (%s;" % PRETTY_PRINT_ENV in capsys.readouterr().err

    def test_ansible_variable_is_written_as_given(self, config, monkeypatch, capsys):
        monkeypatch.setenv(RESULT_FORMAT_ENV, "yaml")

        assert run(config) == 0
        assert "callback_result_format = yaml" in lines(config)
        assert "results in yaml (%s;" % RESULT_FORMAT_ENV in capsys.readouterr().err

    def test_ansible_variable_wins_over_pretty_print(self, config, monkeypatch):
        monkeypatch.setenv(PRETTY_PRINT_ENV, "1")
        monkeypatch.setenv(RESULT_FORMAT_ENV, "json")

        assert run(config) == 0
        assert "callback_result_format = json" in lines(config)

    def test_an_empty_ansible_variable_counts_as_unset(self, config, monkeypatch):
        monkeypatch.setenv(RESULT_FORMAT_ENV, " ")

        assert run(config) == 0
        assert not config.exists()

        monkeypatch.setenv(PRETTY_PRINT_ENV, "1")
        assert run(config) == 0
        assert "callback_result_format = yaml" in lines(config)

    def test_an_invalid_format_is_refused(self, config, monkeypatch, capsys):
        monkeypatch.setenv(RESULT_FORMAT_ENV, "xml")

        assert run(config) == 2
        assert not config.exists()
        assert "must be one of json, yaml, not 'xml'" in capsys.readouterr().err

    def test_usage(self, capsys):
        assert ansible_cfg.main(["ansible-cfg.py"]) == 2
        assert "usage" in capsys.readouterr().err


class TestNothingCarriesOver:
    """The build copy outlives a run: what one run wrote must not shape the next."""

    def test_the_generated_file_is_removed_when_nothing_is_asked_for(self, config, monkeypatch, capsys):
        monkeypatch.setenv(PRETTY_PRINT_ENV, "1")
        assert run(config) == 0
        assert config.exists()

        monkeypatch.delenv(PRETTY_PRINT_ENV)
        assert run(config) == 0
        assert not config.exists()
        assert "results in Ansible's default format" in capsys.readouterr().err

    def test_the_generated_setting_is_replaced_not_duplicated(self, config, monkeypatch):
        monkeypatch.setenv(PRETTY_PRINT_ENV, "1")
        run(config)
        monkeypatch.setenv(RESULT_FORMAT_ENV, "json")
        run(config)

        assert lines(config).count("callback_result_format = json") == 1
        assert "callback_result_format = yaml" not in lines(config)

    def test_other_settings_in_a_generated_file_survive_the_cleanup(self, config, monkeypatch):
        """A hand-edited build copy: only the script's own setting goes."""
        config.write_text(ansible_cfg.GENERATED + "\n[defaults]\ncallback_result_format = yaml\nforks = 3\n")

        assert run(config) == 0
        assert config.exists()
        assert lines(config) == [ansible_cfg.GENERATED, "[defaults]", "forks = 3", ""]

    def test_a_committed_file_gains_the_setting_and_keeps_its_own(self, config, monkeypatch):
        config.write_text(COMMITTED)
        monkeypatch.setenv(PRETTY_PRINT_ENV, "1")

        assert run(config) == 0
        assert lines(config) == [
            ansible_cfg.AMENDED,
            "[defaults]",
            "host_key_checking = False",
            "callback_result_format = yaml",
            "",
            "[inventory]",
            "enable_plugins = yaml",
            "",
        ]

    def test_a_committed_file_is_never_removed(self, config):
        """Its own callback_result_format, if any, is the user's choice; make layout copies it afresh before every run."""
        config.write_text(COMMITTED.replace("host_key_checking = False", "callback_result_format = yaml"))

        assert run(config) == 0
        assert config.read_text() == COMMITTED.replace("host_key_checking = False", "callback_result_format = yaml")

    def test_an_amended_committed_file_is_not_treated_as_generated(self, config, monkeypatch):
        config.write_text(COMMITTED)
        monkeypatch.setenv(PRETTY_PRINT_ENV, "1")
        run(config)
        monkeypatch.delenv(PRETTY_PRINT_ENV)

        assert run(config) == 0
        assert config.exists()
        assert "host_key_checking = False" in lines(config)
