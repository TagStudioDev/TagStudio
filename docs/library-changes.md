---
title: Library Changes
icon: material/database-edit
---

<!-- SPDX-FileCopyrightText: (c) TagStudio Contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-only -->

# :material-database-edit: Library Changes

This page outlines the various changes made to the TagStudio library save file format over time, sometimes referred to as the "database" or "database file".

---

## JSON <small>v1.0.0 - v9.4.2</small>

Legacy (JSON) library save format versions were tied to the release version of the program itself. This number was stored in a `version` key inside the JSON file.

### Versions 1.0.0 - 9.4.2

| Used in Releases | Format | Location                                      |
| ---------------- | ------ | --------------------------------------------- |
| v1.0.0 - v9.4.2  | JSON   | `<Library Folder>`/.TagStudio/ts_library.json |

The legacy database format for public TagStudio releases [v9.1](https://github.com/TagStudioDev/TagStudio/tree/Alpha-v9.1) through [v9.4.2](https://github.com/TagStudioDev/TagStudio/releases/tag/v9.4.2). Variations of this format had been used privately since v1.0.0.

Replaced by the new SQLite format introduced in TagStudio [v9.5.0 Pre-Release 1](https://github.com/TagStudioDev/TagStudio/releases/tag/v9.5.0-pr1).

---

## SQLite <small>v9.5.0+</small>

Starting with TagStudio [v9.5.0-pr1](https://github.com/TagStudioDev/TagStudio/releases/tag/v9.5.0-pr1), the library save format has been moved to the [SQLite](https://sqlite.org) format. Legacy JSON libraries are migrated (with the user's consent) to the new format when opening in current versions of the program. The save format versioning is now separate from the program's versioning number.

The database storage location of all SQLite versions to date is at:

`<Library Folder>`/.TagStudio/ts_library.sqlite

### Versioning

Versions **1-100** stored the database version in a table called `preferences` in a row with the `key` column of `"DB_VERSION"` inside the corresponding `value` column.

Versions **>101** store the database version in a table called `versions` in a row with the `key` column of `'CURRENT'` inside the corresponding `value` column. The `versions` table also stores the initial database version in which the file was created with under the `'INITIAL'` key. Databases created before this key was introduced will always have `'INITIAL'` value of `100`.

#### `versions` Table

| key (`VARCHAR`) | value (`INTEGER`)                          |
| --------------- | ------------------------------------------ |
| `'INITIAL'`     | Version DB was created with, minimum `100` |
| `'CURRENT'`     | Current version of DB                      |

#### Major and Minor Versioning

Version **100** came along with a major/minor versioning system built into to the single version number. The version number divided by 100 denotes the major version, while remaining digits denote the minor version. TagStudio will allow reading from "future" databases so long as the major version does not increase past the last one it understands.

For example, a database with version 204 would still be readable in an older version of TagStudio that understands version 200. A database with version 300, on the other hand, would no longer be readable in that same older version and an error message would display.

<!-- prettier-ignore -->
!!! note ""Version 0" Message"
    If you see an message when opening a library along the lines of **"Found Version 0"**, this means that you're opening a library created with a newer version of TagStudio in an older version of TagStudio that does not recognize the future versioning system. To open your library, you should use a TagStudio version greater than or equal to the one the library was created or last used with.

---

### Versions 1 - 5

These versions were used while developing the new SQLite file format, outside of any official or recommended release. These versions **were never supported** in any official capacity and were actively warned against using for real libraries.

---

### Version 6

| Added in Commit                          | Introduced in Release                                                           | Format |
| ---------------------------------------- | ------------------------------------------------------------------------------- | ------ |
| d1b006a8978a7fa1b7f1a82243e490aca8a8355e | [v9.5.0-pr1](https://github.com/TagStudioDev/TagStudio/releases/tag/v9.5.0-pr1) | SQLite |

The first public version of the SQLite save file format.

Migration from the legacy JSON format is provided via a walkthrough when opening a legacy library in TagStudio [v9.5.0 Pre-Release 1](https://github.com/TagStudioDev/TagStudio/releases/tag/v9.5.0-pr1) or later.

---

### Version 7

| Added in Commit                          | Introduced in Release                                                           | Format |
| ---------------------------------------- | ------------------------------------------------------------------------------- | ------ |
| 480328b83bc1c69ab52a3eb11e2935337d3460ab | [v9.5.0-pr2](https://github.com/TagStudioDev/TagStudio/releases/tag/v9.5.0-pr2) | SQLite |

- ~~Repairs "Description" fields to use a TEXT_LINE key instead of a TEXT_BOX key.~~ _See [Version 200](#version-200)_
- Repairs tags that may have a disambiguation_id pointing towards a deleted tag.

---

### Version 8

| Added in Commit                          | Introduced in Release                                                           | Format |
| ---------------------------------------- | ------------------------------------------------------------------------------- | ------ |
| 28de21ade757aa5b80e87f77a459f4a3af21ffe0 | [v9.5.0-pr4](https://github.com/TagStudioDev/TagStudio/releases/tag/v9.5.0-pr4) | SQLite |

- Adds the `color_border` column to the `tag_colors` table. Used for instructing the [secondary color](colors.md#secondary-color) to apply to a tag's border as a new optional behavior.
- Adds three new default colors: "Burgundy (TagStudio Shades)", "Dark Teal (TagStudio Shades)", and "Dark Lavender (TagStudio Shades)".
- Updates Neon colors to use the new `color_border` property.

---

### Version 9

| Added in Commit                          | Introduced in Release                                                   | Format |
| ---------------------------------------- | ----------------------------------------------------------------------- | ------ |
| 31833245a4d7a655dc4e66e6005a9dd78c36c04d | [v9.5.2](https://github.com/TagStudioDev/TagStudio/releases/tag/v9.5.2) | SQLite |

- Adds the `filename` column to the `entries` table. Used for sorting entries by filename in search results.

---

### Versions 100 - 104

#### Version 100

| Added in Commit                          | Introduced in Release | Format |
| ---------------------------------------- | --------------------- | ------ |
| 74383e3c3c12f72be1481ab0b86c7360b95c2d85 | _None_                | SQLite |

- Introduces built-in minor versioning
    - The version number divided by 100 (and floored) constitutes the **major** version. Major version indicate breaking changes that prevent libraries from being opened in TagStudio versions older than the ones they were created in.
    - Values more precise than this ("ones" through "tens" columns) constitute the **minor** version. These indicate minor changes that don't prevent a newer library from being opened in an older version of TagStudio, as long as the major version is not also increased.
- Swaps `parent_id` and `child_id` values in the `tag_parents` table

#### Version 101

| Added in Commit                          | Introduced in Release                                                   | Format |
| ---------------------------------------- | ----------------------------------------------------------------------- | ------ |
| 12e074b71d8860282b44e49e0e1a41b7a2e4bae8 | [v9.5.4](https://github.com/TagStudioDev/TagStudio/releases/tag/v9.5.4) | SQLite |

- Deprecates the `preferences` table, set to be removed in a [future](#version-104) TagStudio version.
- Introduces the `versions` table
    - Has a string `key` column and an int `value` column
    - The `key` column stores one of two values: `'INITIAL'` and `'CURRENT'`
    - `'INITIAL'` stores the database version number in which in was created
        - Pre-existing databases set this number to `100`
    - `'CURRENT'` stores the current database version number

#### Version 102

| Added in Commit                          | Introduced in Release                                                   | Format |
| ---------------------------------------- | ----------------------------------------------------------------------- | ------ |
| 71d04254cf87f4200bb7ffc81656e50dfb122e4d | [v9.5.5](https://github.com/TagStudioDev/TagStudio/releases/tag/v9.5.5) | SQLite |

- Applies repairs to the `tag_parents` table created in [version 100](#version-100), removing rows that reference tags that have been deleted.

#### Version 103

| Added in Commit                          | Introduced in Release                                                   | Format |
| ---------------------------------------- | ----------------------------------------------------------------------- | ------ |
| 88d0b47a86821ccfadba653f30a515abce5b24b0 | [v9.5.7](https://github.com/TagStudioDev/TagStudio/releases/tag/v9.5.7) | SQLite |

- Adds the `is_hidden` column to the `tags` table (default `0`). Used for excluding entries tagged with hidden tags from library searches.
- Sets the `is_hidden` field on the built-in Archived tag to `1`, to match the Archived tag now being hidden by default.

#### Version 104

| Added in Commit                          | Introduced in Release | Format |
| ---------------------------------------- | --------------------- | ------ |
| ad2cbbca483018d245b44348e2c4f5a0e0bb28f1 | _None_                | SQLite |

- Removes the `preferences` table, after migrating the contained extension list to the .ts_ignore file, if necessary.

---

### Versions 200 - 202

#### Version 200

| Added in Commit                          | Introduced in Release | Format |
| ---------------------------------------- | --------------------- | ------ |
| c15e2b56eedd0a3c13391fa43571b8f8f7c7a91f | _None_                | SQLite |

- Adds `text_field_templates` and `date_field_templates` tables.
- Drops `boolean_fields` and `value_type` tables.
- Adds `name` columns to `text_fields` and `datetime_fields` tables.
    - Values in the `name` columns are taken from the `type_key` columns and are changed to "Title Case".
    - **Example:** "DATE_CREATED" -> "Date Created"
- Drops `position` columns from `text_fields` and `datetime_fields` tables.
- Adds `is_multiline` column to `text_fields` table.
    - Values are set to `TRUE` if the field row was previously a "TEXT_BOX" type.
- Repairs existing "Description" fields inside the `text_fields` table to have their `is_multiline` column set to `TRUE` _(Previously done in [Version 7](#version-7))_.
- Repairs existing "Comments" fields inside the `text_fields` table to have their `is_multiline` column set to `TRUE`.

#### Version 201

| Added in Commit                          | Introduced in Release                                                   | Format |
| ---------------------------------------- | ----------------------------------------------------------------------- | ------ |
| 38da7bb3a920a01d4d70fa065fd19c83ff6eecb1 | [v9.6.0](https://github.com/TagStudioDev/TagStudio/releases/tag/v9.6.0) | SQLite |

- Drops `type_key` columns from `text_fields` and `datetime_fields` tables.
- Enforces column positions for `text_fields` and `datetime_fields` tables.

#### Version 202

| Added in Commit                          | Introduced in Release                                                   | Format |
| ---------------------------------------- | ----------------------------------------------------------------------- | ------ |
| 95e2fe7b4449951c385e35a2e13f0c1925f1f98e | [v9.6.1](https://github.com/TagStudioDev/TagStudio/releases/tag/v9.6.1) | SQLite |

- Applies repairs to the `tag_parents` table, removing rows that reference child tags that have been deleted.

---

### Version 300

| Added in Commit                          | Introduced in Release                                                   | Format |
| ---------------------------------------- | ----------------------------------------------------------------------- | ------ |
| 51a9c16f50ca785d810911d2d0c83fa33eb1c0ae | [v9.6.2](https://github.com/TagStudioDev/TagStudio/releases/tag/v9.6.2) | SQLite |

- Drops `folder` columns from the `entries` table.
- Drops the unused `folders` table.

---

### Version 400

| Added in Commit                          | Introduced in Release                                                   | Format |
| ---------------------------------------- | ----------------------------------------------------------------------- | ------ |
| 3fe7922642e569c69dc6d247991f708f2b053ddc | [v9.6.4](https://github.com/TagStudioDev/TagStudio/releases/tag/v9.6.4) | SQLite |

- Adds the `category_exclusion` table.

---

### Versions 500 - 5xx

#### Version 500

| Added in Commit                          | Introduced in Release | Format |
| ---------------------------------------- | --------------------- | ------ |
| 3b1328130af51498f3dbd32e70994d8cf8e2f4d6 | _None_                | SQLite |

- Rebuilds the `date_created` and `date_modified` columns in the `entries` table with `REAL`/`float` types instead of `DATETIME`.
- Adds an `INTEGER` `file_size` column in the `entries` table.
- Normalizes the `path`, `filename`, and `suffix` columns in the `entries` table to [Unicode Normalization Form D (NFD)](https://unicode.org/reports/tr15/#Norm_Forms).
- Adds a `!*/` line after the first `*` line in the `.ts_ignore` file (if one isn't already present) to align with proper [`.gitignore`](https://git-scm.com/docs/gitignore) behavior.

#### Version 501

| Added in Commit                          | Introduced in Release | Format |
| ---------------------------------------- | --------------------- | ------ |
| 088f15733131962e5b123f88b1660ec72efb684e | _None_                | SQLite |

- Rebuilds the `entries` table with an `AUTOINCREMENT` primary key.
- Changes the database [page size](https://www.sqlite.org/fileformat.html#page_size) to 32 KB.
- Adds the `idx_entries_id` and `idx_entries_suffix` indexes to the `entries` table.

#### Version 502

| Added in Commit                          | Introduced in Release                                                           | Format |
| ---------------------------------------- | ------------------------------------------------------------------------------- | ------ |
| fe2f425af5b40b774b087c3c3565b52bc97cdaaf | [v9.7.0-pr1](https://github.com/TagStudioDev/TagStudio/releases/tag/v9.7.0-pr1) | SQLite |

- Applies repairs to the `tag_entries`, `text_fields`, and `datetime_fields` tables, removing rows that reference entries that have been deleted.
- Applies repairs to the `tag_entries` and `category_exclusions` tables, removing rows that reference tags that have been deleted.
- Applies repairs to the `tags` table, clearing colors that have been deleted.
- Adds the `idx_text_fields_entry_id` and `idx_datetime_fields_entry_id` indexes to the `text_fields` and `datetime_fields` tables.

#### Version 503

| Added in Commit | Introduced in Release | Format |
| --------------- | --------------------- | ------ |
| TBD             | TBD                   | SQLite |

- Applies repairs to the `entries` table, updating any `filename` and `suffix` values that don't match the entry's `path`.
