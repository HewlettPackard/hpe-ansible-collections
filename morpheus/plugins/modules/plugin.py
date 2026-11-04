#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: plugin
short_description: Manage Morpheus plugins
version_added: 0.1.0
description:
  - Install, upgrade, enable, disable, configure or remove a plugin on an HPE
    Morpheus appliance, from a plugin jar on the host running the module
    (O(jar_path)) or downloaded from a URL (O(jar_url)).
  - The plugin is found by O(id) when given, otherwise by the C(Morpheus-Code)
    in the jar's C(META-INF/MANIFEST.MF).
  - A plugin that is not installed is installed. An installed plugin is
    uploaded again only when its version differs from the jar's
    C(Plugin-Version).
  - Updating or removing a plugin needs only O(id) (or a jar, whose manifest
    code is looked up). O(enabled) and O(config) given without a jar update
    only those settings.
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.plugin_gen
options:
  jar_sha256:
    description:
      - Hex-encoded SHA-256 of the plugin jar (for example the Morpheus Exchange
        C(shaHash)). When set, the jar is verified before anything is uploaded
        and the module fails on a mismatch; the comparison ignores case.
      - Required with a plain C(http://) O(jar_url), or one that redirects to
        C(http://).
      - Whether set or not, the jar's SHA-256 is returned as RV(plugin.jar_sha256).
    type: str
  config:
    description:
      - Plugin settings keyed by the plugin's option field names.
      - Only the keys given are compared with the appliance. When one differs,
        they are sent together with the plugin's other current settings, because
        the appliance clears a setting that a change leaves out. A boolean is
        sent as the appliance's C(on)/C(off).
      - Keys the appliance returns masked (password fields, and keys containing
        C(password) or C(pwd)) are secrets; see O(update_secrets). A secret that
        is not being sent goes as the appliance's mask, which keeps the stored
        value.
      - A key that is not one of the plugin's settings is refused, because the
        appliance would silently ignore it. The settings are those of the
        installed version, so in check mode the keys are not checked when the
        run would install or upgrade the plugin, and the prediction leaves out
        those the installed version does not declare, because whether they are
        secrets is not known until then.
      - The map is not logged with the module's arguments. In the module's
        output, only the values of the plugin's settings that are not secrets
        are shown; those of secrets, of keys containing C(secret), C(sshkey) or
        C(privatekey), and of keys the plugin does not declare are masked. So
        is every value until the plugin's settings are known, as in a
        check-mode install or a run that fails before the plugin is read, and
        Ansible then masks them inside other values too, such as
        RV(plugin.jar_sha256).
    type: raw
  update_secrets:
    description:
      - V(on_create) sends the O(config) keys the appliance masks only when the
        plugin is installed.
      - V(always) also sends them on every run for an installed plugin, which
        then always reports a change because the appliance cannot confirm the
        current values.
    type: str
    choices: [on_create, always]
    default: on_create
  wait_timeout:
    description:
      - Seconds the run may spend uploading the jar, waiting for the plugin to
        load and settle, and waiting for a removal to finish. One deadline per
        run, starting with the first of these; it also bounds the upload request.
      - Not counted are downloading O(jar_url) (30 seconds per connection attempt
        or read) and the other API requests, each bounded by O(timeout). The
        Terraform provider's timeouts cover those too.
    type: int
    default: 600
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check mode), when in diff mode.
    support: full
notes:
  - The option documentation in the C(hpe.morpheus.plugin_gen) fragment and the
    RETURN block are generated from the Morpheus OpenAPI specification.
  - Plugins are appliance-wide. Managing them needs the C(admin-plugins) permission.
  - O(jar_path) is read on the host running the module, not on the controller
    (unless the task runs there). The upload is named after the path's file name,
    which must end in C(.jar).
  - O(jar_url) must be C(http://) or C(https://) with a host; a plain C(http://)
    URL, or a redirect to one, needs O(jar_sha256) (the Terraform provider checks
    only the URL given). A host that is, or resolves to, a loopback,
    link-local, unspecified or multicast address is refused, on every redirect
    as well. At most 5 redirects are followed, the jar may be at most 512 MiB,
    the proxy environment variables are honoured and a connection attempt times
    out after 30 seconds. The jar is downloaded to a temporary C(plugin-*.jar)
    file, removed afterwards. As in the Terraform provider, the address the
    download actually connects to is checked too. A proxy set in the
    environment is trusted; the provider refuses one on such an address.
  - An installed plugin is uploaded again only when its C(version) differs from the
    jar's C(Plugin-Version) (the Terraform provider compares the jar's SHA-256 with
    its state instead). A jar rebuilt without a version change is therefore not
    uploaded again.
  - Some plugins install under another code than their manifest's C(Morpheus-Code)
    (the Exchange's Vault plugin says C(vault-plugin) but installs as
    C(morpheus-hashicorp-vault-plugin)). The lookup by manifest code then finds
    nothing and every run would upload the jar again; the module warns, and
    passing O(id) avoids it.
  - Uploading a jar re-enables the plugin. The module then restores O(enabled), or
    the value from before the upload when O(enabled) is omitted.
  - After an upload the module checks the plugin every 3 seconds until it reports
    C(loaded); C(error) fails the task. After O(enabled) or O(config) is changed it
    waits for C(loaded) again, at most 5 minutes. Every wait stays within
    O(wait_timeout), as does waiting for a removed plugin to be gone.
  - A new install the run cannot finish (it does not load, its settings are
    refused, or an API request fails) is removed before the task fails (the
    Terraform provider marks it for replacement). A failed upgrade is left in
    place and reported.
  - Upgrading with a jar whose code is not the installed plugin's fails, and the
    plugin that upload installed is left in place, as in the Terraform provider;
    the failure names it (RV(plugin.id), RV(plugin.code)).
  - With O(id), a jar is matched to the plugin by version, so a jar for another
    plugin is only caught when it is uploaded. When nothing is uploaded because
    the versions match, the module warns if both the jar's code and name differ
    from the plugin's.
'''

EXAMPLES = r'''
- name: Install a plugin from a local jar
  hpe.morpheus.plugin:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    jar_path: /opt/plugins/morpheus-sdn-plugin-1.2.0.jar

- name: Install a plugin from the Morpheus Exchange, verified
  hpe.morpheus.plugin:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    jar_url: https://share.morpheusdata.com/api/packages/pull?code=vault-plugin&version=1.4.2
    jar_sha256: "{{ vault_plugin_sha256 }}"

- name: Disable a plugin and configure it
  hpe.morpheus.plugin:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 42
    enabled: false
    config:
      serviceUrl: https://sdn.example.com
      servicePassword: "{{ sdn_password }}"

- name: Remove a plugin
  hpe.morpheus.plugin:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 42
    state: absent
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.plugin_gen.RETURN_DOC (a unit test keeps them in step). ansible-doc
# only reads string literals, so it cannot be referenced from the schema.
RETURN = r'''
plugin:
  description:
    - The plugin object.
  returned: success; null when state=absent and the object did not exist
  type: dict
  contains:
    author:
      description:
        - The author reported by the plugin.
      returned: success
      type: str
    code:
      description:
        - >-
          The unique code reported by the plugin, for example `morpheus-infoblox-plugin`. Uploading
          a jar whose code matches an installed plugin updates that plugin.
      returned: success
      type: str
    config:
      description:
        - Plugin configuration values keyed by the plugin's option type field names.
      returned: success
      type: raw
    date_created:
      description:
        - The date and time the plugin was installed.
      returned: success
      type: str
    description:
      description:
        - The description reported by the plugin.
      returned: success
      type: str
    enabled:
      description:
        - Whether the plugin is enabled.
      returned: success
      type: bool
    has_valid_update:
      description:
        - >-
          Whether a newer compatible version was found on the plugin exchange by the last update
          check.
      returned: success
      type: bool
    id:
      description:
        - The ID of the plugin.
      returned: success
      type: int
    is_prepackaged:
      description:
        - Indicates whether the plugin is prepackaged and bundled with the appliance.
      returned: success
      type: bool
    issue_tracker_url:
      description:
        - The URL of the plugin's issue tracker.
      returned: success
      type: str
    jar_path:
      description:
        - >-
          Local path to the plugin .jar to upload. Exactly one of `jar_path` or `jar_url` must be
          set.
      returned: success
      type: str
    jar_sha256:
      description:
        - >-
          Hex-encoded SHA-256 of the plugin jar, for example the Morpheus Exchange `shaHash`. When
          set, the jar is verified against it before it is uploaded; when omitted, it is computed
          from the jar.
      returned: success
      type: str
    jar_url:
      description:
        - >-
          HTTP(S) URL of the plugin .jar to download and upload (for example a Morpheus Exchange
          `/api/packages/pull?code=...&version=...` link). Exactly one of `jar_path` or `jar_url`
          must be set.
      returned: success
      type: str
    last_updated:
      description:
        - The date and time the plugin was last updated.
      returned: success
      type: str
    name:
      description:
        - The display name reported by the plugin.
      returned: success
      type: str
    providers:
      description:
        - The capabilities (providers) contributed by the plugin.
      returned: success
      type: list
      elements: dict
      contains:
        name:
          description:
            - The display name of the provider.
          returned: success
          type: str
        type:
          description:
            - The provider type, for example `Cloud`, `IPAM` or `Task`.
          returned: success
          type: str
    source_code_location_url:
      description:
        - The URL of the plugin's source code.
      returned: success
      type: str
    status:
      description:
        - The lifecycle status of the plugin, one of `installing`, `updating`, `loaded` or `error`.
      returned: success
      type: str
    status_message:
      description:
        - Details of the last load failure when the status is `error`.
      returned: success
      type: str
    valid:
      description:
        - Whether the plugin descriptor was valid and the plugin class could be loaded.
      returned: success
      type: bool
    version:
      description:
        - The version of the installed plugin jar.
      returned: success
      type: str
    website_url:
      description:
        - The plugin's website URL.
      returned: success
      type: str
'''

import functools
import hashlib
import http.client
import ipaddress
import os
import socket
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, NoReturn, Optional, Set, Tuple

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import is_secret_key, to_bool, to_onoff
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import plugin_gen as schema

PluginModel = schema.PluginModel

# -- classification of the generated arguments (a unit test pins it) ---------

# Select the plugin.
SELECTOR_ARGS = frozenset(["id"])
# Name and verify the jar; never compared with the appliance.
JAR_ARGS = frozenset(["jar_path", "jar_url", "jar_sha256"])
# Compared with the appliance and applied with PUT /api/plugins/{id}.
MANAGED_ARGS = frozenset(["enabled", "config"])
# The module's mode.
MODE_ARGS = frozenset(["state"])

# -- the API ------------------------------------------------------------------

PLUGIN_PATH = "/api/plugins/%d"

STATUS_LOADED = "loaded"
STATUS_ERROR = "error"

# As the provider: GET every 3 seconds while waiting; the settle wait after
# an enabled/config change is at most 5 minutes.
POLL_INTERVAL = 3
SETTLE_TIMEOUT = 300
# Removing a failed new install is waited for at least this long, even when
# the failure was wait_timeout running out.
UNDO_WAIT = 60

# The appliance masks a secret as asterisks (ConfigUtility.maskSecret); its
# own unscrubPasswords recognises one by this prefix.
MASK_PREFIX = "******"

JAR_CONTENT_TYPE = "application/java-archive"

# -- jar_url policy (the provider's jar.go) -----------------------------------

# The largest plugin on the Exchange is about 110 MB.
MAX_JAR_BYTES = 512 << 20
MAX_JAR_REDIRECTS = 5
JAR_CONNECT_TIMEOUT = 30
DOWNLOAD_CHUNK = 1 << 16


class JarError(Exception):
    """A jar that cannot be used: the message is the task's failure."""


class JarFetchPolicy:
    """What a jar_url download may do. Tests relax it to fetch from loopback."""

    def __init__(self, max_bytes: int = MAX_JAR_BYTES, max_redirects: int = MAX_JAR_REDIRECTS, allow_ip: Optional[Callable[[Any], bool]] = None) -> None:
        self.max_bytes = max_bytes
        self.max_redirects = max_redirects
        # Whether an address a jar_url host resolves to may be connected to.
        self.allow_ip: Callable[[Any], bool] = allow_ip or is_plugin_source_address


def is_plugin_source_address(ip: Any) -> bool:
    """Whether a plugin jar may be fetched from ``ip`` (an ipaddress object, or None).

    Global or private unicast only: loopback, link-local (cloud metadata),
    unspecified and multicast addresses are refused. Private networks are
    allowed -- internal artifact servers are a common home for plugin jars.
    """
    if ip is None:
        return False

    mapped = getattr(ip, "ipv4_mapped", None)
    if mapped is not None:
        ip = mapped

    return not (ip.is_unspecified or ip.is_loopback or ip.is_link_local or ip.is_multicast)


def redacted(url: urllib.parse.SplitResult) -> str:
    """The URL with any password replaced, as Go's URL.Redacted()."""
    if url.password is None:
        return url.geturl()

    netloc = "%s:xxxxx@%s" % (url.username or "", url.netloc.rsplit("@", 1)[1])

    return url._replace(netloc=netloc).geturl()


def literal_ip(host: str) -> Any:
    try:
        return ipaddress.ip_address(host)
    except ValueError:
        return None


def check_jar_url_static(url: urllib.parse.SplitResult, policy: JarFetchPolicy) -> None:
    """What can be known of a jar URL without the network (checkJarURLStatic)."""
    if url.scheme not in ("http", "https"):
        raise JarError("jar_url must be an http:// or https:// URL, got: %s" % redacted(url))

    host = url.hostname or ""

    if not host:
        raise JarError("jar_url has no host: %s" % redacted(url))

    ip = literal_ip(host)

    if ip is not None and not policy.allow_ip(ip):
        raise JarError("jar_url %s: %s is not an address a plugin can be fetched from" % (redacted(url), ip))


def parse_url(raw: str) -> urllib.parse.SplitResult:
    url = urllib.parse.urlsplit(raw)
    # Accessing the port validates it, as Go's url.Parse does.
    url.port  # pylint: disable=pointless-statement

    if url.hostname is not None and " " in url.hostname:
        raise ValueError("invalid character \" \" in host name")

    return url


def check_jar_url(url: urllib.parse.SplitResult, policy: JarFetchPolicy) -> None:
    """check_jar_url_static plus what a host name resolves to (checkJarURL).

    A name that cannot be resolved here is let through: a proxy may resolve
    it, and the connection then succeeds or fails on its own merits.
    """
    check_jar_url_static(url, policy)

    host = url.hostname or ""

    if literal_ip(host) is not None:
        return

    try:
        infos = socket.getaddrinfo(host, url.port or (443 if url.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
    except (socket.gaierror, UnicodeError, OSError):
        return

    for info in infos:
        address = literal_ip(str(info[4][0]).split("%", 1)[0])

        if not policy.allow_ip(address):
            raise JarError(
                "jar_url %s: %s resolves to %s, which is not an address a plugin can be fetched from" % (redacted(url), host, address)
            )


def validate_jar_url(raw: str, has_sha: bool) -> None:
    """The plan-time check of jar_url (validateJarURL): before any API call."""
    try:
        url = parse_url(raw)
    except ValueError as err:
        raise JarError("jar_url must be an http:// or https:// URL: %s" % err) from err

    check_jar_url_static(url, JarFetchPolicy())

    if url.scheme == "http" and not has_sha:
        raise JarError(
            "jar_url uses plain http://, so the download cannot be trusted on its own: "
            "set jar_sha256 to the jar's SHA-256, or use an https:// URL"
        )


def format_bytes(n: int) -> str:
    """Whole mebibytes when the count is one, bytes otherwise (formatBytes)."""
    if n >= 1 << 20 and n % (1 << 20) == 0:
        return "%d MiB" % (n >> 20)

    return "%d bytes" % n


class _CheckedRedirects(urllib.request.HTTPRedirectHandler):
    """Follows at most policy.max_redirects redirects, each checked like the original URL.

    A redirect to plain http:// needs jar_sha256, as a plain http:// jar_url
    does: otherwise an https:// URL could hand the download to a connection
    nothing verifies. The provider checks only the URL given.
    """

    def __init__(self, policy: JarFetchPolicy, has_sha: bool = False) -> None:
        super().__init__()
        self.policy = policy
        self.has_sha = has_sha

    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> Any:
        hops = getattr(req, "jar_redirects", 0) + 1

        if hops > self.policy.max_redirects:
            raise JarError("downloading plugin jar: more than %d redirects" % self.policy.max_redirects)

        try:
            target = parse_url(newurl)
        except ValueError as err:
            raise JarError("downloading plugin jar: bad redirect to %s: %s" % (newurl, err)) from err

        check_jar_url(target, self.policy)

        if target.scheme == "http" and not self.has_sha:
            raise JarError(
                "downloading plugin jar: redirected to plain http:// (%s), so the download cannot be trusted on its own: "
                "set jar_sha256 to the jar's SHA-256" % redacted(target)
            )

        new = super().redirect_request(req, fp, code, msg, headers, newurl)

        if new is not None:
            setattr(new, "jar_redirects", hops)  # noqa: B010 - urllib's Request has no slot for it

        return new


def dial_checked(address: Tuple[str, int], timeout: Any = None, source_address: Any = None, *, policy: JarFetchPolicy) -> socket.socket:
    """socket.create_connection, refusing every address the policy refuses (the provider's DialContext).

    The check sits where the connection is made, so a name that answers
    differently after the check before the request is still refused.
    """
    host, port = address
    last_error: Optional[Exception] = None

    for info in socket.getaddrinfo(host, port, 0, socket.SOCK_STREAM):
        family, socktype, proto, sockaddr = info[0], info[1], info[2], info[4]
        address_text = str(sockaddr[0]).split("%", 1)[0]

        if not policy.allow_ip(literal_ip(address_text)):
            last_error = JarError("%s is not an address a plugin can be fetched from" % address_text)
            continue

        sock = socket.socket(family, socktype, proto)

        try:
            if isinstance(timeout, (int, float)):
                sock.settimeout(timeout)

            if source_address:
                sock.bind(source_address)

            sock.connect(sockaddr)
        except OSError as err:
            sock.close()
            last_error = err
            continue

        return sock

    if last_error is None or isinstance(last_error, JarError):
        raise JarError("connecting to %s: %s" % (host, last_error or "no address"))

    raise last_error


def _direct(req: Any) -> bool:
    """Whether a request connects to its URL's own host rather than to a proxy from the environment."""
    return urllib.parse.urlsplit("//" + req.host).hostname == urllib.parse.urlsplit(req.full_url).hostname


def _checked_connection(connection_class: Any, policy: JarFetchPolicy, host: str, **kwargs: Any) -> Any:
    connection = connection_class(host, **kwargs)
    # http.client opens a connection's socket through this attribute.
    setattr(connection, "_create_connection", functools.partial(dial_checked, policy=policy))  # noqa: B010 - an instance hook

    return connection


class _CheckedHTTPHandler(urllib.request.HTTPHandler):
    """Connects to http:// URLs through dial_checked. A proxy from the environment is trusted."""

    def __init__(self, policy: JarFetchPolicy) -> None:
        super().__init__()
        self.policy = policy

    def http_open(self, req: Any) -> Any:
        if not _direct(req):
            return super().http_open(req)

        return self.do_open(functools.partial(_checked_connection, http.client.HTTPConnection, self.policy), req)


class _CheckedHTTPSHandler(urllib.request.HTTPSHandler):
    """Connects to https:// URLs through dial_checked, verifying certificates as the default handler does."""

    def __init__(self, policy: JarFetchPolicy) -> None:
        super().__init__()
        self.policy = policy

    def https_open(self, req: Any) -> Any:
        if not _direct(req):
            return super().https_open(req)

        return self.do_open(functools.partial(_checked_connection, http.client.HTTPSConnection, self.policy), req)


def download_jar(raw: str, policy: Optional[JarFetchPolicy] = None, has_sha: bool = False) -> str:
    """Fetch the jar at ``raw`` into a temporary ``plugin-*.jar`` file; return its path.

    ``has_sha`` says jar_sha256 is set, which a redirect to plain http:// needs.
    The caller removes the file. As in the provider, the URL and every
    redirect are checked before the request, and the address actually
    connected to is checked again by dial_checked. Unlike the provider, a
    proxy from the environment is not checked: Go's dialer refuses one on a
    loopback address.
    """
    policy = policy or JarFetchPolicy()

    try:
        url = parse_url(raw)
    except ValueError as err:
        raise JarError("parsing jar_url %r: %s" % (raw, err)) from err

    check_jar_url(url, policy)

    # build_opener keeps the ProxyHandler, which honours HTTP(S)_PROXY/NO_PROXY,
    # and replaces the default HTTP and HTTPS handlers with the checked ones.
    opener = urllib.request.build_opener(_CheckedHTTPHandler(policy), _CheckedHTTPSHandler(policy), _CheckedRedirects(policy, has_sha))
    shown = redacted(url)

    try:
        response = opener.open(urllib.request.Request(url.geturl(), method="GET"), timeout=JAR_CONNECT_TIMEOUT)
    except urllib.error.HTTPError as err:
        raise JarError("downloading plugin jar from %s: HTTP %d" % (shown, err.code)) from err
    except JarError:
        raise
    except (urllib.error.URLError, OSError, ValueError, http.client.HTTPException) as err:
        reason = getattr(err, "reason", err)

        if isinstance(reason, JarError):
            raise reason from err

        raise JarError("downloading plugin jar from %s: %s" % (shown, reason)) from err

    with response:
        length = response.headers.get("Content-Length")
        declared = int(length) if length is not None and length.isdigit() else None

        if declared is not None and declared > policy.max_bytes:
            raise JarError(
                "plugin jar from %s is %s, over the %s limit" % (shown, format_bytes(declared), format_bytes(policy.max_bytes))
            )

        handle, path = tempfile.mkstemp(prefix="plugin-", suffix=".jar")
        written = 0
        complete = False

        try:
            with os.fdopen(handle, "wb") as out:
                while True:
                    chunk = response.read(DOWNLOAD_CHUNK)

                    if not chunk:
                        break

                    written += len(chunk)

                    if written > policy.max_bytes:
                        raise JarError("plugin jar from %s is over the %s limit" % (shown, format_bytes(policy.max_bytes)))

                    out.write(chunk)

            # http.client's read(amt) ends quietly when the server closes the
            # connection early; Go's reader reports an unexpected EOF, as here.
            if declared is not None and written < declared:
                raise JarError("downloading plugin jar from %s: the download ended after %d of %d bytes" % (shown, written, declared))

            complete = True
        except JarError:
            raise
        except (OSError, http.client.HTTPException, ValueError) as err:
            # A chunked response cut short raises IncompleteRead (an HTTPException).
            raise JarError("downloading plugin jar from %s: %s" % (shown, err)) from err
        finally:
            if not complete:
                os.remove(path)

    return path


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()

    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(DOWNLOAD_CHUNK), b""):
            digest.update(chunk)

    return digest.hexdigest()


def parse_manifest(text: str) -> Dict[str, str]:
    """The main section of a jar manifest.

    The main section ends at the first blank line; a line starting with a
    single space continues the previous value (the space itself is dropped).
    """
    attributes: Dict[str, str] = {}
    last: Optional[str] = None

    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if line == "":
            break

        if line.startswith(" "):
            if last is not None:
                attributes[last] += line[1:]
            continue

        name, sep, value = line.partition(":")

        if not sep:
            continue

        last = name.strip()
        attributes[last] = value[1:] if value.startswith(" ") else value

    return attributes


def read_manifest(path: str) -> Dict[str, str]:
    try:
        with zipfile.ZipFile(path) as jar:
            data = jar.read("META-INF/MANIFEST.MF")
    except KeyError as err:
        raise JarError("plugin jar %s has no META-INF/MANIFEST.MF" % path) from err
    except (zipfile.BadZipFile, OSError) as err:
        raise JarError("plugin jar %s is not a readable jar: %s" % (path, err)) from err

    return parse_manifest(data.decode("utf-8", "replace"))


@dataclass
class Jar:
    """A resolved, verified plugin jar."""

    path: str
    upload_name: str
    sha256: str
    code: str
    version: Optional[str]
    name: Optional[str]
    temporary: bool = False

    def cleanup(self) -> None:
        if self.temporary and os.path.exists(self.path):
            os.remove(self.path)


def resolve_jar(jar_path: Optional[str], jar_url: Optional[str], want_sha: Optional[str], policy: Optional[JarFetchPolicy] = None) -> Jar:
    """Open, hash, verify and read the manifest of the jar (resolveJar)."""
    temporary = False

    if jar_path:
        path = jar_path
        try:
            with open(path, "rb"):
                pass
        except OSError as err:
            raise JarError("could not read plugin jar %r: %s" % (jar_path, err)) from err
    elif jar_url:
        path = download_jar(jar_url, policy, has_sha=bool(want_sha))
        temporary = True
    else:
        raise JarError("exactly one of jar_path or jar_url must be set")

    try:
        try:
            digest = sha256_file(path)
        except OSError as err:
            raise JarError("hashing plugin jar: %s" % err) from err

        if want_sha and want_sha.lower() != digest.lower():
            raise JarError("plugin jar checksum mismatch: expected %s, got %s" % (want_sha, digest))

        manifest = read_manifest(path)
        code = manifest.get("Morpheus-Code")

        if not code:
            raise JarError("plugin jar %s has no Morpheus-Code in its manifest" % (jar_path or jar_url))
    except JarError:
        if temporary:
            os.remove(path)
        raise

    return Jar(
        path=path,
        upload_name=os.path.basename(path),
        sha256=digest,
        code=code,
        version=manifest.get("Plugin-Version"),
        name=manifest.get("Morpheus-Name"),
        temporary=temporary,
    )


def upload_request(jar: Jar, content: Any) -> Any:
    """The multipart upload: the jar in field ``file``, named so it ends in ``.jar`` (the API refuses others)."""
    from openapi import models as sdk_models  # pylint: disable=import-outside-toplevel

    return sdk_models.UploadPluginRequest(file=sdk_models.UploadPluginFile(file_name=jar.upload_name, content=content, content_type=JAR_CONTENT_TYPE))


# -- decisions ------------------------------------------------------------------


def needs_upload(installed_version: Optional[str], jar_version: Optional[str]) -> bool:
    """An installed plugin is uploaded again when its version is not the jar's.

    A jar without a Plugin-Version cannot be compared and is always uploaded.
    """
    return jar_version is None or installed_version != jar_version


def looks_like_another_plugin(jar: Jar, current: Dict[str, Any]) -> bool:
    """Whether a jar seems to be for another plugin than ``current``.

    The manifest's code alone cannot tell: some plugins install under another
    code (the Exchange's Vault jar says vault-plugin and installs as
    morpheus-hashicorp-vault-plugin). Its name still matches but for case
    (Hashicorp Vault, HashiCorp Vault), so a jar is taken for another
    plugin's only when both its code and its name differ.
    """
    if jar.code == current.get("code"):
        return False

    return (jar.name or "").casefold() != str(current.get("name") or "").casefold()


def is_new_install(found_before: bool, ids_before: Set[int], uploaded_id: int) -> bool:
    """Only a plugin that did not exist before the upload may be removed on failure.

    An upload to a code the lookup did not find can still update a plugin
    registered under another code; its id is then among the ids from before.
    """
    return not found_before and uploaded_id not in ids_before


def is_masked(value: Any) -> bool:
    return isinstance(value, str) and value.startswith(MASK_PREFIX)


def same_config_value(wanted: Any, current: Any) -> bool:
    """A config value compared with the appliance's, on/off booleans translated."""
    if isinstance(wanted, bool):
        return to_bool(current) is wanted

    if current is None:
        return wanted is None or wanted == ""

    if isinstance(wanted, (int, float)) and isinstance(current, str):
        return str(wanted) == current

    return wanted == current


def wire_value(value: Any) -> Any:
    """A config value as sent: a boolean as the appliance's on/off."""
    return to_onoff(value) if isinstance(value, bool) else value


def wire_config(config: Dict[str, Any]) -> Dict[str, Any]:
    """The config as sent: booleans as the appliance's on/off."""
    return {key: wire_value(value) for key, value in config.items()}


def config_changes(wanted: Dict[str, Any], current: Dict[str, Any], resend_secrets: bool) -> List[str]:
    """The keys of ``wanted`` that differ from the appliance's ``current`` config.

    A masked key cannot be compared: it is in sync unless secrets are re-sent.
    """
    changed: List[str] = []

    for key, value in wanted.items():
        if is_masked(current.get(key)):
            if resend_secrets:
                changed.append(key)
            continue

        if not same_config_value(value, current.get(key)):
            changed.append(key)

    return changed


def clean_config(config: Any) -> Optional[Dict[str, Any]]:
    """The config as returned: without the <key>Hash companion of each masked key.

    The companion is a deterministic HMAC of the secret.
    """
    if not isinstance(config, dict) or not config:
        return None

    masked = {key for key, value in config.items() if is_masked(value)}

    return {key: value for key, value in config.items() if not (key.endswith("Hash") and key[: -len("Hash")] in masked)}


def put_config(wanted: Dict[str, Any], current: Dict[str, Any], settings: Set[str], send_secrets: bool) -> Dict[str, Any]:
    """The config sent with PUT /api/plugins/{id}: every setting, not only the given ones.

    The appliance applies each setting the plugin declares from the PUT
    (MorpheusUtils.applyOptionTypes): a setting the body leaves out is
    cleared, and one sent as the mask keeps its stored value. So the body
    carries the given value of each key, the current value of every setting
    not given, and the mask for a secret that is not being sent (an update
    with update_secrets=on_create). A PUT without config leaves every setting
    alone (PluginManagerService.updatePlugin applies them only when config is
    a map), so enabled can change on its own.
    """
    body: Dict[str, Any] = {}

    for name in sorted(settings | set(wanted)):
        if name in wanted and (send_secrets or not is_masked(current.get(name))):
            body[name] = wire_value(wanted[name])
        elif name in current:
            body[name] = current[name]

    return body


def update_body(enabled: Optional[bool], config: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """The PUT /api/plugins/{id} body: enabled only when it is to change, config as put_config builds it."""
    plugin: Dict[str, Any] = {}

    if enabled is not None:
        plugin["enabled"] = enabled

    if config is not None:
        plugin["config"] = config

    return {"plugin": plugin}


def config_of(api_plugin: Dict[str, Any]) -> Dict[str, Any]:
    """The plugin's config map as the appliance returns it, {} when it has none."""
    config = api_plugin.get("config")

    return config if isinstance(config, dict) else {}


def setting_names(api_plugin: Dict[str, Any]) -> Set[str]:
    """The config keys the plugin declares (its option types' field names)."""
    names: Set[str] = set()

    for option in api_plugin.get("optionTypes") or []:
        if isinstance(option, dict) and option.get("fieldName") and option.get("fieldContext", "config") == "config":
            names.add(option["fieldName"])

    return names


def secret_setting_names(api_plugin: Dict[str, Any]) -> Set[str]:
    """The settings the appliance keeps secret: the plugin's password fields and the keys it returns masked."""
    names: Set[str] = {key for key, value in config_of(api_plugin).items() if is_masked(value)}

    for option in api_plugin.get("optionTypes") or []:
        if (
            isinstance(option, dict)
            and option.get("fieldName")
            and option.get("type") == "password"
            and option.get("fieldContext", "config") == "config"
        ):
            names.add(option["fieldName"])

    return names


def no_log_strings(value: Any) -> Set[str]:
    """The strings Ansible masks for the value of a no_log argument.

    As its _list_no_log_values: every non-empty string and every number in
    the value, nested ones included; booleans and None are not masked.
    """
    if isinstance(value, str):
        return {value} if value else set()

    if isinstance(value, dict):
        value = list(value.values())

    strings: Set[str] = set()

    if isinstance(value, (list, tuple, set, frozenset)):
        for item in value:
            strings |= no_log_strings(item)
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        strings.add(str(value))

    return strings


def unmasked_config_values(config: Dict[str, Any], api_plugin: Dict[str, Any], argument_spec: Dict[str, Any], params: Dict[str, Any]) -> Set[str]:
    """The no_log strings of config that need no masking, now the plugin's settings are known.

    config is no_log, so Ansible masks each of its values wherever it appears
    in the result, inside other values too: a setting of 2 would mask a plugin
    id of 21 and a version of 1.4.2. A value needs no masking when it is given
    only to settings the plugin declares and does not keep secret. One given
    to a secret, to a key named like one (is_secret_key), to a key the plugin
    does not declare, or carried by another no_log argument (the API token or
    password) stays masked.
    """
    declared = setting_names(api_plugin)
    secret = secret_setting_names(api_plugin)
    shown: Set[str] = set()
    kept: Set[str] = set()

    for key, value in config.items():
        if key in declared and key not in secret and not is_secret_key(key):
            shown |= no_log_strings(value)
        else:
            kept |= no_log_strings(value)

    for name, spec in argument_spec.items():
        if name != "config" and spec.get("no_log") and params.get(name) is not None:
            kept |= no_log_strings(params[name])

    return shown - kept


def sort_providers(providers: Any) -> List[Dict[str, Any]]:
    entries = [{"name": p.get("name"), "type": p.get("type")} for p in providers or [] if isinstance(p, dict)]

    return sorted(entries, key=lambda p: (p["type"] or "", p["name"] or ""))


def plugin_from_api(api: Dict[str, Any], jar: Optional[Jar], params: Dict[str, Any]) -> Dict[str, Any]:
    """The RETURN payload for a plugin read from GET /api/plugins/{id}."""
    model = PluginModel(
        author=api.get("author"),
        code=api.get("code"),
        config=clean_config(api.get("config")),
        date_created=api.get("dateCreated"),
        description=api.get("description"),
        enabled=api.get("enabled"),
        has_valid_update=api.get("hasValidUpdate"),
        id=api.get("id"),
        is_prepackaged=api.get("isPrepackaged"),
        issue_tracker_url=api.get("issueTrackerUrl"),
        jar_path=params.get("jar_path") if jar else None,
        jar_url=params.get("jar_url") if jar else None,
        jar_sha256=jar.sha256 if jar else None,
        last_updated=api.get("lastUpdated"),
        name=api.get("name"),
        source_code_location_url=api.get("sourceCodeLocationUrl"),
        status=api.get("status"),
        status_message=api.get("statusMessage"),
        valid=api.get("valid"),
        version=api.get("version"),
        website_url=api.get("websiteUrl"),
    )
    data = model.to_dict(omit_none=False)
    data["providers"] = sort_providers(api.get("providers"))

    for name in schema.WRITE_ONLY_FIELDS:
        data.pop(name, None)

    return data


class PluginModule(MorpheusModule):
    """MorpheusModule that removes a new install before reporting any failure.

    api_call() reports API failures through fail_json() itself, so this is the
    one place every failure after the upload passes through: a new install the
    run cannot finish -- it does not load, its settings are refused, or an API
    request fails -- is removed first, as the collection removes a failed create.
    """

    # Set by PluginManager while a new install is being finished: removes it
    # and says how that went, without failing the module itself.
    on_failure: Optional[Callable[[], str]] = None

    def fail_json(self, msg: str, **kwargs: Any) -> NoReturn:
        on_failure = self.on_failure

        if on_failure is not None:
            # Cleared first, so a failure while removing is reported as it is.
            self.on_failure = None
            msg = "%s; %s" % (msg, on_failure())

        super().fail_json(msg=msg, **kwargs)


class PluginManager:
    def __init__(self, module: PluginModule) -> None:
        self.module = module
        self.params = module.params
        self.deadline: Optional[float] = None
        self.resend_secrets = self.params["update_secrets"] == "always"
        self.jar: Optional[Jar] = None

        config = self.params.get("config")

        if config is not None and not isinstance(config, dict):
            module.fail_json(msg="config must be a dictionary of the plugin's settings")

        self.config: Optional[Dict[str, Any]] = config
        # config is no_log (EXTRA_ARGUMENT_SPEC): every value of it stays
        # masked until unmask_settings knows the plugin's settings.

    # -- the run's deadline -----------------------------------------------------

    def run_deadline(self) -> float:
        """The run's one wait_timeout deadline, set by its first upload or wait."""
        deadline = self.deadline

        if deadline is None:
            deadline = self.deadline = time.monotonic() + self.params["wait_timeout"]

        return deadline

    def remaining_ms(self) -> int:
        return max(1000, int((self.run_deadline() - time.monotonic()) * 1000))

    # -- the jar ------------------------------------------------------------------

    def resolve(self) -> None:
        """Validate jar_url, then fetch, hash, verify and read the jar: all before any API call."""
        jar_path, jar_url = self.params.get("jar_path"), self.params.get("jar_url")

        if not jar_path and not jar_url:
            return

        try:
            if jar_url:
                validate_jar_url(jar_url, bool(self.params.get("jar_sha256")))

            self.jar = resolve_jar(jar_path, jar_url, self.params.get("jar_sha256"))
        except JarError as err:
            self.module.fail_json(msg=str(err))

    def cleanup(self) -> None:
        if self.jar is not None:
            self.jar.cleanup()

    # -- API calls ----------------------------------------------------------------

    def get(self, plugin_id: int, what: str) -> Optional[Dict[str, Any]]:
        """GET /api/plugins/{id}, or None on a 404.

        Read as JSON rather than through get_plugin: the specification types
        the plugin's config as an object without properties, so the generated
        model (GetPluginConfig) drops every config key.
        """
        try:
            body = self.module.request_json("GET", PLUGIN_PATH % plugin_id)
        except Exception as err:  # noqa: BLE001 - a 404 is "absent"; anything else is reported by api_call
            if self.module.is_not_found(err):
                return None

            with self.module.api_call(what):
                raise

        plugin = body.get("plugin") if isinstance(body, dict) else None

        if not isinstance(plugin, dict):
            self.module.fail_json(msg="%s: plugin %d: API returned an empty plugin" % (what, plugin_id))

        return plugin

    def must_get(self, plugin_id: int, what: str) -> Dict[str, Any]:
        plugin = self.get(plugin_id, what)

        if plugin is None:
            self.module.fail_json(msg="%s: plugin %d does not exist" % (what, plugin_id))

        return plugin

    def list_ids(self, what: str) -> Set[int]:
        """Every installed plugin's id (the endpoint pages)."""
        ids: Set[int] = set()
        offset = 0

        while True:
            with self.module.api_call(what):
                response = self.module.sdk.plugins.list_plugins(max=100, offset=offset)

            page = response.plugins or []
            ids.update(p.id for p in page if p.id is not None)
            offset += len(page)
            total = response.meta.total if response.meta is not None and response.meta.total is not None else offset

            if not page or offset >= total:
                return ids

    def find_by_code(self, code: str) -> Optional[Dict[str, Any]]:
        what = "looking up plugin code %r" % code

        with self.module.api_call(what):
            response = self.module.sdk.plugins.list_plugins(code=code, max=100)

        for entry in response.plugins or []:
            if entry.code == code and entry.id is not None:
                return self.get(entry.id, what)

        return None

    def find(self) -> Optional[Dict[str, Any]]:
        if self.params.get("id") is not None:
            return self.get(self.params["id"], "reading plugin %d" % self.params["id"])

        if self.jar is not None:
            return self.find_by_code(self.jar.code)

        return None

    def require_jar(self) -> Jar:
        if self.jar is None:
            self.module.fail_json(msg="a plugin jar is needed: give jar_path or jar_url")

        return self.jar

    def upload(self, what: str) -> Dict[str, Any]:
        """POST /api/plugins/upload, never retried, bounded by the run's deadline."""
        jar = self.require_jar()

        with open(jar.path, "rb") as content:
            request = upload_request(jar, content)

            with self.module.api_call(what):
                # retries=None: an upload is never retried automatically.
                response = self.module.sdk.plugins.upload_plugin(request=request, retries=None, timeout_ms=self.remaining_ms())

        plugin = response.plugin

        if response.success is False or plugin is None or plugin.id is None:
            self.module.fail_json(msg="%s: the upload response did not include a plugin id" % what)

        return {"id": plugin.id, "code": plugin.code}

    def put(self, plugin_id: int, enabled: Optional[bool], config: Optional[Dict[str, Any]], what: str) -> Optional[str]:
        """PUT /api/plugins/{id}; return the appliance's refusal, or None.

        Sent as JSON rather than through update_plugin: the generated request
        model (UpdatePluginConfigRequest) has no properties and would send
        every config as {}. A refusal can come as HTTP 200 with
        {"success": false, ...}, as for the delete, and reading the plugin back
        cannot show it for a secret, which comes back masked either way.
        """
        with self.module.api_call("%s: applying plugin enabled/config" % what):
            body = self.module.request_json("PUT", PLUGIN_PATH % plugin_id, update_body(enabled, config))

        if not isinstance(body, dict) or body.get("success") is not False:
            return None

        details = [str(body["msg"])] if body.get("msg") else []

        if body.get("errors"):
            details.append("errors: %s" % body["errors"])

        return "%s: applying plugin enabled/config: %s" % (what, "; ".join(details) or "the appliance refused the change")

    def remove(self, plugin_id: int, what: str) -> None:
        """DELETE /api/plugins/{id}, then wait until the GET returns 404.

        Sent as JSON rather than through remove_plugin: a failure is HTTP 200
        with {"success": false, "msg": ...}, and the generated response model
        drops msg.
        """
        try:
            body = self.module.request_json("DELETE", PLUGIN_PATH % plugin_id)
        except Exception as err:  # noqa: BLE001 - a 404 means already gone
            if self.module.is_not_found(err):
                return

            with self.module.api_call(what):
                raise

        if isinstance(body, dict) and body.get("success") is False:
            self.module.fail_json(msg="%s: %s" % (what, body.get("msg") or "the appliance refused the delete"))

        deadline = self.run_deadline()

        while self.get(plugin_id, what) is not None:
            if time.monotonic() >= deadline:
                self.module.fail_json(msg="%s: plugin %d still exists after %d seconds" % (what, plugin_id, self.params["wait_timeout"]))

            time.sleep(POLL_INTERVAL)

    def remove_new_install(self, plugin_id: int) -> str:
        """Remove a new install the run cannot finish, and say how that went.

        Called from fail_json(), so it reports a problem rather than failing.
        It waits for the plugin to be gone within what is left of
        wait_timeout, and at least UNDO_WAIT seconds.
        """

        def reason(err: Exception) -> Any:
            return self.module.describe_api_error(err) if self.module.is_api_error(err) else err

        try:
            body = self.module.request_json("DELETE", PLUGIN_PATH % plugin_id)
        except Exception as err:  # noqa: BLE001 - reported in the failure, never raised from it
            if self.module.is_not_found(err):
                return "the new install was removed"

            return "the new install, plugin %d, could not be removed: %s" % (plugin_id, reason(err))

        if isinstance(body, dict) and body.get("success") is False:
            return "the appliance refused to remove the new install, plugin %d: %s" % (plugin_id, body.get("msg") or "no reason given")

        deadline = max(self.run_deadline(), time.monotonic() + UNDO_WAIT)

        while True:
            try:
                self.module.request_json("GET", PLUGIN_PATH % plugin_id)
            except Exception as err:  # noqa: BLE001 - as above
                if self.module.is_not_found(err):
                    return "the new install was removed"

                return "the new install, plugin %d, is being removed, but checking on it failed: %s" % (plugin_id, reason(err))

            if time.monotonic() >= deadline:
                return "the new install, plugin %d, was still being removed when the wait ended" % plugin_id

            time.sleep(POLL_INTERVAL)

    def poll_loaded(self, plugin_id: int, deadline: float, version: Optional[str] = None) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        """Wait for status loaded, at ``version`` when given; return (plugin, None) or (None, failure).

        After an upload the version is checked too: the appliance records the
        new version before it answers the upload, so a loaded plugin at another
        version is one the upload did not take effect on.
        """
        what = "plugin %d" % plugin_id

        while True:
            plugin = self.get(plugin_id, "waiting for %s to load" % what)
            status = (plugin or {}).get("status") or ""
            loaded_version = (plugin or {}).get("version")

            if status == STATUS_LOADED and (version is None or loaded_version == version):
                return plugin, None

            if status == STATUS_ERROR:
                message = (plugin or {}).get("statusMessage")

                return None, "%s: failed to load%s" % (what, ": %s" % message if message else "")

            if time.monotonic() >= deadline:
                if status == STATUS_LOADED:
                    return None, "%s: loaded at version %r, not the jar's %r, when the wait timed out" % (what, loaded_version, version)

                return None, "%s: still loading (status %r) when the wait timed out" % (what, status)

            time.sleep(POLL_INTERVAL)

    # -- enabled and config -------------------------------------------------------

    def unmask_settings(self, api_plugin: Optional[Dict[str, Any]]) -> None:
        """Unmask the config values of the plugin's settings that are not secrets, once they are known.

        Until then every value of config stays masked, as Ansible masks a
        no_log argument: on a run that fails before the plugin is read, and
        in a check-mode install.
        """
        if self.config and api_plugin is not None:
            self.module.no_log_values.difference_update(
                unmasked_config_values(self.config, api_plugin, self.module.argument_spec, self.params)
            )

    def settings_changes(self, current: Dict[str, Any], enabled: Optional[bool], creating: bool) -> Tuple[Optional[bool], Optional[Dict[str, Any]]]:
        """(enabled to send, config to send) -- None for what is in sync."""
        send_enabled = enabled if enabled is not None and enabled != current.get("enabled") else None
        send_config: Optional[Dict[str, Any]] = None

        if self.config is not None:
            current_cfg = config_of(current)

            if creating or config_changes(self.config, current_cfg, self.resend_secrets):
                send_config = self.config

        if creating and send_config == {}:
            send_config = None

        return send_enabled, send_config

    def refuse_unknown_settings(self, current: Dict[str, Any], what: str) -> Optional[str]:
        """A config key the plugin does not declare would be ignored by the appliance."""
        if not self.config:
            return None

        unknown = sorted(set(self.config) - setting_names(current))

        if unknown:
            return "%s: the plugin has no setting %s; the appliance would ignore %s" % (
                what,
                ", ".join(unknown),
                "it" if len(unknown) == 1 else "them",
            )

        return None

    def apply_settings(
        self, plugin_id: int, current: Dict[str, Any], enabled: Optional[bool], creating: bool, what: str
    ) -> Tuple[Dict[str, Any], Optional[str]]:
        """Send the PUT when enabled/config differ, then the settle wait; return (plugin, failure).

        Every config key given must be one of the plugin's settings, whether
        or not anything differs: a key the plugin does not declare compares
        equal to "" or None, and would otherwise pass unnoticed.
        """
        failure = self.refuse_unknown_settings(current, what)
        self.unmask_settings(current)

        if failure:
            return current, failure

        send_enabled, send_config = self.settings_changes(current, enabled, creating)

        if send_enabled is None and send_config is None:
            return current, None

        body_config: Optional[Dict[str, Any]] = None

        if send_config is not None:
            body_config = put_config(send_config, config_of(current), setting_names(current), creating or self.resend_secrets)

        failure = self.put(plugin_id, send_enabled, body_config, what)

        if failure:
            return current, failure

        settled, failure = self.poll_loaded(plugin_id, min(self.run_deadline(), time.monotonic() + SETTLE_TIMEOUT))

        if failure or settled is None:
            return current, failure

        if send_enabled is not None and settled.get("enabled") != send_enabled:
            return settled, "%s: the appliance did not apply enabled=%s" % (what, send_enabled)

        if send_config is not None:
            stored = config_of(settled)
            ignored = [key for key in config_changes(send_config, stored, False) if not is_masked(stored.get(key))]

            if ignored:
                return settled, "%s: the appliance did not store config %s" % (what, ", ".join(sorted(ignored)))

        return settled, None

    # -- state handlers -------------------------------------------------------------

    def predicted(self, current: Optional[Dict[str, Any]], enabled: Optional[bool]) -> Dict[str, Any]:
        """The plugin as a run would leave it, for check mode."""
        self.unmask_settings(current)
        after = dict(current or {})

        if self.jar is not None:
            if current is None:
                after.update({"code": self.jar.code, "name": self.jar.name})
            after["version"] = self.jar.version

        if enabled is not None:
            after["enabled"] = enabled

        if self.config is not None:
            cfg = dict(after.get("config") or {})
            # Only the installed version's settings: whether any other key is a
            # secret, and so stays masked, is not known until the run installs
            # or upgrades the plugin.
            declared = setting_names(current) if current is not None else set()
            cfg.update(wire_config({key: value for key, value in self.config.items() if key in declared and not is_masked(cfg.get(key))}))
            after["config"] = cfg

        return plugin_from_api(after, self.jar, self.params)

    def ensure_present(self) -> Dict[str, Any]:
        current = self.find()

        if current is None:
            if self.params.get("id") is not None:
                self.module.fail_json(msg="plugin %d does not exist; give jar_path or jar_url without id to install it" % self.params["id"])

            return self.install()

        return self.update(current)

    def install(self) -> Dict[str, Any]:
        what = "installing plugin %r" % (self.jar.code if self.jar else None)
        self.module.validate_create(self.params, what)
        jar = self.require_jar()

        desired = PluginModel(enabled=self.params.get("enabled"))
        self.module.apply_create_defaults(desired)

        if self.module.check_mode:
            after = self.predicted(None, desired.enabled)

            return {"changed": True, "plugin": after, "diff": {"before": None, "after": after}}

        ids_before = self.list_ids(what)
        uploaded = self.upload(what)
        plugin_id = uploaded["id"]
        new = is_new_install(False, ids_before, plugin_id)

        if new:
            # Until the install is finished, every failure -- an API error that
            # api_call() reports included -- removes it first (PluginModule).
            self.module.on_failure = functools.partial(self.remove_new_install, plugin_id)

        if uploaded["code"] != jar.code:
            self.module.warn(
                "the jar's manifest code is %r but the appliance installed it as %r: the lookup by manifest code "
                "finds nothing, so every run uploads the jar again; pass id=%d to manage it" % (jar.code, uploaded["code"], plugin_id)
            )

        loaded, failure = self.poll_loaded(plugin_id, self.run_deadline(), jar.version)

        if loaded is None:
            self.module.fail_json(msg="%s: %s" % (what, failure or "plugin %d did not load" % plugin_id), plugin={"id": plugin_id})

        final, failure = self.apply_settings(plugin_id, loaded, desired.enabled, new, what)

        if failure:
            self.module.fail_json(msg="%s: %s" % (what, failure), plugin={"id": plugin_id})

        self.module.on_failure = None
        after = plugin_from_api(final, self.jar, self.params)

        return {"changed": True, "plugin": after, "diff": {"before": None, "after": after}}

    def update(self, current: Dict[str, Any]) -> Dict[str, Any]:
        plugin_id = int(current["id"])
        what = "updating plugin %d" % plugin_id
        before = plugin_from_api(current, None, self.params)
        upload = self.jar is not None and needs_upload(current.get("version"), self.jar.version)

        if self.jar is not None and not upload and looks_like_another_plugin(self.jar, current):
            # Only an upload proves which plugin a jar is for (the provider's
            # code check runs after it); at the same version there is none.
            self.module.warn(
                "the jar's manifest is for plugin %r (code %r), not plugin %d %r (code %r); nothing was uploaded because "
                "both report version %r: check that the jar is this plugin's"
                % (self.jar.name, self.jar.code, plugin_id, current.get("name"), current.get("code"), self.jar.version)
            )

        # Uploads re-enable a plugin: restore the requested value, or the one from before.
        enabled = self.params.get("enabled")
        restore = enabled if enabled is not None else current.get("enabled")

        if self.module.check_mode:
            # The installed version's settings; an upload may bring others,
            # so the keys are then checked when the change is made.
            failure = None if upload else self.refuse_unknown_settings(current, what)

            if failure:
                self.module.fail_json(msg=failure, plugin=before)

            send_enabled, send_config = self.settings_changes(current, enabled, False)
            if not upload and send_enabled is None and send_config is None:
                return {"changed": False, "plugin": plugin_from_api(current, self.jar, self.params)}

            after = self.predicted(current, restore if upload else enabled)

            return {"changed": True, "plugin": after, "diff": {"before": before, "after": after}}

        changed = False

        if upload:
            uploaded = self.upload(what)
            want_code = current.get("code")

            if uploaded["code"] != want_code:
                self.module.fail_json(
                    msg="%s: the uploaded jar is plugin code %r but this task manages plugin code %r; a jar with a "
                    "different code installs a separate plugin instead of updating this one: the upload went to "
                    "plugin %d, which is left in place" % (what, uploaded["code"], want_code, uploaded["id"]),
                    plugin={"id": uploaded["id"], "code": uploaded["code"]},
                )

            reloaded, failure = self.poll_loaded(plugin_id, self.run_deadline(), self.require_jar().version)

            if reloaded is None:
                self.module.fail_json(msg="%s: %s; the upgrade is left in place" % (what, failure), plugin={"id": plugin_id})

            current = reloaded
            changed = True

        final, failure = self.apply_settings(plugin_id, current, restore if upload else enabled, False, what)

        if failure:
            self.module.fail_json(msg=failure, plugin=plugin_from_api(final, self.jar, self.params))

        changed = changed or final is not current
        after = plugin_from_api(final, self.jar, self.params)
        result: Dict[str, Any] = {"changed": changed, "plugin": after}

        if changed:
            result["diff"] = {"before": before, "after": after}

        return result

    def ensure_absent(self) -> Dict[str, Any]:
        current = self.find()

        if current is None:
            return {"changed": False, "plugin": None}

        before = plugin_from_api(current, self.jar, self.params)
        diff = {"before": before, "after": None}

        if not self.module.check_mode:
            self.remove(int(current["id"]), "deleting plugin %d" % current["id"])

        return {"changed": True, "plugin": before, "diff": diff}


# The module's own arguments, composed over the generated schema. config keeps
# its generated type but is no_log, which leaves it out of the invocation
# Ansible logs before the module runs; PluginManager unmasks the values of the
# settings that are not secrets once it knows them (unmask_settings).
EXTRA_ARGUMENT_SPEC: Dict[str, Dict[str, Any]] = {
    "config": {"type": "raw", "no_log": True},
    # A mode, not a secret: no_log is set explicitly so Ansible's "*secret*"
    # heuristic does not warn.
    "update_secrets": {"type": "str", "choices": ["on_create", "always"], "default": "on_create", "no_log": False},
    "wait_timeout": {"type": "int", "default": 600},
}


def main() -> None:
    module = PluginModule(
        schema,
        extra_argument_spec=EXTRA_ARGUMENT_SPEC,
        required_one_of=[["id", "jar_path", "jar_url"]],
        supports_check_mode=True,
    )

    manager = PluginManager(module)

    try:
        manager.resolve()

        if module.params["state"] == "absent":
            result = manager.ensure_absent()
        else:
            result = manager.ensure_present()
    finally:
        manager.cleanup()

    module.exit_json(**result)


if __name__ == "__main__":
    main()
