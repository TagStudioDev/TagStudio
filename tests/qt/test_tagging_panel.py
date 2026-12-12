# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only

# pyright: reportPrivateUsage = false

from tempfile import TemporaryDirectory

import pytest
from pytestqt.qtbot import QtBot

from tagstudio.core.library.alchemy.library import Library
from tagstudio.qt.controllers.capsule import Capsule
from tagstudio.qt.controllers.tagging_panel import TaggingPanel
from tagstudio.qt.controllers.tiles.tag_data import TagData
from tagstudio.qt.entry_state import EntryState
from tagstudio.qt.helpers.escape_text import escape_text
from tagstudio.qt.tag_lists_state import TagListsState


def capsule_texts(capsules: list[Capsule]) -> list[str]:
    return [capsule.layout().button.text() for capsule in capsules]


def test_recent_tags_newest_first(
    qtbot: QtBot, library: Library, entry_state: EntryState, tag_lists_state: TagListsState
):
    panel = TaggingPanel(library, entry_state, tag_lists_state)
    qtbot.addWidget(panel)
    first_tag, second_tag = library.tags[:2]

    tag_lists_state.add_recent_tags([first_tag.id])
    tag_lists_state.add_recent_tags([second_tag.id])
    tag_lists_state.add_recent_tags([first_tag.id])

    assert capsule_texts(panel.recent_tags._capsules) == [
        escape_text(library.tag_display_name(first_tag)),
        escape_text(library.tag_display_name(second_tag)),
    ]


def test_recent_tags_leave_out_deleted_tags(
    qtbot: QtBot, library: Library, entry_state: EntryState, tag_lists_state: TagListsState
):
    panel = TaggingPanel(library, entry_state, tag_lists_state)
    qtbot.addWidget(panel)
    first_tag, second_tag = library.tags[-2:]
    tag_lists_state.add_recent_tags([first_tag.id, second_tag.id])

    library.remove_tag(first_tag.id)

    assert capsule_texts(panel.recent_tags._capsules) == [
        escape_text(library.tag_display_name(second_tag))
    ]


@pytest.mark.parametrize("library", [TemporaryDirectory()], indirect=True)
def test_pinned_tags_sorted_by_name(
    qtbot: QtBot, library: Library, entry_state: EntryState, tag_lists_state: TagListsState
):
    panel = TaggingPanel(library, entry_state, tag_lists_state)
    qtbot.addWidget(panel)
    foo_id, bar_id = (library.get_tag_ids_by_name(name).pop() for name in ("foo", "bar"))

    tag_lists_state.set_pinned(foo_id, is_pinned=True)
    tag_lists_state.set_pinned(bar_id, is_pinned=True)

    tag_data = panel.pinned_tags._tiles[0].get_inner_widget()
    assert isinstance(tag_data, TagData)
    assert capsule_texts(tag_data.capsules) == ["bar", "foo"]
