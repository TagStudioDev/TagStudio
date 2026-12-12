# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from collections.abc import Callable
from functools import partial
from typing import override

import structlog
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QHideEvent, QKeyEvent, QShowEvent
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from tagstudio.core.library.alchemy.library import Library
from tagstudio.core.library.alchemy.models import Tag, TagAlias, TagColorGroup
from tagstudio.core.library.tag_cache import CachedTag
from tagstudio.core.utils.types import unwrap
from tagstudio.i18n.translations import Translations
from tagstudio.qt.controllers import tag_search_panel  # Module import due to circular import
from tagstudio.qt.controllers.badge import Badge
from tagstudio.qt.controllers.capsule import Capsule
from tagstudio.qt.controllers.modal import Modal
from tagstudio.qt.controllers.modal_content import ModalContent
from tagstudio.qt.mixed.tag_color_selection import TagColorSelection
from tagstudio.qt.resource_manager import ResourceManager
from tagstudio.qt.views.edit_tag_panel_view import EditTagPanelView
from tagstudio.qt.views.search_panel_view import SearchPanelView
from tagstudio.qt.views.styles.stylesheets import RADIUS
from tagstudio.qt.views.styles.tag_icons import tag_icon
from tagstudio.qt.views.styles.tagstudio_style import set_invalid

logger = structlog.get_logger(__name__)


def _match_capsule_widths(section: QWidget) -> None:
    """Widen every capsule in the section up to the widest one."""
    capsules = section.findChildren(Capsule)
    width = max((capsule.sizeHint().width() for capsule in capsules), default=0)
    for capsule in capsules:
        capsule.setMaximumWidth(width)


class CustomTableItem(QLineEdit):
    # TODO: Look into using signals instead of callbacks
    def __init__(
        self,
        text: str,
        on_return: Callable[[], None],
        on_backspace: Callable[[CustomTableItem], None],
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.setText(text)
        self.on_return: Callable[[], None] = on_return
        self.on_backspace: Callable[[CustomTableItem], None] = on_backspace
        self.alias: TagAlias

    @override
    def keyPressEvent(self, arg__1: QKeyEvent):
        if arg__1.key() == Qt.Key.Key_Return or arg__1.key() == Qt.Key.Key_Enter:
            self.on_return()
        elif arg__1.key() == Qt.Key.Key_Backspace and self.text().strip() == "":
            self.on_backspace(self)
        else:
            super().keyPressEvent(arg__1)


class EditTagPanel(ModalContent):
    _tags_edited = Signal(set)

    def __init__(self, library: Library, tag: Tag | None = None) -> None:
        super().__init__()
        self._lib = library
        self.tag: Tag  # NOTE: This gets set at the end of the init.
        self._color_namespace: str | None
        self._color_slug: str | None
        self._disambiguation_id: int | None = None
        self.parent_ids: set[int] = set()
        self.exclusion_ids: set[int] = set()
        self.aliases: list[TagAlias] = []

        self.setMinimumSize(540, 540)
        self.setLayout(EditTagPanelView())

        self._disam_button_group = QButtonGroup(self)
        self._disam_button_group.setExclusive(False)

        tsp_view = SearchPanelView(placeholder_text=Translations["home.search_tags"])
        tsp = tag_search_panel.TagSearchPanel(
            self._lib, exclude=[tag.id] if tag else [], view=tsp_view, has_create_and_add=True
        )
        tsp.item_chosen.connect(self._add_parent_tag_callback)
        self._add_parent_tag_modal = Modal(tsp, title=Translations["tag.parent_tags.add"])

        self._color_selection = TagColorSelection(self._lib)
        choose_color_title = Translations["tag.choose_color"]
        self._choose_color_modal = Modal(
            self._color_selection, choose_color_title, choose_color_title
        )

        self._connect_callbacks()
        self.set_tag(tag or Tag(name=Translations["tag.new"]))

    @override
    def layout(self) -> EditTagPanelView:
        return super().layout()  # pyright: ignore[reportReturnType]

    @override
    def showEvent(self, event: QShowEvent) -> None:
        # NOTE: hideEvent() removes this again, so hidden panels don't refresh on every tag edit
        if self._tags_edited.emit not in self._lib.tag_edit_callbacks:
            self._lib.tag_edit_callbacks.append(self._tags_edited.emit)
        super().showEvent(event)

    @override
    def hideEvent(self, event: QHideEvent) -> None:
        # NOTE: showEvent() adds this again, so hidden panels don't refresh on every tag edit
        if self._tags_edited.emit in self._lib.tag_edit_callbacks:
            self._lib.tag_edit_callbacks.remove(self._tags_edited.emit)
        super().hideEvent(event)

    def _on_tags_edited(self, tag_ids: set[int]) -> None:
        """Show the parent tags and categories again after any tags are edited or deleted."""
        deleted_ids = {tag_id for tag_id in tag_ids if self._lib.get_cached_tag(tag_id) is None}
        self.parent_ids -= deleted_ids
        self.exclusion_ids -= deleted_ids
        if self._disambiguation_id in deleted_ids:
            self._disambiguation_id = None
        self._set_parent_tags()
        self._set_categories()

    def _connect_callbacks(self) -> None:
        self._tags_edited.connect(self._on_tags_edited)
        view = self.layout()
        view.name_field.textChanged.connect(self._on_name_change)
        view.aliases_add_button.clicked.connect(self._create_alias_callback)
        view.parent_tags_add_button.clicked.connect(self._add_parent_tag_modal.show)
        view.is_category_checkbox.toggled.connect(lambda: self._set_categories())
        view.color_button.on_click.connect(self._choose_color_modal.show)
        self._choose_color_modal.done.connect(
            lambda: self._choose_color_callback(self._color_selection.selected_color)
        )

    def _backspace(self, item: CustomTableItem):
        aliases_table = self.layout().aliases_table
        row = next(
            r for r in range(aliases_table.rowCount()) if aliases_table.cellWidget(r, 1) is item
        )
        self._remove_alias_callback(item.alias)
        if aliases_table.rowCount() > 0:
            aliases_table.cellWidget(max(row - 1, 0), 1).setFocus()

    def _add_parent_tag_callback(self, tag_id: int):
        self.parent_ids.add(tag_id)
        self._set_parent_tags()
        self._set_categories()

    def _remove_parent_tag_callback(self, tag_id: int):
        self.parent_ids.remove(tag_id)
        if tag_id == self._disambiguation_id:
            self._disambiguation_id = None
        self._set_parent_tags()
        self._set_categories()

    def _create_alias_callback(self):
        alias = TagAlias("", tag_id=self.tag.id)
        self.aliases.append(alias)

        aliases_table = self.layout().aliases_table
        row = aliases_table.rowCount()
        last = aliases_table.cellWidget(row - 1, 0) if row else self.save_button
        self._fit_aliases_table(row + 1)
        self._add_alias_row(alias, last)
        aliases_table.cellWidget(row, 1).setFocus()

    def _remove_alias_callback(self, alias: TagAlias):
        self.aliases.remove(alias)

        aliases_table = self.layout().aliases_table
        for row in range(aliases_table.rowCount()):
            item = aliases_table.cellWidget(row, 1)
            if isinstance(item, CustomTableItem) and item.alias is alias:
                aliases_table.removeRow(row)
                break
        self._fit_aliases_table(aliases_table.rowCount())

    def _choose_color_callback(self, tag_color_group: TagColorGroup | None):
        if tag_color_group:
            self._color_namespace = tag_color_group.namespace
            self._color_slug = tag_color_group.slug
        else:
            self._color_namespace = None
            self._color_slug = None
        self._show_color(tag_color_group)

    def _show_color(self, color_group: TagColorGroup | None) -> None:
        """Show a color on the color button and the tag preview."""
        self.layout().preview_capsule.set_color_group(color_group)
        color_button = self.layout().color_button
        color_button.set_color_group(color_group)
        color_button.set_text(
            f"{color_group.name} ({self._lib.get_namespace_name(color_group.namespace)})"
            if color_group
            else Translations["color.title.no_color"]
        )

    @classmethod
    def build_modal(cls, library: Library, tag_id: int) -> Modal | None:
        tag = library.get_tag(tag_id)
        if tag is None:
            return None
        panel = cls(library, tag=tag)
        modal = Modal(panel, Translations["tag.edit"], is_savable=True, inline_title=False)
        modal.saved.connect(
            lambda: library.update_tag(
                panel.build_tag(),
                parent_ids=panel.parent_ids,
                aliases=panel.aliases,
                exclusion_ids=panel.exclusion_ids,
            )
        )
        return modal

    def _edit_tag(self, tag_id: int) -> None:
        """Open a nested modal to edit another tag, such as a parent or category."""
        if modal := EditTagPanel.build_modal(self._lib, tag_id):
            modal.show()

    def _set_categories(self):
        category_scroll_layout = self.layout().category_scroll_layout
        while category_scroll_layout.itemAt(0):
            category_scroll_layout.takeAt(0).widget().deleteLater()  # pyright: ignore[reportOptionalMemberAccess]

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)

        # BUG: Since a new tag doesn't have an ID yet, it can't show itself in the categories.
        if self.tag.id is not None and self.layout().is_category_checkbox.isChecked():  # pyright: ignore[reportUnnecessaryComparison]
            last_tab, next_tab, row = self._build_category_row_widget(self.tag)
            layout.addWidget(row)
            self.setTabOrder(last_tab, next_tab)

        categories: list[CachedTag] = []
        for tag_id in self._lib.get_tag_ids_with_ancestors(self.parent_ids):
            category = self._lib.get_cached_tag(tag_id)
            if category is not None and category.is_category and category.id != self.tag.id:
                categories.append(category)
        for category in sorted(categories, key=lambda tag: tag.name.casefold()):
            last_tab, next_tab, row = self._build_category_row_widget(category)
            layout.addWidget(row)
            self.setTabOrder(last_tab, next_tab)
        _match_capsule_widths(container)
        category_scroll_layout.addWidget(container)

    def _build_category_row_widget(
        self, category: Tag | CachedTag
    ) -> tuple[QCheckBox, QPushButton, QWidget]:
        container = QWidget()
        row = QHBoxLayout(container)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(3)

        def update_category_exclusion(category_tag: Tag | CachedTag, checked: bool) -> None:
            if checked:
                self.exclusion_ids.remove(category_tag.id)
            else:
                self.exclusion_ids.add(category_tag.id)

        # Add Category Exclusion Tag Button
        include_checkbox = Badge(
            ResourceManager().eye, is_circular=False, unchecked_icon=ResourceManager().eye_closed
        )
        include_checkbox.setToolTip(Translations["tag.categories.tooltip"])
        include_checkbox.set_color_group(category.color)

        if category.id not in self.exclusion_ids:
            include_checkbox.setChecked(True)
        include_checkbox.toggled.connect(partial(update_category_exclusion, category))

        row.addWidget(include_checkbox)

        # Add Tag Capsule
        capsule = Capsule(edit_label=Translations["tag.edit"], is_tag=True)
        capsule.set_edit_enabled(category.id != self.tag.id)  # Disable edit menu if it's THIS tag
        capsule.set_text(self._lib.tag_display_name(category))
        capsule.set_color_group(category.color)
        capsule.set_icon(tag_icon(category.id))
        capsule.on_edit.connect(partial(self._edit_tag, category.id))
        row.addWidget(capsule, stretch=1)
        row.addStretch()

        return include_checkbox, capsule.layout().button, container

    def _set_parent_tags(self):
        view = self.layout()
        while view.parent_tags_scroll_layout.itemAt(0):
            view.parent_tags_scroll_layout.takeAt(0).widget().deleteLater()  # pyright: ignore[reportOptionalMemberAccess]

        c = QWidget()
        layout = QVBoxLayout(c)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        last_tab: QWidget = view.aliases_table.cellWidget(view.aliases_table.rowCount() - 1, 1)
        next_tab: QWidget = last_tab

        parent_tags: list[CachedTag] = []
        for parent_id in self.parent_ids:
            tag = self._lib.get_cached_tag(parent_id)
            if tag is not None:
                parent_tags.append(tag)
        for tag in sorted(parent_tags, key=lambda parent: parent.name.casefold()):
            is_disam = tag.id == self._disambiguation_id
            last_tab, next_tab, container = self._build_parent_row_widget(tag, tag.id, is_disam)
            layout.addWidget(container)
            # TODO: Disam buttons after the first currently can't be added due to this error:
            # QWidget::setTabOrder: 'first' and 'second' must be in the same window
            self.setTabOrder(last_tab, next_tab)

        self.setTabOrder(next_tab, view.name_field)
        _match_capsule_widths(c)
        view.parent_tags_scroll_layout.addWidget(c)
        self._set_preview_text()

    def _build_parent_row_widget(self, tag: CachedTag, parent_id: int, is_disambiguation: bool):
        container = QWidget()
        row = QHBoxLayout(container)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(3)

        # Add Disambiguation Tag Button
        disam_button = Badge(
            ResourceManager().disambiguation_on,
            is_circular=True,
            unchecked_icon=ResourceManager().disambiguation_off,
        )
        disam_button.setObjectName(f"disambiguationButton.{parent_id}")
        disam_button.setToolTip(Translations["tag.disambiguation.tooltip"])
        disam_button.set_color_group(tag.color)

        self._disam_button_group.addButton(disam_button)
        if is_disambiguation:
            disam_button.setChecked(True)

        disam_button.clicked.connect(lambda checked=False: self._toggle_disam_id(parent_id))
        row.addWidget(disam_button)

        # Add Tag Capsule
        capsule = Capsule(edit_label=Translations["tag.edit"], has_remove=True, is_tag=True)
        capsule.set_text(self._lib.tag_display_name(tag))
        capsule.set_color_group(tag.color)
        capsule.set_icon(tag_icon(tag.id))
        capsule.on_remove.connect(lambda t=parent_id: self._remove_parent_tag_callback(t))
        capsule.on_edit.connect(partial(self._edit_tag, tag.id))
        row.addWidget(capsule, stretch=1)
        row.addStretch()

        return disam_button, capsule.layout().button, container

    def _toggle_disam_id(self, disambiguation_id: int | None):
        if self._disambiguation_id == disambiguation_id:
            self._disambiguation_id = None
        else:
            self._disambiguation_id = disambiguation_id

        for button in self._disam_button_group.buttons():
            if button.objectName() == f"disambiguationButton.{self._disambiguation_id}":
                button.setChecked(True)
            else:
                button.setChecked(False)
        self._set_preview_text()

    def _set_preview_text(self) -> None:
        """Show the tag's name in the preview, including unsaved edits."""
        name = self.layout().name_field.text().strip() or Translations["tag.placeholder"]
        preview_tag = Tag(name=name, disambiguation_id=self._disambiguation_id)
        self.layout().preview_capsule.set_text(self._lib.tag_display_name(preview_tag))

    def _set_aliases(self):
        last: QWidget | None = None
        # Sort the aliases while keeping empty ones at the bottom
        sorted_aliases = sorted(self.aliases, key=lambda alias: (alias.name == "", alias.name))

        self._fit_aliases_table(len(sorted_aliases))
        for alias in sorted_aliases:
            last = self._add_alias_row(alias, last)

    def _add_alias_row(self, alias: TagAlias, last: QWidget | None) -> QWidget:
        """Add a row for the alias after the last tab stop, and return the row's last tab stop."""
        aliases_table = self.layout().aliases_table
        remove_button = QPushButton("–")
        remove_button.setStyleSheet("font-size: 18px; font-weight: 800; padding-bottom: 2px;")
        remove_button.setProperty("radius", RADIUS)
        remove_button.clicked.connect(partial(self._remove_alias_callback, alias))

        row = aliases_table.rowCount()
        new_item = CustomTableItem(alias.name, self._create_alias_callback, self._backspace)
        new_item.alias = alias
        new_item.editingFinished.connect(partial(self._on_alias_change, new_item))

        aliases_table.insertRow(row)
        # Lay out rows now so they don't jiggle later
        aliases_table.doItemsLayout()
        aliases_table.setCellWidget(row, 1, new_item)
        aliases_table.setCellWidget(row, 0, remove_button)

        if last is not None:
            self.setTabOrder(last, new_item)
        self.setTabOrder(new_item, remove_button)
        return remove_button

    def _fit_aliases_table(self, row_count: int) -> None:
        """Limit the aliases table's height to this many rows."""
        aliases_table = self.layout().aliases_table
        aliases_table.setMaximumHeight(
            row_count * aliases_table.verticalHeader().defaultSectionSize()
        )
        # Resizes the table now so an overflow scrollbar doesn't flash for a second
        widget = aliases_table.parentWidget()
        while widget is not None:
            if (layout := widget.layout()) is not None:
                layout.activate()
            widget = widget.parentWidget()

    def _on_alias_change(self, item: CustomTableItem):
        item.alias.name = item.text()

    def set_tag(self, tag: Tag):
        logger.info("[EditTagPanel] Setting Tag", tag_id=tag.id)
        view = self.layout()
        self.tag = tag
        view.preview_capsule.set_icon(tag_icon(tag.id))
        view.name_field.setText(tag.name)
        view.shorthand_field.setText(tag.shorthand or "")

        for alias in tag.aliases:
            self.aliases.append(alias)
        self._set_aliases()

        self._disambiguation_id = tag.disambiguation_id
        for parent_id in self.tag.parent_ids:
            self.parent_ids.add(parent_id)
        self._set_parent_tags()

        for exclusion_id in tag.exclusion_ids:
            self.exclusion_ids.add(exclusion_id)
        self._set_categories()

        try:
            self._color_namespace = tag.color_namespace
            self._color_slug = tag.color_slug
            self._show_color(tag.color)
            self._color_selection.select_radio_button(tag.color)
        except Exception as e:
            # TODO: Investigate why this happens during tests
            logger.error("[EditTagPanel] Could not access Tag member attributes", error=e)
            self._show_color(None)

        view.is_category_checkbox.setChecked(tag.is_category)
        view.is_hidden_checkbox.setChecked(tag.is_hidden)

    def set_name(self, name: str):
        self.layout().name_field.setText(name)

    def _on_name_change(self):
        name_field = self.layout().name_field
        is_empty = not name_field.text().strip()
        set_invalid(name_field, is_empty)
        self._set_preview_text()

        if self.save_button is not None:
            self.save_button.setDisabled(is_empty)

    def build_tag(self) -> Tag:
        view = self.layout()
        tag = self.tag
        tag.name = view.name_field.text()
        tag.shorthand = view.shorthand_field.text()
        tag.disambiguation_id = self._disambiguation_id
        tag.color_namespace = self._color_namespace
        tag.color_slug = self._color_slug
        tag.is_category = view.is_category_checkbox.isChecked()
        tag.is_hidden = view.is_hidden_checkbox.isChecked()

        logger.info("[EditTagPanel] Build Tag", tag_id=tag.id, tag_name=tag.name)
        return tag

    @override
    def parent_post_init(self):
        view = self.layout()
        self.setTabOrder(view.name_field, view.shorthand_field)
        self.setTabOrder(view.shorthand_field, view.aliases_add_button)
        self.setTabOrder(view.aliases_add_button, view.parent_tags_add_button)
        self.setTabOrder(view.parent_tags_add_button, view.color_button)
        self.setTabOrder(view.color_button, unwrap(self.cancel_button))
        self.setTabOrder(unwrap(self.cancel_button), unwrap(self.save_button))
        self.setTabOrder(unwrap(self.save_button), view.aliases_table.cellWidget(0, 1))
        view.name_field.selectAll()
        view.name_field.setFocus()
