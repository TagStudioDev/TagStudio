# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

import structlog

from tagstudio.core.library.alchemy.library import Library
from tagstudio.core.library.alchemy.models import Entry
from tagstudio.core.utils.normalization import is_file
from tagstudio.core.utils.types import unwrap

logger = structlog.get_logger()


@dataclass
class DupeFilesRegistry:
    """State handler for DupeGuru results."""

    library: Library
    groups: list[list[Entry]] = field(default_factory=list)

    @property
    def groups_count(self) -> int:
        return len(self.groups)

    def refresh_dupe_files(self, results_filepath: str | Path):
        """Refresh the list of duplicate files.

        A duplicate file is defined as an identical or near-identical file as determined
        by a DupeGuru results file.
        """
        library_dir = unwrap(self.library.library_dir)
        if not isinstance(results_filepath, Path):
            results_filepath = Path(results_filepath)

        if not is_file(results_filepath):
            raise ValueError("invalid file path")

        self.groups.clear()
        tree = ET.parse(results_filepath)
        root = tree.getroot()
        for group in root:
            # print(f'-------------------- Match Group {i}---------------------')
            files: list[Entry] = []
            for element in group:
                if element.tag == "file":
                    file_path = Path(unwrap(element.attrib.get("path")))

                    try:
                        path_relative = file_path.relative_to(library_dir)
                    except ValueError:
                        # The file is not in the library directory
                        continue

                    entry_id = self.library.get_entry_id_from_path(path_relative)
                    if entry_id is None:
                        # file not in library
                        continue
                    entry = self.library.get_entry(entry_id, with_fields=True)
                    if entry is None:
                        continue

                    files.append(entry)

                if not len(files) > 1:
                    # only one file in the group, nothing to do
                    continue

            self.groups.append(files)

    def merge_dupe_entries(self):
        """Merge the duplicate Entry items.

        A duplicate Entry is defined as an Entry pointing to a file
        that one or more other Entries are also pointing to
        """
        logger.info(
            "Consolidating Entries... (This may take a while for larger libraries)",
            groups=len(self.groups),
        )

        for i, entries in enumerate(self.groups):
            yield i
            remove_ids = entries[1:]
            logger.info("Removing entries group", ids=remove_ids)
            self.library.remove_entries([e.id for e in remove_ids])
