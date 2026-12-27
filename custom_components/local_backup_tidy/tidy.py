"""Tidy-up logic for the WP Local Backup & Tidy integration.

Deletes stray "<name>.bak-YYYY-MM-DD-<anything>" files left around the
config directory, e.g. by editors or other integrations.
"""
from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from homeassistant.core import HomeAssistant

from .const import BACKUP_DIR_NAME, DEFAULT_TIDY_AGE_DAYS, LEGACY_BACKUP_DIR_NAME

_LOGGER = logging.getLogger(__name__)

_BAK_FILE_RE = re.compile(r"\.bak-(\d{4})-(\d{2})-(\d{2})-.+$")


@dataclass
class TidyResult:
    """What a tidy-up run deleted, and what it tried to but couldn't."""

    deleted: list[Path] = field(default_factory=list)
    failed: list[Path] = field(default_factory=list)


async def async_do_tidy(
    hass: HomeAssistant,
    delete_all: bool = False,
    min_age_days: int = DEFAULT_TIDY_AGE_DAYS,
) -> TidyResult:
    """Delete matching .bak files under the config dir, off the event loop.

    By default only files whose embedded date is more than min_age_days
    days before today are deleted; with delete_all, every matching file is.
    Returns the deleted (and undeletable) paths.
    """
    config_dir = Path(hass.config.path())
    return await hass.async_add_executor_job(
        _do_tidy_sync, config_dir, date.today(), delete_all, min_age_days
    )


def _do_tidy_sync(
    config_dir: Path,
    today: date,
    delete_all: bool,
    min_age_days: int = DEFAULT_TIDY_AGE_DAYS,
) -> TidyResult:
    # Our own backups are snapshots, so .bak files inside them stay as-is.
    skip_dirs = {config_dir / BACKUP_DIR_NAME, config_dir / LEGACY_BACKUP_DIR_NAME}
    result = TidyResult()

    for root, dirs, files in os.walk(config_dir):
        root_path = Path(root)
        dirs[:] = [d for d in dirs if root_path / d not in skip_dirs]

        for filename in files:
            match = _BAK_FILE_RE.search(filename)
            if not match:
                continue
            if not delete_all and not _is_old_enough(match, today, min_age_days):
                continue

            path = root_path / filename
            try:
                path.unlink()
            except OSError as err:
                _LOGGER.warning("Couldn't delete %s: %s", path, err)
                result.failed.append(path)
                continue
            _LOGGER.debug("Deleted %s", path)
            result.deleted.append(path)

    return result


def _is_old_enough(match: re.Match[str], today: date, min_age_days: int) -> bool:
    try:
        file_date = date(*(int(part) for part in match.groups()))
    except ValueError:
        # Not a real date (e.g. 2026-13-40), so its age is unknown; leave it.
        return False
    return (today - file_date).days > min_age_days
