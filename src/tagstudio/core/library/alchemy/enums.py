# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


import enum
import random
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import structlog

from tagstudio.core.query_lang.ast import AST
from tagstudio.core.query_lang.parser import Parser

MAX_SQL_VARIABLES = 32766  # 32766 is the max sql bind parameter count as defined here: https://github.com/sqlite/sqlite/blob/master/src/sqliteLimit.h#L140

logger = structlog.get_logger(__name__)


class TagColorEnum(enum.IntEnum):
    DEFAULT = 1
    BLACK = 2
    DARK_GRAY = 3
    GRAY = 4
    LIGHT_GRAY = 5
    WHITE = 6
    LIGHT_PINK = 7
    PINK = 8
    RED = 9
    RED_ORANGE = 10
    ORANGE = 11
    YELLOW_ORANGE = 12
    YELLOW = 13
    LIME = 14
    LIGHT_GREEN = 15
    MINT = 16
    GREEN = 17
    TEAL = 18
    CYAN = 19
    LIGHT_BLUE = 20
    BLUE = 21
    BLUE_VIOLET = 22
    VIOLET = 23
    PURPLE = 24
    LAVENDER = 25
    BERRY = 26
    MAGENTA = 27
    SALMON = 28
    AUBURN = 29
    DARK_BROWN = 30
    BROWN = 31
    LIGHT_BROWN = 32
    BLONDE = 33
    PEACH = 34
    WARM_GRAY = 35
    COOL_GRAY = 36
    OLIVE = 37

    @staticmethod
    def get_color_from_str(color_name: str) -> TagColorEnum:
        for color in TagColorEnum:
            if color.name == color_name.upper().replace(" ", "_"):
                return color
        return TagColorEnum.DEFAULT


class ItemType(enum.Enum):
    ENTRY = 0
    ENTRY_GROUP = 1
    TAG_GROUP = 2


class SortingModeEnum(enum.Enum):
    DATE_ADDED = "sorting.mode.date_added"
    DATE_CREATED = "sorting.mode.date_created"
    DATE_MODIFIED = "sorting.mode.date_modified"
    FILE_NAME = "generic.filename"
    FILE_SIZE = "sorting.mode.file_size"
    PATH = "file.path"
    RANDOM = "sorting.mode.random"


@dataclass
class BrowsingState:
    """Represent a browsing history state for a library."""

    ascending: bool = False
    first_visible_entry_id: int | None = field(default=None, compare=False)
    page_index: int = 0
    query: str | None = None
    random_seed: float = 0
    show_hidden_entries: bool = False
    sorting_mode: SortingModeEnum = SortingModeEnum.DATE_ADDED

    # Abstract Syntax Tree Of the current Search Query
    @property
    def ast(self) -> AST | None:
        if self.query is None:
            return None
        return Parser(self.query).parse()

    @classmethod
    def show_all(cls) -> BrowsingState:
        return BrowsingState()

    @classmethod
    def from_search_query(cls, search_query: str) -> BrowsingState:
        return cls(query=search_query if search_query.strip() else None)

    @classmethod
    def from_tag_id(cls, tag_id: int | str, state: BrowsingState | None = None) -> BrowsingState:
        """Create and return a BrowsingState object given a tag ID.

        Args:
            tag_id(int): The tag ID to search for.
            state(BrowsingState|None): An optional BrowsingState object to use
                existing options from, such as sorting options.

        """
        logger.warning(state)
        if state:
            return state.with_search_query(f"tag_id:{str(tag_id)}")
        return cls(query=f"tag_id:{str(tag_id)}")

    @classmethod
    def from_path(cls, path: Path | str) -> BrowsingState:
        return cls(query=f'path:"{str(path).strip()}"')

    @classmethod
    def from_mediatype(cls, mediatype: str) -> BrowsingState:
        return cls(query=f"mediatype:{mediatype}")

    @classmethod
    def from_filetype(cls, filetype: str) -> BrowsingState:
        return cls(query=f"filetype:{filetype}")

    @classmethod
    def from_tag_name(cls, tag_name: str) -> BrowsingState:
        return cls(query=f'tag:"{tag_name}"')

    def with_page_index(self, index: int) -> BrowsingState:
        return replace(self, page_index=index, first_visible_entry_id=None)

    def with_sorting_mode(self, mode: SortingModeEnum) -> BrowsingState:
        seed = self.random_seed
        if mode == SortingModeEnum.RANDOM:
            seed = random.random()
        return self._with_new_results(sorting_mode=mode, random_seed=seed)

    def with_sorting_direction(self, ascending: bool) -> BrowsingState:
        return self._with_new_results(ascending=ascending)

    def with_search_query(self, search_query: str) -> BrowsingState:
        return self._with_new_results(query=search_query if search_query.strip() else None)

    def with_show_hidden_entries(self, show_hidden_entries: bool) -> BrowsingState:
        return self._with_new_results(show_hidden_entries=show_hidden_entries)

    def _with_new_results(self, **changes: Any) -> BrowsingState:
        """Copy this state with changes to its results, starting back on the first page."""
        return replace(self, page_index=0, first_visible_entry_id=None, **changes)
