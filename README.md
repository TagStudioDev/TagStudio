<!-- SPDX-FileCopyrightText: (c) TagStudio Contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-only -->

# TagStudio: A User-Focused Photo & File Organization System

[![Downloads](https://img.shields.io/github/downloads/TagStudioDev/TagStudio/total.svg)](https://github.com/TagStudioDev/TagStudio/releases)
[![Translations](https://hosted.weblate.org/widget/tagstudio/strings/svg-badge.svg)](https://hosted.weblate.org/projects/tagstudio/strings/)
[![REUSE Status](https://api.reuse.software/badge/github.com/TagStudioDev/TagStudio)](https://api.reuse.software/info/github.com/TagStudioDev/TagStudio)
[![Python Checks](https://github.com/TagStudioDev/TagStudio/actions/workflows/checks_python.yml/badge.svg)](https://github.com/TagStudioDev/TagStudio/actions/workflows/checks_python.yml)

<p align="center">
  <img width="60%" src="src/tagstudio/resources/qt/images/tagstudio_logo-text_color.png">
</p>

TagStudio is a photo & file organization application built on top of an open tag-based system that focuses on giving freedom and flexibility to the user. No proprietary formats or subscriptions, no sea of sidecar files, and no complete upheaval of your filesystem structure. **Read the documentation and more at [docs.tagstud.io](https://docs.tagstud.io)!**

<p align="center">
  <img width="80%" src="docs/assets/screenshot.png" alt="TagStudio Screenshot">
</p>
<p align="center">
  <i>TagStudio Alpha v9.7.0 running on macOS Sequoia.</i>
</p>

## Contents

- [Feature Highlights](#feature-highlights)
- [Basic Usage](#basic-usage)
- [Installation](#installation)
- [Goals & Priorities](#goals--priorities)
- [FAQ](#faq)

Translation hosting generously provided by [Weblate](https://weblate.org/en/). Check out our [project page](https://hosted.weblate.org/projects/tagstudio/) to help translate TagStudio!

## Feature Highlights

### Libraries

A TagStudio library contains all of your tags and fields for a set of files based on one of your system directories. Similar to how Obsidian [vaults](https://help.obsidian.md/vault) function, TagStudio libraries act as a layer on top of your existing folders and file structure, and don't require you to move or duplicate files.

TagStudio places a `.TagStudio` folder in the folder you open as a library. Files included in your library are referred to as "entries", and are tracked in a SQLite database inside the `.TagStudio` folder along with tags and other library data.

### File Entries

All file types are supported in TagStudio libraries, just not all have dedicated preview support. For a full list of file types with supported previews, see the "[Supported Previews](https://docs.tagstud.io/preview-support)" page on the documentation site. There's also playback support for videos, audio files, and supported animated image formats.

For a generalized list of what's currently supported:

- **Images** _(Raster, Vector, Animated, RAW)_
- **Videos**
- **Audio Files**
- **Text Files**
- **Office Documents** _(Where supported)_
- **eBooks** _(Where supported)_
- **Archives**
- **Fonts**
- **STL Files**
- **Photoshop PSDs**, **Blender Projects**, **Krita Projects**, and more!

### [Tags](https://docs.tagstud.io/tags) and [Fields](https://docs.tagstud.io/fields)

Tags represent an object or attribute, which could be a person, place, object, concept, or more. Unlike most tagging systems, TagStudio tags are not represented solely by a line of text or a hashtag. Tags in TagStudio consist of several properties and relationships that allow for more powerful searches, extra customization, and ease of tagging that cannot be achieved by string-based tags alone. TagStudio tags are designed to be as simple or as complex as you'd like, giving options to users of all skill levels and use cases.

Tags currently consist of the following attributes:

- **Full Name**: The normal, full name for your tag. **_This does NOT have to be unique!_**
- **Shortened Name**: The shortest alternate name for your tag, used for abbreviations.
- **Aliases**: Alternate names your tag goes by.
- **Color**: The display color of your tag.
- **Parent Tags**: Other tags this tag inherits from. In practice, this means that this tag can be substituted in searches for any listed parent tags.
    - Selecting the disambiguation button next to one of the parent tags will show that parent's name (or its shortened name, if it has one) in parentheses after this tag's name, helping tell apart tags that share the same name.
    - For example: If you had a tag for "Freddy Fazbear", you might add "Five Nights at Freddy's" as one of the parent tags. If the disambiguation button is selected next to the "Five Nights at Freddy's" parent tag, then the tag "Freddy Fazbear" will display as "Freddy Fazbear (Five Nights at Freddy's)". Furthermore, if the "Five Nights at Freddy's" tag has a shortened name like "FNAF", then the "Freddy Fazbear" tag will display as "Freddy Fazbear (FNAF)".
- **Is Category**: A property that, when selected, treats this tag as a category in the Inspector panel, and puts its child tags under that category. Category visibility for child tags can be toggled under the **Category Visibility** section of the child tag's editor.
- **Hides Tagged Items**: A property that, when selected, hides file entries tagged with this tag from normal searches. These entries can be shown in searches regardless by enabling the "Include Hidden Tags" option in the "Search Settings" button menu to the right of the search bar.

Fields, like tags, are additional pieces of custom metadata that you can add to your file entries. Each field is created from a field template, which sets the field's name and type. TagStudio comes with several templates to start with (e.g. "Title", "Author", "Series"), and you can edit them or create your own.

Field types currently include:

- **Text**: A single line or multiple lines of text.
- **Datetime**: A date and time.

### [Search](https://docs.tagstud.io/search)

- Search for file entries based on tags, file path (`path:`), file types (`filetype:`), and even media types (`mediatype:`). Path searches match any part of a file's path, and also support [glob](<https://en.wikipedia.org/wiki/Glob_(programming)>) syntax for more specific searches.
- Search for text and date [fields](https://docs.tagstud.io/fields) you've added using the `field:` keyword, and fields with specific names using `field: <field content>[name=<field name>]`.
- Use and combine boolean operators (`AND`, `OR`, `NOT`) along with parentheses groups, quotation escaping, and underscore substitution to create detailed search queries.
- Use special search conditions (`special:untagged` and `special:empty`) to find file entries without tags or fields, respectively.

## Basic Usage

> [!TIP]
> For more usage instructions, see the [documentation site](https://docs.tagstud.io/usage)!

### Creating/Opening a Library

With TagStudio opened, start by creating a new library or opening an existing one using File -> Open/Create Library from the menu bar or by pressing <kbd>Ctrl</kbd>+<kbd>O</kbd> (macOS: <kbd>⌘ Command</kbd>+<kbd>O</kbd>). TagStudio will automatically create a new library from the chosen directory if one does not already exist. Upon creating a new library, TagStudio will automatically scan your folders for files and add those to your library, all without moving, copying, or modifying your files.

### Syncing the Library

By default, TagStudio syncs your library with your files on disk every time it's opened, scanning for any new, renamed, moved, or deleted files. To sync the library at any time, select File -> Sync Library from the menu bar or press <kbd>Ctrl</kbd>+<kbd>R</kbd> (macOS: <kbd>⌘ Command</kbd>+<kbd>R</kbd>). Syncing on open can be turned off in the settings.

### [Tagging](https://docs.tagstud.io/usage/#tagging)

With one or more files selected, the easiest way to create tags or add existing ones is with the "Add Tag" button at the bottom of the Inspector, which opens the Quick Tag Search. Type a tag name, then press <kbd>Enter</kbd>/<kbd>Return</kbd> to add the top result to your selection. By default, if no tags match your search, pressing <kbd>Enter</kbd>/<kbd>Return</kbd> creates a new tag from your search and adds it instead. The Quick Tag Search can also be opened by pressing <kbd>Ctrl</kbd>+<kbd>T</kbd> (macOS: <kbd>⌘ Command</kbd>+<kbd>T</kbd>). Press <kbd>Esc</kbd> to close it no matter what is typed.

Tags can be given any name you'd like, along with an optional shortened name and other aliases, a color, parent tags (searching for a parent tag also finds files tagged with its child tags), and other special properties.

Tags can be edited by clicking them, or by right-clicking them and selecting "Edit Tag". To open the tag editor right after creating a new tag, turn on "Edit Tags After Creating" by right-clicking the Quick Tag Search or from the settings.

Once created, tags can be searched for in the main search bar or in any tag search panel, such as the one in the toggleable "Tagging Tools" section of the Inspector.

To remove a tag from a file entry, hover over the tag in the Inspector and click the remove button that appears, or right-click the tag and select "Remove From Entry".

### Adding Fields

Adding fields or creating field templates is very similar to [tagging](#tagging). Click the "Add Field" button or press <kbd>Ctrl</kbd>+<kbd>L</kbd> (macOS: <kbd>⌘ Command</kbd>+<kbd>L</kbd>) to open the Quick Field Search, where you can search for an existing field template or create a new one, then apply it to your current selection. By default, you'll then be prompted to edit the new field, including its name. To edit a field later, hover over it in the Inspector and click the pencil icon.

### Relinking Moved Files

Inevitably some of the files inside your library will be renamed, moved, or deleted. TagStudio automatically relinks most of these entries to their files when syncing your library. Entries that can't be relinked automatically can be reviewed from Tools -> Fix Unlinked Entries. From there you can remove unlinked entries whose files no longer exist (manual relinking coming soon). See [Automatic Relinking](https://docs.tagstud.io/libraries#automatic-relinking) for every case TagStudio can relink on its own.

## Installation

To download executable builds of TagStudio, visit the [Releases](https://github.com/TagStudioDev/TagStudio/releases) page of the GitHub repository and download the latest release for your system under the "Assets" section at the bottom of the release.

TagStudio has builds for **Windows**, **macOS** _(Apple Silicon & Intel)_, and **Linux**. We also offer portable releases for Windows and Linux which are self-contained and easier to move around.

For detailed instructions, installation help, and instructions for developing for TagStudio, please see the "[Installation](https://docs.tagstud.io/install)" page on our documentation website.

<!-- prettier-ignore -->
> [!CAUTION]
> **We do not currently publish TagStudio to any package managers. Any TagStudio distributions outside of the GitHub [Releases](https://github.com/TagStudioDev/TagStudio/releases) page are _unofficial_ and not maintained by us.**
>
> Installation support will not be given to users installing from unofficial sources. Use these versions at your own risk!

> [!IMPORTANT]
> If you're interested in contributing to TagStudio, please take a look at the [contribution guidelines](https://docs.tagstud.io/contributing) for how to get started!

### Third-Party Dependencies

For faster library scanning and syncing, it's recommended you install [ripgrep](https://github.com/BurntSushi/ripgrep).

## Goals & Priorities

TagStudio aims to create an **open** and **robust** format for file tagging that isn't burdened by the limitations of traditional tagging and file metadata systems. The TagStudio application is the first implementation of this format, with a formal [specification](https://docs.tagstud.io/roadmap#format-specification) planned for the future.

See the [**Roadmap**](https://docs.tagstud.io/roadmap) on the documentation site for a complete list of planned features and estimated timeline.

### Overall Goals

- To achieve a portable, private, extensible, open-format, and feature-rich system of organizing and rediscovering files.
- To provide powerful methods for organization, notably the concept of tag inheritance, or "taggable tags" _(and in the near future, the combination of composition-based tags)._
- To create an implementation of such a system that is resilient against a user’s actions outside the program (modifying, moving, or renaming files) while also not burdening the user with mandatory sidecar files or requiring them to change their existing file structures and workflows.
- To support a wide range of users spanning across different platforms, multi-user setups, and those with large (several terabyte) libraries.

### Project Priorities

1. **The concept.** Even if TagStudio as an application fails, I’d hope that the idea lives on in a superior project. The goals outlined above don’t reference TagStudio once - _TagStudio_ is what references the _goals._
2. **The system.** Frontends and implementations can vary, as they should. The core underlying metadata management system is what should be interoperable between different frontends, programs, and operating systems. A standard implementation for this should settle as development continues. This opens up the doors for improved and varied clients, integration with third-party applications, and more.
3. **The application.** If nothing else, TagStudio the application serves as the first (and so far only) implementation for this system of metadata management. This has the responsibility of doing the idea justice and showing just what’s possible when it comes to user file management.

## FAQ

### Will TagStudio move, modify, or mess with my files?

**No**, outside of _explicit_ functionality such as "Move File(s) to Trash".

### Will TagStudio require me to recreate my tags or library in future updates?

**No.** It's our highest priority to ensure that your data safely and smoothly transfers over to newer versions.

### What state is the project currently in?

As of writing (Alpha v9.7.0), the application is perfectly usable, however it is not yet considered "feature complete". Several additional features and changes are still planned (see: [roadmap](https://docs.tagstud.io/roadmap)) that add even more power and flexibility to the tagging and field systems while making it easier to tag in bulk and perform automated operations. A CLI for other programs and scripts to use is also an important part of TagStudio's future.

### What features are you planning on adding?

See the [roadmap](https://docs.tagstud.io/roadmap) page for the core features being planned and implemented for TagStudio. For a more up-to-date look on what's currently being added for upcoming releases, see our GitHub [milestones](https://github.com/TagStudioDev/TagStudio/milestones) for versioned releases.

The most important remaining features before I consider the program to be "feature complete" are:

- List, gallery, and masonry views
- Multiple root directory support for libraries
- File entry groups
- Macros
- Improved search bar with visualized tags and improved autocomplete
- Improved tag management interface
- Fixed and improved mixed entry data displays (see: [#337](https://github.com/TagStudioDev/TagStudio/issues/337))
- Sharable tag data
- Separate core library + CLI

### What features will NOT be added?

- Native Cloud Integration
    - There are plenty of services already (native or third-party) that allow you to mount your cloud drives as virtual drives on your system. Hosting a TagStudio library on one of these mounts should function similarly to what native integration would look like.
    - Supporting native cloud integrations such as these would be an unnecessary "reinventing the wheel" burden for us that is outside the scope of this project.
- Native ChatGPT/Claude/Gemini/_Non-Local_ LLM Integration
    - This could mean different things depending on your intentions. Whether it's trying to use an LLM to replace the native search, or trying to use a model for image recognition, I'm not interested in hooking people's TagStudio libraries into non-local LLMs such as ChatGPT or turning the program into a "chatbot" interface (see: [Overall Goals/Privacy](#overall-goals)).
    - With that being said, the future TagStudio API should be well-suited to connect to any sort of service you'd like, including machine learning models if so you choose. I just won't _personally_ add any native integrations with online services.

### Is a Rust port coming?

There are no active plans for a Rust port at this time. However, if one ever did occur, it would likely only touch the core library once that's split from the rest of the application.

### Windows Defender thinks TagStudio is a virus or a trojan, why?

Unfortunately, executable Python applications "compiled" with something like PyInstaller are notorious for raising false positives in anti-virus software, most commonly Windows Defender (see: [#276](https://github.com/TagStudioDev/TagStudio/issues/276) and related issues). There's really not much we can do about this on our end, as the malware matches frequently change and sample submissions to Microsoft are slow and often ineffective. If you're affected by this, you may need to allow TagStudio to bypass your anti-virus software.

### Why is TagStudio already on version 9.x?

Over the first few years of private development the project went through several major iterations and rewrites. These major version bumps came quickly, and by the time TagStudio was open-sourced the version number had already reached v9.0. Instead of resetting to "v0.0" or "v1.0" for this public release I decided to keep my v9.x numbering scheme and reserve v10.0 for when all the core features on the [roadmap](https://docs.tagstud.io/roadmap/) are implemented. I’ve also labeled this version as an "Alpha" and will drop this once either all of the core features are implemented or the project feels stable and feature-rich enough to be considered "Beta" and beyond.
