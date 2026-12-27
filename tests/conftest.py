"""Let the backup logic be imported without installing Home Assistant.

The integration's __init__.py pulls in much of Home Assistant, so register an
empty package in its place and import only the modules under test.
"""
import sys
import types
from pathlib import Path

PACKAGE_DIR = Path(__file__).parents[1] / "custom_components" / "local_backup_tidy"

package = types.ModuleType("local_backup_tidy")
package.__path__ = [str(PACKAGE_DIR)]
sys.modules["local_backup_tidy"] = package

core = types.ModuleType("homeassistant.core")
core.HomeAssistant = object
sys.modules.setdefault("homeassistant", types.ModuleType("homeassistant"))
sys.modules.setdefault("homeassistant.core", core)
