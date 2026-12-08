---
title: Changelog
icon: material/script-text
toc_depth: 2
---

<!-- SPDX-FileCopyrightText: (c) TagStudio Contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-only -->

# :material-script-text: Changelog

## 9.7.0 <small>TBD</small>

### Added

#### Tagging Tools

The Tagging Tools are a new section of the Inspector panel that can be toggled with the button at the top. This section includes:

- A dedicated tag search panel that remains open with your search while you browse and tag your library
- A "Pinned Tags" section, where you can keep a custom set of tags pinned for easy access
- A "Recent Tags" section full of your recently used tags to quickly apply to additional file entries

##### Commits

- feat(ui): add tagging tools to inspector panel, remove tag search limit by @CyanVoxel in 57c3c8160f4bbf0627e3bd2e2b17faed5a59de04
- feat(ui): implement recent tags panel section by @CyanVoxel in 54025b28b3bf29a2060ce919c332d422836b6dfe
    - feat(ui): store recent tags in library state by @CyanVoxel in 45ad744dedc019c18b3d25040517faea77d49dbe
- feat(ui): add library state, implement pinned tags by @CyanVoxel in 7bf62acd1b48bf9a3035218aeb5a1b4204292e3c
- feat(ui): add action to clear recent and pinned tags by @CyanVoxel in a87bffe37fb791cf287d6e2699876d8631f8db68
- feat(ui): add setting for recent tags limit by @CyanVoxel in 6c3ed9bda563eb7f08eb7944a3676fe780243753

#### Item Grid Navigation and Selection

The main item grid now features arrow key navigation, box selection, and more consistent Shift/Ctrl-clicking behavior.

- feat(ui): add arrow key navigation and selection by @CyanVoxel in #1542
- feat(ui): add box selection to the grid view by @CyanVoxel in #1544

#### Search

- feat(search): add field search by @CyanVoxel in f49c3e537eb785e184717812e58a1bc93d94ee10
    - Search the contents of text and datetime fields with `field:` (See the [documentation](https://docs.tagstud.io/search/#fields) for full details)

#### Previews and Thumbnails

- feat(ui): implement STL preview renderer by @ludvig-sandh in #1429
- feat(ui): asynchronously show media duration labels on thumbnails by @CyanVoxel in #1538
- feat(ui): add settings to toggle file extension and duration labels by @CyanVoxel in 0316c524d7bbc0d379bfd23ca2c501cfb9c2edf6
- feat(ui): add setting to disable media player by @CyanVoxel in 86f58819ca0cb7dfdd4c1e5d5a7a8d6bab023b5d

The item grid thumbnails and the Inspector preview now have the same set of behaviors, including new features. This includes:

- Double-click to open files in their default application (including from the media player)
- Click and drag to share the file outside TagStudio (now applies to thumbnails)
- Consistent right-click actions to open files, open file locations, etc.
- Single-click filename in the Inspector to jump to its selection in the item grid
    - New option to return this to the previous behavior of opening the file outside TagStudio
- Single-click a file entry's folder in the Inspector to start a new `path:` search for that folder
    - New option to return this to the previous behavior of opening the folder outside TagStudio

##### Commits

- feat(ui): use double-click to open files from thumbnails and inspector preview by @CyanVoxel in 2ba6bb0ae70bf20b65f1c4b5e8db6b17e90eb262
- feat(ui): drag file from inspector preview, double click to open file from media player by @CyanVoxel in 66395ec18628e75397d90d8bdd0badf3c1266ece
- feat/refactor(ui): click filename in inspector to jump to selection by default by @CyanVoxel in 8bd08b658f59197f6ceca05b9dd7a552a285d29c
- feat/refactor(ui): add ability to click to search for paths, fix unrelated actions in menu by @CyanVoxel in efc62a4c6bba50b837b1e27b7707d9f38f942874
- feat(ui): enable integration with Hookmark by @CyanVoxel in 9f4db9e738916ee3fba5e37a7651af27c4de2cd0

#### Right-Click Actions for Tags and Fields

- feat(ui): add right-click option to delete tags from library by @CyanVoxel in 1c9ec95a87d9f87e414e740b88eea70acbb8c4fd
- feat(ui): add right-click action to remove a tag from an entry by @CyanVoxel in d648b5b4ddc7fd1a9f436015d4e2e2c93e1c61a1
- feat(ui): add right-click action to exclude a tag from the current category by @CyanVoxel in 3b840cc9057cd7b3fc0e445a8bb5fab4f5a1c241
- feat(ui): expand copy and paste actions for tags and fields by @CyanVoxel in 7c8e6e99052334df424aadffb3a4b310890f09f3
    - Add "Copy Tag" action to tags
    - Add "Copy" button to Inspector tag and field tiles
    - Add "Copy N Tags" action to pinned tags, recent tags, and Inspector tag tiles
    - Add "Copy Field" action to field tiles
    - Add "Copy/Paste N Tags/Fields" actions to the Inspector background
    - Change copy and paste shortcuts for tags and fields to include the <kbd>Shift</kbd> modifier
    - Fix copied tags and fields not clearing when closing a library
- fix(ui): improve preview and thumbnail right-click actions by @CyanVoxel in 9e087516fa0c5d3b4112f7d76bf5e5adfddfa57c
    - Fix actions that weren't using "Title Case"
    - Use specific plurality for file deletion actions

#### Per-Library Settings and Saved Layout

- refactor!: build new settings and state systems using platformdirs by @CyanVoxel in fd13e4d75116bd830c9aa0b775fbbc779b7be02f
- feat!: add per-library settings by @CyanVoxel in 67c1f4fd7066c96fa293011ee01310a198054f02
- feat: save sorting mode, direction, and 'show hidden entries' settings per-library by @CyanVoxel in 429a4501fb26681419e46bd07db4aae31c8d64e1
- feat(ui): remember the main window's size and position by @CyanVoxel in 641c357941e854f1a749afcc31fc1ddb8f19a293
- feat(ui): remember the toggle state of inspector buttons by @CyanVoxel in 5f1baee3abcd6fbcfd221c70eb0eb711cb853b37
- feat(ui): remember the inspector and tagging tools widths by @CyanVoxel in 41e604f9d61fb57bd2ca25c47e3d3582264fb5bd
- feat(ui): remember the preview height and file info collapse state by @CyanVoxel in cc02d27fdef6ea9b52bc9c98eec574cd316e74fd
- feat(ui): remember the tagging tools section heights and collapse state by @CyanVoxel in d3bc0370c85f9b2b059924b3594001962e46a6d3
- feat(ui): remember the media player's volume and mute state by @CyanVoxel in b04265a3b41d5371a88882b719c9327f5fa1c14b

### Changed

#### Library Syncing

The library "Refresh" ability has been reworked and expanded into a new "Sync" system that syncs your library with your files on disk in the background when opening a library or when manually triggering a sync. This also brings the introduction of automatic file entry relinking, where file entries that have become "unlinked" on disk will relink themselves where possible. See the updated [documentation](https://docs.tagstud.io/libraries/#library-syncing) for a thorough explanation on the current cases covered by the automatic relink system.

- refactor!: rebuild the "refresh" system into expanded "sync" system by @CyanVoxel in #1501
- fix/refactor: align wcmatch and ripgrep behavior by @CyanVoxel in #1532
- fix: sort new files by date modified before adding to library by @CyanVoxel in 9e305c9db4cd7190c042156af9a8d2193aa65d63

#### UI Overhaul

The application has received a significant UI overhaul, shedding much of the early Alpha quirks and temporary styling in favor of a more finalized and consistent look. Several changes have been made with future changes in mind, such as the left-hand "Mode" rail anticipating the future "tag manager" rework, and the redesigned file entry badges anticipating the addition of custom tag icons and custom badges.

- refactor(ui): extend inspector and thumb grid, floating pagination bar, MVC splits by @CyanVoxel in #1531
- feat(ui): improved inspector resizing with ~~grid snapping~~ and corner resize handle by @CyanVoxel in #1549
    - ui: dynamically space item thumb columns, nullifying #1549 snapping by @CyanVoxel in f02e049034fc4133a5444ae82a04b6ac9499f00e
    - ui: fully remove #1549 snapping, splitter tweaks by @CyanVoxel in 264fe179b5ba9225ea6623761f8ab0570f1dc9f1
- ui: rework browsing controls bar by @CyanVoxel in 9ce6f583db22d3181650314083f90c148e211605
- ui: add combined history navigation button by @CyanVoxel in e01ead53e3b2c1ac65cfd2b5950f4433508087ba
- feat(ui): add library mode rail by @CyanVoxel in d6f7d11e8a9559d58cd1cdb872c082f0cca2a332
- ui: add custom TagStudio style by @CyanVoxel in 5ec0267aae4e09b41b615a3bd34c5556c771c16a
    - ui: use TagStudio style for tags/capsules by @CyanVoxel in 45e457b37c343f326a2e883672d46044edea7df1
- refactor(ui): reworked badge system that uses tags' own icons, names, and colors by @CyanVoxel in ae42980f0e66df86c877061666d88e427ae906ec
- ui: MVC split and redesign file attributes section by @CyanVoxel in 4d074819c25fbd5095662448811920fcfc1ffc75
- refactor(ui): use alpha backgrounds for thumbs, tweak book and STL styles by @CyanVoxel in 3326547105b5c5cb756e5f11a00d7b7e4dde6200
- ui: style dashed capsule, replace 'Create & Add' button with 'Create' by @CyanVoxel in bcc5cb81b91b52e340a2cde6542a8e00d8aeec6d
- ui: update styling of landing page, about screen, and changelog by @CyanVoxel in 6860e022aec4f817ac283c6b60cded30a5b5ad55
- ui: use the landing page for library opening + migration messages by @CyanVoxel in 52d0cfc38d96ff481e9e07bac41e15b522f27e25
- refactor(ui): organize settings and tweak style by @CyanVoxel in 82823df4b0cb8888a1d257e15572bf5c8a17624d
- ui: remove splash screen by @CyanVoxel in 522fbd7f8b0aff72bbe1b7ee94a830292b90e9c4
- feat(ui): live theme switching, improved macOS theme support by @CyanVoxel in 1fe945f4b5f194d6d30b9e4f0333ce1d6b56e395
- feat(ui): add tag preview and badge-like buttons to tag editor by @CyanVoxel in 5f7288d4ad0e1a0294327fbba3dc35f8fb81e3f7
- feat/refactor(ui): create new `ElidedLabel` class, use with file labels by @CyanVoxel in de708ff46138102bb2cc846991c8f800b1f97585
- feat(ui): use elided text for tags/capsules by @CyanVoxel in 51e5900d8f63da7e928dc2069298563241ed3ab9
- refactor(ui)!: rework 'filepath visibility' setting to only refer to inspector paths by @CyanVoxel in b67ba1dfb9e31a4f6ddddae5d52f10d152b69a6e
- refactor(ui): refer to color namespaces as 'palettes', hide slug info by @CyanVoxel in abf91da6754dcb8b61257efe2a2487ff79650dbf
    - Color namespaces are now referred to as 'palettes' in the UI for simplification
    - Slug info is now hidden from the user, since no current features require the user to know about them
- refactor(ui/docs): clean up tag editor, refer to tag 'shorthands' as 'shortened names' by @CyanVoxel in e3b902c30af505139563804763fd57083d0f6ac9
    - Visual glitches with the tag aliases table have been fixed
    - The term 'shorthand' has been replaced with 'shortened name' across the UI and docs
- ui: use accent color for media player sliders by @CyanVoxel in b93981055ce71caf98913e9f23d41c93d86ad40b

#### Performance

Application and library performance has been significantly improved.

_If you're someone who is still experiencing performance issues after this update, please open a bug report with the details of your system and library. Do not assume that we are already aware of any performance issues you are encountering._

- feat: use WAL mode for the library database by @CyanVoxel in #1525
    - fix: fall back to rollback journal mode if WAL can't be used by @CyanVoxel in d710d7671000e50debe90a2eeb2e9618589ba73b
- perf: add indexes to entries table, increase page size to 32KB, open and migrate libraries off the UI thread by @CyanVoxel in 088f15733131962e5b123f88b1660ec72efb684e
- perf(search): move library searches off the UI thread by @CyanVoxel in fd2f475dfd565c2a36f45a7d93309265064af41a
- perf(search): move tag and field template searches off the UI thread by @CyanVoxel in 20bf734d7bd4949ff79bcdbaab225320ff3f2196
- perf: move entry tag updates off the UI thread by @CyanVoxel in 7f646e3e595c9d309288f72d008b141e26af3cdb
- perf!: add in-memory tag cache by @CyanVoxel in d204547c963f59d7c5ac277f2893ff0b17695a5a
- perf: asynchronously load inspector previews by @CyanVoxel in #1537
- perf(ui): load previewed entry data off the UI thread; show tag changes before they're saved by @CyanVoxel in 6e3b0fcbbcfb739ff0e10a67c451687e02d3b872
- refactor/fix/perf(ui): MVC split `ItemThumb` + `ThumbGrid`, fixes and performance by @CyanVoxel in #1539
- refactor/perf(ui): replace PIL operations with Qt by @CyanVoxel in #1540
- ui: improve thumbnail grid browsing by @CyanVoxel in #1541
- feat(ui): cache large thumb variants, add bigger waveform variant by @CyanVoxel in 0b8e983aa325803c01b7c28e0c4360e5c02a7b79
- perf(ui): cache decorated item_thumb pixmaps by @CyanVoxel in 4d90eb27cf17222f7e00b78b155ceb6b8799ce68
- perf(ui): use QAbstractListModels and setStringList() for modal lists by @CyanVoxel in 217c2b3d384295542605aa5abd06a376ab18cf7e
- perf(ui): don't refill tag search rows on resizes by @CyanVoxel in 0bd8ed19c3d67daa35fc542682912dd50ac41f7d

#### FFmpeg No Longer Required

- feat(ui): replace external FFmpeg and FFprobe uses with PyAV by @CyanVoxel in 65c2359af364a3629e755f9e0c112ad3711a91c1

#### Internal Changes

- refactor: unify archive APIs by @Sola-ris in #1506
- refactor(ui): MVC split `MainWindow` and related classes by @CyanVoxel in #1548
- refactor(ui): use modal class for `TagColorManager` by @CyanVoxel in 09441e962fda20e60a39f98fdd204a293f814918
- refactor(ui): MVC split AboutModal, use Modal system for it by @CyanVoxel in 9c1098dd47544bf8510606f2bbc93d1aea4999ba
- refactor: split `BrowsingHistory` and `clamp()` out of qt_driver.py by @CyanVoxel in 9ab1c58772b4c9d10a76a0fa734140de7d05f3ad
- refactor(ui): split navigation logic out of qt_driver.py by @CyanVoxel in ee9e5a2a2493a25abeab947f2dd24bd632469843
- refactor: split `Theme` enum into backend/frontend `Theme`/`ThemeOption` by @CyanVoxel in b38e5b6bd9e886eeb9ab69699f570056205056c3
- refactor: move `Theme` and `image_effects.py` into `previews/` by @CyanVoxel in 694d9af2effe4a9740b2289d8944c70702c27e6b
- refactor: replace `DriverMixin` with `BaseDriver` class by @CyanVoxel in 392836f9daac2fbc2c49b19a0753bba713d90ee5
- refactor: MVC split settings modal by @CyanVoxel in dcda1a3e4190dd2f147dc6cf17207b6174e5f72c
    - refactor: rename mixed/settings_panel.py to controllers/settings_modal.py by @CyanVoxel in 37f975723f4b09a3a455ba3c80e7b5ab9c1c33e2
- fix(nix): fix package build errors by @TechnoStrife in #1528
- fix(nix): fix build with structuredAttrs enabled by @Ambossmann in #1550

#### Translations

- **French** updated by @kitsumed, Mældrøm
- **German** updated by SalamiStatue
- **Japanese** updated by wany-oh
- **Norwegian Bokmål** updated by Mældrøm
- **Russian** updated by @zenelone
- **Turkish** updated by Hakan YILMAZ

### Fixed

- fix: removed orphaned library data, run entry and tag deletes on library thread by @CyanVoxel in fe2f425af5b40b774b087c3c3565b52bc97cdaaf
- fix: actually enable and enforce foreign key constraints by @CyanVoxel in 8d3dee2240dc8ac561a281db0e5dad31c5ee0bf6
- fix: proper compound ext support + compression ext handling by @CyanVoxel in #1536
- fix: add unused and/or missing translations, use correct button ordering per platform by @CyanVoxel and @Math-Bee in #1535
- fix: decode UTF-8 text previews as UTF-8 by @kratos0718 in #1566
- fix(search): apply a constraint prefix only to its own term by @jayhemnani9910 in #1568
- fix(search): fix case-sensitive path searches with spaces or dots on Windows by @CyanVoxel in d288cb7ce6a63d541b3e6a8b700feb9ae43f28bb
- fix(search): strip whitespace and use NFC normalization in tag searches by @CyanVoxel in 7b80a34a784956c9b03b06b04c11b9f2a8842ccc
- fix(ui): sort tags and categories by casefolded name in the Inspector by @CyanVoxel in ea652b01bc88d5edeff7ddb1fb2f346d3a971939
- refactor/fix(ui): get categories and parents from tag cache for tag editor, sort by casefolded name by @CyanVoxel in 40732113cf669dfc59b7b0393482f69670b4793d
- fix(ui): fix numpad enter key not working with suggest boxes by @CyanVoxel in 45e1cbdfd91220ee50db974538a3002a8efb1e68
- fix(ui): set menu roles for settings and about actions by @CyanVoxel in 6fd37514e5afa8833e6203e05b65049a5d1027b1
- fix(ui): cache thumbnails using relative POSIX paths, not absolute system paths by @CyanVoxel in 7348e48d6339fd7f89e135767ff98f180557ca53
- fix(ui): cap video decoder threads to 1 per CPU core by @CyanVoxel in 561f369fceec3a35be957600d7a570a1e9860a19
- fix(ui): fix some .mov files not updating full player frame by @CyanVoxel in 5ae4b3452c882a61b1023bd0faa4831726733b61
- fix(ui): fix media scrubbing stalling playback by @CyanVoxel in a28083f0fec082a4fd73342a09df70b0801257a2
- fix(ui): stop update check from stalling the program, really for real this time by @CyanVoxel in 8733f39bcea8ac92bb90b24063d60d1516068715
- fix(ui): account for darkened macOS accent colors by @CyanVoxel in 506cc21627751a10904052ad7ef9faadb8d05ec2
- fix(ui): use correct accent color role on linux by @CyanVoxel in 53e903b737c8c0a435f17841d6687f2717f69e31
- fix: use null separators with ripgrep by @CyanVoxel in 1519d95c5d115e590a119390de0255f7736fe009
- fix: account for removed files during a library scan by @CyanVoxel in a0687f8768ffee77552eee3c06e0ddf3cbbc29e1
- fix: check for missing backups folder in library info window by @CyanVoxel in d818b8e889b0708245e99ec2f9a24778bc12de90
- refactor/fix: file opener now always uses same settings by @CyanVoxel in ae8b8df3e493e15711c5acb7ce64313df11ef355
    - Refactor FileOpener to reference the driver settings instead of relying on callers passing the setting
    - Escape paths using URIs on Linux
- fix(ui): render multiline text fields on multiple lines by @CyanVoxel in 4b5afef8025cc7cdb1f0f338e3f06b284b046346
- fix(ui): stop removing/editing tags from resetting inspector scroll position by @CyanVoxel in 79f67009c798edd3b632e6639323fdd033174545
- fix(ui): fix PDF renderer closing files too early by @CyanVoxel in 3bcf3c1f9fae0c343c3584b6e2b62de6fe71e0ec
- fix(ui): refresh parents and categories in tag editor on tag edits by @CyanVoxel in 9d0372b1db1f2e063d1035de2a8df0991e16183d
- fix: ensure UTF-8 encoding for .ts_ignore file by @CyanVoxel in c0034d1510107194a8d3248008ef0712ceb42032
- fix(ui): use logarithmic scaling for volume slider by @CyanVoxel in 12d193867e1f4d3eff6bc7cd05849c966d7ac03f
- fix(ui): don't autoplay audio if player is muted by @CyanVoxel in 8bdc4e8ce3ce1c05188d1e87e8b375a626cb4a50

---

## 9.6.4 <small>October 2nd, 2026</small>

This update includes a way to selectively hide tags from appearing under any inherited categories, new ⓘ info buttons in the tag editor with explanations and examples of complex features, more QoL settings for the tag and field bars, a new changelog window (hello!), and several internal changes and bugfixes.

This will likely be the last small update before 9.7.0 (unless critical bugfixes are needed), which has been developed simultaneously and will include several major improvements and changes when it releases in a few weeks.

_Thank you for continuing to use and support TagStudio!_

### Added

- feat: add per-tag category display options by @Sola-ris in #1470
    - fix(ui): show a tag that's a category under its own visibility section by @CyanVoxel in #1526
- feat(ui): relayout tag editor and add info popover buttons by @CyanVoxel in #1521

<img width="250" alt="edit_tags" src="https://github.com/user-attachments/assets/347376f0-ae55-4ac2-98b2-d6916c701466" /> <img width="250" alt="edit_tags_popover_parent" src="https://github.com/user-attachments/assets/24abfe9b-c9a5-4b9d-b7f1-bafe34f5518d" /> <img width="250" alt="edit_tags_popover_category" src="https://github.com/user-attachments/assets/ddea9612-9422-443c-9dc4-fff1d9011dce" />

- feat(ui): add more qol settings to tag and field bars by @CyanVoxel in #1513

<img width="350"  alt="new_tag_bar_settings" src="https://github.com/user-attachments/assets/ef4d3799-e504-43b5-80cb-c63f42f46d3c" />

- feat(ui): add changelog window by @CyanVoxel in #1517

### Changed

- feat(ui): improve library opening error messages and correct behavior by @CyanVoxel in #1516

#### Internal Changes

- refactor(migrations): better library decoupling by @Computerdores in #1482
- refactor!: organize project layout by @CyanVoxel in #1483
- build: bump python version to 3.14 by @CyanVoxel in #1485
- refactor: media types rework, dynamically load preview renderers by @CyanVoxel in #1498
    - fix: include renderers in pyinstaller build by @TrigamDev in #1504
    - fix: make archive and ebook thumbnail renderers case-insensitive by @Sola-ris in #1510
    - fix(nix/package): update build and Python versions by @Xarvex in 33199f5b2613659fe121c8a09446f0a0e9b70654
- refactor(migrations): sqlalchemy be gone by @Computerdores in #1499
- refactor(ui): refactor BuildTagPanel to use MVC (now EditTagPanel) by @CyanVoxel in #1519
- refactor(ui): merge various tag/tag-like widgets into single Capsule widget by @CyanVoxel in #1520
    - fix(ui): adjust tag text baseline for different systems by @CyanVoxel in b69b46916df6f0c6760c902ba047adbf42a18795
- fix(dev): add reuse linter by @Xarvex in c33455b7a067078bcf217813eabf531c037c667e
- fix(nix/package): update package and dependencies, temporarily ignore tests by @Xarvex in 55b033eca4d03f5e635dc5148f9afaeea5fb570a

#### Translations

- **Dutch** updated by @FlannyH, @Pheubel
- **French** updated by @kitsumed
- **Hungarian** updated by @smileyhead

### Fixed

- fix: fix json migration UI and tests by @CyanVoxel in #1484
- fix(ui): only update inspector once per thumbnail click by @CyanVoxel in #1487
- fix: prevent segfaults after progress bar tasks by @CyanVoxel in #1490
- fix: escape filename in glob matching while relinking entries by @CyanVoxel in #1492
- fix: fix exceptions in folders to tags by @Huluk in #1497
- fix: update blender_thumbnailer.py to read Blender 5.x files by @050011-code in #1481
- fix(ui): don't refresh page after cancelling file deletion by @CyanVoxel in #1512
- fix(ui): shrink selection to normally clicked item by @CyanVoxel in #1515
- fix: unblock migrations of v9.5.6 libraries that somehow got v9.6.2 tables by @CyanVoxel in #1518
- fix(ui): use correct max count for search panels by @CyanVoxel in #1524
- fix: use copyfile() instead of copy2() by @CyanVoxel in 6a06e3e7c851587b6e41e0cd218346a5abbcb9d0
    - Fixes an issue with the `.ts_ignore` file on Nix

---

## 9.6.3 <small>August 15th, 2026</small>

This update includes some critical library bugfixes along with a handful QoL tweaks and additions to the tag/field search bars. The [documentation](https://docs.tagstud.io/usage/#tagging) on this feature has been updated to include the new improvements.

### Added

- feat(ui): show library format version in "About" window by @CyanVoxel in 102cfdf4a2e12635f4b6e47259aa23ea95787421

#### Tag and Field Bars

- feat(ui): keep tag/field search bars open by default by @CyanVoxel in #1472
- feat(ui): translate vertical scrolling to horizontal in tag/field search bars by @CyanVoxel in #1473
- feat(ui): use tab and shift+tab to navigate tag/field search bars by @CyanVoxel in #1474
- feat(ui): add hint icons to tag/field search bars by @CyanVoxel in #1475

### Changed

#### Internal Changes

- refactor: almost final migrations cleanup by @Computerdores in #1456

#### Translations

- **French** updated by @kitsumed
- **Hebrew** updated by @Tatrask
- **Hungarian** updated by @smileyhead
- **Japanese** updated by @coolzdaddy55-art

### Fixed

- fix: fix being unable to create new colors by @CyanVoxel in dd00f4d4a02fd74b24d40c51b55ae3cc7db09203
- fix(ui): increase spacing between color palettes by @CyanVoxel in 354c0a0afcdaae2e490dd6c1eca5a556e7724aea
- fix: fix infinite loading in various refresh operations by @CyanVoxel in 3ce65552f7d459a2edebadb29cf1c17de6a1c742
- fix(ui): fix update popup showing after closing main window by @CyanVoxel in 30c81257fa3882376111ec03637bd6f517500908
- fix(ui): fix accent color issues on Windows by @CyanVoxel in #1477

---

## 9.6.2 <small>August 6th, 2026</small>

### Added

- feat(thumbs): render `.ai` (Adobe Illustrator) thumbnails by @purpletennisball in #1453

### Changed

#### Tag & Field Search/Create Bars (by @CyanVoxel in #1451)

The tagging workflow has gotten a major overhaul! Clicking the "Add Tag" button or pressing <kbd>Ctrl</kbd>+<kbd>T</kbd> will now activate an inline tag search bar that you can also use to quickly create and apply new or existing tags! Creating new tags in an empty library is now as simple as clicking the "Add Tag" button, typing in the name of a tag you wish to create, and hitting <kbd>Enter</kbd>! The whole workflow was redone with both casual and power users in mind, and is entirely keyboard friendly. And fields have also gotten the same treatment!

<img width="270" alt="add_buttons_normal" src="https://github.com/user-attachments/assets/95c9b89a-4d1a-4be1-87db-f9842488da08" /> <img width="270" alt="tag_bar_empty" src="https://github.com/user-attachments/assets/e0e8501f-93f6-4ac3-a717-2881faec0b89" />
<img width="270" alt="tag_bar_search_match" src="https://github.com/user-attachments/assets/c0bdafb1-5115-4dda-b584-890efae53221" /> <img width="270" alt="field_bar_search" src="https://github.com/user-attachments/assets/4ca9a223-5406-44b5-9596-7e570a4bf7e2" />

You can read the brief feature overview below or read the updated [documentation](https://docs.tagstud.io/usage/#tagging) to see the full changes and features:

- Open tagging bar clicking "Add Tag" or using <kbd>Ctrl</kbd>+<kbd>T</kbd>
- Open field bar clicking "Add Field" or using <kbd>Ctrl</kbd>+<kbd>L</kbd>
- When searching, the underlined tag/field template will be added on <kbd>Enter</kbd>
- With no search results, a new tag or field template will be created on <kbd>Enter</kbd> and added to the selection
- Holding <kbd>Shift</kbd> while pressing <kbd>Enter</kbd> will force create a new tag/field template, regardless of the search results
- An option to always open an Edit window for new tags after creation is available by right-clicking the search bar or by going to the Settings (**off** by default)
- An option to always open an Edit window for field content after applying a template is available by right-clicking the search bar or by going to the Settings (**on** by default)
    - Field templates are _always_ edited after being created
- The classic tag search panel can be accessed from **File -> Add Tag to Selected** / <kbd>Shift</kbd>+<kbd>Ctrl</kbd>+<kbd>T</kbd>

#### Internal Changes

- refactor: split out sql migrations from library by @Computerdores in #1432
- refactor: remove dead folders table by @Computerdores in #1444
- ci(docs): migrate from mkdocs to properdocs by @CyanVoxel in #1459
- refactor(ui): refactor PanelModal and PanelWidget into MVC Modal, ModalView, and ModalContent classes by @CyanVoxel in #1454
- refactor(ui): apply new MVC guidelines to search panels by @CyanVoxel in #1461
- refactor: split ThumbRenderer class by @CyanVoxel in #1462

#### Translations

- **French** updated by @kitsumed
- **Hungarian** updated by @smileyhead
- **Chinese (Simplified Han Script)** updated by ？？？
- **Spanish** updated by @2004milenadiaz-source, @JulArr22

### Fixed

- fix: thumbnail rendering for older pxd files by @purpletennisball in #1441
- fix: correctly display duration statistic in preview panel by @ludvig-sandh in #1421
- fix: fix new aliases not saving on new tags by @CyanVoxel in #1455
- fix: don't update media playback when adding tags from menu modal by @CyanVoxel in f52e0fa56816ae43c4faf01b61d46ee8f49b206f

---

## 9.6.1 <small>July 9th, 2026</small>

### Added

- feat(ui): render .pxd thumbnails by @Sola-ris in #1430

### Changed

- feat(ui): organize settings into panels by @purpletennisball in #1425
- feat(ui): left click to edit tag in tag manager by @purpletennisball in #1416

### Fixed

- fix: fix issues with updating tag aliases causing freezes by @CyanVoxel in #1412
- fix: make TagStudio python package executable by @Computerdores in #1414
- fix: use optimized SQL when selecting non-hidden entries by @racerand in #1240
- fix: fix ripgrep not being located for macOS builds by @CyanVoxel in #1427
- fix: remove invalid child_id relationships from tag_parents by @CyanVoxel in #1423
- fix(ui): fix "search for tag" function in tag manager by @CyanVoxel in #1411
- fix(ui): mouse down selects thumbnail instead of mouse up by @purpletennisball in #1420
- fix(ui): thumbnail grid not resizing to fill width by @TheBobBobs in #1433

#### Internal Changes

- fix(nix): add pyright to devshell by @Computerdores in #1415
- fix(deps): replace optional dependencies with dependency groups by @Xarvex in #1435
- feat(ci)!: complete workflows revamp by @Xarvex in #1437

#### Translations

- **French** updated by @kitsumed
- **Hungarian** updated by @smileyhead
- **Russian** updated by @romandobra
- **Spanish** updated by @JCC1998, @2004milenadiaz-source

---

## 9.6.0 <small>June 29th, 2026</small>

<p align="center">
    <img width="480" alt="aurora" src="https://github.com/user-attachments/assets/6103bb88-bc66-4222-9844-ed64d27dd2e7" />
</p>

### Added

#### Customizable Fields

[Fields](https://docs.tagstud.io/fields/) are now fully customizable!

- The built-in list of fields (now referred to as "field templates") has been reduced to a list of handy essential templates that can be fully modified or deleted
- "Text Line" and "Text Box" field types have been combined into a single "Text" type with a "Multiline" option that can be configured on templates or toggled dynamically on existing text fields
- You can now create your own field templates in with custom names, types, and other options
- Fields applied to file entries can now have their names edited

<img width="314" height="507" alt="field_template_manager" src="https://github.com/user-attachments/assets/523fac64-e0d6-4697-ba25-6ff89273d0cb" />
<img width="494" height="342" alt="text_field_editor" src="https://github.com/user-attachments/assets/918956ee-647b-43ca-9843-e8acb67ee58f" />

- refactor!: uncouple fields from hard-coded values by @CyanVoxel in #1354
- fix: drop type_key column from text_fields and datetime_fields tables by @CyanVoxel in #1370
- feat: field template manager by @TrigamDev in #1374
- feat: add field template editor, editable field names by @CyanVoxel in #1396

#### Other Additions

- feat: add ability to configure automatic loading of new files over 10000 by @socalledtheraven in #1349
- feat: dismiss update notification, change missing ffmpeg popup to banner by @CyanVoxel in #1400
- feat: allow all raster images to be used as archive thumbnails. by @Sola-ris in #1373

### Fixed

- fix: Fix update notification crash by @Sola-ris in #1278
- fix: correct ESCAPABLE_CHARS in query_lang tokenizer by @hieuit095 in #1334
- fix: empty ORLists now return false by @TheBobBobs in #1297
- fix: update thumb grid when adding tags from preview panel by @TheBobBobs in #1245
- fix: match against the correct path in the ignore registry by @TrigamDev in #1382
- fix: fix tag aliases by @CyanVoxel in #1399
- fix: fix faulty progress bars by @ludvig-sandh in #1293
- perf: Optimize searching tags with DB indexes by @TheBobBobs in #1129

### Changed

- ui: add v9.6 assets, update misc resources by @CyanVoxel in #1398

#### Internal Changes

- minor refactor: cleanup parameters of open_library and open_sqlite_library by @Computerdores in #1294
- refactor: sql migrations by @Computerdores in #1295
- fix: remove preferences table by @Computerdores in #1298
- doc: add REUSE license information by @Computerdores in #1361
- docs/chore: add .editorconfig and .prettierrc.toml configs by @CyanVoxel in #1362
- refactor(docs): uniform formatting pass by @CyanVoxel in #1363
- fix: pyright errors in ts_qt.py by @Computerdores in #1237
- fix(ci): address remaining pyright errors by @CyanVoxel in #1368
- ci: add pyright workflow by @Computerdores in #1232
- refactor(ci): remove mypy by @CyanVoxel in #1371
- chore(deps-dev): bump pytest from 8.3.5 to 9.0.3 by @dependabot[bot] in #1372
- doc(install): add common error message help text by @Computerdores in #1369
- chore(ci): bump ruff to 0.15.17 by @CyanVoxel in #1393
- fix(pyproject): allow Python 3.13 to function by @xarvex in #1047

#### Translations

- **Amharic** added by @Birhant _(11%, can manually enable in settings file)_
- **Hebrew** added by @JonathanGlixman _(2%, can manually enable in settings file)_
- **French** updated by @SodiumBismuth, @kitsumed
- **Russian** updated by @WerDei, @NikitaNik-of, @Dott-rus
- **Hungarian** updated by @smileyhead
- **Japanese** updated by wany-oh
- **Italian** updated by @EdelFlosWeiss
- **Spanish** updated by @JulArr22
- **Toki Pona** updated by Cyborus
- **Viossa** updated by @Nginearing
- **Portuguese** updated by ssantos

---

## 9.5.7 <small>May 5th, 2026</small>

This update adds several bugfixes and additions that have been sitting on the main branch for quite some time.

### Added

- feat: add hidden tags by @TrigamDev in #1139
- feat: render `.pdn` thumbnails. by @Sola-ris in #1149
- feat: render `.mdp` thumbnails. by @Sola-ris in #1153
- feat: update notification by @Computerdores in #1166
- feat: render `.clip` thumbnails. by @Sola-ris in #1150
- feat: render archive thumbnails by @Sola-ris in #1194

### Fixed

- fix: "Search for Tag" in Tag Manager executes multiple queries by @CallMeHein in #1173
- fix: 'Add Tag to Selected' action fails by @TrigamDev in #1224
- fix: escape dash in URL regex by @TrigamDev in #1255
- fix: running the 'Fix Ignored Entries' tool from the menu bar causes an error in the log by @TrigamDev in #1188
- fix: when deleting tag remove all TagParent rows with it's id by @TheBobBobs in #1250
- fix: remove entry even if deleting it's file failed by @TheBobBobs in #1246
- fix: tab order in build_tag modal by @Computerdores in #1235
- fix: prevent deadlock when wanted mnemonics conflict by @Computerdores in #1200
- fix: call ripgrep with explicit utf-8 encoding. by @Sola-ris in #1199
- fix: persist entry selection across pages and save scroll positions by @TheBobBobs in #1248
- fix: MacOS system theme fix (#999) by @terahidro2003 in #1328
- perf: Bulk insert/delete tag_entries by @TheBobBobs in #1296

### Changed

#### Internal Changes

- fix(nix): replace wrapGAppsHook with wrapGAppsHook3 by @Ambossmann in #1189
- feat: add windows runner for pytest by @Sola-ris in #1201
- chore(thumb_renderer): bump Pillow by @xarvex in #1227
- fix(nix): add requests and semver to nix package by @Ambossmann in #1265
- fix: errors in DupeFilesRegistry by @Computerdores in #1233
- fix: pyright errors in blender_renderer.py by @Computerdores in #1236

#### Translations

- **Cebuano** added by @StartsMercury
- **Chinese (Simpliflied Han Script)** updated by @ngivanyh
- **Chinese (Traditional Han Script)** updated by @ngivanyh
- **Dutch** updated by @timomen
- **French** updated by @kitsumed
- **Finnish** updated by @JonneSaloranta
- **German** updated by @Dariton4000, @HerrChaos
- **Greek** updated by @Gvolexe
- **Hungarian** updated by @smileyhead
- **Icelandic** updated by @kristinnssig
- **Italian** updated by @EdelFlosWeiss
- **Japanese** updated by wany-oh
- **Portugese (Brazil)** updated by José Victor, dmto dmto, @AsmodeumX
- **Spanish** updated by @JCC1998, @JulArr22, @r40s-0
- **Swedish** updated by @vimml
- **Tamil** updated by @TamilNeram
- **Toki Pona** updated by @Math-Bee, Star Athendwyl

---

## 9.5.6 <small>October 20th, 2025</small>

### Added

- feat: render .cb7 thumbnails. by @Sola-ris in #1118
- feat: add infinite scrolling, improve page performance by @TheBobBobs in #1119

### Fixed

- fix: process ignore patterns for wcmatch in unlinked registry by @CyanVoxel in #1124
- fix: respect trailing slash patterns in glob by @CyanVoxel in #1127
- fix: always hide duration badge on non video ext by @TheBobBobs in #1134
- fix: update entry cache when toggling tags by @TheBobBobs in #1135
- fix: use absolute path for file opener by @TheBobBobs in #1136
- fix: toggle play only with left mouse button click by @csponge in #1152
- fix: Fix searching `A AND A` returning no results by @TrigamDev in #1138
- fix: add periodic yield to save_new_files by @TheBobBobs in #1040

### Changed

#### Internal Changes

- fix: apply unwrap where necessary by @Computerdores in #1113
- fix: renderer type fixes by @Computerdores in #1114

#### Translations

- **Dutch** updated by @FlannyH
- **French** updated by @kitsumed
- **Hungarian** updated by @smileyhead
- **Italian** added and updated by @OmnipresentW
- **Japanese** updated by wany-oh
- **Norwegian Bokmål** updated by @Neemek
- **Spanish** updated by @JCC1999

---

## 9.5.5 <small>September 8th, 2025</small>

### Added

#### New Settings

- feat(ui): add thumbnail cache size setting to settings panel by @CyanVoxel in #1088
- feat: add cached thumbnail quality and resolution settings by @CyanVoxel in #1101
    - Only available by editing the `cached_thumb_quality` and `cached_thumb_resolution` options in the `settings.toml` config file
- fix: add option to use old Windows 'start' command by @CyanVoxel in #1084
    - Only available by editing the `windows_start_command` option in the `settings.toml` file
    - Fixes niche issue on Windows systems, see #1036
- translations: add Czech, Portuguese (Portugal), and Romanian to settings panel (2db8bed)

#### File Previews

- feat: render .cbr thumbnails by @Sola-ris in #1112
- feat: render .cbt thumbnails by @Sola-ris in #1116

### Fixed

- fix: JSON migration window getting stuck on finishing migration by @CyanVoxel in #1094
- fix: VTF files not rendering on Linux by @CyanVoxel in #1093
- fix: account for leading slash ignore pattern by @CyanVoxel in #1092
- fix: add option to use old Windows 'start' command by @CyanVoxel in #1084
- fix: always show first frame of video; autoplay will always play by @SumithSudheer and @CyanVoxel in #1104
- feat: read epub cover from ComicInfo.xml, if available. by @Sola-ris in #1109 and #1111
- fix: prevent mnemonic removal from removing escaped ampersands by @CyanVoxel in #1110
- fix: properly delete tag_parents row when deleting tag by @CyanVoxel in #1107

### Changed

#### Translations

- **French** updated by @kitsumed , @RustyNova016
- **Hungarian** updated by @smileyhead
- **Russian** updated by @purpletennisball
- **Spanish** updated by @danpg94
- **Toki Pona** updated by @Math-Bee

#### Internal Changes

- refactor: untangle backend and frontend files by @CyanVoxel in #1095
- refactor: fix most pyright issues in `library/alchemy/` by @CyanVoxel in #1103

---

## 9.5.4 <small>September 1st, 2025</small>

### Added

#### `.ts_ignore` File and Folder Ignore System

The previous system for ignoring file extensions has been replaced by a new `.gitignore`-style pattern matching system. This uses a `.ts_ignore` file inside your library's `.TagStudio` folder with glob-like rules to give more power options than what was previously possible. This file can be edited inside within TagStudio or externally, and rules are hot-reloaded in either case. Existing extension rules have been migrated as closely as possible to this new system. For more information on this new system, visit the "[Ignore Files](https://docs.tagstud.io/ignore/)" page on the documentation site.

<img width="764" height="677" alt="Screenshot 2025-08-22 at 14 31 15" src="https://github.com/user-attachments/assets/116d6b71-939c-4aa2-9101-6134e1c22341" />

Along with this system also comes the additional features:

- TagStudio can now traverse symlinks in your library folders
- TagStudio can now leverage [ripgrep](https://github.com/BurntSushi/ripgrep), a rust-based directory search tool, for faster library refreshing
    - ripgrep must be [installed on your system](https://docs.tagstud.io/install/#ripgrep) and able to be located by TagStudio

##### Pull Requests:

- feat: add `.ts_ignore` pattern ignoring system by @CyanVoxel in #897
- feat: replace extension exclusion system with `.ts_ignore` by @CyanVoxel in #1046

#### Library Information Window

A new "Library Information" window has been added and is accessible under the "View" window. This window includes statistics about your currently opened library, as well as convenient access to library cleanup tools. This includes a new tool to cleanup "ignored files", which are files that have been previously added to your library but now no longer meet the ignore pattern rules.

<img width="912" height="620" alt="Screenshot 2025-08-30 at 15 53 08" src="https://github.com/user-attachments/assets/a12b4a2e-8c4a-448b-9e78-d84d39b19e3e" />

##### Pull Requests:

- feat: add LibraryInfoWindow with library statistics by @CyanVoxel in #1056
- feat: add library cleanup screen and 'fix ignored files' window by @CyanVoxel in #1070

#### Other Additions

- feat: add random sorting by @TheBobBobs in #1029
- feat: add exr thumbnail support by @CyanVoxel in #1035
- feat: add thumbnail generation toggle by @ZwodahS in #1057
- feat: cli version argument by @HeikoWasTaken in #1060
- feat: add setting to select splash screen by @CyanVoxel in #1077
    - Includes a new "'95" splash screen originally intended for the [9.5.0](https://github.com/TagStudioDev/TagStudio/releases/tag/v9.5.0) release

<img width="540" height="360" alt="splash_selection_half" src="https://github.com/user-attachments/assets/3cd6562f-0eaf-420d-9d70-d10d1519da84" />

### Fixed

- fix: searching with internal tag ids ignores sorting order by @CyanVoxel in #1038
- fix: folders with names of unlinked entries are linked by @purpletennisball in #1027
- fix: parent tags in tag editor are uneditable by @purpletennisball in #1073
- feat: auto mnemonics by @Computerdores in #1082 and #1083

### Changed

#### Performance

- perf: optimize sql for or queries by @TheBobBobs in #948
- perf: Optimize db queries for preview panel by @TheBobBobs in #942
- fix: add tags to selected entries in bulk not individually by @Computerdores in #1028

#### Translations

- **Chinese** _(Traditional Han Script)_ by @tkiuvvv233
- **French** updated by @Bamowen, @kitsumed
- **German** updated by @Livesi5e
- **Hungarian** updated by @smileyhead
- **Japanese** updated by wany-oh
- **Polish** updated by @FeatherPrince
- **Portuguese** updated by @SantosSi
- **Romanian** updated by @VLTNOgithub
- **Russian** updated by @Dott-rus
- **Spanish** updated by @JCC1998
- **Swedish** updated by konto

#### Internal Changes

- feat: swap IDs in tag_parents table by @HeikoWasTaken in #998
    - fix: swap parent and child logic for TAG_CHILDREN_QUERY by @CyanVoxel in #1064
- fix(nix): fixup and rework, always use nixpkgs PySide/Qt by @xarvex in #1048
- refactor: make cache_manager thread safe by @TheBobBobs in #1039
- ci(tests): fix broken tests and add type hints by @CyanVoxel in #1062
- refactor: store DB version inside `versions` table by @CyanVoxel in #1058
- refactor: unwrap instead of assert not None by @Computerdores in #1068
- chore(thumb_renderer): prepare for pillow_heif removing AVIF support by @xarvex in #1065

---

## 9.5.3 <small>August 7th, 2025</small>

### Added

- Datetime fields by @Computerdores in #921, #946, and #926
- Add date_format and hour_format settings by @JCC1998 in #904
- Invert selection by @zfbx in #909
- Show stems for extension-less files by @CyanVoxel in #899
- Press enter when adding fields by @rsazra in #941
- Option to change tag click behavior by @Computerdores in #945
- Krita/Open Raster thumbnails by @mashed5894 in #985
- Zoom keyboard shortcuts by @purpletennisball in #956
- Clickable links in text fields by @TrigamDev in #924

### Fixed

- Restore page navigation state by @Computerdores in #933
- Proper error on unterminated quoted string by @Computerdores in #936
- Creating new tag now refreshes the menu using the current search text by @purpletennisball in #939
- Preview thumbnails don't scale as large as they could by @Computerdores in #1005
- Add Nix path to FFmpeg locations on macOS by @thibmaek in #990
- Use srctools instead of vtf2img to render vtf files by @CyanVoxel in #1014

### Changed

- Add parent tags to `folders_to_tags` macro and start tagging at root folder by @rsazra in #940
- Optimize page loading by @TheBobBobs in #954
- Add arrow icons for navigation buttons by @CyanVoxel in #1016
- Tweak media player style and behavior by @CyanVoxel in #1025

### Translations

- **Chinese** _(Simplified Han Script)_ added and updated by @tkiuvvv233, Luoyu, @ngivanyh
- **Dutch** updated by @Pheubel
- **Filipino** updated by @searinminecraft
- **French** updated by @kitsumed
- **German** updated by @Livesi5e, @Stereo157E
- **Hungarian** updated by @smileyhead
- **Japanese** updated by wany-oh
- **Norwegian Bokmål** updated by @Neemek
- **Polish** updated by @FeatherPrince
- **Russian** updated by @Dott-rus, Utof, @maximmax42
- **Spanish** updated by @JCC1998, Joan, Sunny, @danpg94
- **Tamil** updated by @TamilNeram
- **Toki Pona** updated by @Math-Bee
- **Viossa** updated by @Nginearing

### Internal Changes

- refactor: type fixes and minor improvements to preview_thumb.py by @VasigaranAndAngel in #906
- fix(test): Fix tests to pass on windows without disrupting other platforms by @zfbx in #903
- chore(pyproject): version bumping/relaxing by @xarvex in #886
- fix: tests were overwriting the settings.toml by @Computerdores in #928
- fix(nix/package): override PySide6 if later version is being used by @xarvex in #917
- refactor: split QtDriver into View and Controller to follow MVC model by @Computerdores in #935
- refactor: resource_manager.py by @VasigaranAndAngel in #958
- Type fixes to folders_to_tags.py, collage_icon.py and item_thumb.py by @VasigaranAndAngel in #959
- Type fixes to preview_panel.py, progress.py, tag.py and tag_box.py by @VasigaranAndAngel in #961
- Type improvements to landing.py and panel.py by @VasigaranAndAngel in #960
- refactor(preview_panel): mvc split by @Computerdores in #952
- refactor(preview_thumb): mvc split by @Computerdores in #978
- refactor: type improvements for main_window.py by @VasigaranAndAngel in #957
- fix(library): get_tag_by_name by @Computerdores in #1006
- fix: ensure initial browsing state uses UI values by @CyanVoxel in #1008
- refactor(tag_box): mvc split by @Computerdores in #1003
- fix(ui): hide empty ProgressWidget cancel button by @CyanVoxel in #1011
- fix(ui): fix audio waveform generation on numpy 2.3 by @CyanVoxel in #1013
- refactor: replace remaining instances of logging with structlog by @CyanVoxel in #1012
- fix: don't fail when posix env var is not present by @Computerdores in #1018
- fix(ui): show correct thumb labels by @CyanVoxel in #1010

### Documentation

- Update CHANGELOG.md by @Math-Bee in #914
- Add QT MVC structure to style guide by @Computerdores in #950
- Fix wrong date on Changelog by @ugurozturk in #966

---

## 9.5.2 <small>March 31st, 2025</small>

### Added

#### Search

- feat(ui): add setting to not display full filepaths by @HermanKassler in #841
- feat: add filename and path sorting by @Computerdores in #842

#### Settings

- feat: new settings menu + settings backend by @Computerdores in #859

#### UI

- feat(ui): merge media controls by @csponge in #805
    - fix: Remove border from video preview top and left by @zfbx in #900
- feat(ui): add more default icons and file type equivalencies by @CyanVoxel in #882
- ui: recent libraries list improvements by @CyanVoxel in #881

#### Misc

- feat: provide a .desktop file by @xarvex in #870

### Fixed

- fix: catch NotImplementedError for Float16 JPEG-XL files by @CyanVoxel in #849
- fix(nix/package): account for GTK platform by @xarvex in #868
- fix: do not set palette for Linux-like systems that offer theming by @xarvex in #869
- fix(flake): remove pinned input, only consume in Nix shell by @xarvex in #872
- fix: stop ffmpeg cmd windows, refactor ffmpeg_checker by @CyanVoxel in #855
- fix: hide mnemonics on macOS by @CyanVoxel in #856
- fix: use UNION instead of UNION ALL by @CyanVoxel in #877
- fix: remove unescaped ampersand from "about.description" by @CyanVoxel in #885
- fix(ui): display 0 frame webp files in preview panel by @CyanVoxel in 64dc88afa90bb11f3c9b74a2522f947370ce21db
- fix: close pdf file object in thumb renderer by @Computerdores in #893
- perf: improve responsiveness of GIF entries by @Computerdores in #894
- fix(ui): seamlessly loop videos by @CyanVoxel in #902

### Internal Changes

- refactor!: change layout; import and build change by @xarvex and @CyanVoxel in #844
- fix: log all problems in translation test by @Computerdores in #839
- refactor: split translation keys for about screen by @CyanVoxel in #845
- feat(ci): development tooling refresh and split documentation by @xarvex in #867
- refactor: type hints and improvements in file_opener.py by @VasigaranAndAngel in #876
- build: update spec file to use proper pathex and datas paths by @Leonard2 in #895
- refactor: fix various missing and broken type hints@VasigaranAndAngel in #901
- refactor: fix type hints and overrides in flowlayout.py by @VasigaranAndAngel in #880

### Documentation

- docs: fix typos and grammar by @Gawidev in #879
- docs: update `ThumbRenderer` source by @emmanuel-ferdman in #896

### Translations

- **Filipino** updated by @searinminecraft
- **French** updated by @kitsumed
- **German** updated by @DontBlameMe99, @Computerdores
- **Hungarian** updated by Szíjártó Levente Pál
- **Japanese** added by @needledetector
- **Portuguese** _(Brazil)_ updated by @viniciushelder
- **Russian** updated by werdi, @Dott-rus
- **Spanish** updated by Joan, @Nginearing
- **Tamil** updated by @TamilNeram
- **Toki Pona** updated by @Math-Bee
- **Turkish** updated by @Nyghl

---

## 9.5.1 <small>March 6th, 2025</small>

### Fixed

- Fixed translations crashing the program and preventing it from being reopened (#827)
    - fix: restore `translate_formatted()` method as `format()` by @CyanVoxel in #830
    - tests: add tests for translations by @Computerdores in #833
    - fix(translations): fix invalid placeholders by @CyanVoxel in #835
- Removed empty parentheses from the "About" screen title
    - fix: separate about screen title from translations by @CyanVoxel in #836

### Translations

- **French** updated by @alessdangelo, @Bamowen, @kitsumed
- **German** updated by @Thesacraft
- **Portuguese** _(Brazil)_ updated by @viniciushelder
- **Russian** updated by werdei
- **Spanish** updated by @JCC1998

### Documentation

- docs: fix category typo by @salem404 in #834

---

## 9.5.0 <small>March 3rd, 2025</small>

<p align="center">
    <img width="480" alt="TagStudio 9.5 Banner" src="https://github.com/user-attachments/assets/858f1494-216f-4521-aefe-d0aa4f754b9e" />
</p>

### Added

#### Overhauled Search Engine

##### Boolean Operators

- feat: implement query language by @Computerdores in #606
- feat: optimize AND queries by @Computerdores in #679

##### Filetype, Mediatype, and Glob Path + Smartcase Searches

- fix: remove wildcard requirement for tags by @Tyrannicodin in #481
- feat: add filetype and mediatype searches by @python357-1 in #575
- feat: make path search use globs by @python357-1 in #582
- feat: implement search equivalence of "jpg" and "jpeg" filetypes by @Computerdores in #649
- feat: add smartcase and globless path searches by @CyanVoxel in #743

##### Sortable Results

- feat: sort by "date added" in library by @Computerdores in #674

##### Autocomplete

- feat: add autocomplete for search engine by @python357-1 in #586

#### Replaced "Tag Fields" with Tag Categories

Instead of tags needing to be added to a tag field type such as "Meta Tags", "Content Tags", or just the "Tags" field, tags are now added directly to file entries with no intermediary step. While tag field types offered a way to further organize tags, it was cumbersome, inflexible, and simply not fully fleshed out. Tag Categories offer all of the previous (intentional) functionality while greatly increasing the ease of use and customization.

- feat!: tag categories by @CyanVoxel in #655

<img width="200" alt="Screenshot 2025-01-04 at 04 23 43" src="https://github.com/user-attachments/assets/0b92eca5-db8f-4e3e-954b-1b4f3795f073" />

#### Thumbnails and File Previews

##### New Thumbnail Support

- feat: add svg thumbnail support (port #442) by @Tyrannicodin and @CyanVoxel in #540
- feat: add pdf thumbnail support (port #378) by @Heiholf and @CyanVoxel in #543
- feat: add ePub thumbnail support (port #387) by @Heiholf and @CyanVoxel in #539
- feat: add OpenDocument thumbnail support (port #366) by @Joshua-Beatty and @CyanVoxel in #545
- feat: add JXL thumbnail and animated APNG + WEBP support (port #344 and partially port #357) by @BPplays and @CyanVoxel in #549
    - fix: catch ImportError for pillow_jxl module by @CyanVoxel in a2f9685bc0d744ea6f5334c6d2926aad3f6d375a

##### Audio Playback

- feat: audio playback by @csponge in #576
    - feat(ui): add audio volume slider by @SkeleyM in #691

##### Thumbnail Caching

- feat(ui): add thumbnail caching by @CyanVoxel in #694

#### Tags

##### Delete Tags _(Finally!)_

- feat: remove and create tags from tag database panel by @DandyDev01 in #569

##### Custom User-Created Tag Colors

Create your own custom tag colors via the new Tag Color Manager! Tag colors are assigned a namespace (group) and include a name, primary color, and optional secondary color. By default the secondary color is used for the tag text color, but this can also be toggled to apply to the border color as well!

- feat(ui)!: user-created tag colors by @CyanVoxel in #801

<img width="300" src="https://github.com/user-attachments/assets/b591f1fe-1c44-4d82-b6e5-d166590aeab1" />
<img width="500" src="https://github.com/user-attachments/assets/96e81b08-6993-4a5e-96d0-3b05b50fbe44" />

##### New Tag Colors + UI

- feat: expanded tag color system by @CyanVoxel in #709
- fix(ui): use correct pink tag color by @CyanVoxel in 431efe4fe93213141c763e59ca9887215766fd42
- fix(ui): use consistent tag outline colors by @CyanVoxel in 020a73d095c74283d6c80426d3c3db8874409952

<img width="250" alt="Screenshot 2025-01-04 at 04 23 43" src="https://github.com/user-attachments/assets/c8f82d89-ad7e-4be6-830e-b91cdc58e4c6" />

##### New Tag Alias UI

- fix: preview panel aliases not staying up to date with database by @DandyDev01 in #641
- fix: subtags/parent tags & aliases update the UI for building a tag by @DandyDev01 in #534

#### Translations

TagStudio now has official translation support! Head to the new settings panel and select from one of the initial languages included. Note that many languages currently have incomplete translations.

Translation hosting generously provided by [Weblate](https://weblate.org/en/). Check out our [project page](https://hosted.weblate.org/projects/tagstudio/) to help translate TagStudio! Thank you to everyone who's helped contribute to the translations so far!

- translations: add string tokens for en.json by @Bamowen in #507
- feat: translations by @Computerdores in #662
- feat(ui): add language setting by @CyanVoxel in #803

Initial Languages:

- **Chinese** _(Traditional Han Script)_ by @brisu
- **Dutch** by @Pheubel
- **Filipino** by @searinminecraft
- **French** by @Bamowen, @alessdangelo, @kitsumed, Obscaeris
- **German** by @Ryussei, @Computerdores, Aaron M, @JoeJoeTV, @Kurty00
- **Hungarian** by @smileyhead
- **Norwegian Bokmål** by @comradekingu
- **Polish** by Anonymous
- **Portuguese** _(Brazil)_ by @LoboMetalurgico, @SpaceFox1, @DaviMarquezeli, @viniciushelder, Alexander Lennart Formiga Johnsson
- **Russian** by @The-Stolas
- **Spanish** by @gallegonovato, @Nginearing, @noceno
- **Swedish** by @adampawelec, @mashed5894
- **Tamil** by @VasigaranAndAngel
- **Toki Pona** by @goldstargloww
- **Turkish** by @Nyghl

#### Miscellaneous

- feat: about section by @mashed5894 in #712
- feat(ui): add configurable splash screens by @CyanVoxel in #703
- feat(ui): show filenames in thumbnail grid by @CyanVoxel in #633
- feat(about): clickable links to docs/discord/etc in about modal by @SkeleyM in #799

### Fixed

- fix(ui): display all tags in panel during empty search by @samuellieberman in #328
- fix: avoid `KeyError` in `add_folders_to_tree()` (fix #346) by @CyanVoxel in #347
- fix: error on closing library by @yedpodtrzitko in #484
- fix: resolution info #550 by @Roc25 in #551
- fix: remove queued thumnail jobs when closing library by @yedpodtrzitko in #583
- fix: use absolute ffprobe path on macos (Fix #511) by @CyanVoxel in #629
- fix(ui): prevent duplicate parent tags in UI by @SkeleyM in #665
- fix: fix -o flag not working if path has whitespace around it by @python357-1 in #670
- fix: better file opening compatibility with non-ascii filenames by @SkeleyM in #667
- fix: restore environment before launching external programs by @mashed5894 in #707
- fix: have pydub use known ffmpeg + ffprobe locations by @CyanVoxel in #724
- fix: add ".DS_Store" to `GLOBAL_IGNORE_SET` by @CyanVoxel in b72a2f233141db4db6aa6be8796b626ebd3f0756
- fix: don't add ".\_" files to libraries by @CyanVoxel in eb1f634d386cd8a5ecee1e6ff6a0b7d8811550fa

### Changed

#### SQLite Save File Format

This was the main focus of this update, and where the majority of development time and resources have been spent since v9.4. These changes include everything that was done to migrate from the JSON format to SQLite starting from the initial SQLite PR, while re-implementing every feature from v9.4 as the initial SQLite PR was based on v9.3.x at the time.

- refactor!: use SQLite and SQLAlchemy for database backend by @yedpodtrzitko in #332
- feat: make search results more ergonomic by @yedpodtrzitko in #498
- feat: store `Entry` suffix separately by @yedpodtrzitko in #503
- feat: port thumbnail (#390) and related features to v9.5 by @CyanVoxel in #522
- fix: don't check db version with new library by @yedpodtrzitko in #536
- fix(ui): update ui when removing fields by @DandyDev01 in #560
- feat(parity): backend for aliases and parent tags by @DandyDev01 in #596
- fix: "open in explorer" opens correct folder by @KirilBourakov in #603
- fix: ui/ux parity fixes for thumbnails and files by @CyanVoxel in #608
- feat(parity): migrate json libraries to sqlite by @CyanVoxel in #604
- fix: clear all setting values when opening a library by @VasigaranAndAngel in #622
- fix: remove/rework windows path tests by @VasigaranAndAngel in #625
- fix: add check to see if library is loaded in filter_items by @Roc25 in #547
- fix: multiple macro errors by @Computerdores in #612
- fix: don't allow blank tag alias values in db by @CyanVoxel in #628
- feat: Reimplement drag drop files on sql migration by @seakrueger in #528
- fix: stop sqlite db from being updated while running tests by @python357-1 in #648
- fix: enter/return adds top result tag by @SkeleyM in #651
- fix: show correct unlinked files count by @SkeleyM in #653
- feat: implement parent tag search by @Computerdores in #673
- fix: only close add tag menu with no search by @SkeleyM in #685
- fix: drag and drop no longer resets by @SkeleyM in #710
- feat(ui): port "create and add tag" to main branch by @SkeleyM in #711
- fix: don't add default title field, use proper phrasing for adding files by @CyanVoxel in #701
- fix: preview panel + main window fixes and optimizations by @CyanVoxel in #700
- fix: sort tag results by @mashed5894 in #721
- fix: restore opening last library on startup by @SkeleyM in #729
- fix(ui): don't always create tag on enter by @SkeleyM in #731
- fix: use tag aliases in tag search by @CyanVoxel in #726
- fix: keep initial id order in `get_entries_full()` by @CyanVoxel in #736
- fix: always catch db mismatch by @CyanVoxel in #738
- fix: relink unlinked entry to existing entry without sql error by @mashed5894 in #730
- fix: refactor and fix bugs with missing_files.py by @CyanVoxel in #739
- fix: dragging files references correct entry IDs @CyanVoxel in 44ff17c0b3f05570e356c112f005dbc14c7cc05d
- ui: port splash screen from Alpha-v9.4 by @CyanVoxel in af760ee61a523c84bab0fb03a68d7465866d0e05
- fix: tags created from tag database now add aliases by @CyanVoxel in 2903dd22c45c02498687073d075bb88886de6b62
- fix: check for tag name parity during JSON migration by @CyanVoxel in #748
- feat(ui): re-implement tag display names on sql by @CyanVoxel in #747
- fix(ui): restore Windows accent color on PySide 6.8.0.1 by @CyanVoxel in #755
- fix(ui): (mostly) fix right-click search option on tags by @CyanVoxel in #756
- feat: copy/paste fields and tags by @mashed5894 in #722
- perf: optimize query methods and reduce preview panel updates by @CyanVoxel in #794
- feat: port file trashing (#409) to v9.5 by @CyanVoxel in #792
- fix: prevent future library versions from being opened by @CyanVoxel in bcf3b2f96bc8b876ca4b0c1d1882ce14a190f249

#### UI/UX

- feat(ui): pre-select default tag name in `BuildTagPanel` by @Cool-Game-Dev in #592
- feat(ui): keyboard navigation for editing tags by @Computerdores in #407
- feat(ui): use tag query as default new tag name by @CyanVoxel in 29c0dfdb2d88e8f473e27c7f1fe7ede6e5bd0feb
- feat(ui): shortcut to add tags to selected entries; change click behavior of tags to edit by @CyanVoxel in #749
- fix(ui): use consistent dark mode colors for all systems by @CyanVoxel in #752
- fix(ui): use camera white balance for raw images by @CyanVoxel in 6ee5304b52f217af0f5df543fcb389649203d6b2
- Mixed field editing has been limited due to various bugs in both the JSON and SQL implementations. This will be re-implemented in a future release.
- fix(ui): improve tagging ux by @CyanVoxel in #633
- fix(ui): hide library actions when no library is open by @CyanVoxel in #787
- refactor(ui): recycle tag list in TagSearchPanel by @CyanVoxel in #788
    - feat(ui): add tag view limit dropdown
- fix(ui): expand usage of esc and enter for modals by @CyanVoxel in #793

#### Performance

- feat: improve performance of "Delete Missing Entries" by @Toby222 and @Computerdores in #696

#### Internal Changes

- refactor: combine open launch args by @UnusualEgg in #364
- feat: add date_created, date_modified, and date_added columns to entries table by @CyanVoxel in #740

---

## 9.5.0-pr4 <small>February 17th, 2025</small>

### Added

#### Custom User-Created Tag Colors (@CyanVoxel in #801)

Create your own custom tag colors via the new Tag Color Manager! Tag colors are assigned a namespace (group) and include a name, primary color, and optional secondary color. By default the secondary color is used for the tag text color, but this can also be toggled to apply to the border color as well!

<img width="300" src="https://github.com/user-attachments/assets/b591f1fe-1c44-4d82-b6e5-d166590aeab1" />
<img width="500" src="https://github.com/user-attachments/assets/96e81b08-6993-4a5e-96d0-3b05b50fbe44" />

#### Translations

TagStudio now has official translation support! Head to the new settings panel and select from one of the initial languages included. Note that many languages currently have incomplete translations.

Translation hosting generously provided by [Weblate](https://weblate.org/en/). Check out our [project page](https://hosted.weblate.org/projects/tagstudio/) to help translate TagStudio! Thank you to everyone who's helped contribute to the translations so far!

- translations: add string tokens for en.json by @Bamowen in #507
- feat: translations by @Computerdores in #662
- feat(ui): add language setting by @CyanVoxel in #803

Initial Languages:

- Chinese (Traditional) (68%)
    - @brisu
- Dutch (35%)
    - @Pheubel
- Filipino (15%)
    - @searinminecraft
- French (89%)
    - @Bamowen, @alessdangelo, @kitsumed, Obscaeris
- German (73%)
    - @Ryussei, @Computerdores, Aaron M
- Hungarian (89%)
    - @smileyhead
- Norwegian Bokmål (16%)
    - @comradekingu
- Polish (76%)
    - Anonymous
- Portuguese (Brazil) (22%)
    - @LoboMetalurgico, @SpaceFox1
- Russian (22%)
    - @The-Stolas
- Spanish (46%)
    - @gallegonovato, @Nginearing, @noceno
- Swedish (24%)
    - @adampawelec, @mashed5894
- Tamil (22%)
    - @VasigaranAndAngel
- Toki Pona (32%)
    - @goldstargloww
- Turkish (22%)
    - @Nyghl

### Fixed

- feat(about): clickable links to docs/discord/etc in about modal by @SkeleyM in #799

### Internal Changes

This release increases the internal `DB_VERSION` to 8. Libraries created with this version of TagStudio can still be opened in earlier v9.5.0 pre-release versions, however the behavior of custom color borders will not be identical to the behavior in this PR. Otherwise it should still be possible to use any custom colors created in this version in these earlier pre-releases (but not really recommended).

---

## 9.5.0-pr3 <small>February 10th, 2025</small>

### Added

##### #743 by @CyanVoxel

Added "Smartcase" and Globless Path Search

- `path: temp`: Returns all paths that have "temp" **(Case insensitive)** somewhere in the name.
- `path: Temp`: Returns all paths that have "Temp" **(Case sensitive)** somewhere in the name.

Glob Patterns w/ Smartcase

- `path: *temp*`: Returns all paths that have "temp" **(Case insensitive)** somewhere in the name.
- `path: *Temp*`: Returns all paths that have "Temp" **(Case sensitive)** somewhere in the name.
- `path: temp*`: Returns all paths that start with "temp" **(Case insensitive)** somewhere in the name.
- `path: Temp*`: Returns all paths that start with "Temp" **(Case sensitive)** somewhere in the name.
- `path: *temp`: Returns all paths that end with "temp" **(Case insensitive)** somewhere in the name.
- `path: *TEmP`: Returns all paths that end with "TEmP" **(Case sensitive)** somewhere in the name.

##### #788 by @CyanVoxel

- Added a "View Limit" dropdown to tag search boxes to limit the number of on-screen tags. Previously this limit was hardcoded to 100, but now options range from 25 to unlimited.
  <img width="350" src="https://github.com/user-attachments/assets/7f7da065-888d-4fe5-a4e7-f99447bcce98" />

### Changed

- fix(ui): expand usage of esc and enter for modals by @CyanVoxel in #793
- perf: optimize query methods and reduce preview panel updates by @CyanVoxel in #794

##### #788 by @CyanVoxel

- Improved performance of tag search boxes, including the tag manager

### Fixed

- fix(ui): hide library actions when no library is open by @CyanVoxel in #787
- feat: port file trashing (#409) to v9.5 by @CyanVoxel in #792

### Docs

- Added references to alternative POSIX shells, as well as pyenv to CONTRIBUTING.md by @ChloeZamorano in #791

---

## 9.5.0-pr2 <small>February 3rd, 2025</small>

### Added

##### #784 by @CyanVoxel

- Add Ctrl+M shortcut to open the "Tag Manager"

### Fixed

- fix: don't wrap field names too early by @CyanVoxel in 2215403201e3b416a43ead0a322688180af6d71b and 90a826d12804b3386a0b9003abb20f23f88ab3be
- fix: save all tag attributes from "Create & Add" modal by @SkeleyM in #762
- fix: allow tag names with colons in search by @SkeleyM in #765
- fix: catch `ParsingError` by @CyanVoxel in #779
- fix: patch incorrect description type & invalid disambiguation_id refs by @CyanVoxel in #782

##### #784 by @CyanVoxel

- Reset tag search box and focus each time a tag search panel is opened
- Include tag parents in tag search results (v9.4 parity)
- Lowercase tag names now get properly sorted with uppercase ones
- Don't include tag display names in "closeness" factor when searching
- Escape "&" characters inside tag names so Qt doesn't treat them as mnemonics
- Set minimum tag width
- Fix "Add Tags" panel missing its window title when accessing from the keyboard shortcut

### Changed

##### #784 by @CyanVoxel

- The "use for disambiguation" button has been moved to the right-hand side of parent tags in order to prevent accidental clicks involving the left-hand "remove tag" button
- Add "Create & Add" button to the bottom of all non-whitespace searches, even if they return some tags
- The awkward "+" button next to tags in the "Add Tags" panel has been removed in favor of clicking on tags themselves
- Improved visual feedback for highlighting, keyboard focusing, and clicking tags
- The clickable area of the "-" button on tags has been increased and has visual feedback when you hover and click it
- You can now tab into the tag search list and add tags with a spacebar press (previously possible but very janky)
- In tag search panels, pressing the Esc key will return your focus to the search bar and highlight your previous query. If the search box is already highlighted, pressing Esc will close the modal
- In modals such as the "Add Tag" and "Edit Tag" panels, pressing Esc will cancel the operation and close the modal

### Internal Changes

- refactor: wrap migration_iterator lambda in a try/except block by @CyanVoxel in #773

### Docs

- docs: update field and library pages by @CyanVoxel in f5ff4d78c1ad53134e9c64698886aee68c0f1dc1
- docs: add information about "tag manager" by @CyanVoxel in 9bdbafa40c4274922f6533b5b5fcee9a4fe43030
- docs: add note about glob searching in the readme by @CyanVoxel in 6e402ac34d2d60e71fbd36ad234fe3914d5eb8e0
- docs: add library_search page by @CyanVoxel in 5be7dfc314b21042c18b2f08893f2b452d12394a
- docs: docs: add more links to index.md by @CyanVoxel in d7958892b7762586837204d686a6a2a993e3c26e
- docs: fix typo for "category" in usage.md by @pinheadtf2 in #760
- fix(docs): fix screenshot sometimes not rendering by @SkeleyM in #775

---

## 9.5.0-pr1 <small>January 31st, 2025</small>

### Added

#### Overhauled Search Engine

##### Boolean Operators

- feat: implement query language by @Computerdores in #606
- feat: optimize AND queries by @Computerdores in #679

##### Filetype, Mediatype, and Glob Path Searches

- fix: remove wildcard requirement for tags by @Tyrannicodin in #481
- feat: add filetype and mediatype searches by @python357-1 in #575
- feat: make path search use globs by @python357-1 in #582
- feat: implement search equivalence of "jpg" and "jpeg" filetypes by @Computerdores in #649

##### Sortable Results

- feat: sort by "date added" in library by @Computerdores in #674

##### Autocomplete

- feat: add autocomplete for search engine by @python357-1 in #586

#### Replaced "Tag Fields" with Tag Categories

Instead of tags needing to be added to a tag field type such as "Meta Tags", "Content Tags", or just the "Tags" field, tags are now added directly to file entries with no intermediary step. While tag field types offered a way to further organize tags, it was cumbersome, inflexible, and simply not fully fleshed out. Tag Categories offer all of the previous (intentional) functionality while greatly increasing the ease of use and customization.

- feat!: tag categories by @CyanVoxel in #655

#### Thumbnails and File Previews

##### New Thumbnail Support

- feat: add svg thumbnail support (port #442) by @Tyrannicodin and @CyanVoxel in #540
- feat: add pdf thumbnail support (port #378) by @Heiholf and @CyanVoxel in #543
- feat: add ePub thumbnail support (port #387) by @Heiholf and @CyanVoxel in #539
- feat: add OpenDocument thumbnail support (port #366) by @Joshua-Beatty and @CyanVoxel in #545
- feat: add JXL thumbnail and animated APNG + WEBP support (port #344 and partially port #357) by @BPplays and @CyanVoxel in #549
    - fix: catch ImportError for pillow_jxl module by @CyanVoxel in a2f9685bc0d744ea6f5334c6d2926aad3f6d375a

##### Audio Playback

- feat: audio playback by @csponge in #576
    - feat(ui): add audio volume slider by @SkeleyM in #691

##### Thumbnail Caching

- feat(ui): add thumbnail caching by @CyanVoxel in #694

#### Tags

##### Delete Tags _(Finally!)_

- feat: remove and create tags from tag database panel by @DandyDev01 in #569

##### New Tag Colors + UI

- feat: expanded tag color system by @CyanVoxel in #709
- fix(ui): use correct pink tag color by @CyanVoxel in 431efe4fe93213141c763e59ca9887215766fd42
- fix(ui): use consistent tag outline colors by @CyanVoxel in 020a73d095c74283d6c80426d3c3db8874409952

##### New Tag Alias UI

- fix: preview panel aliases not staying up to date with database by @DandyDev01 in #641
- fix: subtags/parent tags & aliases update the UI for building a tag by @DandyDev01 in #534

#### Miscellaneous

- feat: about section by @mashed5894 in #712
- feat(ui): add configurable splash screens by @CyanVoxel in #703
- feat(ui): show filenames in thumbnail grid by @CyanVoxel in #633

### Fixed

- fix(ui): display all tags in panel during empty search by @samuellieberman in #328
- fix: avoid `KeyError` in `add_folders_to_tree()` (fix #346) by @CyanVoxel in #347
- fix: error on closing library by @yedpodtrzitko in #484
- fix: resolution info #550 by @Roc25 in #551
- fix: remove queued thumnail jobs when closing library by @yedpodtrzitko in #583
- fix: use absolute ffprobe path on macos (fix #511) by @CyanVoxel in #629
- fix(ui): prevent duplicate parent tags in UI by @SkeleyM in #665
- fix: fix -o flag not working if path has whitespace around it by @python357-1 in #670
- fix: better file opening compatibility with non-ascii filenames by @SkeleyM in #667
- fix: restore environment before launching external programs by @mashed5894 in #707
- fix: have pydub use known ffmpeg + ffprobe locations by @CyanVoxel in #724
- fix: add ".DS_Store" to `GLOBAL_IGNORE_SET` by @CyanVoxel in b72a2f233141db4db6aa6be8796b626ebd3f0756
- fix: don't add ".\_" files to libraries by @CyanVoxel in eb1f634d386cd8a5ecee1e6ff6a0b7d8811550fa

### Changed

#### SQLite Save File Format

This was the main focus of this update, and where the majority of development time and resources have been spent since v9.4. These changes include everything that was done to migrate from the JSON format to SQLite starting from the initial SQLite PR, while re-implementing every feature from v9.4 as the initial SQLite PR was based on v9.3.x at the time.

- refactor!: use SQLite and SQLAlchemy for database backend by @yedpodtrzitko in #332
- feat: make search results more ergonomic by @yedpodtrzitko in #498
- feat: store `Entry` suffix separately by @yedpodtrzitko in #503
- feat: port thumbnail (#390) and related features to v9.5 by @CyanVoxel in #522
- fix: don't check db version with new library by @yedpodtrzitko in #536
- fix(ui): update ui when removing fields by @DandyDev01 in #560
- feat(parity): backend for aliases and parent tags by @DandyDev01 in #596
- fix: "open in explorer" opens correct folder by @KirilBourakov in #603
- fix: ui/ux parity fixes for thumbnails and files by @CyanVoxel in #608
- feat(parity): migrate json libraries to sqlite by @CyanVoxel in #604
- fix: clear all setting values when opening a library by @VasigaranAndAngel in #622
- fix: remove/rework windows path tests by @VasigaranAndAngel in #625
- fix: add check to see if library is loaded in filter_items by @Roc25 in #547
- fix: multiple macro errors by @Computerdores in #612
- fix: don't allow blank tag alias values in db by @CyanVoxel in #628
- feat: Reimplement drag drop files on sql migration by @seakrueger in #528
- fix: stop sqlite db from being updated while running tests by @python357-1 in #648
- fix: enter/return adds top result tag by @SkeleyM in #651
- fix: show correct unlinked files count by @SkeleyM in #653
- feat: implement parent tag search by @Computerdores in #673
- fix: only close add tag menu with no search by @SkeleyM in #685
- fix: drag and drop no longer resets by @SkeleyM in #710
- feat(ui): port "create and add tag" to main branch by @SkeleyM in #711
- fix: don't add default title field, use proper phrasing for adding files by @CyanVoxel in #701
- fix: preview panel + main window fixes and optimizations by @CyanVoxel in #700
- fix: sort tag results by @mashed5894 in #721
- fix: restore opening last library on startup by @SkeleyM in #729
- fix(ui): don't always create tag on enter by @SkeleyM in #731
- fix: use tag aliases in tag search by @CyanVoxel in #726
- fix: keep initial id order in `get_entries_full()` by @CyanVoxel in #736
- fix: always catch db mismatch by @CyanVoxel in #738
- fix: relink unlinked entry to existing entry without sql error by @mashed5894 in #730
- fix: refactor and fix bugs with missing_files.py by @CyanVoxel in #739
- fix: dragging files references correct entry IDs @CyanVoxel in 44ff17c0b3f05570e356c112f005dbc14c7cc05d
- ui: port splash screen from Alpha-v9.4 by @CyanVoxel in af760ee61a523c84bab0fb03a68d7465866d0e05
- fix: tags created from tag database now add aliases by @CyanVoxel in 2903dd22c45c02498687073d075bb88886de6b62
- fix: check for tag name parity during JSON migration by @CyanVoxel in #748
- feat(ui): re-implement tag display names on sql by @CyanVoxel in #747
- fix(ui): restore Windows accent color on PySide 6.8.0.1 by @CyanVoxel in #755
- fix(ui): (mostly) fix right-click search option on tags by @CyanVoxel in #756
- feat: copy/paste fields and tags by @mashed5894 in #722

#### UI/UX

- feat(ui): pre-select default tag name in `BuildTagPanel` by @Cool-Game-Dev in #592
- feat(ui): keyboard navigation for editing tags by @Computerdores in #407
- feat(ui): use tag query as default new tag name by @CyanVoxel in 29c0dfdb2d88e8f473e27c7f1fe7ede6e5bd0feb
- feat(ui): shortcut to add tags to selected entries; change click behavior of tags to edit by @CyanVoxel in #749
- fix(ui): use consistent dark mode colors for all systems by @CyanVoxel in #752
- fix(ui): use camera white balance for raw images by @CyanVoxel in 6ee5304b52f217af0f5df543fcb389649203d6b2
- Mixed field editing has been limited due to various bugs in both the JSON and SQL implementations. This will be re-implemented in a future release.

#### Performance

- feat: improve performance of "Delete Missing Entries" by @Toby222 and @Computerdores in #696

#### Internal Changes

- refactor: combine open launch args by @UnusualEgg in #364
- feat: add date_created, date_modified, and date_added columns to entries table by @CyanVoxel in #740

---

## 9.4.2 <small>December 1st, 2024</small>

### Added/Fixed

- Create auto-backup of library for use in save failures (fix #343) by @CyanVoxel in #554

---

## 9.4.1 <small>September 13th, 2024</small>

### Added

- Warn user if FFmpeg is not installed
- Support for `.raf` and `.orf` raw image thumbnails and previews

### Fixed

- Use `birthtime` for file creation time on Mac & Windows
- Use audio icon fallback when FFmpeg is not detected
- Retain search query upon directory refresh

### Changed

- Significantly improve file re-scanning performance

---

## 9.4.0 <small>September 3rd, 2024</small>

### Added

- Copy and paste fields
- Add multiple fields at once
- Drag and drop files in/out of the program
    - Files can be shared by dragging them from the thumbnail grid to other programs
    - Files can be added to library folder by dragging them into the program
- Manage Python virtual environment in Nix flake
- Ability to create tag when adding tags
- Blender preview thumbnail support
- File deletion/trashing
    - Added right-click option on thumbnails and preview panel to delete files
    - Added Edit Menu option for deleting files
    - Added <kbd>Delete</kbd> key shortcut for deleting files
- Font preview thumbnail support
    - Short "Aa" previews for thumbnails
    - Full alphabet preview for the preview pane
- Sort tags by alphabetical/color
- File explorer action follows OS naming
- Preview Source Engine files
- Expanded thumbnail and preview features
    - Add album cover art thumbnails
    - Add audio waveform thumbnails for audio files without embedded cover art
    - Add new default file thumbnails, both for generic and specific file types
    - Change the unlinked file icon to better convey its meaning
    - Add dropdown for different thumbnail sizes
- Show File Creation and Modified dates; Restyle file path label

### Fixed

- Backslashes in f-string on file dupe widget
- Tags not shown when none searched
- Avoid error from eagerly grabbing data values
- Correct behavior for tag search options
- Load Gallery-DL sidecar files correctly
- Correct duplicate file matching
- GPU hardware acceleration in Nix flake
- Suppress command prompt windows for FFmpeg in builds

### Internal Changes

- Move type constants to media classes
- Combine open launch arguments
- Revamp Nix flake with devenv/direnv in cb4798b
- Remove impurity of Nix flake when used with direnv in bc38e56

## 9.3.2 <small>July 18th, 2024</small>

### Fixed

- Fix signal log warning
- Fix "Folders to Tags" feature
- Fix search ignoring case of extension list

### Internal Changes

- Add tests into CI by
- Create testing library files ad-hoc
- Refactoring: centralize field IDs
- Update to pyside6 version 6.7.1

---

## 9.3.1 <small>June 13th, 2024</small>

### Fixed

- Separately pin QT nixpkg version
- Bugfix for #252, don't attempt to read video file if invalid or 0 frames long
- Toggle Mouse Event Transparency on ItemThumbs
- Refactor `video_player.py`

---

## 9.3.0 <small>June 8th, 2024</small>

### Added

- Added playback previews for video files
- Added Boolean "and/or" search mode selection
- Added ability to scan and fix duplicate entries (not to be confused with duplicate files) from the "Fix Unlinked Entries" menu
- Added “Select All” (<kbd>Ctrl</kbd>+<kbd>A</kbd> / <kbd>⌘ Command</kbd>+<kbd>A</kbd>) hotkey for the library grid view
- Added "Clear Selection" hotkey (<kbd>Esc</kbd>) for the library grid view
- Added the ability to invert the file extension inclusion list into an exclusion list
- Added default landing page when no library is open

### Fixed

- TagStudio will no longer attempt to or allow you to reopen a library from a missing location
- Fixed `PermissionError` when attempting to access files with a higher permission level upon scanning the library directory
- Fixed RAW image previews sometimes not loadingand
- Fixed most non-UTF-8 encoded text files from not being able to be previewed
- Fixed "Refresh Directories"/"Fix Unlinked Entries" creating duplicate entries
- Other miscellaneous fixes

### Changed

- Renamed "Subtags" to "Parent Tags" to help better describe their function
- Increased number of tags shown by default in the "Add Tag" modal from 29 to 100
- Documentation is now split into individual linked files and updated to include future features
- Replaced use of `os.path` with `pathlib`
- `.cr2` files are now included in the list of RAW image file types
- Minimum supported macOS version raised to 12.0

---

## 9.2.1 <small>May 23rd, 2024</small>

### Added

- Basic thumbnail/preview support for RAW images (currently `.raw`, `.dng`, `.rw2`, `.nef`, `.arw`, `.crw`, `.cr3`)
    - NOTE: These previews are currently slow to load given the nature of rendering them. In the future once thumbnail caching is added, this process should only happen once.
- Thumbnail/preview support for HEIF images

### Fixed

- Fixed sidebar not expanding horizontally
- Fixed "Recent Library" list not updating when creating a new library
- Fixed palletized images not loading with alpha channels
- Low resolution images (such as pixel art) now render with crisp edges in thumbnails and previews
- Fixed visual bug where the edit icon would show for incorrect fields

---

## 9.2.0 <small>May 14th, 2024</small>

### Added

- Full macOS and Linux support
- Ability to apply tags to multiple selections at once
- Right-click context menu for opening files or their locations
- Support for all filetypes inside of the library
- Configurable filetype blacklist
- Option to automatically open last used library on startup
- Tool to convert folder structure to tag tree
- SIGTERM handling in console window
- Keyboard shortcuts for basic functions
- Basic support for plaintext thumbnails
- Default icon for files with no thumbnail support
- Menu action to close library
- All tags now show in the "Add Tag" panel by default
- Modal view to view and manage all library tags
- Build scripts for Windows and macOS
- Help menu option to visit the GitHub repository
- Toggleable "Recent Libraries" list in the entry side panel

### Fixed

- Fixed errors when performing actions with no library open
- Fixed bug where built-in tags were duplicated upon saving
- QThreads are now properly terminated on application exit
- Images with rotational EXIF data are now properly displayed
- Fixed "truncated" images causing errors
- Fixed images with large resolutions causing errors

### Changed

- Updated minimum Python version to 3.12
- Various UI improvements
    - Improved legibility of the Light Theme (still a WIP)
    - Updated Dark Theme
    - Added hand cursor to several clickable elements
- Fixed network paths not being able to load
- Various code cleanup and refactoring
- New application icons

### Known Issues

- Using and editing multiple entry fields of the same type may result in incorrect field(s) being updated
- Adding Favorite or Archived tags via the thumbnail badges may apply the tag(s) to incorrect fields
- Searching for tag names with spaces does not currently function as intended
    - A temporary workaround it to omit spaces in tag names when searching
- Sorting fields using the "Sort Fields" macro may result in edit icons being shown for incorrect fields

---

## 9.1.0 <small>April 22nd, 2024</small>

### Added

- Initial public release
