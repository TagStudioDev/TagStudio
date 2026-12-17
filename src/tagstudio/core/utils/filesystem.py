# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: MIT


import platform
from pathlib import Path

import psutil
import structlog

logger = structlog.get_logger(__name__)


def is_network_fs(path: Path) -> bool:
    """Whether the path is on a network filesystem."""
    path = path.resolve()
    if path.anchor.startswith(r"\\"):  # Windows UNC path
        return True
    mounts = [p for p in psutil.disk_partitions(all=True) if path.is_relative_to(p.mountpoint)]
    mount = max(mounts, key=lambda p: len(p.mountpoint))  # Use the longest matching mount point
    is_remote = "remote" in mount.opts.split(",")  # Windows 'remote' option
    return is_remote or mount.fstype in {
        "cifs",
        "fuse.sshfs",
        "nfs",
        "nfs4",
        "smb3",
        "smbfs",
    }


def is_fs_case_sensitive() -> bool:
    """Whether the filesystem is case sensitive.

    NOTE: Not authoritative for OSes other than Windows.
    """
    # TODO: Make this more robust instead of assuming Windows == NTFS/exFAT
    # and other OS filesystems are automatically case sensitive.
    return platform.system() != "Windows"
