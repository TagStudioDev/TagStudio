# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
import structlog
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from tagstudio.core.library.alchemy.enums import BrowsingState, SortingModeEnum
from tagstudio.core.library.alchemy.fields import (
    DatetimeField,
    TextField,
)
from tagstudio.core.library.alchemy.joins import CategoryExclusion
from tagstudio.core.library.alchemy.library import Library
from tagstudio.core.library.alchemy.models import Entry, Namespace, Tag, TagAlias, TagColorGroup
from tagstudio.core.utils.types import unwrap

logger = structlog.get_logger()


def test_library_add_alias(library: Library, generate_tag: Callable[..., Tag]):
    tag = unwrap(library.add_tag(generate_tag("xxx", id=123)))

    parent_ids: set[int] = set()
    aliases: set[TagAlias] = set()
    aliases.add(TagAlias("test_alias", tag.id))
    library.update_tag(tag, parent_ids, aliases)
    tag = unwrap(library.get_tag(tag.id))
    alias_ids = set(tag.alias_ids)

    assert len(alias_ids) == 1


def test_library_get_alias(library: Library, generate_tag: Callable[..., Tag]):
    tag = unwrap(library.add_tag(generate_tag("xxx", id=123)))

    parent_ids: set[int] = set()
    aliases: set[TagAlias] = set()
    aliases.add(TagAlias("test_alias", tag.id))
    library.update_tag(tag, parent_ids, aliases)
    tag = unwrap(library.get_tag(tag.id))
    alias_ids = tag.alias_ids

    alias = unwrap(library.get_alias(tag.id, alias_ids[0]))
    assert alias.name == "test_alias"


def test_library_update_alias(library: Library, generate_tag: Callable[..., Tag]):
    tag: Tag = unwrap(library.add_tag(generate_tag("xxx", id=123)))

    parent_ids: set[int] = set()
    aliases: set[TagAlias] = set()
    test_alias = TagAlias("test_alias", tag.id)
    aliases.add(test_alias)
    library.update_tag(tag, parent_ids, aliases)
    tag = unwrap(library.get_tag(tag.id))
    alias_ids = tag.alias_ids

    alias = unwrap(library.get_alias(tag.id, alias_ids[0]))
    assert alias.name == "test_alias"

    aliases.remove(test_alias)
    aliases.add(TagAlias("alias_update", tag.id))
    library.update_tag(tag, parent_ids, aliases)

    tag = unwrap(library.get_tag(tag.id))
    assert len(tag.alias_ids) == 1
    alias = unwrap(library.get_alias(tag.id, tag.alias_ids[0]))
    assert alias.name == "alias_update"


@pytest.mark.parametrize("library", [TemporaryDirectory()], indirect=True)
def test_library_add_file(library: Library):
    """Check Entry.path handling for insert vs lookup"""
    entry = Entry(
        path=Path("bar.txt"),
        fields=[TextField(name="Title", value="I'm a Test Title")],
    )

    assert library.get_entry_id_from_path(entry.path) == -1
    assert library.add_entries([entry])
    assert library.get_entry_id_from_path(entry.path)


def test_path_cache_untouched_when_not_yet_built(library: Library):
    """Only `get_or_build_path_cache()` may build the path cache."""
    assert library.path_cache is None
    entry = Entry(path=Path("before_any_cache.txt"), fields=[])
    library.add_entries([entry])
    assert library.path_cache is None


def test_path_cache_self_maintained_by_add_entries(library: Library):
    """`add_entries()` must keep an already-built path cache up to date on its own."""
    library.is_fs_case_sensitive = True
    cache = library.get_or_build_path_cache()
    assert "added_directly.txt" not in cache

    entry = Entry(path=Path("added_directly.txt"), fields=[])
    new_ids = library.add_entries([entry])
    assert cache.get("added_directly.txt") == new_ids[0]


def test_path_cache_self_maintained_by_remove_entries(library: Library):
    library.is_fs_case_sensitive = True
    cache = library.get_or_build_path_cache()
    entry = Entry(path=Path("to_remove.txt"), fields=[])
    entry_id = library.add_entries([entry])[0]
    assert cache.get("to_remove.txt") == entry_id

    library.remove_entries([entry_id])
    assert "to_remove.txt" not in cache


def test_path_cache_self_maintained_by_update_entry_path(library: Library):
    library.is_fs_case_sensitive = True
    cache = library.get_or_build_path_cache()
    entry = Entry(path=Path("old_location.txt"), fields=[])
    entry_id = library.add_entries([entry])[0]

    assert library.update_entry_path(entry_id, Path("new_location.txt"))
    assert "old_location.txt" not in cache
    assert cache.get("new_location.txt") == entry_id


def test_path_cache_sharp_s_and_ss_not_duplicates(library: Library):
    """Paths differing by "ß" vs. "ss" must not be treated as duplicates when case-insensitive."""
    library.is_fs_case_sensitive = False
    library.add_entries(
        [
            Entry(path=Path("Straße.jpg"), fields=[]),
            Entry(path=Path("Strasse.jpg"), fields=[]),
        ]
    )
    library.get_or_build_path_cache()
    assert library.duplicate_path_entry_ids == []


def test_cancelled_path_cache_build_not_kept(library: Library):
    """A cancelled `get_or_build_path_cache()` must leave the path cache unbuilt."""
    checks: list[None] = []

    def cancel_after_first_chunk() -> bool:
        checks.append(None)
        return len(checks) > 1

    library.get_or_build_path_cache(is_cancelled=cancel_after_first_chunk)
    assert library.path_cache is None
    assert library.duplicate_path_entry_ids is None
    assert len(library.get_or_build_path_cache()) == 2


def test_get_entries_across_chunks(library: Library, monkeypatch: pytest.MonkeyPatch):
    """`get_entries()` must return every requested entry (in order) across chunks."""
    monkeypatch.setattr("tagstudio.core.library.alchemy.library.MAX_SQL_VARIABLES", 2)
    entry_ids = library.add_entries([Entry(path=Path(f"{i}.txt"), fields=[]) for i in range(5)])

    requested = [*reversed(entry_ids), -1]
    assert [entry.id for entry in library.get_entries(requested)] == requested[:-1]


def test_get_file_entry_tuples_across_chunks(library: Library, monkeypatch: pytest.MonkeyPatch):
    """`get_file_entry_tuples()` must yield every requested entry's stored path across chunks."""
    monkeypatch.setattr("tagstudio.core.library.alchemy.library.MAX_SQL_VARIABLES", 2)
    entry_ids = library.add_entries([Entry(path=Path(f"{i}.txt"), fields=[]) for i in range(5)])

    expected = {entry_id: f"{i}.txt" for i, entry_id in enumerate(entry_ids)}
    file_entries = library.get_file_entry_tuples([*entry_ids, -1])
    assert {entry.id: entry.path for entry in file_entries} == expected


def test_create_tag(library: Library, generate_tag: Callable[..., Tag]):
    # tag already exists
    assert library.add_tag(generate_tag("foo", id=1000)) is None

    # new tag name
    tag = unwrap(library.add_tag(generate_tag("xxx", id=123)))
    assert tag.id == 123

    tag_inc = unwrap(library.add_tag(generate_tag("yyy")))
    assert tag_inc.id > 1000


def test_add_tag_adds_nothing_on_failure(library: Library):
    cat_tag = Tag(name="Cat")
    assert library.add_tag(cat_tag, aliases={TagAlias(name="Kitty")}, exclusion_ids={-1}) is None

    assert "Cat" not in {tag.name for tag in library.tags}


def test_add_tag_trims_name_shorthand_and_aliases(library: Library):
    tag = unwrap(
        library.add_tag(Tag(name=" Anatomy ", shorthand=" Ana "), aliases={TagAlias(name=" Body ")})
    )

    saved = unwrap(library.get_tag(tag.id))
    assert saved.name == "Anatomy"
    assert saved.shorthand == "Ana"
    assert saved.alias_strings == ["Body"]


def test_tag_self_parent(library: Library, generate_tag: Callable[..., Tag]):
    # tag already exists
    assert library.add_tag(generate_tag("foo", id=1000)) is None

    # new tag name
    tag = unwrap(library.add_tag(generate_tag("xxx", id=123)))
    assert tag.id == 123

    library.update_tag(tag, {tag.id}, [])
    tag = unwrap(library.get_tag(tag.id))
    assert len(tag.parent_ids) == 0


def test_library_search(library: Library, entry_full: Entry):
    assert library.entries_count == 2
    tag = list(entry_full.tags)[0]

    results = library.search_library(
        BrowsingState.from_tag_name(tag.name),
        page_size=500,
    )

    assert results.total_count == 1
    assert len(results) == 1


def test_tag_search(library: Library):
    tag = library.tags[0]

    assert library.search_tags(tag.name.lower())
    assert library.search_tags(tag.name.upper())
    assert library.search_tags(tag.name[2:-2])
    assert library.search_tags(tag.name * 2) == []


def test_tag_search_without_query_includes_all_tags(library: Library):
    assert set(library.search_tags("")) == {tag.id for tag in library.tags}


def test_get_entry(library: Library, entry_min: Entry):
    result = unwrap(library.get_entry_full(unwrap(entry_min.id)))
    assert len(result.tags) == 1


def test_entries_count(library: Library):
    entries = [Entry(path=Path(f"{x}.txt"), fields=[]) for x in range(10)]
    new_ids = library.add_entries(entries)
    assert len(new_ids) == 10

    results = library.search_library(BrowsingState.show_all(), page_size=5)

    assert results.total_count == 12
    assert len(results) == 5


@pytest.mark.parametrize(
    "sorting_mode",
    [SortingModeEnum.DATE_CREATED, SortingModeEnum.DATE_MODIFIED, SortingModeEnum.FILE_SIZE],
)
def test_search_library_sorting(library: Library, sorting_mode: SortingModeEnum):
    entries = [
        Entry(
            path=Path(f"sort_{i}.txt"),
            fields=[],
            date_created=float(i),
            date_modified=float(i),
            file_size=i,
        )
        for i in range(3)
    ]
    new_ids = library.add_entries(entries)
    assert len(new_ids) == 3

    results = library.search_library(
        BrowsingState.show_all()
        .with_sorting_mode(sorting_mode)
        .with_sorting_direction(ascending=True),
        page_size=None,
    )

    sorted_new_ids = [entry_id for entry_id in results if entry_id in new_ids]
    assert sorted_new_ids == new_ids


def test_parents_add(library: Library, generate_tag: Callable[..., Tag]):
    # Given
    tag: Tag = library.tags[0]

    parent_tag: Tag = generate_tag("parent_tag_01")
    parent_tag = unwrap(library.add_tag(parent_tag))

    # When
    assert library.add_parent_tag(tag.id, unwrap(parent_tag.id))

    # Then
    tag = unwrap(library.get_tag(unwrap(tag.id)))
    assert tag.parent_ids


def test_add_category_exclusion(library: Library, generate_tag: Callable[..., Tag]):
    unwrap(library.add_tag(generate_tag("category", id=123, is_category=True)))
    unwrap(library.add_tag(generate_tag("excluder", id=124), parent_ids={123}))

    assert library.add_category_exclusion(124, 123)

    assert unwrap(library.get_cached_tag(124)).exclusion_ids == (123,)


def test_remove_tag(library: Library, generate_tag: Callable[..., Tag]):
    tag = unwrap(library.add_tag(generate_tag("food", id=123)))

    tag_count = len(library.tags)

    library.remove_tag(tag.id)
    assert len(library.tags) == tag_count - 1


@pytest.mark.parametrize("removed_tag_id", [123, 124])
def test_remove_tag_removes_its_category_exclusions(
    library: Library, generate_tag: Callable[..., Tag], removed_tag_id: int
):
    unwrap(library.add_tag(generate_tag("category", id=123, is_category=True)))
    unwrap(library.add_tag(generate_tag("excluder", id=124), exclusion_ids={123}))

    library.remove_tag(removed_tag_id)

    with Session(library.engine) as session:
        assert not session.scalars(
            select(CategoryExclusion).where(
                CategoryExclusion.tag_id == 124, CategoryExclusion.category_id == 123
            )
        ).all()


def test_search_library_case_insensitive(library: Library):
    # Given
    entries = list(library.all_entries(with_joins=True))
    assert len(entries) == 2, entries

    entry = entries[0]
    tag = list(entry.tags)[0]

    # When
    results = library.search_library(
        BrowsingState.from_tag_name(tag.name.upper()),
        page_size=500,
    )

    # Then
    assert results.total_count == 1
    assert len(results) == 1

    assert results[0] == entry.id


def test_remove_entry_field(library: Library, entry_full: Entry):
    title_field = entry_full.text_fields[0]

    library.remove_entry_field(title_field, [entry_full.id])

    entry = next(library.all_entries(with_joins=True))
    assert not entry.text_fields


def test_remove_text_field_entry_with_multiple_fields(library: Library, entry_full: Entry):
    # Given
    title_field = entry_full.text_fields[0]

    # When
    # add identical field
    assert library.add_field_to_entries(entry_full.id, field=title_field)

    # remove entry field
    library.remove_entry_field(title_field, [entry_full.id])

    # Then one field should remain
    entry = next(library.all_entries(with_joins=True))
    assert len(entry.text_fields) == 1


def test_update_entry_field(library: Library, entry_full: Entry):
    title_field = entry_full.text_fields[0]

    library.update_text_field(
        entry_full.id, title_field, title_field.name, "new value", title_field.is_multiline
    )

    entry = next(library.all_entries(with_joins=True))
    assert entry.text_fields[0].value == "new value"


def test_update_entry_with_multiple_identical_text_fields(library: Library, entry_full: Entry):
    # Given
    title_field = entry_full.text_fields[0]

    # When
    # add identical field
    empty_title = TextField(name="Title", value="")
    library.add_field_to_entries(entry_full.id, field=empty_title)

    # update one of the fields
    library.update_text_field(
        entry_full.id, title_field, title_field.name, "new value", title_field.is_multiline
    )

    # Then only one should be updated
    entry = next(library.all_entries(with_joins=True))
    values = {field.id: field.value for field in entry.text_fields}
    assert values.pop(title_field.id) == "new value"
    assert list(values.values()) == [""]


def test_add_field_to_entries_returns_created_rows(library: Library, entry_full: Entry):
    created = library.add_field_to_entries(
        [entry_full.id, 2], field=TextField(name="Notes", value="n")
    )

    assert {row.entry_id for row in created} == {entry_full.id, 2}
    assert all(row.id is not None for row in created)
    reloaded = {
        entry.id: {field.name: field.value for field in entry.fields}
        for entry in library.get_entries_full([entry_full.id, 2])
    }
    assert reloaded[entry_full.id]["Notes"] == "n"
    assert reloaded[2]["Notes"] == "n"


def test_chunked_multi_entry_fields(library: Library, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("tagstudio.core.library.alchemy.library.MAX_SQL_VARIABLES", 2)
    entry_ids = library.add_entries(
        [
            Entry(
                path=Path(f"chunk-{index}.txt"),
                fields=[
                    TextField(name="Title", value="same"),
                    DatetimeField(name="Date", value="2024-01-01 00:00:00"),
                ],
            )
            for index in range(5)
        ]
    )
    library.add_tags_to_entries(entry_ids, 1000)

    loaded = library.get_entries_fields_and_tag_ids(entry_ids)
    assert [entry.id for entry, _, _ in loaded] == list(entry_ids)
    assert all(1000 in tag_ids for _, tag_ids, _ in loaded)
    assert all(
        [field.class_name for field in fields] == ["TextField", "DatetimeField"]
        for _, _, fields in loaded
    )

    text_rows = [
        next(field for field in fields if isinstance(field, TextField)) for _, _, fields in loaded
    ]
    datetime_rows = [
        next(field for field in fields if isinstance(field, DatetimeField))
        for _, _, fields in loaded
    ]
    library.update_text_field(entry_ids, text_rows, "Title", "updated", is_multiline=False)
    library.update_datetime_field(
        entry_ids,
        datetime_rows,
        "Date",
        datetime.fromisoformat("2024-05-01 00:00:00"),
    )

    reloaded = library.get_entries_fields_and_tag_ids(entry_ids)
    for _, _, fields in reloaded:
        assert fields[0].value == "updated"
        assert fields[1].value == "2024-05-01 00:00:00"

    library.remove_entry_field(text_rows, list(entry_ids))
    after_remove = library.get_entries_fields_and_tag_ids(entry_ids)
    for _, _, fields in after_remove:
        assert [field.class_name for field in fields] == ["DatetimeField"]

    untouched = unwrap(library.get_entry_full(1))
    assert untouched.text_fields[0].value == "I'm a Test Title"


def test_mirror_entry_fields(library: Library):
    # Create and add entries with fields
    entry_a = Entry(
        path=Path("title_and_date.txt"),
        fields=[
            TextField(name="Title", value="I'm a Test Title"),
            DatetimeField(name="Date", value="2026-05-07 12:59:24"),
        ],
    )
    entry_b = Entry(
        path=Path("notes.txt"),
        fields=[
            TextField(name="Notes", value="These are my notes.\nNo peeking!", is_multiline=True),
            TextField(name="Title", value="I'm a Test Title"),
        ],
    )
    entry_c = Entry(
        path=Path("date_published.txt"),
        fields=[
            DatetimeField(name="Date Published", value="2000-01-01 12:00:00"),
        ],
    )
    entry_a_id, entry_b_id, entry_c_id = library.add_entries([entry_a, entry_b, entry_c])

    # Retrieve from library
    entry_a_ = unwrap(library.get_entry_full(entry_a_id))
    entry_b_ = unwrap(library.get_entry_full(entry_b_id))
    entry_c_ = unwrap(library.get_entry_full(entry_c_id))

    # Sanity check for initial fields
    assert entry_a_.fields[0].name == "Title"
    assert entry_a_.fields[1].name == "Date"
    assert entry_b_.fields[0].name == "Notes"
    assert entry_c_.fields[0].name == "Date Published"
    assert len(entry_a_.fields) == 2
    assert len(entry_b_.fields) == 2
    assert len(entry_c_.fields) == 1

    # Mirror fields between entries
    library.mirror_entry_fields([entry_b_, entry_a_, entry_c_])

    # Retrieve from library, again
    entry_a_mirrored = unwrap(library.get_entry_full(entry_a_id))
    entry_b_mirrored = unwrap(library.get_entry_full(entry_b_id))
    entry_c_mirrored = unwrap(library.get_entry_full(entry_c_id))

    for entry in [entry_a_mirrored, entry_b_mirrored, entry_c_mirrored]:
        logger.info(
            "[Library][mirror_fields]", entry_id=entry.id, field_count_after=len(entry.fields)
        )

    # Assert presence of all fields on all entries
    assert len(entry_a_mirrored.fields) == 4
    assert len(entry_b_mirrored.fields) == 4
    assert len(entry_c_mirrored.fields) == 4

    assert {(type(x), x.name) for x in entry_a_mirrored.fields} == {
        (TextField, "Title"),
        (TextField, "Notes"),
        (DatetimeField, "Date"),
        (DatetimeField, "Date Published"),
    }


def test_merge_entries(library: Library):
    tag_0: Tag = unwrap(library.add_tag(Tag(id=1010, name="tag_0")))
    tag_1: Tag = unwrap(library.add_tag(Tag(id=1011, name="tag_1")))
    tag_2: Tag = unwrap(library.add_tag(Tag(id=1012, name="tag_2")))

    entry_a = Entry(
        path=Path("a"),
        fields=[
            TextField(name="Author", value="Author McAuthorson"),
            TextField(name="Description", value="test description", is_multiline=True),
        ],
    )
    entry_b = Entry(
        path=Path("b"),
        fields=[TextField(name="Notes", value="test note", is_multiline=True)],
    )
    entry_a_id, entry_b_id = library.add_entries([entry_a, entry_b])

    library.add_tags_to_entries(entry_a_id, [tag_0.id, tag_2.id])
    library.add_tags_to_entries(entry_b_id, [tag_1.id])

    entry_a_: Entry = unwrap(library.get_entry_full(entry_a_id))
    entry_b_: Entry = unwrap(library.get_entry_full(entry_b_id))

    assert library.merge_entries(entry_a_, entry_b_)
    assert library.get_entry_id_from_path(Path("a")) == -1
    assert library.get_entry_id_from_path(Path("b"))

    entry_b_merged = unwrap(library.get_entry_full(entry_b_id))

    fields = [field.value for field in entry_b_merged.fields]
    assert "Author McAuthorson" in fields
    assert "test description" in fields
    assert "test note" in fields
    b_tags = [t.id for t in entry_b_merged.tags]
    assert tag_0.id in b_tags
    assert tag_1.id in b_tags
    assert tag_2.id in b_tags


def test_remove_tags_from_entries(library: Library, entry_full: Entry):
    removed_tag_id = -1
    for tag in entry_full.tags:
        removed_tag_id = tag.id
        library.remove_tags_from_entries(entry_full.id, tag.id)

    entry = next(library.all_entries(with_joins=True))
    assert removed_tag_id not in [t.id for t in entry.tags]


def test_remove_entries_removes_their_tags_and_fields(library: Library):
    assert library.add_field_to_entries(2, field=DatetimeField(name="Date", value=None))
    library.remove_entries([2])

    assert library.get_tag_entries([2000], [2]) == {2000: set()}
    with Session(library.engine) as session:
        assert not session.scalars(select(TextField).where(TextField.entry_id == 2)).all()
        assert not session.scalars(select(DatetimeField).where(DatetimeField.entry_id == 2)).all()


def test_library_enforces_foreign_keys(library: Library):
    with pytest.raises(IntegrityError):
        library.add_tags_to_entries(99999, 1000)


@pytest.mark.parametrize(
    ["query_name", "has_result"],
    [
        (1, 1),
        ("1", 1),
        ("xxx", 0),
        (222, 0),
    ],
)
def test_search_entry_id(library: Library, query_name: int, has_result: bool):
    result = library.get_entry(query_name)

    assert (result is not None) == has_result


def test_path_search_ilike(library: Library):
    results = library.search_library(BrowsingState.from_path("bar.md"), page_size=500)
    assert results.total_count == 1
    assert len(results.ids) == 1


def test_path_search_like(library: Library):
    results = library.search_library(BrowsingState.from_path("BAR.MD"), page_size=500)
    assert results.total_count == 0
    assert len(results.ids) == 0


def test_path_search_like_with_space_and_dot(library: Library):
    library.add_entries([Entry(path=Path("Well/Big Show.jpg"), fields=[])])
    results = library.search_library(BrowsingState.from_path("Big Show.jpg"), page_size=500)
    assert results.total_count == 1
    assert len(results.ids) == 1


def test_path_search_default_with_sep(library: Library):
    results = library.search_library(BrowsingState.from_path("one/two"), page_size=500)
    assert results.total_count == 1
    assert len(results.ids) == 1


def test_path_search_glob_after(library: Library):
    results = library.search_library(BrowsingState.from_path("foo*"), page_size=500)
    assert results.total_count == 1
    assert len(results.ids) == 1


def test_path_search_glob_in_front(library: Library):
    results = library.search_library(BrowsingState.from_path("*bar.md"), page_size=500)
    assert results.total_count == 1
    assert len(results.ids) == 1


def test_path_search_glob_both_sides(library: Library):
    results = library.search_library(BrowsingState.from_path("*one/two*"), page_size=500)
    assert results.total_count == 1
    assert len(results.ids) == 1


# TODO: deduplicate this code with pytest parametrisation or a for loop
def test_path_search_ilike_glob_equality(library: Library):
    results_ilike = library.search_library(BrowsingState.from_path("one/two"), page_size=500)
    results_glob = library.search_library(BrowsingState.from_path("*one/two*"), page_size=500)
    assert results_ilike.ids == results_glob.ids
    results_ilike, results_glob = None, None

    results_ilike = library.search_library(BrowsingState.from_path("bar.md"), page_size=500)
    results_glob = library.search_library(BrowsingState.from_path("*bar.md*"), page_size=500)
    assert results_ilike.ids == results_glob.ids
    results_ilike, results_glob = None, None

    results_ilike = library.search_library(BrowsingState.from_path("bar"), page_size=500)
    results_glob = library.search_library(BrowsingState.from_path("*bar*"), page_size=500)
    assert results_ilike.ids == results_glob.ids
    results_ilike, results_glob = None, None

    results_ilike = library.search_library(BrowsingState.from_path("bar.md"), page_size=500)
    results_glob = library.search_library(BrowsingState.from_path("*bar.md*"), page_size=500)
    assert results_ilike.ids == results_glob.ids
    results_ilike, results_glob = None, None


# TODO: isn't this the exact same as the one before?
def test_path_search_like_glob_equality(library: Library):
    results_ilike = library.search_library(BrowsingState.from_path("ONE/two"), page_size=500)
    results_glob = library.search_library(BrowsingState.from_path("*ONE/two*"), page_size=500)
    assert results_ilike.ids == results_glob.ids
    results_ilike, results_glob = None, None

    results_ilike = library.search_library(BrowsingState.from_path("BAR.MD"), page_size=500)
    results_glob = library.search_library(BrowsingState.from_path("*BAR.MD*"), page_size=500)
    assert results_ilike.ids == results_glob.ids
    results_ilike, results_glob = None, None

    results_ilike = library.search_library(BrowsingState.from_path("BAR.MD"), page_size=500)
    results_glob = library.search_library(BrowsingState.from_path("*bar.md*"), page_size=500)
    assert results_ilike.ids != results_glob.ids
    results_ilike, results_glob = None, None

    results_ilike = library.search_library(BrowsingState.from_path("bar.md"), page_size=500)
    results_glob = library.search_library(BrowsingState.from_path("*BAR.MD*"), page_size=500)
    assert results_ilike.ids != results_glob.ids
    results_ilike, results_glob = None, None


@pytest.mark.parametrize(["filetype", "num_of_filetype"], [("md", 1), ("txt", 1), ("png", 0)])
def test_filetype_search(library: Library, filetype: str, num_of_filetype: int):
    results = library.search_library(BrowsingState.from_filetype(filetype), page_size=500)
    assert len(results.ids) == num_of_filetype


@pytest.mark.parametrize(["filetype", "num_of_filetype"], [("png", 2), ("apng", 1), ("ng", 0)])
def test_filetype_return_one_filetype(
    file_mediatypes_library: Library, filetype: str, num_of_filetype: int
):
    results = file_mediatypes_library.search_library(
        BrowsingState.from_filetype(filetype), page_size=500
    )
    assert len(results.ids) == num_of_filetype


@pytest.mark.parametrize(["mediatype", "num_of_mediatype"], [("plaintext", 2), ("image", 0)])
def test_mediatype_search(library: Library, mediatype: str, num_of_mediatype: int):
    results = library.search_library(BrowsingState.from_mediatype(mediatype), page_size=500)
    assert len(results.ids) == num_of_mediatype


@pytest.mark.parametrize(
    ["query", "paths"],
    [
        ("filetype:tar.gz", {"backup.tar.gz", "photos.tgz"}),
        ("filetype:TAR.GZ", {"backup.tar.gz", "photos.tgz"}),
        ("filetype:tgz", {"backup.tar.gz", "photos.tgz"}),
        ("filetype:tar.xz", {"my.cool.archive.tar.xz", "CAPITAL.TAR.XZ"}),
        (
            "filetype:tar",
            {
                "plain.tar",
                "backup.tar.gz",
                "photos.tgz",
                "my.cool.archive.tar.xz",
                "CAPITAL.TAR.XZ",
            },
        ),
        (
            "mediatype:archive",
            {
                "plain.tar",
                "backup.tar.gz",
                "photos.tgz",
                "my.cool.archive.tar.xz",
                "CAPITAL.TAR.XZ",
            },
        ),
        (
            "mediatype:compressed",
            {"backup.tar.gz", "my.cool.archive.tar.xz", "CAPITAL.TAR.XZ", "log.gz"},
        ),
    ],
)
def test_compound_ext_search(query: str, paths: set[str]):
    lib = Library()
    assert lib.open_library(Path(""), in_memory=True).success
    names = [
        "plain.tar",
        "backup.tar.gz",
        "photos.tgz",
        "my.cool.archive.tar.xz",
        "CAPITAL.TAR.XZ",
        "log.gz",
        "notes.txt",
    ]
    assert lib.add_entries([Entry(path=Path(name), fields=[]) for name in names])

    results = lib.search_library(BrowsingState.from_search_query(query), page_size=500)
    assert {str(unwrap(lib.get_entry(entry_id)).path) for entry_id in results.ids} == paths


def test_update_tag_reports_edited_tag(library: Library, generate_tag: Callable[..., Tag]):
    tag = unwrap(library.add_tag(generate_tag("xxx", id=123)))
    edited: list[set[int]] = []
    library.tag_edit_callbacks.append(edited.append)

    tag.name = "yyy"
    library.update_tag(tag)

    assert edited == [{123}]


def test_remove_tag_reports_edited_tag(library: Library, generate_tag: Callable[..., Tag]):
    tag = unwrap(library.add_tag(generate_tag("xxx", id=123)))
    edited: list[set[int]] = []
    library.tag_edit_callbacks.append(edited.append)

    library.remove_tag(tag.id)

    assert edited == [{123}]


def test_update_color_reports_tags_using_it(library: Library, generate_tag: Callable[..., Tag]):
    red = unwrap(library.get_tag_color("red", "tagstudio-standard"))
    library.add_tag(generate_tag("red tag", id=123, color_slug="red"))
    library.add_tag(generate_tag("blue tag", id=124, color_slug="blue"))
    edited: list[set[int]] = []
    library.tag_edit_callbacks.append(edited.append)

    new_red = TagColorGroup(
        slug=red.slug, namespace=red.namespace, name=red.name, primary="#ff0000"
    )
    library.update_color(red, new_red)

    assert 123 in edited[0]
    assert 124 not in edited[0]


def test_renamed_color_stays_on_its_tags(library: Library, generate_tag: Callable[..., Tag]):
    red = unwrap(library.get_tag_color("red", "tagstudio-standard"))
    library.add_tag(generate_tag("red tag", id=123, color_slug="red"))

    crimson = TagColorGroup(
        slug="crimson", namespace=red.namespace, name="Crimson", primary=red.primary
    )
    library.update_color(red, crimson)

    assert unwrap(library.get_tag(123)).color_slug == "crimson"


def test_tags_lose_deleted_color(library: Library, generate_tag: Callable[..., Tag]):
    library.add_namespace(Namespace("custom", "Custom"))
    color = unwrap(
        library.add_color(
            TagColorGroup(slug="teal", namespace="custom", name="Teal", primary="#008080")
        )
    )
    library.add_tag(generate_tag("teal tag", id=123, color_namespace="custom", color_slug="teal"))

    library.delete_color(color)
    library.add_color(
        TagColorGroup(slug="teal", namespace="custom", name="Teal", primary="#008080")
    )

    assert unwrap(library.get_tag(123)).color is None


def test_tags_lose_colors_of_deleted_namespace(library: Library, generate_tag: Callable[..., Tag]):
    library.add_namespace(Namespace("custom", "Custom"))
    library.add_color(
        TagColorGroup(slug="teal", namespace="custom", name="Teal", primary="#008080")
    )
    library.add_tag(generate_tag("teal tag", id=123, color_namespace="custom", color_slug="teal"))

    library.delete_namespace("custom")
    library.add_namespace(Namespace("custom", "Custom"))
    library.add_color(
        TagColorGroup(slug="teal", namespace="custom", name="Teal", primary="#008080")
    )

    assert unwrap(library.get_tag(123)).color is None
