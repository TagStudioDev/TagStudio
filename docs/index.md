---
title: Home
hide:
    - toc
    - navigation
---

<!-- SPDX-FileCopyrightText: (c) TagStudio Contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-only -->

#

<link rel="stylesheet" href="stylesheets/home.css">

<figure markdown="span">
  ![TagStudio](./assets/tagstudio_logo-text_color.png){ width=80% }<h2>A User-Focused Photo & File Organization System</h2>
</figure>

<figure markdown="span">
  <img src="./assets/screenshot.png" alt="TagStudio screenshot" style="width: 80%; transform: perspective(2000px) rotateX(10deg);">
  <figcaption>TagStudio Alpha v9.7.0 running on macOS Sequoia.</figcaption>
</figure>

<div class="grid" markdown>

![Example tags with custom colors](./assets/tag_bubbles.png)

<span style="font-family: Bai Jamjuree, Roboto, sans-serif; font-size: 1.1rem; letter-spacing: -0.05rem;"><span style="font-weight: 900;">Tag</span><span style="font-weight: 500;"><i>Studio</i></span></span> is a photo & file organization application built on top of an open tag-based system that focuses on giving freedom and flexibility to the user. No proprietary formats or subscriptions, no sea of sidecar files, and no complete upheaval of your filesystem structure.

</div>

<figure markdown="span">
  [:material-github: Download Latest Release](https://github.com/TagStudioDev/TagStudio/releases){ .md-button .md-button--primary }
</figure>

## :material-star: Core Features

<div class="grid cards" markdown>

- :material-file-multiple:{ .lg .middle } **[All Files](entries.md) Welcome**

    ***

    TagStudio works with photos, videos, music, documents, and more. **All file types** are recognized by TagStudio, with most common ones having built-in preview support.

    [:material-arrow-right: See Full Preview Support](preview-support.md)

- :material-tag-text:{ .lg .middle } **Create [Tags](tags.md) Your Way**

    ***
    - :material-format-font: No character restrictions
    - :material-form-textbox: Add aliases/alternate names
    - :material-palette: Customize colors and styles
    - :material-tag-multiple: Tags can be [tagged with other tags](tags.md#parent-tags)!
    - :material-plus-circle: And more!

- :material-magnify:{ .lg .middle } **Powerful [Search](search.md)**

    ***
    - [Boolean operator](search.md) support
    - Filename and path search with [glob](<https://en.wikipedia.org/wiki/Glob_(programming)>) syntax
    - [File extension](search.md#file-types) and [media type](search.md#media-types) search (e.g. "Photo", "Video", "Document")
    - Text and date [field](search.md#fields) search
    - Special searches (e.g. "Untagged")
    - "[Smartcase](search.md#case-sensitivity)" case sensitivity

- :material-text-box:{ .lg .middle } **Text and Date [Fields](fields.md)**

    ***

    Along with tags, you can add text and date fields to your files, with custom names and reusable templates.

    These are useful for adding notes, descriptions, and titles, as well as important dates and times.

</div>

## :material-toolbox: Built Different

<div class="grid cards" markdown>

- :material-scale-balance:{ .lg .middle } **Open Source**

    ***

    TagStudio is licensed under GPL-3.0, with the source code and releases available on [GitHub](https://github.com/TagStudioDev/TagStudio).

    Work is underway to split TagStudio's core into its own library under the more permissive MIT license, so other frontends and projects can build on it without having to be licensed under GPL-3.0 themselves.

    [:material-arrow-right: Roadmap to MIT Core Library License](roadmap.md#core-library-cli)

- :material-database:{ .lg .middle } **Local, Non-Destructive Format**

    ***

    Instead of filling your folders with [sidecar files](https://en.wikipedia.org/wiki/Sidecar_file), moving or copying your files, or requiring a cloud subscription, TagStudio keeps your tags and metadata in a single portable `.TagStudio` folder inside each [library](libraries.md) you create.

    That data moves with your library to new folders, drives, or computers, while your files and folder structure stay exactly as they are.

    [:material-arrow-right: Read More About the Format](libraries.md#library-data-folder)

</div>

---

## :material-layers-triple: More Than an Application

TagStudio aims to create an **open** and **robust** format for file tagging that isn't burdened by the limitations of traditional tagging and file metadata systems. The TagStudio application is the first implementation of this format, with a formal [specification](roadmap.md#format-specification) planned for the future.

<div class="grid cards" markdown>

- :material-map-check:{ .lg .middle } See the [**Roadmap**](roadmap.md) for future features and updates

</div>
