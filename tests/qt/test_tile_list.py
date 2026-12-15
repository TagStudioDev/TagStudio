# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only
from collections.abc import Callable
from pathlib import Path

from tagstudio.core.library.alchemy.library import Library

# pyright: reportPrivateUsage=false
from tagstudio.core.library.alchemy.models import Entry, Tag
from tagstudio.core.utils.types import unwrap
from tagstudio.qt.controllers.inspector import Inspector
from tagstudio.qt.qt_driver import QtDriver
from tagstudio.qt.views.styles.stylesheets import header


def test_update_selection_empty(qt_driver: QtDriver):
    panel = Inspector(qt_driver)

    # Clear the library selection (selecting 1 then unselecting 1)
    qt_driver.selection.toggle_item_selection(1, append=False, bridge=False)
    qt_driver.selection.toggle_item_selection(1, append=True, bridge=False)

    # TileList should hide all tiles
    for container in panel.containers._tiles:
        assert container.isHidden()


def test_update_selection_single(qt_driver: QtDriver, entry_full: Entry):
    panel = Inspector(qt_driver)

    # Select the single entry
    qt_driver.selection.toggle_item_selection(entry_full.id, append=False, bridge=False)

    # TileList should show all applicable tag and field tiles
    for container in panel.containers._tiles:
        assert not container.isHidden()


def test_update_selection_multiple(qt_driver: QtDriver, qtbot):
    panel = Inspector(qt_driver)

    # Select the multiple entries. Both share the Title field; their tags differ.
    qt_driver.selection.toggle_item_selection(1, append=False, bridge=False)
    qt_driver.selection.toggle_item_selection(2, append=True, bridge=False)
    qtbot.waitUntil(lambda: panel.containers._loaded_entry_ids == [1, 2])

    visible_shared = [tile for tile in panel.containers._tiles if not tile.isHidden()]
    visible_partial = [tile for tile in panel.containers._partial_tiles if not tile.isHidden()]
    assert len(visible_shared) == 1
    assert visible_shared[0].edit_callback is not None
    assert visible_partial
    assert all(tile.edit_callback is None for tile in visible_partial)
    header = panel.containers.layout().partial_header
    assert not header.isHidden()
    assert type(header).__name__ == "QLabel"


def test_add_tag_to_selection_single(qt_driver: QtDriver, entry_full: Entry):
    panel = Inspector(qt_driver)

    assert {t.id for t in entry_full.tags} == {1000}

    # Select the single entry
    qt_driver.selection.toggle_item_selection(entry_full.id, append=False, bridge=False)

    # Add new tag
    panel.containers.add_tags_to_selected(2000)

    # Then reload entry
    refreshed_entry: Entry = next(qt_driver.lib.all_entries(with_joins=True))
    assert {t.id for t in refreshed_entry.tags} == {1000, 2000}


def test_add_same_tag_to_selection_single(qt_driver: QtDriver, entry_full: Entry):
    panel = Inspector(qt_driver)

    assert {t.id for t in entry_full.tags} == {1000}

    # Select the single entry
    qt_driver.selection.toggle_item_selection(entry_full.id, append=False, bridge=False)

    # Add an existing tag
    panel.containers.add_tags_to_selected(1000)

    # Then reload entry
    refreshed_entry = next(qt_driver.lib.all_entries(with_joins=True))
    assert {t.id for t in refreshed_entry.tags} == {1000}


def test_add_tag_to_selection_multiple(qt_driver: QtDriver):
    panel = Inspector(qt_driver)
    all_entries = qt_driver.lib.all_entries(with_joins=True)

    # We want to verify that tag 1000 is on some, but not all entries already.
    tag_present_on_some: bool = False
    tag_absent_on_some: bool = False

    for e in all_entries:
        if 1000 in [t.id for t in e.tags]:
            tag_present_on_some = True
        else:
            tag_absent_on_some = True

    assert tag_present_on_some
    assert tag_absent_on_some

    # Select the multiple entries
    for i, e in enumerate(qt_driver.lib.all_entries(with_joins=True), start=0):
        qt_driver.selection.toggle_item_selection(
            e.id,
            append=(True if i == 0 else False),  # noqa: SIM210
            bridge=False,
        )

    # Add new tag
    panel.containers.add_tags_to_selected(1000)

    # Then reload all entries and recheck the presence of tag 1000
    refreshed_entries = qt_driver.lib.all_entries(with_joins=True)
    tag_present_on_some = False
    tag_absent_on_some = False

    for e in refreshed_entries:
        if 1000 in [t.id for t in e.tags]:
            tag_present_on_some = True
        else:
            tag_absent_on_some = True

    assert tag_present_on_some
    assert not tag_absent_on_some


def test_meta_tag_category(qt_driver: QtDriver, entry_full: Entry):
    panel = Inspector(qt_driver)

    # Ensure the Favorite tag is on entry_full
    qt_driver.lib.add_tags_to_entries(1, entry_full.id)

    # Select the single entry
    qt_driver.selection.toggle_item_selection(entry_full.id, append=False, bridge=False)

    # TileList should hide all tiles
    assert len(panel.containers._tiles) == 3
    for i, container in enumerate(panel.containers._tiles):
        match i:
            case 0:
                # Check if the container is the Meta Tags category
                tag: Tag = unwrap(qt_driver.lib.get_tag(2))
                assert container.title == header(tag.name, 4)
            case 1:
                # Check if the container is the Tags category
                assert container.title == header("Tags", 4)
            case 2:
                # Make sure the container isn't a duplicate Tags category
                assert container.title != header("Tags", 4)
            case _:
                pass


def test_custom_tag_category(qt_driver: QtDriver, entry_full: Entry):
    panel = Inspector(qt_driver)

    # Set tag 1000 (foo) as a category
    tag: Tag = unwrap(qt_driver.lib.get_tag(1000))
    tag.is_category = True
    qt_driver.lib.update_tag(tag)

    # Ensure the Favorite tag is on entry_full
    qt_driver.lib.add_tags_to_entries(1, entry_full.id)

    # Select the single entry
    qt_driver.selection.toggle_item_selection(entry_full.id, append=False, bridge=False)

    # TileList should hide all tiles
    assert len(panel.containers._tiles) == 3
    for i, container in enumerate(panel.containers._tiles):
        match i:
            case 0:
                # Check if the container is the custom "foo" category
                assert container.title == header(tag.name, 4)
            case 1:
                # Check if the container is the Meta Tags category
                tag_2: Tag = unwrap(qt_driver.lib.get_tag(2))
                assert container.title == header(tag_2.name, 4)
            case 2:
                # Make sure the container isn't a plain Tags category
                assert container.title != header("Tags", 4)
            case _:
                pass


def test_exclude_tag_category(
    qt_driver: QtDriver, library: Library, generate_tag: Callable[..., Tag]
):
    panel = Inspector(qt_driver)

    category_parent = unwrap(generate_tag("category_parent", id=123, is_category=True))
    library.add_tag(category_parent)

    tag = unwrap(generate_tag("tag", id=124))
    library.add_tag(tag, parent_ids={category_parent.id}, exclusion_ids={category_parent.id})

    entry = Entry(id=777, path=Path("test.txt"), fields=[])

    library.add_entries([entry])
    library.add_tags_to_entries(entry.id, tag.id)

    qt_driver.selection.toggle_item_selection(entry.id, append=False, bridge=False)

    assert len(panel.containers._tiles) == 1
    assert panel.containers._tiles[0].title == header("Tags", 4)


def test_exclude_self_from_tag_category(
    qt_driver: QtDriver, library: Library, generate_tag: Callable[..., Tag]
):
    panel = Inspector(qt_driver)

    category_parent = generate_tag("category_parent", id=123, is_category=True)
    library.add_tag(category_parent)

    tag = generate_tag("tag", id=124, is_category=True)
    library.add_tag(tag, parent_ids={category_parent.id}, exclusion_ids={tag.id})

    entry = Entry(id=777, path=Path("test.txt"), fields=[])

    library.add_entries([entry])
    library.add_tags_to_entries(entry.id, tag.id)

    qt_driver.selection.toggle_item_selection(entry.id, append=False, bridge=False)

    assert len(panel.containers._tiles) == 1
    assert panel.containers._tiles[0].title == header(category_parent.name, 4)


def test_exclude_self_from_tag_category_without_parent(
    qt_driver: QtDriver, library: Library, generate_tag: Callable[..., Tag]
):
    panel = Inspector(qt_driver)

    tag = generate_tag("tag", id=124, is_category=True)
    library.add_tag(tag, exclusion_ids={tag.id})

    entry = Entry(id=777, path=Path("test.txt"), fields=[])

    library.add_entries([entry])
    library.add_tags_to_entries(entry.id, tag.id)

    qt_driver.selection.toggle_item_selection(entry.id, append=False, bridge=False)

    assert len(panel.containers._tiles) == 1
    assert panel.containers._tiles[0].title == header("Tags", 4)
