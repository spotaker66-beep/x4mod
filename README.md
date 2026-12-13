# x4mod

A mod manager for **X4: Foundations** on Linux, with a command line and a local web interface.

> **Created by Claude** (the Claude Sonnet 5.5 model, through Claude Code by Anthropic), at the request and under the direction of the owner of this repository.

## Features

- Install and update mods from zip/7z/rar files in your download folder
- Enable/disable, uninstall (restorable), delete permanently, roll back
- Dependency check
- Full backup of mods, save games and station plans to a folder you choose; restore mods or saves separately
- Update check on Nexus Mods, no account or API key. Results are split into confirmed and unconfirmed by comparing the installed files with the file lists on Nexus
- Zips you keep in the download folder are recognised by their MD5 on Nexus, so the installed version is known exactly
- Mod details: what a mod does and which parts of the game it touches
- Fix a wrong Nexus link from the interface
- Categories from Nexus or your own, with enable/disable per category
- Dark and light themes

## Requirements

Linux, Python 3.9+, `7z` (package `p7zip-full` or `7zip`; RAR files also need `7zip-rar` or `p7zip-rar`), and X4 running through Proton.

## Installation

```bash
./install.sh
x4mod gui
```

## Locations

The game folder, save profile and Downloads are detected automatically (non-Steam shortcut, Steam libraries, `~/Games`). Check the result:

```bash
x4mod where
```

If it is wrong, set it yourself:

```bash
x4mod where --game "/path/to/X4 Foundations" --profile "/path/to/Egosoft/X4/<id>"
x4mod where --auto   # go back to automatic detection
```

The variables `X4MOD_EXT`, `X4MOD_PROFIL`, `X4MOD_DOWNLOADS`, `X4MOD_BACKUP`, `X4MOD_CONFIG`, `X4MOD_PORT` work too.

## Commands

| Command | What it does |
|---|---|
| `x4mod install [file] [--dry-run] [--force]` | Install or update mods |
| `x4mod rollback <folder>` | Return to the previous version |
| `x4mod remove <folder>` | Uninstall to backup |
| `x4mod delete <folder>` | Delete permanently, backups included |
| `x4mod enable / disable <folder>` | Change the enabled state |
| `x4mod deps` | Check dependencies |
| `x4mod backup [folder]` | Back up all mods (without DLC) and save games |
| `x4mod backups` | List full backups |
| `x4mod restore <backup> [--uninstall-extra]` | Put the mods of a backup back |
| `x4mod restore <backup> --saves` | Put the save games of a backup back |
| `x4mod check [--all]` | Check Nexus for updates |
| `x4mod link <folder> <url>` | Link a mod to its Nexus page |
| `x4mod ignore <folder>...` | Hide updates you have checked |
| `x4mod category [folder] [name]` | List or set categories |
| `x4mod where [--game F] [--profile F]` | Show or set locations |
| `x4mod gui` | Open the graphical interface |

Close X4 before changing mods or backing up. `x4mod rollback` only restores mod files, so make a full backup before big updates.

## Limitations

- Downloading from Nexus is manual.
- Without a kept zip, mods are matched to Nexus pages by name and author. A match is rejected if the page never contained that mod folder, but it can still be missing or wrong.
- The update check can be wrong: authors number versions differently, and Nexus has no file list for some uploads.
- Installed files are compared with Nexus by name and size, not byte by byte.
- There are no automated tests yet.

This repository contains no game files and no third-party mods.

## License

[MIT](LICENSE)
