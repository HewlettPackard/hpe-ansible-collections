# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""The helpers the affinity group modules share (module_utils/affinity.py):
the membership as the API reports it against how it is sent, the merge that
never removes a member, and the lock around a group's read-modify-write.

The provider's affinityread_test.go: TestServersFromList -> test_server_ids;
TestIDsFromList and TestNewIDFromList recover a created group's id from a
listing, which no caller needs (the create response carries the id).
"""

from __future__ import annotations

import fcntl
import os
import stat
import tempfile

import pytest

from ansible_collections.hpe.morpheus.plugins.module_utils import affinity
from ansible_collections.hpe.morpheus.tests.unit import payloads


def test_server_ids():
    """The API reports members as {id, name} objects (SDK models, or dicts
    from a raw read) and takes ids: the ids, in canonical order, without
    duplicates; an empty or missing list is an empty list, not None."""
    response = payloads.get_cluster_affinity_group(servers=[{"id": 3, "name": "c"}, {"id": 1, "name": "a"}, {"id": 3, "name": "c"}, {"name": "no id"}])

    assert response.affinity_group is not None
    assert affinity.server_ids(response.affinity_group.servers) == [1, 3]
    assert affinity.server_ids([{"id": 2}, {"id": "1"}]) == [1, 2]
    assert affinity.server_ids([]) == []
    assert affinity.server_ids(None) == []


def test_merged_members_keeps_what_the_group_holds():
    assert affinity.merged_members([3, 1], [2, 1]) == [1, 2, 3]
    assert affinity.merged_members([], [5]) == [5]
    assert affinity.merged_members([5], []) == [5]


def test_membership_lock_is_held_for_the_block_and_released_after(tmp_path):
    """The lock is a file lock keyed by scope, parent and group, so two
    forks of one controller writing the same group take turns; it is
    released on the way out, however the block ends."""
    path = str(tmp_path / "cluster-15056-6221.lock")

    def contended() -> bool:
        probe = os.open(path, os.O_RDWR)
        try:
            fcntl.flock(probe, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        else:
            fcntl.flock(probe, fcntl.LOCK_UN)
            return False
        finally:
            os.close(probe)

    with affinity.membership_lock("cluster", 15056, 6221, str(tmp_path)):
        assert os.path.exists(path)
        assert contended()

    assert not contended()

    with pytest.raises(RuntimeError):
        with affinity.membership_lock("cluster", 15056, 6221, str(tmp_path)):
            raise RuntimeError("the write failed")

    assert not contended()


def test_the_lock_files_live_in_a_directory_of_this_users_own(tmp_path, monkeypatch):
    """The system temp directory is shared: another user's lock file there
    could not be opened, and one they hold would hold every fork. The lock
    files therefore live in a private directory of this user's under it,
    and a directory another user could reach under that name (here: open to
    the group) is refused rather than used."""
    monkeypatch.setattr(tempfile, "gettempdir", lambda: str(tmp_path))

    directory = affinity.lock_directory()

    assert directory == str(tmp_path / ("hpe-morpheus-affinity-%d" % os.getuid()))
    assert stat.S_IMODE(os.stat(directory).st_mode) == 0o700

    os.chmod(directory, 0o770)

    with pytest.raises(PermissionError):
        affinity.lock_directory()
