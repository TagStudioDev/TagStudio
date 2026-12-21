# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)

from tagstudio.i18n.translations import Translations
from tagstudio.qt.controllers.capsule import Capsule
from tagstudio.qt.controllers.info_button import InfoButton
from tagstudio.qt.resource_manager import ResourceManager
from tagstudio.qt.views.info_popovers.categories_info_view import CategoriesInfoView
from tagstudio.qt.views.info_popovers.info_popover_view import InfoPopoverView
from tagstudio.qt.views.info_popovers.parent_tags_info_view import ParentTagsInfoView
from tagstudio.qt.views.styles.color_overlay import set_svg_icon
from tagstudio.qt.views.styles.palette import Palette
from tagstudio.qt.views.styles.stylesheets import (
    CHECKBOX_SIZE,
    MED_HEIGHT,
    PAD,
    RADIUS,
    header,
)


class EditTagPanelView(QVBoxLayout):
    _ICON_SIZE = QSize(18, 18)

    def __init__(self) -> None:
        super().__init__()
        self.setContentsMargins(0, 0, 0, 0)
        self.setSpacing(PAD * 2)

        # Tag Preview ----------------------------------------------------------
        self.preview_capsule = Capsule(is_tag=True)
        self.preview_capsule.setEnabled(False)

        # Name -----------------------------------------------------------------
        name_widget = QWidget()
        name_layout = QVBoxLayout(name_widget)
        name_layout.setContentsMargins(0, 0, 0, 0)
        name_layout.setSpacing(0)
        name_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        name_layout.addWidget(QLabel(header(Translations["tag.name"], 3)))
        name_layout.addSpacing(PAD)
        name_layout.addWidget(QLabel(Translations["tag.full_name"]))
        self.name_field = QLineEdit()
        self.name_field.setFixedHeight(MED_HEIGHT)
        self.name_field.setPlaceholderText(Translations["tag.tag_name_required"])
        name_layout.addWidget(self.name_field)

        # Shorthand ------------------------------------------------------------
        shorthand_widget = QWidget()
        shorthand_layout = QVBoxLayout(shorthand_widget)
        shorthand_layout.setContentsMargins(0, 0, 0, 0)
        shorthand_layout.setSpacing(0)
        shorthand_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        shorthand_layout.addWidget(QLabel(Translations["tag.shorthand"]))
        self.shorthand_field = QLineEdit()
        self.shorthand_field.setFixedHeight(MED_HEIGHT)
        self.shorthand_field.setPlaceholderText(Translations["tag.shorthand_placeholder"])
        shorthand_layout.addWidget(self.shorthand_field)

        # Aliases --------------------------------------------------------------
        aliases_title = QLabel(Translations["tag.aliases"])

        self.aliases_table = QTableWidget(0, 2)
        self.aliases_table.horizontalHeader().setVisible(False)
        self.aliases_table.verticalHeader().setVisible(False)
        self.aliases_table.horizontalHeader().setStretchLastSection(True)
        self.aliases_table.setColumnWidth(0, MED_HEIGHT)
        self.aliases_table.setShowGrid(False)
        self.aliases_table.setTabKeyNavigation(False)
        self.aliases_table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        # Hide the focused row's highlight
        self.aliases_table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.aliases_table.setStyleSheet("QTableWidget { background: transparent; }")
        self.aliases_table.setFrameShape(QFrame.Shape.NoFrame)

        self.aliases_add_button = QPushButton()
        self.aliases_add_button.setIconSize(self._ICON_SIZE)
        self.aliases_add_button.setProperty("radius", RADIUS)
        self.aliases_add_button.setFixedSize(QSize(MED_HEIGHT, MED_HEIGHT))

        # Parent Tags ----------------------------------------------------------
        parent_tags_widget = QWidget()
        parent_tags_layout = QVBoxLayout(parent_tags_widget)
        parent_tags_layout.setContentsMargins(0, 0, 0, 0)
        parent_tags_layout.setSpacing(0)
        parent_tags_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        parent_tags_layout.addWidget(
            self._title_row(Translations["tag.parent_tags"], ParentTagsInfoView())
        )

        self.parent_tags_add_button = QPushButton()
        self.parent_tags_add_button.setIconSize(self._ICON_SIZE)
        self.parent_tags_add_button.setProperty("radius", RADIUS)
        self.parent_tags_add_button.setFixedSize(QSize(MED_HEIGHT, MED_HEIGHT))

        parent_tags_scroll_contents = QWidget()
        parent_tags_contents_layout = QVBoxLayout(parent_tags_scroll_contents)
        parent_tags_contents_layout.setContentsMargins(0, PAD, PAD, 0)
        parent_tags_contents_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.parent_tags_scroll_layout = QVBoxLayout()
        self.parent_tags_scroll_layout.setContentsMargins(0, 0, 0, 0)
        parent_tags_contents_layout.addLayout(self.parent_tags_scroll_layout)
        parent_tags_contents_layout.addWidget(
            self.parent_tags_add_button, alignment=Qt.AlignmentFlag.AlignCenter
        )
        parent_tags_layout.addWidget(self._scroll_area(parent_tags_scroll_contents))

        # Categories -----------------------------------------------------------
        category_widget = QWidget()
        category_layout = QVBoxLayout(category_widget)
        category_layout.setContentsMargins(0, 0, 0, 0)
        category_layout.setSpacing(0)
        category_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        category_layout.addWidget(
            self._title_row(Translations["tag.categories"], CategoriesInfoView())
        )
        category_layout.addWidget(self._subtitle(Translations["tag.categories.subtitle"]))

        category_scroll_contents = QWidget()
        self.category_scroll_layout = QVBoxLayout(category_scroll_contents)
        self.category_scroll_layout.setContentsMargins(0, PAD, PAD, 0)
        self.category_scroll_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        category_layout.addWidget(self._scroll_area(category_scroll_contents))

        # Color ----------------------------------------------------------------
        color_widget = QWidget()
        color_layout = QVBoxLayout(color_widget)
        color_layout.setContentsMargins(0, 0, 0, 6)
        color_layout.setSpacing(PAD)
        color_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        color_layout.addWidget(QLabel(header(Translations["tag.color"], 3)))
        self.color_button = Capsule()
        color_layout.addWidget(self.color_button)

        # Properties -----------------------------------------------------------
        self.is_category_checkbox = QCheckBox()
        is_category_widget = self._checkbox_row(
            self.is_category_checkbox, Translations["tag.is_category"]
        )
        self.is_hidden_checkbox = QCheckBox()
        is_hidden_widget = self._checkbox_row(
            self.is_hidden_checkbox, Translations["tag.is_hidden"]
        )

        # ----------------------------------------------------------------------

        # Left Column (Tag Attributes)
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(name_widget)
        left_layout.addWidget(shorthand_widget)
        left_layout.addWidget(aliases_title)
        left_layout.addWidget(self.aliases_table, stretch=1)
        left_layout.addWidget(self.aliases_add_button, alignment=Qt.AlignmentFlag.AlignCenter)
        left_layout.addStretch()
        self._add_separator(left_layout)
        left_layout.addWidget(color_widget)
        self._add_separator(left_layout)
        left_layout.addWidget(QLabel(header(Translations["tag.properties"], 3)))
        left_layout.addWidget(is_category_widget)
        left_layout.addWidget(is_hidden_widget)

        # Right Column (Tag Relationships)
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.addWidget(parent_tags_widget, stretch=1)
        self._add_separator(right_layout)
        right_layout.addWidget(category_widget, stretch=1)

        columns_layout = QHBoxLayout()
        columns_layout.setSpacing(PAD)
        columns_layout.addWidget(left_widget, stretch=1)
        columns_layout.addWidget(self._separator(QFrame.Shape.VLine))
        columns_layout.addWidget(right_widget, stretch=1)

        self.addWidget(self.preview_capsule, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.addLayout(columns_layout, stretch=1)

        self.set_icons()

    def set_icons(self) -> None:
        """Color icons for the current theme."""
        rm = ResourceManager()
        set_svg_icon(self.aliases_add_button, rm.add_icon, Palette.contrast())
        set_svg_icon(self.parent_tags_add_button, rm.add_icon, Palette.contrast())
        for row in range(self.aliases_table.rowCount()):
            remove_button = self.aliases_table.cellWidget(row, 0)
            assert isinstance(remove_button, QPushButton)
            set_svg_icon(remove_button, rm.remove_icon, Palette.contrast())

    def create_alias_remove_button(self) -> QPushButton:
        remove_button = QPushButton()
        remove_button.setIconSize(self._ICON_SIZE)
        set_svg_icon(remove_button, ResourceManager().remove_icon, Palette.contrast())
        remove_button.setProperty("radius", RADIUS)
        return remove_button

    def _scroll_area(self, contents: QWidget) -> QScrollArea:
        scroll_area = QScrollArea()
        scroll_area.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShadow(QFrame.Shadow.Plain)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setStyleSheet("QScrollArea { background: transparent; }")
        scroll_area.setWidget(contents)
        # NOTE: setWidget() turns this on
        contents.setAutoFillBackground(False)
        return scroll_area

    def _title_row(self, title: str, info: InfoPopoverView) -> QWidget:
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel(header(title, 3)))
        layout.addStretch(1)
        layout.addWidget(InfoButton(info, title))
        return widget

    def _subtitle(self, text: str) -> QLabel:
        subtitle = QLabel(text)
        subtitle.setWordWrap(True)
        opacity_effect = QGraphicsOpacityEffect(subtitle)
        opacity_effect.setOpacity(0.5)
        subtitle.setGraphicsEffect(opacity_effect)
        return subtitle

    def _checkbox_row(self, checkbox: QCheckBox, title: str) -> QWidget:
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(PAD)
        layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        checkbox.setFixedSize(CHECKBOX_SIZE, CHECKBOX_SIZE)
        layout.addWidget(checkbox)
        layout.addWidget(QLabel(title))
        return widget

    def _separator(self, shape: QFrame.Shape) -> QFrame:
        sep = QFrame()
        sep.setFrameShape(shape)
        sep.setFrameShadow(QFrame.Shadow.Plain)
        opacity_effect = QGraphicsOpacityEffect(sep)
        opacity_effect.setOpacity(0.1)
        sep.setGraphicsEffect(opacity_effect)
        return sep

    def _add_separator(self, layout: QVBoxLayout) -> None:
        layout.addWidget(self._separator(QFrame.Shape.HLine))
