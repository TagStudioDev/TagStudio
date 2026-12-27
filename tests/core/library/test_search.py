# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from unittest.mock import patch

import pytest
import structlog
from sqlalchemy.exc import OperationalError

from tagstudio.core.library.alchemy.enums import BrowsingState
from tagstudio.core.library.alchemy.library import Library
from tagstudio.core.query_lang.util import ParsingError

logger = structlog.get_logger()


def verify_count(lib: Library, query: str, count: int):
    results = lib.search_library(BrowsingState.from_search_query(query), page_size=500)
    logger.info("results", entry_ids=results.ids, count=results.total_count)
    assert results.total_count == count
    assert len(results.ids) == count


@pytest.mark.parametrize(
    ["query", "count"],
    [
        ("", 32),
        ("path:*", 32),
        ("path:*inherit*", 24),
        ("path:*comp*", 5),
        ("special:untagged", 3),
        ("filetype:png", 25),
        ("filetype:jpg", 6),
        ("filetype:'jpg'", 6),
        ("tag_id:1011", 5),
        ("tag_id:1038", 11),
        ("doesnt exist", 0),
        ("archived", 0),
        ("favorite", 0),
        ("tag:favorite", 0),
        ("circle", 11),
        ("tag:square", 11),
        ("green", 5),
        ("orange", 5),
        ("tag:orange", 5),
    ],
)
def test_single_constraint(search_library: Library, query: str, count: int):
    verify_count(search_library, query, count)


@pytest.mark.parametrize(
    ["query", "count"],
    [
        ("circle aND square", 5),
        ("circle square", 5),
        ("green AND square", 2),
        ("green square", 2),
        ("orange AnD square", 2),
        ("orange square", 2),
        ("orange and filetype:png", 5),
        ("square and filetype:jpg", 2),
        ("orange filetype:png", 5),
        ("green path:*inherit*", 4),
        ("filetype:png orange", 5),
        ("green && square", 2),
        ("orange & square", 2),
        ("circle + square", 5),
        ("orange ^ filetype:png", 5),
    ],
)
def test_and(search_library: Library, query: str, count: int):
    verify_count(search_library, query, count)


@pytest.mark.parametrize(
    ["query", "count"],
    [
        ("square or circle", 17),
        ("orange or green", 10),
        ("orange Or circle", 14),
        ("orange oR square", 14),
        ("square OR green", 14),
        ("circle or green", 14),
        ("green or circle", 14),
        ("filetype:jpg or tag:orange", 11),
        ("red or filetype:png", 28),
        ("filetype:jpg or path:*comp*", 11),
        ("orange || square", 14),
        ("square | green", 14),
        ("circle ~ green", 14),
    ],
)
def test_or(search_library: Library, query: str, count: int):
    verify_count(search_library, query, count)


@pytest.mark.parametrize(
    ["query", "count"],
    [
        ("not unexistant", 32),
        ("not path:*", 0),
        ("not not path:*", 32),
        ("not special:untagged", 29),
        ("not filetype:png", 7),
        ("not filetype:jpg", 26),
        ("not tag_id:1011", 27),
        ("not tag_id:1038", 21),
        ("not green", 27),
        ("tag:favorite", 0),
        ("not circle", 21),
        ("not tag:square", 21),
        ("circle and not square", 6),
        ("not circle and square", 6),
        ("special:untagged or not filetype:jpg", 26),
        ("not square or green", 23),
        ("special:untagged || ! filetype:jpg", 26),
        ("! ! path:*", 32),
        ("- special:untagged", 29),
        ("¬ filetype:png", 7),
        ("! filetype:jpg", 26),
        ("- tag_id:1011", 27),
        ("! tag_id:1038", 21),
    ],
)
def test_not(search_library: Library, query: str, count: int):
    verify_count(search_library, query, count)


@pytest.mark.parametrize(
    ["query", "count"],
    [
        ("(tag_id:1041)", 11),
        ("(((tag_id:1041)))", 11),
        ("not (not tag_id:1041)", 11),
        ("((circle) and (not square))", 6),
        ("(not ((square) OR (green)))", 18),
        ("filetype:png and (tag:square or green)", 12),
        ("((circle) && (! square))", 6),
        ("(¬ ((square) | (green)))", 18),
        ("filetype:png ^ (tag:square ~ green)", 12),
    ],
)
def test_parentheses(search_library: Library, query: str, count: int):
    verify_count(search_library, query, count)


@pytest.mark.parametrize(
    ["query", "count"],
    [
        ("ellipse", 17),
        ("yellow", 15),
        ("color", 25),
        ("shape", 24),
        ("yellow not green", 10),
    ],
)
def test_parent_tags(search_library: Library, query: str, count: int):
    verify_count(search_library, query, count)


@pytest.mark.parametrize(
    ["query", "paths"],
    [
        ("field: holmes", {"adventures.txt", "memoirs.txt"}),
        ("field: ADVENTURES", {"adventures.txt"}),
        ('field: "adventures of"', {"adventures.txt"}),
        ("field: 2024-05", {"adventures.txt"}),
        ("field: 1_2", set()),
        ("field: 1%2", set()),
        ("field: holmes[name=title]", {"adventures.txt"}),
        ("field: holmes[name=TITLE]", {"adventures.txt"}),
        ("field: holmes[NAME=title]", {"adventures.txt"}),
        ('field: holmes[name="series title"]', {"memoirs.txt"}),
        ('field: chapter[name="series title"]', set()),
        ('field: 2024[name="date taken"]', {"adventures.txt"}),
        ("bar field: test", {"one/two/bar.md"}),
        ("field: adventures or field: memoirs", {"adventures.txt", "memoirs.txt"}),
        ("not field: holmes", {"foo.txt", "one/two/bar.md"}),
    ],
)
def test_fields(field_library: Library, query: str, paths: set[str]):
    results = field_library.search_library(BrowsingState.from_search_query(query), page_size=500)
    assert {entry.path.as_posix() for entry in field_library.get_entries(results.ids)} == paths


def test_unknown_field_property(field_library: Library):
    with pytest.raises(NotImplementedError):
        field_library.search_library(
            BrowsingState.from_search_query("field: holmes[nmae=title]"), page_size=500
        )


def test_non_field_constraint_property(field_library: Library):
    with pytest.raises(NotImplementedError):
        field_library.search_library(
            BrowsingState.from_search_query("path: holmes[name=title]"), page_size=500
        )


@pytest.mark.parametrize(
    "invalid_query", ["asd AND", "asd AND AND", "tag:(", "(asd", "asd[]", "asd]", ":", "tag: :"]
)
def test_syntax(search_library: Library, invalid_query: str):
    with pytest.raises(ParsingError) as e_info:  # noqa: F841  # pyright: ignore[reportUnusedVariable]
        search_library.search_library(BrowsingState.from_search_query(invalid_query), page_size=500)


def test_cancelled_search_stops(search_library: Library):
    with (
        patch("tagstudio.core.library.alchemy.library.CANCEL_SEARCH_INTERVAL", 1),
        pytest.raises(OperationalError, match="interrupted"),
    ):
        search_library.search_library(
            BrowsingState.show_all(), page_size=0, is_cancelled=lambda: True
        )
