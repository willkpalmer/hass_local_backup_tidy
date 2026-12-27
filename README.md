# WP Local Backup & Tidy

<img src="icon.png" alt="WP Local Backup &amp; Tidy icon" width="128" height="128">

A Home Assistant custom integration that periodically backs up your
`config/esphome` directory and the YAML files in the root of `config/` into
dated folders under `config/local_backup_tidy/`, and tidies away old backups
according to a configurable retention count.

Formerly **WP ESPHome Backup** — see
[Upgrading from WP ESPHome Backup](#upgrading-from-wp-esphome-backup).

## What it does

- On each configured run, copies `config/esphome` to
  `config/local_backup_tidy/yyyy-mm-dd/hhmm` — one folder per day, holding one
  subfolder per backup taken that day, named with its time. If two backups
  land in the same minute, the later one gets a suffix (e.g. `1430_2`).
- Files named `CLAUDE.md`, and copies named `CLAUDE.md.*` (e.g.
  `CLAUDE.md.bak-2026-12-27-preaudit`), are left out of the backup at any depth
  in `config/esphome`, in any mix of upper and lower case. Backups made before
  0.12.0 keep theirs until they're pruned.
- Each backup also includes a `00-HAOS-YAML` subfolder holding copies of
  every YAML file (`*.yaml` / `*.yml`) in the root of `config/` — e.g.
  `configuration.yaml`, `automations.yaml`, `secrets.yaml`. Subfolders of
  `config/` aren't included.
- Supports two kinds of scheduled run, each with its own list of times:
  - **Full** — a plain, independent copy of every file.
  - **Incremental** — a copy where any file identical to the one in the
    previous backup is hardlinked instead of copied. The resulting folder
    still looks like a complete, independently-restorable snapshot, it just
    uses far less disk space when little has changed. Pruning an old backup
    is always safe even if newer backups link to its files — deleting a
    folder just drops its links, and a file's data isn't freed until every
    backup referencing it is gone.
- After creating a backup (full or incremental), deletes the oldest backups
  in `config/local_backup_tidy/` until only the configured number remain — full
  and incremental backups share one combined retention count. A day folder
  is removed once its last backup has been pruned.
- Optionally **tidies up** stray backup files left around `config/` — any
  file whose name contains `.bak-YYYY-MM-DD-` followed by more text (e.g.
  `configuration.yaml.bak-2026-10-24-120000`) and whose date is more than
  a set number of days (1 by default) before the day of the run. See
  [Tidy up](#tidy-up).
- Fully configured through the Home Assistant UI (no YAML).
- Adds **Backup now**, **Backup now (incremental)**, **Tidy up now** and
  **Delete all .bak files** button entities, plus a `local_backup_tidy.backup_now` service
  (always a full backup) for use in automations.

## Installation

### Via HACS (custom repository)

1. In HACS, go to **Integrations → ⋮ → Custom repositories**.
2. Add `https://github.com/willkpalmer/hass_local_backup_tidy` as category
   **Integration**.
3. Install **WP Local Backup & Tidy**, then restart Home Assistant.

### Manual

1. Copy `custom_components/local_backup_tidy` into your Home Assistant
   `config/custom_components/` directory.
2. Restart Home Assistant.

## Configuration

1. Go to **Settings → Devices & Services → Add Integration**, search for
   **WP Local Backup & Tidy**.
2. Set:
   - **Full backup times** — one or more 24h `HH:MM` times, comma-separated
     (e.g. `02:00` or `02:00,14:00`). A full backup runs at each listed
     time, every day.
   - **Incremental backup times** — same format, optional. An incremental
     backup runs at each of these times; leave blank to disable incremental
     backups entirely. A time can't appear in both lists.
   - **Number of backups to retain** — how many backups (the `hhmm`
     folders, across all days) under `config/local_backup_tidy/` to keep,
     counting full and incremental backups together. Once a new backup is
     written, the oldest are deleted until the count is back at this number.
   - **Tidy-up times** — same format, optional. A [tidy up](#tidy-up) runs
     at each of these times; leave blank to disable scheduled tidy-ups. These
     may share times with backups.
   - **Tidy-up age in days** — how old a `.bak` file's date must be before a
     tidy up deletes it: more than this many days before today. Defaults to
     `1`; `0` deletes anything dated before today.
3. Options can be changed later from the integration's **Configure** button;
   the schedule reloads automatically.

## Upgrading from WP ESPHome Backup

Version 0.9.0 renamed the integration from **WP ESPHome Backup**
(`esphome_backup`) to **WP Local Backup & Tidy** (`local_backup_tidy`).
Home Assistant treats that as a different integration, so after updating:

1. Restart Home Assistant, then go to **Settings → Devices & Services**,
   delete the old **WP ESPHome Backup** entry and add **WP Local Backup &
   Tidy**, re-entering your times and retention.
2. If the old `config/custom_components/esphome_backup` folder is still
   there, delete it and restart again.
3. Update any automations or scripts that call `esphome_backup.backup_now`
   or use the old button entities, to the new service and buttons.

Existing backups aren't lost: on its first run, the integration moves
`config/esphome_backup/` to `config/local_backup_tidy/` (as long as the new
folder doesn't exist yet) and carries on pruning them as normal.

## Manual backup

Under the **WP Local Backup & Tidy** device, two backup button entities are
available:

- **Backup now** — an immediate full backup.
- **Backup now (incremental)** — an immediate incremental backup (hardlinks
  unchanged files; falls back to a full copy if there's no previous backup
  or hardlinking isn't possible, same as a scheduled incremental run).

The `local_backup_tidy.backup_now` service (e.g. from Developer Tools →
Services, or an automation) is also available and always does a full
backup. Any of these run + prune immediately, outside the schedule.

## Tidy up

A tidy up looks through the whole `config/` directory, including
subfolders, for files whose name contains `.bak-YYYY-MM-DD-` followed by at
least one more character, and deletes them. The integration's own backups
folder (`config/local_backup_tidy/`) is skipped, so the snapshots stay
exactly as they were taken.

Two buttons under the **WP Local Backup & Tidy** device run it:

- **Tidy up now** — deletes only files whose `YYYY-MM-DD` is more than the
  **Tidy-up age in days** option before today. With the default of 1, on the
  26th, files dated the 24th or earlier go and files dated the 25th or 26th
  stay. Files whose date isn't a real date
  (e.g. `2026-13-40`) are left alone. Scheduled tidy-ups (the **Tidy-up
  times** option) do exactly the same.
- **Delete all .bak files** — deletes **every** matching file, whatever its
  date. This can't be scheduled; it only runs when you press the button.

When either button is pressed, a Home Assistant notification (the bell in
the sidebar) confirms the run has finished, says how many files were
removed and lists them (the first 20, then a count of the rest). Any files
that couldn't be deleted, e.g. because of permissions, are listed
separately. Pressing the same button again replaces its previous
notification. Scheduled tidy-ups don't notify; every run, scheduled or not,
logs the number of files deleted at info level.

## Notes

- Backups made before 0.8.0 used flat `config/local_backup_tidy/yyyy-mm-dd_hhmmss`
  folders. These are left in place, still count towards retention, and are
  pruned as normal as newer backups replace them.
- Only folders named in the backup layout are touched when pruning; anything
  else you put in `config/local_backup_tidy/` is left alone.
- If `config/esphome` doesn't exist at run time, that run is skipped and a
  warning is logged — nothing is deleted.
- Backups are plain directories (not archives), so they're easy to inspect
  or restore by copying a folder back to `esphome` (leaving out the
  `00-HAOS-YAML` subfolder, whose files belong in `config/`) — this holds for
  incremental backups too, since hardlinked files are indistinguishable
  from copies when read or restored.
- Backups don't contain `CLAUDE.md` files, so keep your existing ones if you
  replace the `esphome` folder with a backup.
- If the very first backup ever created is an incremental one (nothing to
  link against yet), or a hardlink can't be created (e.g. `config` is on a
  network share that doesn't support them), that run/file falls back to a
  plain copy automatically.

## Versioning / updates

This repo uses semantic versioning in `manifest.json`; each GitHub release
tag matches the manifest version so HACS can detect and offer updates.

Releases are created automatically by the
[Release workflow](.github/workflows/release.yml): on every push to the
default branch it reads `version` from
`custom_components/local_backup_tidy/manifest.json` and, if there's no
matching `v<version>` release yet, creates one with auto-generated notes.
So to ship an update, bump `version` and push - pushes that don't change
the version do nothing. The workflow can also be run by hand from the
**Actions** tab.

## Icon

`icon.png` / `icon@2x.png` at the repo root are a skeuomorphic mark combining
an ESPHome-style chip with a classic backup floppy disk; HACS displays this
in the store listing for the custom repository.

The same images are duplicated under
`custom_components/local_backup_tidy/brand/` so Home Assistant (2026.3+) shows
them natively on **Settings → Devices & Services** too, without needing a
PR to [home-assistant/brands](https://github.com/home-assistant/brands) —
local brand images take priority over that repository automatically. On
older Home Assistant versions this page falls back to a generic icon.
