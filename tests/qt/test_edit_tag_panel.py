# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only

# pyright: reportPrivateUsage = false
# pyright: reportOptionalMemberAccess=false

from collections.abc import Callable

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QCheckBox, QVBoxLayout
from pytestqt.qtbot import QtBot

from tagstudio.core.library.alchemy.library import Library
from tagstudio.core.library.alchemy.models import Tag, TagAlias
from tagstudio.core.utils.types import unwrap
from tagstudio.i18n.translations import Translations
from tagstudio.qt.controllers.capsule import Capsule
from tagstudio.qt.controllers.edit_tag_panel import CustomTableItem, EditTagPanel
from tagstudio.qt.qt_driver import QtDriver


def test_edit_tag_panel_init(qtbot: QtBot, library: Library):
    panel = EditTagPanel(library)

    qtbot.addWidget(panel)


def test_edit_tag_panel_add_tag_callback(qt_driver: QtDriver):
    # Given
    assert len(qt_driver.lib.tags) == 6
    qt_driver.open_new_tag_modal()

    # When
    panel = unwrap(qt_driver.new_tag_modal).layout().content_widget
    assert isinstance(panel, EditTagPanel)
    panel.set_name("xxx")
    unwrap(qt_driver.new_tag_modal).saved.emit()

    # Then
    tags: list[Tag] = qt_driver.lib.tags
    assert len(tags) == 7
    assert "xxx" in {tag.name for tag in tags}


def test_edit_tag_panel_add_sub_tag_callback(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    parent = unwrap(library.add_tag(generate_tag("xxx", id=123)))
    child = unwrap(library.add_tag(generate_tag("xx", id=124)))

    panel: EditTagPanel = EditTagPanel(library, child)
    qtbot.addWidget(panel)

    panel._add_parent_tag_callback(parent.id)

    assert len(panel.parent_ids) == 1


def test_edit_tag_panel_remove_subtag_callback(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    parent = unwrap(library.add_tag(generate_tag("xxx", id=123)))
    child = unwrap(library.add_tag(generate_tag("xx", id=124)))

    library.update_tag(child, {parent.id}, [])

    child = unwrap(library.get_tag(child.id))

    panel: EditTagPanel = EditTagPanel(library, child)
    qtbot.addWidget(panel)

    panel._remove_parent_tag_callback(parent.id)

    assert len(panel.parent_ids) == 0


import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"


def test_edit_tag_panel_add_alias_callback(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    tag = unwrap(library.add_tag(generate_tag("xxx", id=123)))

    panel: EditTagPanel = EditTagPanel(library, tag)
    qtbot.addWidget(panel)

    panel._create_alias_callback()

    assert panel.layout().aliases_table.rowCount() == 1


def test_edit_tag_panel_remove_alias_callback(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    tag: Tag = unwrap(library.add_tag(generate_tag("xxx", id=123)))

    alias_1 = TagAlias("alias", tag.id)
    alias_2 = TagAlias("alias_2", tag.id)
    library.update_tag(tag, [], {alias_1, alias_2})

    tag = unwrap(library.get_tag(tag.id))

    assert "alias" in tag.alias_strings
    assert "alias_2" in tag.alias_strings

    panel: EditTagPanel = EditTagPanel(library, tag)
    qtbot.addWidget(panel)

    alias = panel.aliases[0]
    panel._remove_alias_callback(alias)

    assert len(panel.aliases) == 1
    assert alias not in panel.aliases
    assert (alias.id, alias.name) not in [(a.id, a.name) for a in panel.aliases]


def test_edit_tag_panel_set_parent_tags(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    parent = unwrap(library.add_tag(generate_tag("parent", id=123)))
    child = unwrap(library.add_tag(generate_tag("child", id=124)))

    library.add_parent_tag(parent.id, child.id)

    child = library.get_tag(child.id)

    panel: EditTagPanel = EditTagPanel(library, child)
    qtbot.addWidget(panel)

    assert len(panel.parent_ids) == 1
    assert panel.layout().parent_tags_scroll_layout.count() == 1


def test_edit_tag_panel_add_aliases(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    tag: Tag = unwrap(library.add_tag(generate_tag("xxx", id=123)))

    alias_1 = TagAlias("alias", tag.id)
    alias_2 = TagAlias("alias_2", tag.id)
    library.update_tag(tag, [], {alias_1, alias_2})

    tag = unwrap(library.get_tag(tag.id))

    assert "alias" in tag.alias_strings
    assert "alias_2" in tag.alias_strings

    panel: EditTagPanel = EditTagPanel(library, tag)
    qtbot.addWidget(panel)

    widget = panel.layout().aliases_table.cellWidget(0, 1)
    assert isinstance(widget, CustomTableItem)

    alias_names: set[str] = set()
    alias_names.add(widget.text())

    widget = panel.layout().aliases_table.cellWidget(1, 1)
    assert isinstance(widget, CustomTableItem)
    alias_names.add(widget.text())

    assert "alias" in alias_names
    assert "alias_2" in alias_names


def test_edit_tag_panel_set_aliases(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    tag: Tag = unwrap(library.add_tag(generate_tag("xxx", id=123)))
    alias_1 = TagAlias("Alias 1", tag.id)
    library.update_tag(tag, [], [alias_1])

    tag = unwrap(library.get_tag(tag.id))

    assert len(tag.alias_ids) == 1

    panel: EditTagPanel = EditTagPanel(library, tag)
    qtbot.addWidget(panel)

    assert panel.layout().aliases_table.rowCount() == 1
    assert len(panel.aliases) == 1


def test_edit_tag_panel_set_tag(qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]):
    tag = unwrap(library.add_tag(generate_tag("xxx", id=123)))

    panel: EditTagPanel = EditTagPanel(library, tag)
    qtbot.addWidget(panel)

    assert unwrap(panel.tag).name == "xxx"


def test_edit_tag_panel_build_tag(qtbot: QtBot, library: Library):
    panel: EditTagPanel = EditTagPanel(library)
    qtbot.addWidget(panel)

    tag: Tag = panel.build_tag()

    assert tag.name == Translations["tag.new"]


def test_edit_tag_panel_show_category_from_parent(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    parent = unwrap(library.add_tag(generate_tag("parent", id=123, is_category=True)))
    child = unwrap(library.add_tag(generate_tag("child", id=124, parent_tags={parent})))

    panel: EditTagPanel = EditTagPanel(library, child)
    qtbot.addWidget(panel)

    capsule = _find_category_capsule(panel)
    assert capsule is not None
    assert capsule.layout().button.text() == parent.name


def test_edit_tag_panel_show_category_from_grandparent(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    grandparent = unwrap(library.add_tag(generate_tag("grandparent", id=122, is_category=True)))
    parent = unwrap(library.add_tag(generate_tag("parent", id=123, parent_tags={grandparent})))
    child = unwrap(library.add_tag(generate_tag("child", id=124, parent_tags={parent})))

    panel: EditTagPanel = EditTagPanel(library, child)
    qtbot.addWidget(panel)

    capsule = _find_category_capsule(panel)
    assert capsule is not None
    assert capsule.layout().button.text() == grandparent.name


def test_edit_tag_panel_add_category_through_parent(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    parent = unwrap(library.add_tag(generate_tag("parent", id=123, is_category=True)))
    child = unwrap(library.add_tag(generate_tag("child", id=124)))

    panel: EditTagPanel = EditTagPanel(library, child)
    qtbot.addWidget(panel)

    assert _find_category_capsule(panel) is None

    child.parent_tags.add(parent)

    panel._add_parent_tag_callback(parent.id)
    capsule = _find_category_capsule(panel)
    assert capsule is not None
    assert capsule.layout().button.text() == parent.name


def test_edit_tag_panel_add_category_through_grandparent(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    grandparent = unwrap(library.add_tag(generate_tag("grandparent", id=122, is_category=True)))
    parent = unwrap(library.add_tag(generate_tag("parent", id=123, parent_tags={grandparent})))
    child = unwrap(library.add_tag(generate_tag("child", id=124)))

    panel: EditTagPanel = EditTagPanel(library, child)
    qtbot.addWidget(panel)

    assert _find_category_capsule(panel) is None

    child.parent_tags.add(parent)

    panel._add_parent_tag_callback(parent.id)
    capsule = _find_category_capsule(panel)
    assert capsule is not None
    assert capsule.layout().button.text() == grandparent.name


def test_edit_tag_panel_remove_category_through_parent(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    parent = unwrap(library.add_tag(generate_tag("parent", id=123, is_category=True)))
    child = unwrap(library.add_tag(generate_tag("child", id=124, parent_tags={parent})))

    panel: EditTagPanel = EditTagPanel(library, child)
    qtbot.addWidget(panel)

    capsule = _find_category_capsule(panel)
    assert capsule is not None
    assert capsule.layout().button.text() == parent.name

    panel._remove_parent_tag_callback(parent.id)

    assert _find_category_capsule(panel) is None


def test_edit_tag_panel_remove_category_through_grandparent(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    grandparent = unwrap(library.add_tag(generate_tag("grandparent", id=122, is_category=True)))
    parent = unwrap(library.add_tag(generate_tag("parent", id=123, parent_tags={grandparent})))
    child = unwrap(library.add_tag(generate_tag("child", id=124, parent_tags={parent})))

    panel: EditTagPanel = EditTagPanel(library, child)
    qtbot.addWidget(panel)

    capsule = _find_category_capsule(panel)
    assert capsule is not None
    assert capsule.layout().button.text() == grandparent.name

    panel._remove_parent_tag_callback(parent.id)

    assert _find_category_capsule(panel) is None


def test_edit_tag_panel_exclude_from_category(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    parent = unwrap(library.add_tag(generate_tag("parent", id=123, is_category=True)))
    child = unwrap(library.add_tag(generate_tag("child", id=124, parent_tags={parent})))

    panel: EditTagPanel = EditTagPanel(library, child)
    qtbot.addWidget(panel)

    assert len(panel.exclusion_ids) == 0

    capsule = _find_category_capsule(panel)
    assert capsule is not None

    checkbox = _find_include_checkbox(capsule)
    assert checkbox.isChecked()

    checkbox.click()

    assert parent.id in panel.exclusion_ids


def test_edit_tag_panel_include_in_category(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    parent = unwrap(library.add_tag(generate_tag("parent", id=123, is_category=True)))
    child = unwrap(
        library.add_tag(
            generate_tag("child", id=124, parent_tags={parent}, category_exclusions={parent})
        )
    )

    panel: EditTagPanel = EditTagPanel(library, child)
    qtbot.addWidget(panel)

    assert parent.id in panel.exclusion_ids

    capsule = _find_category_capsule(panel)
    assert capsule is not None

    checkbox = _find_include_checkbox(capsule)
    assert not checkbox.isChecked()

    checkbox.click()

    assert len(panel.exclusion_ids) == 0


def test_edit_tag_panel_show_self_category(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    parent = unwrap(library.add_tag(generate_tag("parent", id=123, is_category=True)))
    library.add_tag(generate_tag("tag", id=124, is_category=True, parent_tags={parent}))
    tag = unwrap(library.get_tag(124))

    panel: EditTagPanel = EditTagPanel(library, tag)
    qtbot.addWidget(panel)

    capsule = _find_category_capsule(panel)
    assert capsule is not None
    assert capsule.layout().button.text() == tag.name
    assert not _get_edit_action(capsule).isEnabled()  # This tag is not editable

    capsule = _find_category_capsule(panel, 1)
    assert capsule is not None
    assert capsule.layout().button.text() == parent.name
    assert _get_edit_action(capsule).isEnabled()  # Other parent tags are editable


def test_edit_tag_panel_exclude_self_from_category(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    library.add_tag(generate_tag("tag", id=123, is_category=True))
    tag = unwrap(library.get_tag(123))

    panel: EditTagPanel = EditTagPanel(library, tag)
    qtbot.addWidget(panel)

    capsule = _find_category_capsule(panel)
    assert capsule is not None

    checkbox = _find_include_checkbox(capsule)
    assert checkbox.isChecked()

    checkbox.click()

    assert tag.id in panel.exclusion_ids


def test_edit_tag_panel_include_self_in_category(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    library.add_tag(generate_tag("tag", id=123, is_category=True), exclusion_ids={123})
    tag = unwrap(library.get_tag(123))

    panel: EditTagPanel = EditTagPanel(library, tag)
    qtbot.addWidget(panel)

    assert tag.id in panel.exclusion_ids

    capsule = _find_category_capsule(panel)
    assert capsule is not None

    checkbox = _find_include_checkbox(capsule)
    assert not checkbox.isChecked()

    checkbox.click()

    assert len(panel.exclusion_ids) == 0


def test_edit_tag_panel_toggle_self_category(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    library.add_tag(generate_tag("tag", id=123))
    tag = unwrap(library.get_tag(123))

    panel: EditTagPanel = EditTagPanel(library, tag)
    qtbot.addWidget(panel)

    assert _find_category_capsule(panel) is None

    panel.layout().is_category_checkbox.setChecked(True)

    capsule = _find_category_capsule(panel)
    assert capsule is not None
    assert capsule.layout().button.text() == tag.name

    panel.layout().is_category_checkbox.setChecked(False)

    assert _find_category_capsule(panel) is None


def test_edit_tag_panel_remove_duplicate_category_retained(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    grandparent = unwrap(library.add_tag(generate_tag("grandparent", id=122, is_category=True)))
    parent = unwrap(library.add_tag(generate_tag("parent", id=123, parent_tags={grandparent})))
    other_parent = unwrap(
        library.add_tag(generate_tag("other_parent", id=124, parent_tags={grandparent}))
    )
    child = unwrap(
        library.add_tag(generate_tag("child", id=125, parent_tags={parent, other_parent}))
    )

    panel: EditTagPanel = EditTagPanel(library, child)
    qtbot.addWidget(panel)

    capsule = _find_category_capsule(panel)
    assert capsule is not None
    assert capsule.layout().button.text() == grandparent.name

    panel._remove_parent_tag_callback(parent.id)

    capsule = _find_category_capsule(panel)
    assert capsule is not None
    assert capsule.layout().button.text() == grandparent.name


def test_edit_tag_panel_new_tag_multiple_categories(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    parent = unwrap(library.add_tag(generate_tag("parent", id=123, is_category=True)))
    other_parent = unwrap(library.add_tag(generate_tag("other_parent", id=124, is_category=True)))

    panel: EditTagPanel = EditTagPanel(library)
    qtbot.addWidget(panel)

    capsule = _find_category_capsule(panel)
    assert capsule is None

    panel._add_parent_tag_callback(parent.id)

    capsule = _find_category_capsule(panel)
    assert capsule is not None
    assert capsule.layout().button.text() == parent.name

    panel._add_parent_tag_callback(other_parent.id)

    category_names = _capsule_texts(panel.layout().category_scroll_layout)
    assert category_names == [other_parent.name, parent.name]


def test_edit_tag_panel_sorts_parent_tags_by_name(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    banana = unwrap(library.add_tag(generate_tag("Banana", id=123)))
    apple = unwrap(library.add_tag(generate_tag("apple", id=124)))
    child = unwrap(library.add_tag(generate_tag("child", id=125, parent_tags={banana, apple})))

    panel: EditTagPanel = EditTagPanel(library, child)
    qtbot.addWidget(panel)

    parent_names = _capsule_texts(panel.layout().parent_tags_scroll_layout)
    assert parent_names == ["apple", "Banana"]


def test_edit_tag_panel_sorts_categories_by_name(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    banana = unwrap(library.add_tag(generate_tag("Banana", id=123, is_category=True)))
    apple = unwrap(library.add_tag(generate_tag("apple", id=124, is_category=True)))
    child = unwrap(library.add_tag(generate_tag("child", id=125, parent_tags={banana, apple})))

    panel: EditTagPanel = EditTagPanel(library, child)
    qtbot.addWidget(panel)

    category_names = _capsule_texts(panel.layout().category_scroll_layout)
    assert category_names == ["apple", "Banana"]


def test_edit_tag_panel_category_not_shown_for_self(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    library.add_tag(generate_tag("category", id=123, is_category=True))

    panel: EditTagPanel = EditTagPanel(library)
    qtbot.addWidget(panel)

    capsule = _find_category_capsule(panel)
    assert capsule is None


def test_edit_tag_panel_remove_inherited_from_multiple_parents_during_tag_creation(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    parent = unwrap(library.add_tag(generate_tag("parent", id=123, is_category=True)))
    child1 = unwrap(library.add_tag(generate_tag("child1", id=124, parent_tags={parent})))
    child2 = unwrap(library.add_tag(generate_tag("child2", id=125, parent_tags={parent})))

    panel: EditTagPanel = EditTagPanel(library)
    qtbot.addWidget(panel)

    panel._add_parent_tag_callback(124)
    panel._add_parent_tag_callback(125)

    capsule = _find_category_capsule(panel)
    assert capsule is not None

    panel._remove_parent_tag_callback(child1.id)
    capsule = _find_category_capsule(panel)
    assert capsule is not None

    panel._remove_parent_tag_callback(child2.id)
    capsule = _find_category_capsule(panel)
    assert capsule is None


def test_edit_tag_panel_add_different_category_after_removing_other_category(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    category = unwrap(library.add_tag(generate_tag("category", id=123, is_category=True)))
    tag = unwrap(library.add_tag(generate_tag("tag", id=124, parent_tags={category})))
    other = unwrap(library.add_tag(generate_tag("other", id=125)))

    panel: EditTagPanel = EditTagPanel(library, tag)
    qtbot.addWidget(panel)

    capsule = _find_category_capsule(panel)
    assert capsule is not None

    panel._remove_parent_tag_callback(category.id)
    capsule = _find_category_capsule(panel)
    assert capsule is None

    panel._add_parent_tag_callback(other.id)
    capsule = _find_category_capsule(panel)
    assert capsule is None


def test_edit_tag_panel_remove_category_inherited_directly_and_indirectly(
    qtbot: QtBot, library: Library, generate_tag: Callable[..., Tag]
):
    parent = unwrap(library.add_tag(generate_tag("parent", id=123, is_category=True)))
    child = unwrap(library.add_tag(generate_tag("child", id=124, parent_tags={parent})))
    grandchild = unwrap(
        library.add_tag(generate_tag("grandchild", id=125, parent_tags={parent, child}))
    )

    panel: EditTagPanel = EditTagPanel(library, grandchild)
    qtbot.addWidget(panel)

    capsule = _find_category_capsule(panel)
    assert capsule is not None

    panel._remove_parent_tag_callback(parent.id)
    capsule = _find_category_capsule(panel)
    assert capsule is not None

    panel._remove_parent_tag_callback(child.id)
    capsule = _find_category_capsule(panel)
    assert capsule is None


def _find_category_capsule(panel: EditTagPanel, index: int = 0) -> Capsule | None:
    row = panel.layout().category_scroll_layout.itemAt(0).widget().layout().itemAt(index)
    if row is None:
        return None
    return row.widget().findChild(Capsule)


def _get_edit_action(capsule: Capsule) -> QAction:
    capsule._create_actions()
    actions = capsule.layout().button.actions()
    return next(action for action in actions if action.text() == Translations["tag.edit"])


def _capsule_texts(scroll_layout: QVBoxLayout) -> list[str]:
    rows = scroll_layout.itemAt(0).widget().layout()
    return [
        rows.itemAt(index).widget().findChild(Capsule).layout().button.text()
        for index in range(rows.count())
    ]


def _find_include_checkbox(capsule: Capsule) -> QCheckBox:
    checkbox = capsule.parentWidget().findChild(QCheckBox)
    assert checkbox is not None
    return checkbox
