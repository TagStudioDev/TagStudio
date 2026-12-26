# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only

# pyright: reportPrivateUsage=false
# pyright: reportUnusedFunction=false


import shutil
import sys
from collections.abc import Callable, Generator
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import pytest
from pytestqt.qtbot import QtBot

from tagstudio.core.library.alchemy.fields import DatetimeField, TextField
from tagstudio.core.media_types import MediaTypes

CWD = Path(__file__).parent
# this needs to be above `src` imports
sys.path.insert(0, str(CWD.parent))

from tagstudio.core.constants import BACKUP_FOLDER_NAME, THUMB_CACHE_NAME, TS_FOLDER_NAME
from tagstudio.core.library.alchemy.enums import SortingModeEnum
from tagstudio.core.library.alchemy.library import Library
from tagstudio.core.library.alchemy.models import Entry, Tag
from tagstudio.core.library.ignore import GLOBAL_IGNORE, Ignore, IgnoreMatcher
from tagstudio.core.library.tag_cache import CachedTag, TagCache, TagCacheData
from tagstudio.qt.app_settings import AppSettings
from tagstudio.qt.controllers.pagination import Pagination
from tagstudio.qt.controllers.thumb_grid import ThumbGrid
from tagstudio.qt.entry_state import EntryState
from tagstudio.qt.navigator import Navigator
from tagstudio.qt.qt_driver import QtDriver
from tagstudio.qt.tag_lists_state import TagListsState


@pytest.fixture
def cwd():
    return CWD


@pytest.fixture
def file_mediatypes_library():
    lib = Library()

    status = lib.open_library(Path(""), in_memory=True)
    assert status.success

    entry1 = Entry(
        path=Path("foo.png"),
        fields=[TextField(name="Title", value="I'm a Test Title")],
    )

    entry2 = Entry(
        path=Path("bar.png"),
        fields=[TextField(name="Title", value="I'm a Test Title")],
    )

    entry3 = Entry(
        path=Path("baz.apng"),
        fields=[TextField(name="Title", value="I'm a Test Title")],
    )

    assert lib.add_entries([entry1, entry2, entry3])
    assert len(lib.tags) == 3

    return lib


@pytest.fixture(scope="session")
def library_dir():
    """Creates a shared library path for tests, that cleans up after the session."""
    with TemporaryDirectory() as tmp_dir_name:
        library_path = Path(tmp_dir_name)

        thumbs_path = library_path / TS_FOLDER_NAME / THUMB_CACHE_NAME
        thumbs_path.mkdir(parents=True, exist_ok=True)

        yield library_path


@pytest.fixture
def library(request, library_dir: Path):  # pyright: ignore
    # when no param is passed, use the default
    library_path = library_dir
    if hasattr(request, "param"):
        if isinstance(request.param, TemporaryDirectory):
            library_path = Path(request.param.name)  # pyright: ignore[reportArgumentType]
        else:
            library_path = Path(request.param)

    lib = Library()
    status = lib.open_library(library_path, in_memory=True)
    assert status.success

    tag = Tag(
        name="foo",
        color_namespace="tagstudio-standard",
        color_slug="red",
    )
    assert lib.add_tag(tag)

    parent_tag = Tag(
        id=1500,
        name="subbar",
        color_namespace="tagstudio-standard",
        color_slug="yellow",
    )
    assert lib.add_tag(parent_tag)

    tag2 = Tag(
        id=2000,
        name="bar",
        color_namespace="tagstudio-standard",
        color_slug="blue",
        parent_tags={parent_tag},
    )
    assert lib.add_tag(tag2)

    # default item with deterministic name
    entry = Entry(
        id=1,
        path=Path("foo.txt"),
        fields=[TextField(name="Title", value="I'm a Test Title")],
    )

    entry2 = Entry(
        id=2,
        path=Path("one/two/bar.md"),
        fields=[TextField(name="Title", value="I'm a Test Title")],
    )

    assert lib.add_entries([entry, entry2])
    assert lib.add_tags_to_entries(entry.id, tag.id)
    assert lib.add_tags_to_entries(entry2.id, tag2.id)
    assert len(lib.tags) == 6

    yield lib

    # NOTE: Catches tag writes that don't update the tag cache
    _assert_tag_cache_matches_database(lib)


def _assert_tag_cache_matches_database(library: Library) -> None:
    """Fail if an open library's tag cache differs from a new read of the database."""
    if library.library_dir is not None:
        new_data = TagCache(library.engine).load()
        assert _tag_cache_contents(library._tag_cache.load()) == _tag_cache_contents(new_data)


def _tag_cache_contents(data: TagCacheData) -> tuple[object, ...]:
    return (
        {
            tag_id: CachedTag(
                tag.id,
                tag.name,
                tag.shorthand,
                tag.aliases,
                tag.color,
                tag.disambiguation_id,
                tag.is_category,
                tag.parent_ids,
                tuple(sorted(tag.exclusion_ids)),
            )
            for tag_id, tag in data.tags.items()
        },
        data.names,
        data.joined_aliases,
        {tag_id: sorted(child_ids) for tag_id, child_ids in data.children.items()},
    )


@pytest.fixture
def search_library(tmp_path: Path) -> Generator[Library]:
    shutil.copytree(
        CWD / "fixtures" / "search_library" / TS_FOLDER_NAME,
        tmp_path / TS_FOLDER_NAME,
        ignore=shutil.ignore_patterns(BACKUP_FOLDER_NAME),
    )
    lib = Library()
    status = lib.open_library(tmp_path)
    assert status.success
    yield lib
    _assert_tag_cache_matches_database(lib)
    lib.close()


@pytest.fixture
def field_library(library: Library) -> Library:
    assert library.add_entries(
        [
            Entry(
                path=Path("adventures.txt"),
                fields=[
                    TextField(name="Title", value="The Adventures of Sherlock Holmes"),
                    DatetimeField(name="Date Taken", value="2024-05-01 12:34:56"),
                ],
            ),
            Entry(
                path=Path("memoirs.txt"),
                fields=[
                    TextField(name="Series Title", value="The Memoirs of Sherlock Holmes"),
                    TextField(name="Notes", value="Chapter 1-2"),
                ],
            ),
        ]
    )
    return library


@pytest.fixture
def entry_min(library: Library):
    yield next(library.all_entries())


@pytest.fixture
def entry_full(library: Library):
    yield next(library.all_entries(with_joins=True))


@pytest.fixture(autouse=True)
def _init_qtbot(qtbot: QtBot):
    """Ensures that a QtBot is initialized for all subsequent tests, regardless of order."""
    return qtbot


@pytest.fixture(autouse=True)
def _reset_media_types():
    """Snapshot the MediaTypes state before each test, then restore it after."""
    pre_snapshop = MediaTypes._snapshot()

    yield

    post_snapshop = MediaTypes._snapshot()

    if pre_snapshop != post_snapshop:
        MediaTypes._restore(pre_snapshop)
        assert pre_snapshop == MediaTypes._snapshot(), "The MediaTypes state was not restored!"


@pytest.fixture(autouse=True)
def _reset_ignore():
    """Reset the Ignore state after each test."""
    yield
    Ignore._last_loaded = None
    Ignore._patterns = [*GLOBAL_IGNORE, TS_FOLDER_NAME]
    Ignore.matcher = IgnoreMatcher(Ignore._patterns)


@pytest.fixture
def mock_thread_pool() -> Mock:
    # NOTE: Each thread opens its own blank in-memory DB, so run pool tasks on the test thread.
    # See: https://www.sqlite.org/inmemorydb.html
    mock_thread_pool = Mock()
    mock_thread_pool.start.side_effect = lambda task: task()
    return mock_thread_pool


@pytest.fixture(autouse=True)
def _search_pools_on_test_thread(mock_thread_pool: Mock):
    """Mock threads for threaded search boxes."""
    with (
        patch("tagstudio.qt.controllers.search_panel.QThreadPool", return_value=mock_thread_pool),
        patch("tagstudio.qt.controllers.suggest_box.QThreadPool", return_value=mock_thread_pool),
    ):
        yield


@pytest.fixture
def entry_state(library: Library, mock_thread_pool: Mock) -> EntryState:
    return EntryState(library, mock_thread_pool)


@pytest.fixture
def tag_lists_state(library: Library) -> TagListsState:
    state = TagListsState(library, AppSettings())
    state.load()
    return state


@pytest.fixture
def qt_driver(library: Library, library_dir: Path, mock_thread_pool: Mock):
    class Args:
        settings_file = library_dir / "settings.toml"
        state_file = library_dir / "app_state.json"
        open = library_dir
        ci = True

    with (
        patch("tagstudio.qt.qt_driver.Consumer"),
        patch("tagstudio.qt.qt_driver.CustomRunnable"),
        # NOTE: Patching the QThreadPool stops Python's garbage collector from causing segfaults
        patch("tagstudio.qt.qt_driver.QThreadPool"),
        patch("tagstudio.qt.controllers.thumb_grid.QThreadPool", return_value=mock_thread_pool),
        patch(
            "tagstudio.qt.controllers.preview_cluster.QThreadPool", return_value=mock_thread_pool
        ),
        patch(
            "tagstudio.qt.controllers.tiles.entry_tile_list.QThreadPool",
            return_value=mock_thread_pool,
        ),
    ):
        driver = QtDriver(Args())  # pyright: ignore[reportArgumentType]
        driver.lib = library
        driver.library_pool = mock_thread_pool
        driver.entry_state = EntryState(library, driver.library_pool)
        driver.navigator = Navigator(library, driver.library_pool, driver.selection)
        driver.tag_lists_state = TagListsState(library, driver.app_settings)

        driver.app = Mock()
        driver.main_window = Mock()
        driver.main_window.thumb_size = 128
        driver.main_window.sorting_mode = SortingModeEnum.DATE_ADDED
        driver.main_window.sorting_direction = False
        driver.main_window.show_hidden_entries = False
        driver.main_window.thumb_grid = ThumbGrid(driver, Pagination())
        driver.main_window.menu_bar.autofill_action = Mock()

        # TODO - downsize this method and use it
        # driver.start()
        driver.navigator.frame_content = [e.id for e in library.all_entries()]
        yield driver


@pytest.fixture
def generate_tag() -> Generator[Callable[..., Tag]]:
    def inner(name: str, **kwargs) -> Tag:  # pyright: ignore
        params = dict(name=name, color_namespace="tagstudio-standard", color_slug="red") | kwargs
        return Tag(**params)  # pyright: ignore[reportArgumentType]

    yield inner
