"""Tests for the configurable age at which .bak files are tidied up."""
import asyncio
import importlib.util
import sys
import types
from datetime import date, timedelta
from unittest.mock import MagicMock

import pytest

from conftest import PACKAGE_DIR
from local_backup_tidy.tidy import _do_tidy_sync

TODAY = date(2026, 12, 27)


def _bak(config_dir, days_old, today=TODAY):
    day = today - timedelta(days=days_old)
    path = config_dir / f"automations.yaml.bak-{day.isoformat()}-x"
    path.write_text("x")
    return path


@pytest.mark.parametrize("age", [0, 1, 7])
def test_deletes_only_files_older_than_age(tmp_path, age):
    kept = _bak(tmp_path, age)
    removed = _bak(tmp_path, age + 1)

    result = _do_tidy_sync(tmp_path, TODAY, False, age)

    assert result.deleted == [removed]
    assert kept.exists()


def test_default_age_is_one_day(tmp_path):
    kept = _bak(tmp_path, 1)
    removed = _bak(tmp_path, 2)

    assert _do_tidy_sync(tmp_path, TODAY, False).deleted == [removed]
    assert kept.exists()


def test_delete_all_ignores_age(tmp_path):
    path = _bak(tmp_path, 0)

    assert _do_tidy_sync(tmp_path, TODAY, True, 30).deleted == [path]


@pytest.fixture
def ha(monkeypatch):
    """Stand in for the parts of Home Assistant the setup and options use."""

    class _Flow:
        def __init_subclass__(cls, **kwargs):
            pass

    modules = {
        name: MagicMock()
        for name in (
            "homeassistant.components",
            "homeassistant.config_entries",
            "homeassistant.const",
            "homeassistant.helpers",
            "homeassistant.helpers.event",
            "homeassistant.helpers.selector",
        )
    }
    modules["homeassistant.config_entries"].ConfigFlow = _Flow
    modules["homeassistant.config_entries"].OptionsFlow = _Flow
    core = types.ModuleType("homeassistant.core")
    core.HomeAssistant = core.ServiceCall = object
    core.callback = lambda func: func
    modules["homeassistant.core"] = core
    for name, module in modules.items():
        monkeypatch.setitem(sys.modules, name, module)
    return modules


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        f"local_backup_tidy.{name}",
        PACKAGE_DIR / filename,
        # Load __init__.py as a plain module, so ".backup" means the package's.
        submodule_search_locations=None,
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_options_save_the_age_as_a_whole_number(ha):
    flow = _load("flow_under_test", "config_flow.py")

    data = flow._validate_user_input(
        {"times": "02:00", "retain": 7.0, "tidy_age_days": 5.0}
    )

    assert data["tidy_age_days"] == 5
    assert isinstance(data["tidy_age_days"], int)


@pytest.mark.parametrize(
    ("data", "options", "age", "wording"),
    [
        ({}, {}, 1, "dated more than 1 day ago."),
        ({"tidy_age_days": 3}, {}, 3, "dated more than 3 days ago."),
        ({"tidy_age_days": 3}, {"tidy_age_days": 0}, 0, "dated before today."),
    ],
)
def test_tidy_button_uses_the_configured_age(
    ha, tmp_path, data, options, age, wording
):
    integration = _load("integration_under_test", "__init__.py")
    kept = _bak(tmp_path, age, date.today())
    removed = _bak(tmp_path, age + 1, date.today())

    async def _run_in_executor(func, *args):
        return func(*args)

    async def _forward(*args):
        return None

    hass = MagicMock()
    hass.data = {}
    hass.config.path.return_value = str(tmp_path)
    hass.async_add_executor_job = _run_in_executor
    hass.config_entries.async_forward_entry_setups = _forward
    entry = MagicMock(entry_id="id", data=data, options=options)

    async def _press():
        await integration.async_setup_entry(hass, entry)
        await hass.data["local_backup_tidy"]["id"]["run_tidy"]()

    asyncio.run(_press())

    assert not removed.exists()
    assert kept.exists()
    notify = ha["homeassistant.components"].persistent_notification.async_create
    assert wording in notify.call_args.args[1]
