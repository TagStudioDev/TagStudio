# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


import shutil
import subprocess
import sys
from pathlib import Path

import structlog

from tagstudio.core.utils.normalization import exists, is_file, path_on_disk
from tagstudio.core.utils.silent_subprocess import silent_popen  # pyright: ignore
from tagstudio.qt.app_settings import AppSettings

logger = structlog.get_logger(__name__)


def _open(path: str | Path, file_manager: bool = False, windows_start_command: bool = False):
    """Open a file in the default application or file explorer.

    Args:
        path (str): The path to the file to open.
        file_manager (bool, optional): Whether to open the file in the file manager
            (e.g. Finder on macOS). Defaults to False.
        windows_start_command (bool): Flag to determine if the older 'start' command should be used
            on Windows for opening files. This fixes issues on some systems in niche cases.
    """
    path = Path(path)
    logger.info("[FileOpener] Opening file...", path=path)
    if not exists(path):
        logger.error("[FileOpener] File not found", path=path)
        return

    path = str(path_on_disk(path).resolve())
    try:
        if sys.platform == "win32":
            if file_manager:
                command_name = "explorer"
                command_arg = f'/select,"{path}"'

                # For some reason, if the args are passed in a list, this will error when the
                # path has spaces, even while surrounded in double quotes.
                silent_popen(
                    command_name + command_arg,
                    shell=True,
                    close_fds=True,
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
                    | subprocess.CREATE_BREAKAWAY_FROM_JOB,
                )
            else:
                if windows_start_command:
                    command_name = "start"
                    # First parameter is for title, NOT filepath
                    command_args = ["", path]
                    silent_popen(
                        [command_name] + command_args,
                        shell=True,
                        close_fds=True,
                        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
                        | subprocess.CREATE_BREAKAWAY_FROM_JOB,
                    )
                else:
                    command = f'"{path}"'
                    silent_popen(
                        command,
                        shell=True,
                        close_fds=True,
                        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
                        | subprocess.CREATE_BREAKAWAY_FROM_JOB,
                    )
        else:
            if sys.platform == "darwin":
                command_name = "open"
                command_args = [str(path)]
                if file_manager:
                    command_args.append("-R")  # Reveal in Finder
            else:
                if file_manager:
                    command_name = "dbus-send"
                    # might not be guaranteed to launch default?
                    command_args = [
                        "--session",
                        "--dest=org.freedesktop.FileManager1",
                        "--type=method_call",
                        "/org/freedesktop/FileManager1",
                        "org.freedesktop.FileManager1.ShowItems",
                        f"array:string:{Path(path).as_uri()}",
                        "string:",
                    ]
                else:
                    command_name = "xdg-open"
                    command_args = [str(path)]
            command = shutil.which(command_name)
            if command is not None:
                silent_popen([command] + command_args, close_fds=True)
            else:
                logger.info(
                    "[FileOpener] Could not find command on system PATH", command=command_name
                )
    except Exception as e:
        logger.error("[FileOpener] Could not open file", path=path, error=e)


class FileOpener:
    def __init__(self, app_settings: AppSettings) -> None:
        self._app_settings = app_settings

    def open_file(self, path: Path) -> None:
        """Open a file in its default application."""
        if is_file(path):
            _open(path, windows_start_command=self._app_settings.windows_start_command)

    def open_folder(self, path: Path) -> None:
        """Open a folder in the file manager."""
        _open(path)

    def show_in_file_manager(self, path: Path) -> None:
        """Show a file in the file manager."""
        if is_file(path):
            _open(path, file_manager=True)
