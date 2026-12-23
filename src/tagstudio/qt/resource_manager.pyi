# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only

from collections.abc import Callable
from pathlib import Path

from PIL import Image
from PySide6.QtGui import QPixmap

class ResourceManager:
    # Methods
    get: Callable[..., Image.Image | bytes | None]
    get_path: Callable[..., Path | None]

    # Attributes
    _map: dict[str, dict[str, str]]
    _cache: dict[str, bytes | str | Image.Image | QPixmap]
    _instance: ResourceManager | None

    # Resources IDs from "resources.json"
    aurora_bg: QPixmap
    add_icon: bytes
    adobe_illustrator: Image.Image
    adobe_photoshop: Image.Image
    affinity_photo: Image.Image
    alert: QPixmap
    archived_icon: bytes
    archive: Image.Image
    arrow_right: bytes
    arrow_right_bottom: bytes
    audio: Image.Image
    broken_link_icon: Image.Image
    disambiguation_on: bytes
    disambiguation_off: bytes
    chevron_down: bytes
    colors_icon: bytes
    colors_icon_solid: bytes
    copy_icon_solid: bytes
    database: Image.Image
    document: Image.Image
    dupe_file_stat: Image.Image
    ebook: Image.Image
    edit_icon_solid: bytes
    entries_icon: bytes
    entries_icon_solid: bytes
    eye: bytes
    eye_closed: bytes
    favorite_icon: bytes
    file_generic: Image.Image
    file_info_icon: bytes
    file_info_icon_solid: bytes
    file_system_icons_view_icon: bytes
    file_system_list_view_icon: bytes
    font: Image.Image
    gallery_view_icon: bytes
    grid_view_icon: bytes
    hint_field_add: bytes
    hint_field_create: bytes
    hint_field_issue: bytes
    hint_tag_add: bytes
    hint_tag_added: bytes
    hint_tag_create: bytes
    hint_tag_issue: bytes
    icon: Image.Image
    ignored_stat: Image.Image
    ignored: Image.Image
    image_vector: Image.Image
    image: Image.Image
    info_outline: bytes
    info_solid: bytes
    left_arrow: bytes
    library_stats_icon: bytes
    library_stats_icon_solid: bytes
    list_view_icon: bytes
    masonry_view_icon: bytes
    material: Image.Image
    model: Image.Image
    mute_icon: bytes
    pause_icon: bytes
    pin_icon: bytes
    pin_off_icon: bytes
    pin_off_icon_solid: bytes
    pinned_tags_icon_solid: bytes
    plaintext: Image.Image
    plus_box_multiple_icon_solid: bytes
    presentation: Image.Image
    preview_icon: bytes
    preview_icon_solid: bytes
    program: Image.Image
    recent_tags_icon_solid: bytes
    remove_icon: bytes
    right_arrow: bytes
    right_side_panel_collapse_icon: bytes
    right_side_panel_show_icon: bytes
    search_settings_icon: bytes
    search_settings_icon_solid: bytes
    settings_icon: bytes
    settings_icon_solid: bytes
    shader: Image.Image
    shortcut: Image.Image
    sort_alphabetical_ascending_icon: bytes
    sort_alphabetical_descending_icon: bytes
    sort_calendar_ascending_icon: bytes
    sort_calendar_descending_icon: bytes
    sort_numeric_ascending_icon: bytes
    sort_numeric_descending_icon: bytes
    sort_random_icon: bytes
    spreadsheet: Image.Image
    sync_icon: bytes
    tag_search_icon_solid: bytes
    tagging_panel_icon: bytes
    tagging_panel_icon_solid: bytes
    tags_fields_icon: bytes
    tags_fields_icon_solid: bytes
    tags_icon: bytes
    tags_icon_solid: bytes
    thumb_loading: Image.Image
    trash_icon_solid: bytes
    ts_logo_text_color: Image.Image
    ts_logo_text_mono: Image.Image
    unlinked_stat: Image.Image
    video: Image.Image
    volume_icon: bytes
