# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency, decision-logic and API-quirk tests for the plugin module.

Installing, upgrading, enabling and removing a plugin is covered by the
integration target (tests/integration/targets/plugin/) against a live
appliance, not simulated here. What is here: the module against its
generated schema, the jar handling ported from the provider's
jar_internal_test.go (a loopback http.server stands in for httptest), the
module's own decisions, and pins of the wire shapes it relies on.

Not ported: the provider's plan_modifier_internal_test.go, which tests
Terraform plan semantics (jar_sha256 known-after-apply) Ansible does not have.
"""

from __future__ import annotations

import hashlib
import http.server
import io
import ipaddress
import os
import threading
import zipfile
from typing import Any, Callable, Iterator, Optional
from unittest import mock

import pytest
from ansible.module_utils.common.parameters import _list_no_log_values, remove_values
from openapi import models as sdk_models
from openapi import utils as sdk_utils

from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus_plugin
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import AUTH_ARGUMENT_SPEC
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import plugin_gen
from ansible_collections.hpe.morpheus.plugins.modules import plugin as plugin_module

# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert plugin_module.RETURN.strip() == plugin_gen.RETURN_DOC.strip()


def test_every_argument_is_classified_once():
    groups = [plugin_module.SELECTOR_ARGS, plugin_module.JAR_ARGS, plugin_module.MANAGED_ARGS, plugin_module.MODE_ARGS]
    names = [name for group in groups for name in group]

    assert sorted(names) == sorted(plugin_gen.ARGUMENT_SPEC), "classify every generated argument exactly once"
    assert plugin_gen.CREATE_REQUIRED_ONE_OF == [["jar_path", "jar_url"]]
    assert plugin_gen.CREATE_DEFAULTS == {"enabled": True}


def test_result_carries_every_attribute():
    result = plugin_module.plugin_from_api({"id": 1}, None, {})

    assert set(result) == set(plugin_gen.PluginModel.__dataclass_fields__)


# -- the manifest ----------------------------------------------------------------

SKELETON_MANIFEST = (
    "Manifest-Version: 1.0\r\n"
    "Plugin-Version: 0.1.0\r\n"
    "Morpheus-Name: HPE Terraform Skeleton\r\n"
    "Morpheus-Code: hpe-terraform-skeleton-plugin\r\n"
    "Morpheus-Description: Inert plugin used by the HPE Terraform provider ac\r\n"
    " ceptance tests\r\n"
    "\r\n"
    "Name: com/example/\r\n"
    "Morpheus-Code: not-the-main-section\r\n"
)


def test_manifest_main_section_and_continuations():
    attrs = plugin_module.parse_manifest(SKELETON_MANIFEST)

    assert attrs["Morpheus-Code"] == "hpe-terraform-skeleton-plugin"
    assert attrs["Plugin-Version"] == "0.1.0"
    assert attrs["Morpheus-Description"] == "Inert plugin used by the HPE Terraform provider acceptance tests"
    assert "Name" not in attrs


def make_jar(tmp_path: Any, manifest: str = SKELETON_MANIFEST, name: str = "x.jar") -> str:
    path = os.path.join(str(tmp_path), name)

    with zipfile.ZipFile(path, "w") as jar:
        jar.writestr("META-INF/MANIFEST.MF", manifest)

    return path


def test_resolve_jar_path(tmp_path):
    path = make_jar(tmp_path, name="skeleton-0.1.0.jar")
    with open(path, "rb") as stream:
        digest = hashlib.sha256(stream.read()).hexdigest()

    jar = plugin_module.resolve_jar(path, None, digest.upper())

    assert (jar.code, jar.version, jar.sha256, jar.upload_name) == ("hpe-terraform-skeleton-plugin", "0.1.0", digest, "skeleton-0.1.0.jar")


def test_resolve_jar_checksum_mismatch(tmp_path):
    with pytest.raises(plugin_module.JarError, match="plugin jar checksum mismatch: expected 0000, got "):
        plugin_module.resolve_jar(make_jar(tmp_path), None, "0000")


def test_resolve_jar_unreadable_path(tmp_path):
    missing = os.path.join(str(tmp_path), "missing.jar")

    with pytest.raises(plugin_module.JarError, match='could not read plugin jar .*missing.jar'):
        plugin_module.resolve_jar(missing, None, None)


def test_resolve_jar_without_code(tmp_path):
    with pytest.raises(plugin_module.JarError, match="no Morpheus-Code"):
        plugin_module.resolve_jar(make_jar(tmp_path, "Manifest-Version: 1.0\r\n\r\n"), None, None)


# -- jar_url policy (the provider's jar_internal_test.go) ------------------------


@pytest.mark.parametrize(
    "ip, want",
    [
        ("203.0.113.10", True),
        ("10.227.122.211", True),
        ("192.168.1.20", True),
        ("2001:db8::1", True),
        ("fd12:3456::1", True),
        ("127.0.0.1", False),
        ("::1", False),
        ("169.254.169.254", False),
        ("fe80::1", False),
        ("0.0.0.0", False),
        ("::", False),
        ("224.0.0.251", False),
        ("ff02::1", False),
        ("::ffff:127.0.0.1", False),
    ],
)
def test_is_plugin_source_address(ip, want):
    assert plugin_module.is_plugin_source_address(ipaddress.ip_address(ip)) is want


def test_is_plugin_source_address_none():
    assert plugin_module.is_plugin_source_address(None) is False


@pytest.mark.parametrize(
    "url, has_sha, want",
    [
        ("https://share.morpheusdata.com/api/packages/pull?code=x&version=1", False, None),
        ("https://share.morpheusdata.com/api/packages/pull?code=x&version=1", True, None),
        ("http://artifacts.internal/plugins/x.jar", True, None),
        ("http://artifacts.internal/plugins/x.jar", False, "set jar_sha256"),
        ("https://127.0.0.1/x.jar", True, "not an address"),
        ("http://169.254.169.254/x.jar", True, "not an address"),
        ("ftp://artifacts.internal/x.jar", True, "must be an http:// or https:// URL"),
        ("https:///x.jar", True, "has no host"),
        ("https://bad host/x.jar", True, "must be an http:// or https:// URL"),
    ],
)
def test_validate_jar_url(url, has_sha, want):
    if want is None:
        plugin_module.validate_jar_url(url, has_sha)
    else:
        with pytest.raises(plugin_module.JarError, match=want):
            plugin_module.validate_jar_url(url, has_sha)


@pytest.mark.parametrize(
    "url, want",
    [
        ("http://127.0.0.1:1/plugin.jar", "not an address a plugin can be fetched from"),
        ("http://[::1]/plugin.jar", "not an address a plugin can be fetched from"),
        ("http://169.254.169.254/latest/meta-data/", "not an address a plugin can be fetched from"),
        ("http://0.0.0.0/plugin.jar", "not an address a plugin can be fetched from"),
        ("http://224.0.0.1/plugin.jar", "not an address a plugin can be fetched from"),
        ("ftp://plugins.example.com/plugin.jar", "must be an http:// or https:// URL"),
        ("http:///plugin.jar", "has no host"),
    ],
)
def test_download_refuses_blocked_urls(url, want):
    with pytest.raises(plugin_module.JarError, match=want):
        plugin_module.download_jar(url)


def test_download_refuses_names_resolving_to_blocked_addresses():
    with mock.patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("127.0.0.1", 80))]):
        with pytest.raises(plugin_module.JarError, match="resolves to 127.0.0.1"):
            plugin_module.download_jar("https://plugins.example.com/x.jar")


def test_dial_refuses_blocked_addresses():
    """The provider's DialContext check: the address the connection is made to."""
    with mock.patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("169.254.169.254", 80))]):
        with pytest.raises(plugin_module.JarError, match="connecting to metadata.example: 169.254.169.254 is not an address"):
            plugin_module.dial_checked(("metadata.example", 80), 5, None, policy=plugin_module.JarFetchPolicy())


def test_download_checks_the_address_it_connects_to(serve):
    """A name that answers differently after the check before the request is still refused when connecting."""
    url = serve(lambda h: send(h, 200, b"jar-bytes"))
    checked = []

    def allow(ip: Any) -> bool:
        checked.append(ip)
        # The check before the request passes; the one made when connecting does not.
        return len(checked) == 1

    policy = plugin_module.JarFetchPolicy(max_bytes=1 << 20, max_redirects=2, allow_ip=allow)

    with pytest.raises(plugin_module.JarError, match="connecting to 127.0.0.1: 127.0.0.1 is not an address"):
        plugin_module.download_jar(url + "/plugin.jar", policy)

    assert len(checked) >= 2


def loopback_policy(max_bytes: int) -> plugin_module.JarFetchPolicy:
    return plugin_module.JarFetchPolicy(
        max_bytes=max_bytes,
        max_redirects=2,
        allow_ip=lambda ip: ip is not None and (ip.is_loopback or plugin_module.is_plugin_source_address(ip)),
    )


@pytest.fixture
def serve(monkeypatch: pytest.MonkeyPatch) -> Iterator[Callable[[Callable[[http.server.BaseHTTPRequestHandler], None]], str]]:
    # A proxy setting in the environment keeps urllib from asking macOS's
    # SystemConfiguration for one, which aborts in a forked test worker.
    monkeypatch.setenv("no_proxy", "*")
    servers = []

    def start(handle: Callable[[http.server.BaseHTTPRequestHandler], None]) -> str:
        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def do_GET(self) -> None:  # noqa: N802 - the http.server hook name
                handle(self)

            def log_message(self, format: str, *args: Any) -> None:  # pylint: disable=redefined-builtin  # noqa: A002 - the base signature
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        # shutdown() below waits for the serving loop's next poll; the
        # default half-second poll was the whole of each test's teardown.
        threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        servers.append(server)

        return "http://127.0.0.1:%d" % server.server_address[1]

    yield start

    for server in servers:
        server.shutdown()
        server.server_close()


def send(handler: http.server.BaseHTTPRequestHandler, status: int, body: bytes = b"", headers: Optional[dict] = None, length: bool = True) -> None:
    handler.send_response(status)
    for key, value in (headers or {}).items():
        handler.send_header(key, value)
    if length:
        handler.send_header("Content-Length", str(len(body)))
    else:
        handler.send_header("Connection", "close")
    handler.end_headers()
    handler.wfile.write(body)
    if not length:
        handler.close_connection = True


def test_download_follows_redirects_into_a_jar_temp_file(serve):
    def handle(h: http.server.BaseHTTPRequestHandler) -> None:
        if h.path == "/pull":
            send(h, 302, headers={"Location": "/cdn/plugin.jar"})
        else:
            send(h, 200, b"jar-bytes")

    # The test server is plain http, so the redirect is followed only with jar_sha256 set.
    path = plugin_module.download_jar(serve(handle) + "/pull", loopback_policy(1 << 20), has_sha=True)

    try:
        with open(path, "rb") as stream:
            assert stream.read() == b"jar-bytes"
        assert os.path.basename(path).startswith("plugin-") and path.endswith(".jar")
    finally:
        os.remove(path)


def test_download_refuses_redirect_to_plain_http_without_sha(serve):
    """Stricter than the provider: an https:// jar_url must not hand the download to plain http:// unverified.

    The test server has no TLS; the rule looks at the redirect's target only.
    """
    url = serve(lambda h: send(h, 302, headers={"Location": "/cdn/plugin.jar"}))

    with pytest.raises(plugin_module.JarError, match="redirected to plain http://.*set jar_sha256"):
        plugin_module.download_jar(url + "/pull", loopback_policy(1 << 20))


def test_download_refuses_too_many_redirects(serve):
    url = serve(lambda h: send(h, 302, headers={"Location": "/again"}))

    with pytest.raises(plugin_module.JarError, match="redirects"):
        plugin_module.download_jar(url + "/start", loopback_policy(1 << 20), has_sha=True)


def test_download_refuses_redirect_to_blocked_address(serve):
    url = serve(lambda h: send(h, 302, headers={"Location": "http://169.254.169.254/latest/meta-data/"}))

    with pytest.raises(plugin_module.JarError, match="not an address a plugin can be fetched from"):
        plugin_module.download_jar(url + "/pull", loopback_policy(1 << 20))


def test_download_reports_http_errors(serve):
    url = serve(lambda h: send(h, 404))

    with pytest.raises(plugin_module.JarError, match="HTTP 404"):
        plugin_module.download_jar(url + "/x.jar", loopback_policy(1 << 20))


@pytest.mark.parametrize(
    "size, declare, fails",
    [(1024, True, False), (1025, True, True), (1024, False, False), (1025, False, True)],
    ids=["declared at the limit", "declared over the limit", "streamed at the limit", "streamed over the limit"],
)
def test_download_size_limit(serve, tmp_path, size, declare, fails):
    url = serve(lambda h: send(h, 200, b"x" * size, length=declare))

    with mock.patch.object(plugin_module.tempfile, "tempdir", str(tmp_path)):
        if fails:
            with pytest.raises(plugin_module.JarError, match="limit"):
                plugin_module.download_jar(url + "/plugin.jar", loopback_policy(1024))
            assert not os.listdir(str(tmp_path)), "the partial download is removed"
            return

        path = plugin_module.download_jar(url + "/plugin.jar", loopback_policy(1024))

    with open(path, "rb") as stream:
        assert len(stream.read()) == size
    os.remove(path)


def test_download_cut_short_is_refused_and_removed(serve, tmp_path):
    """Fewer bytes than Content-Length: Go reports an unexpected EOF; http.client's read(amt) just stops."""
    url = serve(lambda h: send(h, 200, b"x" * 1024, headers={"Content-Length": "4096"}, length=False))

    with mock.patch.object(plugin_module.tempfile, "tempdir", str(tmp_path)):
        with pytest.raises(plugin_module.JarError, match="the download ended after 1024 of 4096 bytes"):
            plugin_module.download_jar(url + "/plugin.jar", loopback_policy(1 << 20))

    assert not os.listdir(str(tmp_path)), "the partial download is removed"


def test_chunked_download_cut_short_is_refused_and_removed(serve, tmp_path):
    def handle(h: http.server.BaseHTTPRequestHandler) -> None:
        h.send_response(200)
        h.send_header("Transfer-Encoding", "chunked")
        h.send_header("Connection", "close")
        h.end_headers()
        # One 1024-byte chunk, then the connection closes without the last chunk.
        h.wfile.write(b"400\r\n" + b"x" * 1024 + b"\r\n")
        h.close_connection = True

    url = serve(handle)

    with mock.patch.object(plugin_module.tempfile, "tempdir", str(tmp_path)):
        with pytest.raises(plugin_module.JarError, match="downloading plugin jar from .*IncompleteRead"):
            plugin_module.download_jar(url + "/plugin.jar", loopback_policy(1 << 20))

    assert not os.listdir(str(tmp_path)), "the partial download is removed"


@pytest.mark.parametrize("n, want", [(1024, "1024 bytes"), (1 << 20, "1 MiB"), (512 << 20, "512 MiB"), ((1 << 20) + 1, "1048577 bytes")])
def test_format_bytes(n, want):
    assert plugin_module.format_bytes(n) == want


# -- decisions -----------------------------------------------------------------------


@pytest.mark.parametrize(
    "installed, jar, want",
    [("0.1.0", "0.1.0", False), ("0.1.0", "0.2.0", True), (None, "0.1.0", True), ("0.1.0", None, True)],
)
def test_needs_upload(installed, jar, want):
    assert plugin_module.needs_upload(installed, jar) is want


@pytest.mark.parametrize(
    "current, want",
    [
        ({"code": "hpe-terraform-skeleton-plugin", "name": "Anything"}, False),
        ({"code": "morpheus-hashicorp-vault-plugin", "name": "HashiCorp Vault"}, False),
        ({"code": "other-plugin", "name": "Other"}, True),
    ],
    ids=["same code", "another code, same name but for case (the Vault jar)", "another plugin"],
)
def test_looks_like_another_plugin(current, want):
    skeleton = plugin_module.Jar(
        path="x.jar", upload_name="x.jar", sha256="0", code="hpe-terraform-skeleton-plugin", version="0.1.0", name="HPE Terraform Skeleton"
    )
    vault = plugin_module.Jar(path="v.jar", upload_name="v.jar", sha256="0", code="vault-plugin", version="1.4.2", name="Hashicorp Vault")
    jar = vault if current["code"] == "morpheus-hashicorp-vault-plugin" else skeleton

    assert plugin_module.looks_like_another_plugin(jar, current) is want


def test_same_version_jar_for_another_plugin_is_warned_about(tmp_path):
    """Only an upload proves which plugin a jar is for; at the same version nothing is uploaded."""
    module = failure_module()
    manager = plugin_module.PluginManager(module)
    manager.jar = plugin_module.resolve_jar(make_jar(tmp_path), None, None)

    result = manager.update({"id": 12, "code": "other-plugin", "name": "Other", "version": "0.1.0", "enabled": True})

    assert result["changed"] is False
    assert "nothing was uploaded because both report version '0.1.0'" in module.warn.call_args.args[0]


def test_is_new_install():
    assert plugin_module.is_new_install(False, {1, 2}, 3) is True
    # An upload to an unmatched manifest code that updated a plugin registered
    # under another code: never removed on failure.
    assert plugin_module.is_new_install(False, {1, 2}, 2) is False
    assert plugin_module.is_new_install(True, set(), 3) is False


def test_config_changes_masked_keys_and_onoff():
    current = {"url": "https://a", "verify": "on", "password": "************", "passwordHash": "abc"}
    wanted = {"url": "https://a", "verify": True, "password": "s3cret"}

    assert plugin_module.config_changes(wanted, current, False) == []
    assert plugin_module.config_changes(wanted, current, True) == ["password"]
    assert plugin_module.config_changes({"verify": False, "url": "https://b"}, current, False) == ["verify", "url"]
    assert plugin_module.config_changes({"port": 8443}, {"port": "8443"}, False) == []


def test_clean_config_drops_hash_companions():
    cfg = {"password": "************", "passwordHash": "abc", "configHash": "kept", "url": "u"}

    assert morpheus_plugin.clean_config(cfg) == {"password": "************", "configHash": "kept", "url": "u"}
    assert morpheus_plugin.clean_config({}) is None


def test_providers_sorted_by_type_then_name():
    providers = [{"type": "Task", "name": "b"}, {"type": "Cloud", "name": "z"}, {"type": "Task", "name": "a"}]

    assert morpheus_plugin.sort_providers(providers) == [
        {"type": "Cloud", "name": "z"},
        {"type": "Task", "name": "a"},
        {"type": "Task", "name": "b"},
    ]


# -- wire shapes ------------------------------------------------------------------------


def test_put_body_enabled_only_when_changing():
    assert plugin_module.update_body(False, {"verify": "on", "url": "u"}) == {"plugin": {"enabled": False, "config": {"verify": "on", "url": "u"}}}
    assert plugin_module.update_body(None, {"url": "u"}) == {"plugin": {"config": {"url": "u"}}}
    assert plugin_module.update_body(True, None) == {"plugin": {"enabled": True}}


def test_put_config_carries_every_setting():
    """The appliance clears a setting a PUT leaves out and keeps one sent as the mask
    (MorpheusUtils.applyOptionTypes), so the body carries every setting.
    """
    current = {"url": "https://a", "verify": "on", "password": "************", "passwordHash": "abc", "timeout": "30"}
    settings = {"url", "verify", "password", "timeout"}

    # An update with update_secrets=on_create: the given secret goes as the
    # mask (the stored one is kept), the settings not given keep their values,
    # and the hash companion, which is not a setting, is not sent.
    assert plugin_module.put_config({"url": "https://b", "password": "s3cret"}, current, settings, False) == {
        "password": "************",
        "timeout": "30",
        "url": "https://b",
        "verify": "on",
    }
    # An install, or update_secrets=always: the given secret is sent.
    assert plugin_module.put_config({"password": "s3cret", "verify": False}, current, settings, True) == {
        "password": "s3cret",
        "timeout": "30",
        "url": "https://a",
        "verify": "off",
    }
    # A secret not stored yet is not masked, so it is sent whatever update_secrets says.
    assert plugin_module.put_config({"token": "t"}, {}, {"token", "url"}, False) == {"token": "t"}


# -- masking the config's secrets ---------------------------------------------------

# Every kind of value a config can hold, nested ones included.
MIXED_CONFIG = {
    "servicePassword": "s3cr3t-Pa55",
    "vaultUrl": "https://vault.example.com:8200",
    "retries": 2,
    "ratio": 1.5,
    "verify": True,
    "unset": None,
    "empty": "",
    "nested": {"names": ["x", 3]},
}


def composed_argument_spec() -> dict:
    """The module's argument spec as MorpheusModule composes it."""
    spec = dict(plugin_gen.ARGUMENT_SPEC)
    spec.update(AUTH_ARGUMENT_SPEC)
    spec.update(plugin_module.EXTRA_ARGUMENT_SPEC)

    return spec


def config_module(config: dict, **params: Any) -> mock.MagicMock:
    """A module whose no_log_values are those Ansible computes for its arguments."""
    module = mock.MagicMock()
    module.params = {"update_secrets": "on_create", "wait_timeout": 600, "config": config, **params}
    module.argument_spec = composed_argument_spec()
    module.no_log_values = _list_no_log_values(module.argument_spec, module.params)

    return module


def test_config_is_no_log_with_its_generated_type():
    spec = dict(plugin_module.EXTRA_ARGUMENT_SPEC["config"])

    assert spec.pop("no_log") is True
    assert spec == plugin_gen.ARGUMENT_SPEC["config"]


def test_no_log_strings_are_those_ansible_masks():
    want = _list_no_log_values({"config": {"type": "raw", "no_log": True}}, {"config": MIXED_CONFIG})

    assert plugin_module.no_log_strings(MIXED_CONFIG) == want


def plugin_declaring(*keys: str, passwords: tuple = (), config: Optional[dict] = None) -> dict:
    """An API plugin declaring the settings keys, those in passwords as password fields."""
    return {
        "id": 21,
        "optionTypes": [{"fieldName": key, "type": "password" if key in passwords else "text"} for key in keys],
        "config": config or {},
    }


def test_config_values_stay_masked_until_the_plugins_settings_are_known():
    """no_log on config masks a setting of 2 inside the plugin's id (21) and
    version (1.4.2), and every setting returned. That holds until the plugin's
    settings are known (a run failing before the plugin is read, a check-mode
    install); then only the secrets stay masked.
    """
    module = config_module(dict(MIXED_CONFIG), api_token="tok-123")
    manager = plugin_module.PluginManager(module)

    assert module.no_log_values == plugin_module.no_log_strings(MIXED_CONFIG) | {"tok-123"}

    manager.unmask_settings(plugin_declaring(*MIXED_CONFIG, passwords=("servicePassword",)))

    assert module.no_log_values == {"s3cr3t-Pa55", "tok-123"}

    result = {"plugin": {"id": 21, "version": "1.4.2", "config": {"servicePassword": "s3cr3t-Pa55", "retries": "2"}}}

    assert remove_values(result, module.no_log_values) == {
        "plugin": {"id": 21, "version": "1.4.2", "config": {"servicePassword": "VALUE_SPECIFIED_IN_NO_LOG_PARAMETER", "retries": "2"}}
    }


def test_secret_settings_stay_masked_whatever_their_names():
    """A password field and a key the appliance returns masked stay masked
    whatever their names, and so does a key named like a secret.
    """
    module = config_module({"apiKey": "k-123", "token": "t-456", "sshKey": "ssh-1", "region": "eu"})
    manager = plugin_module.PluginManager(module)

    manager.unmask_settings(plugin_declaring("apiKey", "token", "sshKey", "region", passwords=("apiKey",), config={"token": "************"}))

    assert module.no_log_values == {"k-123", "t-456", "ssh-1"}


def test_values_shared_with_a_masked_key_stay_masked():
    """A value given to an undeclared key or to a secret, or carried by another
    no_log argument, stays masked even where a plain setting has it too.
    """
    module = config_module({"region": "eu", "newKey": "n-1", "username": "admin", "password": "admin", "retries": "2"}, api_password="2")
    manager = plugin_module.PluginManager(module)

    manager.unmask_settings(plugin_declaring("region", "username", "password", "retries"))

    assert module.no_log_values == {"n-1", "admin", "2"}


def test_check_mode_predicts_only_the_installed_versions_settings():
    """Whether a key the installed version does not declare is a secret is not
    known before the run installs or upgrades the plugin, so its value is not
    predicted, and stays masked.
    """
    manager = plugin_module.PluginManager(config_module({"apiKey": "k-123", "region": "eu"}))

    # An install: nothing is declared yet, so nothing is predicted or unmasked.
    assert manager.predicted(None, True)["config"] is None
    assert manager.module.no_log_values == {"k-123", "eu"}

    # An upgrade whose new version adds apiKey.
    assert manager.predicted(plugin_declaring("region", config={"region": "us"}), True)["config"] == {"region": "eu"}
    assert manager.module.no_log_values == {"k-123"}


class TestSDKContract:
    def test_upload_is_multipart_field_file_with_a_jar_name(self, tmp_path):
        jar = plugin_module.resolve_jar(make_jar(tmp_path, name="skeleton.jar"), None, None)
        content = io.BytesIO(b"jar")
        body = sdk_utils.serialize_request_body(
            plugin_module.upload_request(jar, content), False, True, "multipart", Optional[sdk_models.UploadPluginRequest]
        )

        assert body is not None
        assert body.media_type == "multipart/form-data"
        assert body.files == [("file", ("skeleton.jar", content, "application/java-archive"))]

    def test_update_model_drops_config(self):
        """Why the PUT goes through request_json: the spec gives plugin config no properties.

        When this fails, morpheus-openapi has been fixed and the SDK
        regenerated: switch put() and get() back to the typed operations.
        """
        model = sdk_models.UpdatePluginPluginRequest.model_validate({"enabled": False, "config": {"url": "u"}})

        assert model.model_dump(mode="json", by_alias=True, exclude_none=True) == {"enabled": False, "config": {}}

    def test_get_model_drops_config(self):
        model = sdk_models.GetPluginConfig.model_validate({"url": "u"})

        assert model.model_dump(mode="json") == {}


def test_upload_is_never_retried_and_bounded_by_the_deadline(tmp_path):
    module = mock.MagicMock()
    module.params = {"update_secrets": "on_create", "wait_timeout": 600, "config": None}
    module.sdk.plugins.upload_plugin.return_value = sdk_models.UploadPluginResponse(
        plugin=sdk_models.UploadPluginPluginResponse(id=7, code="hpe-terraform-skeleton-plugin"), success=True
    )
    manager = plugin_module.PluginManager(module)
    manager.jar = plugin_module.resolve_jar(make_jar(tmp_path), None, None)

    assert manager.upload("installing") == {"id": 7, "code": "hpe-terraform-skeleton-plugin"}

    kwargs = module.sdk.plugins.upload_plugin.call_args.kwargs
    assert kwargs["retries"] is None
    assert 590_000 < kwargs["timeout_ms"] <= 600_000


# -- failure paths no integration test can reach -------------------------------------
#
# A live run cannot make a jar install a different plugin, or a new install
# fail after the upload, on demand; these pin how the module reports and
# undoes them.


class Failed(Exception):
    """Stands in for fail_json's exit."""


class NotFound(Exception):
    """Stands in for an SDK 404."""


def failure_module() -> mock.MagicMock:
    module = mock.MagicMock()
    module.check_mode = False
    module.params = {"update_secrets": "on_create", "wait_timeout": 600, "config": None, "enabled": None, "jar_path": "x.jar", "jar_url": None}
    module.fail_json.side_effect = Failed
    module.is_not_found.side_effect = lambda err: isinstance(err, NotFound)
    module.is_api_error.return_value = False

    return module


def test_upgrade_with_another_plugins_jar_names_where_the_upload_went(tmp_path):
    module = failure_module()
    manager = plugin_module.PluginManager(module)
    manager.jar = plugin_module.resolve_jar(make_jar(tmp_path), None, None)

    with mock.patch.object(manager, "upload", return_value={"id": 34, "code": "other-plugin"}):
        with pytest.raises(Failed):
            manager.update({"id": 12, "code": "hpe-terraform-skeleton-plugin", "version": "0.0.9", "enabled": True})

    kwargs = module.fail_json.call_args.kwargs
    assert kwargs["plugin"] == {"id": 34, "code": "other-plugin"}
    assert "the upload went to plugin 34, which is left in place" in kwargs["msg"]


def test_failure_removes_a_new_install_first():
    """api_call() fails through fail_json(), so PluginModule.fail_json is where a new install is removed."""
    module = plugin_module.PluginModule.__new__(plugin_module.PluginModule)
    module.on_failure = mock.Mock(return_value="the new install was removed")

    with mock.patch.object(plugin_module.MorpheusModule, "fail_json") as base_fail_json:
        module.fail_json("installing plugin 'x': HTTP 500", plugin={"id": 7})

    base_fail_json.assert_called_once_with(msg="installing plugin 'x': HTTP 500; the new install was removed", plugin={"id": 7})
    assert module.on_failure is None


@pytest.mark.parametrize(
    "responses, want",
    [
        ([{"success": True}, NotFound()], "the new install was removed"),
        ([NotFound()], "the new install was removed"),
        ([{"success": False, "msg": "plugin in use"}], "the appliance refused to remove the new install, plugin 7: plugin in use"),
        ([RuntimeError("connection reset")], "the new install, plugin 7, could not be removed: connection reset"),
    ],
    ids=["removed", "already gone", "refused", "delete failed"],
)
def test_remove_new_install_reports_how_it_went(responses, want):
    module = failure_module()
    module.request_json.side_effect = responses
    manager = plugin_module.PluginManager(module)

    assert manager.remove_new_install(7) == want
    module.fail_json.assert_not_called()


PLUGIN_WITH_SETTINGS = {
    "id": 12,
    "code": "hpe-terraform-skeleton-plugin",
    "version": "0.1.0",
    "enabled": True,
    "config": {"url": "https://a"},
    "optionTypes": [{"fieldName": "url", "fieldContext": "config"}],
}


@pytest.mark.parametrize("value", ["", None, "x"], ids=["empty", "null", "a value"])
def test_undeclared_config_key_is_refused_even_when_it_would_change_nothing(value):
    """A key the plugin does not declare compares equal to "" or None: refused before anything is compared."""
    module = failure_module()
    module.params["config"] = {"url": "https://a", "uurl": value}
    manager = plugin_module.PluginManager(module)

    plugin, failure = manager.apply_settings(12, PLUGIN_WITH_SETTINGS, None, False, "updating plugin 12")

    assert plugin is PLUGIN_WITH_SETTINGS
    assert failure == "updating plugin 12: the plugin has no setting uurl; the appliance would ignore it"
    module.request_json.assert_not_called()


def test_check_mode_refuses_an_undeclared_config_key():
    module = failure_module()
    module.check_mode = True
    module.params["config"] = {"uurl": ""}
    manager = plugin_module.PluginManager(module)

    with pytest.raises(Failed):
        manager.update(dict(PLUGIN_WITH_SETTINGS))

    assert "the plugin has no setting uurl" in module.fail_json.call_args.kwargs["msg"]


def test_put_reports_a_refusal_sent_with_http_200():
    """As the delete, the update can answer 200 with success: false; a masked secret could not show it on read-back."""
    module = failure_module()
    module.request_json.return_value = {"success": False, "msg": "Invalid setting", "errors": {"url": "required"}}
    manager = plugin_module.PluginManager(module)

    assert manager.put(7, None, {"url": ""}, "updating plugin 7") == (
        "updating plugin 7: applying plugin enabled/config: Invalid setting; errors: {'url': 'required'}"
    )

    module.request_json.return_value = {"success": True, "plugin": {"id": 7}}

    assert manager.put(7, False, None, "updating plugin 7") is None


@pytest.mark.parametrize(
    "stored_url, want_failure",
    [("https://b", None), ("https://a", "updating plugin 12: the appliance did not store config url")],
    ids=["stored", "ignored by the appliance"],
)
def test_config_change_is_sent_whole_then_read_back(stored_url, want_failure):
    """The one path no live test reaches: the skeleton plugin declares no settings.

    The PUT carries every setting (the appliance clears one it leaves out), and
    the read-back after the settle wait catches a value the appliance did not store.
    """
    module = failure_module()
    module.params["config"] = {"url": "https://b"}
    manager = plugin_module.PluginManager(module)
    current = {
        "id": 12,
        "status": "loaded",
        "enabled": True,
        "config": {"url": "https://a", "verify": "on"},
        "optionTypes": [{"fieldName": "url", "fieldContext": "config"}, {"fieldName": "verify", "fieldContext": "config"}],
    }
    settled = dict(current, config={"url": stored_url, "verify": "on"})
    # The PUT, then the GET of the settle wait.
    module.request_json.side_effect = [{"success": True}, {"plugin": settled}]

    plugin, failure = manager.apply_settings(12, current, None, False, "updating plugin 12")

    assert module.request_json.call_args_list[0].args == ("PUT", "/api/plugins/12", {"plugin": {"config": {"url": "https://b", "verify": "on"}}})
    assert plugin == settled
    assert failure == want_failure


def test_upload_wait_holds_out_for_the_jars_version():
    """A loaded plugin at another version than the jar's is one the upload has not taken effect on (yet)."""
    module = failure_module()
    old = {"id": 12, "status": "loaded", "version": "0.1.0"}
    new = {"id": 12, "status": "loaded", "version": "0.2.0"}
    module.request_json.side_effect = [{"plugin": old}, {"plugin": new}]
    manager = plugin_module.PluginManager(module)

    with mock.patch.object(plugin_module.time, "sleep"):
        assert manager.poll_loaded(12, plugin_module.time.monotonic() + 60, "0.2.0") == (new, None)

    module.request_json.side_effect = None
    module.request_json.return_value = {"plugin": old}

    assert manager.poll_loaded(12, plugin_module.time.monotonic() - 1, "0.2.0") == (
        None,
        "plugin 12: loaded at version '0.1.0', not the jar's '0.2.0', when the wait timed out",
    )
