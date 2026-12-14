# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""The lookup every ``*_info`` module shares: find exactly one object by id or by name.

A lookup selects by ``id`` (a GET; a 404 fails) or by ``name`` (a filtered
list, one page of at most ``PAGE_SIZE``, then a case-insensitive match over
the entries; no match or more than one fails). Every Morpheus list endpoint
filters names case-insensitively (an ``ilike``, or an ``eq`` under the
database's collation), so the match never refuses a name the API itself
matched; a same-name collision fails with the candidates' ids rather than
picking one. A name match is always re-read by id, so the object a module
maps is the full GET shape whichever selector the playbook used - list
entries are summaries, sometimes with different types.

Failure messages contain the phrases ``no <noun> found`` and
``multiple <plural> were returned``, which playbooks (and the integration
targets) may match on.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Tuple, TypeVar

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule

T = TypeVar("T")
E = TypeVar("E")

# The page size of a name lookup; more matches than this fail the lookup.
PAGE_SIZE = 100


def find_one(
    module: MorpheusModule,
    noun: str,
    plural: str,
    object_id: Optional[int],
    name: Optional[str],
    get: Callable[[int], Optional[T]],
    search: Callable[[str, int], Tuple[List[E], Optional[int]]],
    id_of: Callable[[E], Optional[int]],
    name_of: Callable[[E], Optional[str]],
    key: str = "name",
    scope: str = "",
    label_of: Optional[Callable[[E], str]] = None,
) -> T:
    """Return the one object selected by ``object_id`` or ``name``; fail the module otherwise.

    ``get(id)`` reads the object (None when the response carries none);
    ``search(name, max)`` lists the candidates and returns them with the
    API's reported total (None when not reported); ``id_of``/``name_of``
    read a list entry. Names are compared case-insensitively. ``scope``
    (for example ``"in cluster 3 (cloud 1)"``) names the filters ``search``
    applies; it is appended to the name-lookup failure messages. ``label_of``
    describes a list entry (for example ``"7 (cloud 1)"``); when given, the
    ambiguous-match failure also carries the matches as ``candidates``, so
    a playbook can tell which filter would select one.

    ``key`` is the selector's argument name, used in the failure messages:
    a lookup by another natural key (a plugin's ``code``) passes it, and
    ``name``/``name_of`` then carry that key's value.
    """
    suffix = " " + scope if scope else ""

    if object_id is not None:
        return read(module, noun, object_id, get)

    if name is None or not name.strip():
        # A blank name matches nothing; refuse it before any call.
        module.fail_json(msg="%s must not be empty" % key)

    with module.api_call("looking up %s %r" % (noun, name)):
        entries, total = search(name, PAGE_SIZE)

    if total is not None and total > len(entries):
        module.fail_json(msg="looking up %s %r: %d %s match, more than one page; use id to select one" % (noun, name, total, plural))

    wanted = name.casefold()
    matches = [entry for entry in entries if (name_of(entry) or "").casefold() == wanted]

    if not matches:
        module.fail_json(msg="no %s found with %s %r%s" % (noun, key, name, suffix))

    if len(matches) > 1:
        details: Dict[str, Any] = {"ids": [id_of(entry) for entry in matches]}

        if label_of is not None:
            details["candidates"] = [label_of(entry) for entry in matches]

        module.fail_json(msg="multiple %s were returned for %s %r%s; use id to select one" % (plural, key, name, suffix), **details)

    match_id = id_of(matches[0])

    if match_id is None:
        module.fail_json(msg="looking up %s %r: the API returned a %s without an id" % (noun, name, noun))

    return read(module, noun, match_id, get)


def read(module: MorpheusModule, noun: str, object_id: int, get: Callable[[int], Optional[T]]) -> T:
    """Read one object by id; a 404 fails with ``no <noun> found with id <id>``."""
    try:
        found = get(object_id)
    except Exception as err:  # noqa: BLE001 - anything but a 404 is re-raised through api_call
        if module.is_not_found(err):
            module.fail_json(msg="no %s found with id %s" % (noun, object_id))

        with module.api_call("reading %s %s" % (noun, object_id)):
            raise

    if found is None:
        module.fail_json(msg="reading %s %s: the API returned no %s object" % (noun, object_id, noun))

    return found
