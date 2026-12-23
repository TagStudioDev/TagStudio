# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


import math
import platform

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QGuiApplication, QIcon
from PySide6.QtWidgets import QWidget

from tagstudio.core.library.alchemy.enums import TagColorEnum
from tagstudio.core.library.alchemy.models import TagColorGroup
from tagstudio.core.library.tag_cache import TagColor
from tagstudio.core.utils.singleton import Singleton
from tagstudio.qt.resource_manager import ResourceManager
from tagstudio.qt.views.styles.color_overlay import menu_icon
from tagstudio.qt.views.styles.palette import (
    ColorType,
    Palette,
    ThemePalette,
    UiColor,
    blend,
    burn,
    get_tag_color,
    get_ui_color,
    screen,
)

# TODO: There's plenty of good opportunities here to consolidate similar styles.
# Work should be done to more closely use Qt's theming systems rather than override them.


RADIUS = 6  # Standard corner radius
LARGE_RADIUS = RADIUS * 2  # Corners of large areas, like the browsing area and pagination bar
INNER_RADIUS = RADIUS // 2  # Inner/small corder radius

OUTLINE_WIDTH = 2  # Hover/selection outlines
RESIZE_HANDLE_LENGTH = 24  # Length of each side of splitter and corner handles
RESIZE_HANDLE_WIDTH = 3
MED_HEIGHT = 30  # Height for medium-sized widgets (all line edits, some buttons)
MED_ICON_SIZE = 22  # Icons inside medium-height widgets
CHECKBOX_SIZE = 20  # Checkboxes and radio buttons
FLAT_ICON_SIZE = 24  # Icons on flat icon-only buttons, like the mode rail's
CAPSULE_HEIGHT = 24
CAPSULE_FONT_SIZE = 13
CAPSULE_FONT_WEIGHT = QFont.Weight.DemiBold
SWATCH_SIZE = 24
CHEVRON_SIZE = QSize(20, 20)
EDIT_ICON = (  # Theme icon for edit actions
    QIcon.ThemeIcon.MailMessageNew
    if platform.system() in ("Darwin", "Windows")
    else "document-edit"
)

FADED_OPACITY = 0.3

PAD = 6  # Standard padding value
HALF_PAD = PAD // 2
WIN_PAD = 12  # Padding used for window edge margins

TAG_LIST_MIN_HEIGHT = (CAPSULE_HEIGHT * 2) + (PAD * 2) + HALF_PAD

# macOS supports tinting the window color with a color picked from the user's wallpaper,
# which can be shown in Qt by setting the window to transparent.
# The slight color overlays exactly match how macOS apps shade on top of backgrounds.
MACOS_WINDOW_BG_DARK = "#22000000"
MACOS_WINDOW_BG_LIGHT = "#00FFFFFF"

# Shade for the background of special windows, like those with aurora image backgrounds
WINDOW_BG_SHADE_DARK = "#88000000"


class TagShape(metaclass=Singleton):
    """How tags and their badges are shaped."""

    is_pill: bool = True
    is_circle_badge: bool = True
    PILL_INSET_REDUCTION = 2  # Content insets are smaller beside pills for visual balance

    @staticmethod
    def content_inset(inset: int) -> int:
        """The content inset beside tags. Smaller beside pills for visual balance."""
        return inset - TagShape.PILL_INSET_REDUCTION if TagShape.is_pill else inset


def tile_hover_color() -> QColor:
    """The hover color of Tile widgets."""
    return QColor("#0FFFFFFF" if is_dark_theme() else "#22000000")


def container_style(
    object_name: str = "tile",
    is_highlighted: bool = False,
    is_copied: bool = False,
    has_hover: bool = True,
) -> str:
    """Style used for Tile widgets (and the tagging tools section header right-click state)."""
    hover_color = tile_hover_color()
    if is_copied:
        hover_color = Palette.accent_alt()
        hover_color.setAlpha(100)
    hover = f"rgba{hover_color.toTuple()}"
    background = f"background-color: {hover};" if is_highlighted else ""
    style = f"""
    QWidget#{object_name}{{
        border-radius: 4px;
        {background}
    }}
    """
    if not has_hover:
        return style
    return f"""{style}
    QWidget#{object_name}::hover{{
        background-color: {hover};
    }}
    QWidget#{object_name}::pressed{{
        background-color: {ThemePalette.COLOR_PRESSED.value};
    }}
    """


def form_content_style(background: QColor) -> str:
    return f"""
    QLabel{{
        background-color: rgba{background.toTuple()};
        border-radius: {INNER_RADIUS}px;
        font-weight: 500;
        padding: 1px;
    }}
    """


def capsule_side_padding(is_pill: bool) -> int:
    """Padding beside Capsule text."""
    return HALF_PAD + (HALF_PAD - 1 if is_pill else 0)


def capsule_bottom_padding() -> int:
    """Padding under Capsule text."""
    # Set the font baseline depending on the metrics instead of a constant value
    font = QFont()
    font.setPixelSize(CAPSULE_FONT_SIZE)
    font.setWeight(CAPSULE_FONT_WEIGHT)
    metrics = QFontMetricsF(font)
    return math.floor(metrics.ascent() - metrics.descent() - metrics.capHeight())


def capsule_text_style(
    text_color: QColor,
    pressed_text_color: QColor,
    left_padding: int,
    right_padding: int,
    bottom_padding: int,
) -> str:
    """Style used for Capsule text."""
    return f"""
    QPushButton{{
        background: transparent;
        color: rgba{text_color.toTuple()};
        font-weight: {CAPSULE_FONT_WEIGHT.value};
        border: 2px solid transparent;
        border-radius: {RADIUS}px;
        font-size: {CAPSULE_FONT_SIZE}px;
        padding-right: {right_padding}px;
        padding-left: {left_padding}px;
        padding-bottom: {bottom_padding}px;
    }}
    QPushButton::pressed{{
        color: rgba{pressed_text_color.toTuple()};
    }}
    QPushButton::focus{{
        outline: none;
    }}
    """


def capsule_button_style(
    primary_color: QColor,
    text_color: QColor,
    border_color: QColor,
    highlight_color: QColor,
    radius: int | None = None,
) -> str:
    """Style used for icon buttons on Capsules, like (-) and (+)."""
    rest_radius = 5 if radius is None else radius
    hover_radius = RADIUS if radius is None else radius
    return f"""
    QPushButton{{
        background: rgba{text_color.toTuple()};
        border-radius: {rest_radius}px;
        border-width: 4;
        border-color: rgba(0,0,0,0);
    }}
    QPushButton::hover{{
        background: rgba{primary_color.toTuple()};
        border-color: rgba{highlight_color.toTuple()};
        border-width: 2;
        border-radius: {hover_radius}px;
    }}
    QPushButton::pressed{{
        background: rgba{border_color.toTuple()};
    }}
    """


def title_line_edit_style() -> str:
    """Used to mimic an H3-like header style inside a QLineEdit."""
    return """
    font-weight: bold;
    font-size: 16px;
    """


def inset_container_style(object_name: str = "") -> str:
    """Used for darkened inset areas, like TileList."""
    return f"""
    QWidget{"#" + object_name if object_name else ""}{{
        background: #00000000;
        }}
    """


def info_popover_text_style() -> str:
    """Style used for headers inside info popovers, given as a CSS `<style>` tag.

    Used in cases where QSS doesn't work, like for rich text inside QLabels.
    """
    return """
    <style>
        h1, h2, h3, h4, h5, h6 {
            margin-top: 0px;
            margin-bottom: 0px;
        }
    </style>
    """


def is_dark_theme() -> bool:
    return QGuiApplication.styleHints().colorScheme() is Qt.ColorScheme.Dark


def get_contrast_text_color(background_color: QColor) -> QColor:
    """Return plain black or white, whichever reads better against `background_color`."""
    return QColor(0, 0, 0) if background_color.lightness() > 140 else QColor(255, 255, 255)


def _banner_button_hover_style(object_name: str) -> str:
    """Shared hover/pressed/focus feedback for the banner's accent-tinted buttons."""
    hover = Palette.accent().darker(140)
    pressed = Palette.accent().lighter(120)
    return f"""
    QPushButton#{object_name}::hover {{
        background-color: rgba{hover.toTuple()};
    }}
    QPushButton#{object_name}::pressed {{
        background-color: rgba{pressed.toTuple()};
    }}
    QPushButton#{object_name}::focus {{
        outline: none;
    }}
    """


def banner_close_button_style() -> str:
    """Style for the banner's close ("X") button in accent-colored notice modes."""
    accent = Palette.accent().darker(180)
    text_color = get_contrast_text_color(accent)

    return f"""
    QPushButton#bannerCloseButton {{
        font-size: 24px;
        padding-bottom: 4px;
        background: transparent;
        color: rgba{text_color.toTuple()};
        border: none;
        border-radius: {INNER_RADIUS}px;
    }}
    {_banner_button_hover_style("bannerCloseButton")}
    """


def banner_notice_bg_color() -> QColor:
    """Fill color for the banner card in "notice" and "fleeting_notice" modes."""
    return Palette.accent_alt()


def banner_notice_style() -> str:
    """Label/button rules for the banner's accent-colored "notice" and "fleeting_notice" modes."""
    accent = Palette.accent()
    text_color = get_contrast_text_color(accent)

    return f"""
    #banner QLabel {{ color: rgba{text_color.toTuple()}; background: transparent; }}
    QPushButton#bannerActionButton {{ color: rgba{text_color.toTuple()}; }}
    {banner_close_button_style()}
    """


def banner_close_button_progress_style() -> str:
    """Close button style for the progress banner mode."""
    is_dark = is_dark_theme()
    text_color = QColor(255, 255, 255) if is_dark else QColor(0, 0, 0)
    hover = "rgba(255, 255, 255, 40)" if is_dark else "rgba(0, 0, 0, 40)"
    pressed = "rgba(255, 255, 255, 70)" if is_dark else "rgba(0, 0, 0, 70)"

    return f"""
    QPushButton#bannerCloseButton {{
        font-size: 24px;
        padding-bottom: 4px;
        background: transparent;
        color: rgba{text_color.toTuple()};
        border: none;
        border-radius: {INNER_RADIUS}px;
    }}
    QPushButton#bannerCloseButton::hover {{
        background-color: {hover};
    }}
    QPushButton#bannerCloseButton::pressed {{
        background-color: {pressed};
    }}
    QPushButton#bannerCloseButton::focus {{
        outline: none;
    }}
    """


def banner_progress_bg_color() -> QColor:
    """Fill color for the banner card in "progress" mode."""
    is_dark = is_dark_theme()
    return QColor(
        ThemePalette.COLOR_BG_DARK.value if is_dark else ThemePalette.COLOR_BG_LIGHT.value
    )


def banner_progress_style() -> str:
    """Label/button rules for the banner's neutral "progress" mode."""
    is_dark = is_dark_theme()
    text_str = "white" if is_dark else "black"

    return f"""
    #banner QLabel {{ color: {text_str}; background: transparent; }}
    {banner_close_button_progress_style()}
    """


def boxed_label_style(is_large: bool = False, color: UiColor | None = None) -> str:
    """Style used for boxed text labels, like file extensions and durations on item thumbnails.

    With a color it's styled as a clickable QPushButton, like a file's Ignored and Unlinked labels.
    """
    font_size = 18 if is_large else 12
    style = (
        "background-color: rgba(0, 0, 0, 192);"
        "color: #FFFFFF;"
        "font-family: Oxanium;"
        "font-weight: bold;"
        f"font-size: {font_size}px;"
        "border-radius: 3px;"
        "padding-top: 4px;"
        "padding-right: 1px;"
        "padding-bottom: 1px;"
        "padding-left: 1px;"
    )
    if color is None:
        return style
    dark_accent = QColor(get_ui_color(ColorType.DARK_ACCENT, color))
    return f"""
    QPushButton{{
        {style}
        color: {get_ui_color(ColorType.PRIMARY, color)};
        border: none;
        padding-left: 4px;
        padding-right: 4px;
    }}
    QPushButton:hover{{
        background-color: {dark_accent.darker(150).name()};
    }}
    QPushButton:pressed{{
        background-color: {dark_accent.lighter(150).name()};
        color: #FFFFFF;
    }}
    """


def icon_button_style() -> str:
    """Style used for icon-only buttons, which draw no background even while pressed."""
    return "QPushButton { background: transparent; border: none; }"


def pin_menu_icon(is_pinned: bool, widget: QWidget) -> QIcon:
    """The context menu icon for pinning or unpinning tags."""
    rm = ResourceManager()
    return menu_icon(rm.pin_off_icon if is_pinned else rm.pin_icon, widget)


def item_thumb_filename_style(is_selected: bool = False, is_placeholder: bool = False) -> str:
    """Style used for filename labels under item thumbnails, highlighted when selected."""
    if is_selected:
        return (
            "background-color: palette(highlight);"
            "color: palette(highlighted-text);"
            "font-size: 10px;"
            "padding-bottom: 1px;"
            "padding-left: 1px;"
            f"border-radius: {HALF_PAD}px;"
        )
    if is_placeholder:
        background = "rgba(255, 255, 255, 13)" if is_dark_theme() else "rgba(0, 0, 0, 34)"
        return (
            f"background-color: {background};"
            "font-size: 10px;"
            "padding-bottom: 1px;"
            "padding-left: 1px;"
            f"border-radius: {HALF_PAD}px;"
        )
    return "font-size: 10px; padding-left: 1px; padding-bottom: 1px;"


def box_selection_style() -> str:
    """Style for box selections.

    NOTE: This does not style Qt's `QRubberBand` widget as that doesn't respect stylesheets.
    This style is used for custom implemented plain QWidgets treated as box selections.
    """
    accent = Palette.accent()
    return (
        f"background-color: rgba({accent.red()}, {accent.green()}, {accent.blue()}, 64);"
        f"border: 1px solid {accent.name()};"
        f"border-radius: {INNER_RADIUS}px;"
    )


def item_thumb_faded_select_color() -> QColor:
    """Semi-transparent accent color used to fill selected item thumbnails."""
    color = Palette.accent()
    color.setHsl(color.hslHue(), color.hslSaturation(), max(color.lightness(), 127), 127)
    return color


def item_thumb_hover_color() -> QColor:
    """Lightened accent color for hovered item thumbnails and resize handles."""
    color = Palette.accent()
    color.setHsl(
        color.hslHue(),
        min(255, round(color.hslSaturation() * 1.25)),
        min(color.lightness() + 80, 255),
        color.alpha(),
    )
    return color


def banner_progress_chunk_color() -> QColor:
    """Fill color for the banner's custom-painted progress bar chunk."""
    chunk = Palette.accent_alt()
    return chunk


def window_style() -> str:
    if platform.system() == "Darwin":
        background = MACOS_WINDOW_BG_DARK if is_dark_theme() else MACOS_WINDOW_BG_LIGHT
        return f"""
        QMainWindow {{ background: {background}; }}
        QWidget#modal {{ background: {background}; }}
        """.strip()
    else:
        return ""


def header(string: str, level: int, color: str | None = None) -> str:
    """Wrap a string in HTML header tags.

    Args:
        string (str): The string to format.
        level (int): A value between 1 and 6 denoting the header level.
            For example, "1" will create <h1> tags, "6" will create <h6> tags, etc.
        color: Optional color string to pass as an inline HTML style.
    """
    if level < 1:
        level = 1
    elif level > 6:
        level = 6

    style_tag: str = ""
    if color is not None:
        style_tag = f" style='color: {color}'"

    return f"<h{level}{style_tag}>{string}</h{level}>"


def set_tabular_numbers(target: QWidget | QFont) -> None:
    """Set numbers to use equal widths for a font or a widget's fonts."""
    font = target.font() if isinstance(target, QWidget) else target
    font.setFeature(QFont.Tag("tnum"), 1)
    if isinstance(target, QWidget):
        target.setFont(font)


def tag_colors(
    color_group: TagColorGroup | TagColor | None,
) -> tuple[QColor, QColor, QColor, QColor]:
    """Return the primary, border, highlight, and text colors for a tag color group."""
    primary = QColor(
        color_group.primary
        if color_group
        else get_tag_color(ColorType.PRIMARY, TagColorEnum.DEFAULT)
    )
    border = get_tag_border_color(primary)
    highlight = get_tag_highlight_color(primary)
    text = get_tinted_tag_text_color(primary)

    if color_group and color_group.secondary:
        secondary = QColor(color_group.secondary)
        highlight, text = get_tag_highlight_color(secondary), secondary
        if color_group.color_border:
            border = secondary

    return primary, border, highlight, text


def capsule_colors(
    color_group: TagColorGroup | TagColor | None,
) -> tuple[QColor, QColor | None, QColor, QColor]:
    """Return a Capsule's fill, border (only if the tag has one), highlight, and text colors."""
    if color_group is None:
        # Translucent, so tags without a color blend with whatever they sit on
        return _colorless_capsule_colors(QColor(48, 48, 52, 128))

    primary, border, highlight, text = tag_colors(color_group)
    has_border = bool(color_group.secondary and color_group.color_border)
    return primary, border if has_border else None, highlight, text


def control_capsule_colors() -> tuple[QColor, QColor | None, QColor, QColor]:
    """Return the colors for controls drawn like tags/capsules, for example special checkboxes."""
    return _colorless_capsule_colors(QColor(0, 0, 0, 128))


def _colorless_capsule_colors(dark_primary: QColor) -> tuple[QColor, None, QColor, QColor]:
    """Capsule colors with a fill for the dark theme, or translucent white for the light theme."""
    is_dark = QGuiApplication.styleHints().colorScheme() is Qt.ColorScheme.Dark
    primary = dark_primary if is_dark else QColor(255, 255, 255, 128)
    highlight = get_tag_highlight_color(primary)
    return primary, None, highlight, get_tag_text_color(primary, highlight)


def get_tag_border_color(primary_color: QColor) -> QColor:
    border_color: QColor = QColor(primary_color)
    border_color.setRed(min(border_color.red() + 20, 255))
    border_color.setGreen(min(border_color.green() + 20, 255))
    border_color.setBlue(min(border_color.blue() + 20, 255))

    return border_color


def get_tag_highlight_color(primary_color: QColor) -> QColor:
    highlight_color: QColor = QColor(primary_color)
    highlight_color = highlight_color.toHsl()
    highlight_color.setHsl(highlight_color.hue(), min(highlight_color.saturation(), 200), 225, 255)
    highlight_color = highlight_color.toRgb()

    return highlight_color


def get_tinted_tag_text_color(primary_color: QColor) -> QColor:
    """A tag's color darkened or lightened for contrast, then tinted by burning or screening it."""
    tag_text_darkness = 0.65  # Black blended with tag text color, for light background colors
    tag_text_lightness = 0.75  # White blended with tag text color, for dark background colors
    tag_text_tint = 0.5  # How much burning or screening tints the tag text

    fill = QColor(primary_color.red(), primary_color.green(), primary_color.blue())
    if primary_color.lightness() > 120:
        base = blend(fill, QColor(Qt.GlobalColor.black), tag_text_darkness)
        mode = burn
    else:
        base = blend(fill, QColor(Qt.GlobalColor.white), tag_text_lightness)
        mode = screen
    tinted = QColor(
        mode(base.red(), fill.red()),
        mode(base.green(), fill.green()),
        mode(base.blue(), fill.blue()),
    )
    return blend(base, tinted, tag_text_tint)


def get_tag_text_color(primary_color: QColor, highlight_color: QColor) -> QColor:
    if primary_color.lightness() > 120:
        text_color = QColor(primary_color)
        text_color = text_color.toHsl()
        text_color.setHsl(text_color.hue(), text_color.saturation(), 50, 255)
        return text_color.toRgb()
    else:
        return highlight_color
