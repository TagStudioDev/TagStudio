# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only

# pyright: reportPrivateUsage=false

from unittest.mock import Mock

from PySide6.QtCore import QRect
from PySide6.QtWidgets import QApplication, QLabel
from pytestqt.qtbot import QtBot

from tagstudio.core.constants import TAG_FAVORITE
from tagstudio.core.library.alchemy.fields import DatetimeField, TextField, TextFieldTemplate
from tagstudio.core.library.alchemy.models import Entry, Tag
from tagstudio.core.utils.types import unwrap
from tagstudio.i18n.translations import Translations
from tagstudio.qt.controllers.capsule import Capsule
from tagstudio.qt.controllers.inspector import Inspector
from tagstudio.qt.controllers.modal import Modal
from tagstudio.qt.controllers.tiles.tag_data import TagData
from tagstudio.qt.qt_driver import QtDriver
from tagstudio.qt.views.styles.stylesheets import header


def category_names(panel: Inspector, tag_id: int) -> dict[str | None, set[str]]:
    cached_tag = unwrap(panel.containers.lib.get_cached_tag(tag_id))
    categories = panel.containers.get_tag_categories([cached_tag])
    return {
        category.name if category else None: {tag.name for tag in tags}
        for category, tags in categories.items()
    }


def test_update_selection_empty(qt_driver: QtDriver):
    panel = Inspector(qt_driver)

    # Clear the library selection (selecting 1 then unselecting 1)
    qt_driver.selection.toggle_item_selection(1, append=False, bridge=False)
    qt_driver.selection.toggle_item_selection(1, append=True, bridge=False)

    # Panel should disable UI that allows for entry modification
    assert panel.layout().add_tag_button.isEnabled() == panel.layout().add_field_button.isEnabled()
    assert (
        not panel.layout().add_tag_button.isEnabled()
        and not panel.layout().add_field_button.isEnabled()
    )


def test_update_selection_single(qt_driver: QtDriver, entry_full: Entry):
    panel = Inspector(qt_driver)

    # Select the single entry
    qt_driver.selection.toggle_item_selection(entry_full.id, append=False, bridge=False)

    # Panel should enable UI that allows for entry modification
    assert panel.layout().add_tag_button.isEnabled() == panel.layout().add_field_button.isEnabled()
    assert panel.layout().add_tag_button.isEnabled() and panel.layout().add_field_button.isEnabled()


def test_update_selection_multiple(qt_driver: QtDriver):
    panel = Inspector(qt_driver)

    # Select the multiple entries
    qt_driver.selection.toggle_item_selection(1, append=False, bridge=False)
    qt_driver.selection.toggle_item_selection(2, append=True, bridge=False)

    # Panel should enable UI that allows for entry modification
    assert panel.layout().add_tag_button.isEnabled() == panel.layout().add_field_button.isEnabled()
    assert panel.layout().add_tag_button.isEnabled() and panel.layout().add_field_button.isEnabled()


def test_tag_changes_refresh_shown_tags(qt_driver: QtDriver, entry_full: Entry, qtbot: QtBot):
    panel = Inspector(qt_driver)
    qt_driver.selection.toggle_item_selection(entry_full.id, append=False, bridge=False)
    qtbot.waitUntil(lambda: panel.containers._loaded_entry_ids == [entry_full.id])
    containers = panel.containers

    def shown_tag_ids() -> set[int]:
        return set(containers.tags)

    panel.layout().tag_search_box.item_chosen.emit(2000)
    assert shown_tag_ids() == {1000, 2000}
    assert set(panel.layout().tag_search_box.added) == {1000, 2000}

    tag_data = containers._tiles[0].get_inner_widget()
    assert isinstance(tag_data, TagData)
    tag_data._on_remove(unwrap(qt_driver.lib.get_cached_tag(2000)))
    assert shown_tag_ids() == {1000}

    qt_driver.entry_state.add_tags(entry_full.id, TAG_FAVORITE)
    assert shown_tag_ids() == {1000, TAG_FAVORITE}


def test_reloading_an_unchanged_entry_does_not_redraw(qt_driver: QtDriver, entry_full: Entry):
    panel = Inspector(qt_driver)
    qt_driver.selection.toggle_item_selection(entry_full.id, append=False, bridge=False)
    shown_contents = panel.containers._shown_contents

    panel.containers.update_from_entry(entry_full.id)

    assert panel.containers._shown_contents is shown_contents


def test_finished_tag_writes_show_before_the_entry_reloads(qt_driver: QtDriver, entry_full: Entry):
    panel = Inspector(qt_driver)
    qt_driver.selection.toggle_item_selection(entry_full.id, append=False, bridge=False)
    panel.containers._load_pool = Mock()  # Never runs the reloads

    panel.layout().tag_search_box.item_chosen.emit(2000)

    assert set(panel.containers.tags) == {1000, 2000}


def test_tags_show_under_category_ancestors(qt_driver: QtDriver):
    lib = qt_driver.lib
    category = unwrap(lib.add_tag(Tag(name="Character", is_category=True)))
    parent = unwrap(lib.add_tag(Tag(name="Cartoon"), parent_ids={category.id}))
    tag = unwrap(lib.add_tag(Tag(name="Jonathan"), parent_ids={parent.id}))

    assert category_names(Inspector(qt_driver), tag.id) == {"Character": {"Jonathan"}}


def test_tags_skip_excluded_categories(qt_driver: QtDriver):
    lib = qt_driver.lib
    category = unwrap(lib.add_tag(Tag(name="Character", is_category=True)))
    tag = unwrap(
        lib.add_tag(Tag(name="Jonathan"), parent_ids={category.id}, exclusion_ids={category.id})
    )

    assert category_names(Inspector(qt_driver), tag.id) == {None: {"Jonathan"}}


def test_categories_sort_by_name(qt_driver: QtDriver, entry_full: Entry):
    lib = qt_driver.lib
    banana = unwrap(lib.add_tag(Tag(name="Banana", is_category=True)))
    apple = unwrap(lib.add_tag(Tag(name="apple", is_category=True)))
    tag = unwrap(lib.add_tag(Tag(name="Jonathan"), parent_ids={banana.id, apple.id}))
    lib.add_tags_to_entries(entry_full.id, tag.id)
    panel = Inspector(qt_driver)

    qt_driver.selection.toggle_item_selection(entry_full.id, append=False, bridge=False)

    titles = [tile.title for tile in panel.containers._tiles[:2]]
    assert titles == [header("apple", 4), header("Banana", 4)]


def test_tags_sort_by_name(qt_driver: QtDriver, entry_full: Entry):
    lib = qt_driver.lib
    banana = unwrap(lib.add_tag(Tag(name="Banana")))
    apple = unwrap(lib.add_tag(Tag(name="apple")))
    lib.add_tags_to_entries(entry_full.id, {banana.id, apple.id})
    panel = Inspector(qt_driver)

    qt_driver.selection.toggle_item_selection(entry_full.id, append=False, bridge=False)

    tag_data = panel.containers._tiles[0].get_inner_widget()
    assert isinstance(tag_data, TagData)
    capsules = tag_data.findChildren(Capsule)
    assert [capsule.layout().button.text() for capsule in capsules] == ["apple", "Banana", "foo"]


def _select(qt_driver: QtDriver, *entry_ids: int) -> None:
    for index, entry_id in enumerate(entry_ids):
        qt_driver.selection.toggle_item_selection(entry_id, append=index > 0, bridge=False)


def _partial_tag_data(panel: Inspector) -> TagData:
    for tile in panel.containers._partial_tiles:
        if tile.isHidden():
            continue
        inner = tile.get_inner_widget()
        if isinstance(inner, TagData):
            return inner
    raise AssertionError("expected a partial tag tile")


def test_mixed_selection_splits_shared_and_partial_tags(qt_driver: QtDriver, qtbot: QtBot):
    panel = Inspector(qt_driver)
    _select(qt_driver, 1, 2)
    qtbot.waitUntil(lambda: panel.containers._loaded_entry_ids == [1, 2])

    assert set(panel.containers.tags) == set()
    assert set(panel.layout().tag_search_box.added) == set()
    header_label = panel.containers.layout().partial_header
    assert isinstance(header_label, QLabel)
    assert not header_label.isHidden()
    assert not isinstance(header_label, panel.containers._tiles[0].__class__)

    partial = _partial_tag_data(panel)
    capsules = partial.findChildren(Capsule)
    assert capsules
    assert all(capsule._is_partial for capsule in capsules)
    assert {capsule.layout().button.text() for capsule in capsules} == {"foo", "bar"}
    apply_labels = [
        action.text()
        for capsule in capsules
        for action in capsule.layout().button.actions()
        if action.text() == Translations["tag.apply_to_all_selected"]
    ]
    assert apply_labels

    partial._on_apply(unwrap(qt_driver.lib.get_cached_tag(1000)))
    assert set(panel.containers.tags) == {1000}
    assert panel.containers._loaded_entry_ids == [1, 2]

    partial = _partial_tag_data(panel)
    partial._on_remove(unwrap(qt_driver.lib.get_cached_tag(2000)))
    assert 2000 not in set(panel.containers.tags)
    qt_driver.entry_state.wait_for_writes()
    assert qt_driver.lib.get_tag_entries([2000], [1, 2])[2000] == set()


def test_differing_favorite_badges_stay_in_sync(qt_driver: QtDriver, qtbot: QtBot):
    qt_driver.entry_state.add_tags(1, TAG_FAVORITE)
    qt_driver.entry_state.wait_for_writes()
    panel = Inspector(qt_driver)
    _select(qt_driver, 1, 2)
    grid = qt_driver.main_window.thumb_grid
    grid.set_entries([1, 2])
    grid.layout().setGeometry(QRect(0, 0, 1000, 1000))
    qtbot.waitUntil(
        lambda: (
            panel.containers._loaded_entry_ids == [1, 2]
            and not grid._held
            and grid.layout().widget_at(1) is not None
        )
    )

    assert TAG_FAVORITE not in set(panel.containers.tags)
    thumbs = [unwrap(grid.layout().widget_at(index)) for index in (0, 1)]
    assert thumbs[0].layout().badges[TAG_FAVORITE].isChecked()
    assert not thumbs[1].layout().badges[TAG_FAVORITE].isChecked()

    qt_driver.entry_state.set_tag([1, 2], TAG_FAVORITE, value=True)
    assert qt_driver.entry_state.has_badge(1, TAG_FAVORITE)
    assert qt_driver.entry_state.has_badge(2, TAG_FAVORITE)
    assert all(thumb.layout().badges[TAG_FAVORITE].isChecked() for thumb in thumbs)
    assert TAG_FAVORITE in set(panel.containers.tags)
    assert panel.containers._loaded_entry_ids == [1, 2]


def test_shared_fields_edit_and_remove_across_entries(qt_driver: QtDriver, qtbot: QtBot):
    library = qt_driver.lib
    library.add_field_to_entries(1, field=TextField(name="Notes", value="keep"))
    library.add_field_to_entries(
        [1, 2], field=DatetimeField(name="Date", value="2024-02-02 03:04:05")
    )
    panel = Inspector(qt_driver)
    _select(qt_driver, 1, 2)
    qtbot.waitUntil(lambda: panel.containers._loaded_entry_ids == [1, 2])

    def group(name: str):
        return next(
            item
            for item in panel.containers._shared_field_groups
            if item.representative.name == name
        )

    title_fields = [field for field in group("Title").fields if isinstance(field, TextField)]
    date_fields = [field for field in group("Date").fields if isinstance(field, DatetimeField)]
    panel.containers.update_text_field_callback(
        title_fields,
        {"name": "Title", "value": "Updated Together", "is_multiline": False},
    )
    panel.containers.update_datetime_field_callback(
        date_fields, {"name": "Date", "value": "2024-06-01T00:00:00"}
    )
    qtbot.waitUntil(
        lambda: (
            unwrap(library.get_entry_full(1)).text_fields[0].value == "Updated Together"
            and unwrap(library.get_entry_full(2)).text_fields[0].value == "Updated Together"
        )
    )
    date_values = {
        field.value
        for entry_id in (1, 2)
        for field in unwrap(library.get_entry_full(entry_id)).datetime_fields
        if field.name == "Date"
    }
    assert date_values == {"2024-06-01 00:00:00"} or date_values == {"2024-06-01T00:00:00"}
    assert panel.containers._loaded_entry_ids == [1, 2]

    panel.containers.remove_field_callback(group("Title").fields)
    qtbot.waitUntil(lambda: panel.containers._loaded_entry_ids == [1, 2])
    entry_1 = unwrap(library.get_entry_full(1))
    entry_2 = unwrap(library.get_entry_full(2))
    assert all(field.name != "Title" for field in entry_1.fields)
    assert all(field.name != "Title" for field in entry_2.fields)
    assert any(field.name == "Notes" and field.value == "keep" for field in entry_1.fields)
    assert all(field.name != "Notes" for field in entry_2.fields)


def test_mixed_fields_are_not_editable(qt_driver: QtDriver, qtbot: QtBot):
    library = qt_driver.lib
    title = unwrap(library.get_entry_full(2)).text_fields[0]
    library.update_text_field(2, title, title.name, "different", title.is_multiline)
    panel = Inspector(qt_driver)
    _select(qt_driver, 1, 2)
    qtbot.waitUntil(lambda: panel.containers._loaded_entry_ids == [1, 2])

    shared_names = [item.representative.name for item in panel.containers._shared_field_groups]
    assert "Title" not in shared_names
    mixed = [
        tile
        for tile in panel.containers._partial_tiles
        if not tile.isHidden() and "Title" in tile.title
    ]
    assert len(mixed) == 1
    assert mixed[0].edit_callback is None
    assert mixed[0].remove_callback is None


def test_adding_and_pasting_fields_keeps_the_multi_selection(qt_driver: QtDriver, qtbot: QtBot):
    panel = Inspector(qt_driver)
    _select(qt_driver, 1, 2)
    qtbot.waitUntil(lambda: panel.containers._loaded_entry_ids == [1, 2])

    qt_driver.app_settings.edit_field_on_add = True
    panel._add_field_to_selected(TextFieldTemplate(name="Notes", is_multiline=False))
    qtbot.waitUntil(lambda: panel.containers._loaded_entry_ids == [1, 2])
    modals = [
        widget
        for widget in QApplication.topLevelWidgets()
        if isinstance(widget, Modal) and widget.isVisible()
    ]
    assert modals
    for modal in modals:
        modal.close()

    notes = {
        entry_id: [
            field.value
            for field in unwrap(qt_driver.lib.get_entry_full(entry_id)).text_fields
            if field.name == "Notes"
        ]
        for entry_id in (1, 2)
    }
    assert notes[1] == [None] or notes[1] == [""]
    assert notes == {1: notes[1], 2: notes[1]}

    qt_driver.set_copy_buffer([], [TextField(name="Source", value="pasted")])
    qt_driver.paste_fields_action_callback()
    qtbot.waitUntil(
        lambda: all(
            any(field.name == "Source" and field.value == "pasted" for field in entry.fields)
            for entry in (
                unwrap(qt_driver.lib.get_entry_full(1)),
                unwrap(qt_driver.lib.get_entry_full(2)),
            )
        )
    )
    assert panel.containers._loaded_entry_ids == [1, 2]


def test_tile_remove_and_copy_buttons_handle_qt_clicked_signal(qt_driver: QtDriver, qtbot: QtBot):
    library = qt_driver.lib
    library.add_field_to_entries(
        [1, 2], field=DatetimeField(name="Date", value="2024-02-02 03:04:05")
    )
    panel = Inspector(qt_driver)
    _select(qt_driver, 1)
    qtbot.waitUntil(lambda: panel.containers._loaded_entry_ids == [1])

    def shared_tile(title_part: str):
        return next(
            tile
            for tile in panel.containers._tiles
            if not tile.isHidden() and title_part in tile.title
        )

    shared_tile("Tags").layout().copy_button.click()
    assert qt_driver.copy_buffer["tags"] == [1000]

    shared_tile("Title").layout().copy_button.click()
    assert len(qt_driver.copy_buffer["fields"]) == 1
    assert qt_driver.copy_buffer["fields"][0].name == "Title"

    shared_tile("Date").layout().copy_button.click()
    assert len(qt_driver.copy_buffer["fields"]) == 1
    assert qt_driver.copy_buffer["fields"][0].name == "Date"

    # Confirm removal automatically so QMessageBox.exec() doesn't block headless tests.
    panel.containers.remove_message_box = lambda prompt, callback: callback()

    shared_tile("Date").layout().remove_button.click()
    qtbot.waitUntil(lambda: not unwrap(library.get_entry_full(1)).datetime_fields)

    _select(qt_driver, 1, 2)
    qtbot.waitUntil(lambda: panel.containers._loaded_entry_ids == [1, 2])
    shared_tile("Title").layout().remove_button.click()
    qtbot.waitUntil(
        lambda: (
            all(field.name != "Title" for field in unwrap(library.get_entry_full(1)).fields)
            and all(field.name != "Title" for field in unwrap(library.get_entry_full(2)).fields)
        )
    )
    assert panel.containers._loaded_entry_ids == [1, 2]


def test_editing_tag_name_redraws_in_multi_selection(qt_driver: QtDriver, qtbot: QtBot):
    library = qt_driver.lib
    panel = Inspector(qt_driver)
    _select(qt_driver, 1, 2)
    qtbot.waitUntil(lambda: panel.containers._loaded_entry_ids == [1, 2])

    tag = unwrap(library.get_tag(1000))
    tag.name = "renamed_foo"
    library.update_tag(tag)
    panel.containers.update_from_entries([1, 2])

    def partial_capsule_names() -> list[str]:
        tag_data = _partial_tag_data(panel)
        return [capsule.layout().button.text() for capsule in tag_data.findChildren(Capsule)]

    qtbot.waitUntil(lambda: "renamed_foo" in partial_capsule_names())
