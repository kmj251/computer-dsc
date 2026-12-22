"""Static validation of the DSC configuration files and apply script."""
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIGS = sorted(ROOT.glob("*.dsc.yaml"))
SCHEMA_HEADER = "# yaml-language-server: $schema=https://aka.ms/configuration-dsc-schema/0.2"
REGISTRY_TYPES = {"String", "Binary", "DWord", "QWord", "MultiString", "ExpandString"}
GENERATED = {"configuration.dsc.yaml", "configuration-no-software.dsc.yaml"}
BUILD_RE = re.compile(r"^\d+\.\d+\.\d+(\.\d+)?$")


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def resources(path):
    return load(path)["properties"]["resources"]


def test_configs_found():
    assert CONFIGS, "no *.dsc.yaml files found"


@pytest.mark.parametrize("path", CONFIGS, ids=lambda p: p.name)
class TestConfig:
    def test_schema_header(self, path):
        assert path.read_text(encoding="utf-8").strip().splitlines()[0] == SCHEMA_HEADER

    def test_structure(self, path):
        props = load(path)["properties"]
        assert props["configurationVersion"] == "0.2.0"
        assert isinstance(props["resources"], list) and props["resources"]

    def test_assertions_valid(self, path):
        for a in load(path)["properties"].get("assertions", []):
            assert a["resource"] == "Microsoft.Windows.Developer/OsVersion"
            assert BUILD_RE.match(str(a["settings"]["MinVersion"]))

    def test_resources_well_formed(self, path):
        for r in resources(path):
            assert "/" in r["resource"], r
            assert r.get("directives", {}).get("description"), r
            assert isinstance(r.get("settings"), dict), r

    def test_ids_unique_and_dependencies_exist(self, path):
        ids = [r["id"] for r in resources(path) if "id" in r]
        assert len(ids) == len(set(ids)), "duplicate resource ids"
        for r in resources(path):
            for dep in r.get("dependsOn", []):
                assert dep in ids, f"{r.get('id')} depends on unknown id {dep}"

    def test_registry_resources(self, path):
        for r in resources(path):
            if r["resource"] != "PSDscResources/Registry":
                continue
            s = r["settings"]
            assert s["Key"].startswith(("HKEY_LOCAL_MACHINE\\", "HKEY_CURRENT_USER\\"))
            assert s["ValueType"] in REGISTRY_TYPES
            assert s["Ensure"] in {"Present", "Absent"}
            if s["ValueType"] == "DWord":
                assert isinstance(s["ValueData"], int) and 0 <= s["ValueData"] <= 0xFFFFFFFF
            if s["ValueType"] == "Binary":
                data = str(s["ValueData"])
                assert re.fullmatch(r"([0-9a-fA-F]{2})+", data), "Binary data must be even-length hex"

    def test_winget_packages(self, path):
        for r in resources(path):
            if r["resource"] == "Microsoft.WinGet.DSC/WinGetPackage":
                assert r["settings"]["id"] and r["settings"]["source"]

    def test_script_resources(self, path):
        for r in resources(path):
            if r["resource"] == "PSDscResources/Script":
                for k in ("GetScript", "TestScript", "SetScript"):
                    assert r["settings"].get(k), f"{k} missing"


def test_generated_configs_are_up_to_date():
    result = subprocess.run(
        [sys.executable, str(ROOT / "build-config.py"), "--check"], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr


def test_merged_config_restarts_explorer_once_at_end():
    scripts = [
        r["id"]
        for r in resources(ROOT / "configuration.dsc.yaml")
        if r["resource"] == "PSDscResources/Script" and "Stop-Process -Name explorer" in r["settings"]["SetScript"]
    ]
    assert scripts == ["RestartExplorer"]
    assert resources(ROOT / "configuration.dsc.yaml")[-1]["id"] == "RestartExplorer"


def test_apply_script_references_existing_configs():
    script = (ROOT / "apply-config.ps1").read_text(encoding="utf-8")
    referenced = set(re.findall(r'"([\w-]+\.dsc\.yaml)"', script))
    assert referenced
    for name in referenced:
        assert (ROOT / name).exists(), f"{name} referenced but missing"


def test_apply_script_covers_all_configs():
    script = (ROOT / "apply-config.ps1").read_text(encoding="utf-8")
    referenced = set(re.findall(r'"([\w-]+\.dsc\.yaml)"', script))
    missing = {p.name for p in CONFIGS} - referenced - GENERATED
    assert not missing, f"configs not applied by apply-config.ps1: {missing}"


@pytest.mark.parametrize("filename", ["taskbar.dsc.yaml", "configuration.dsc.yaml"])
def test_taskbar_settings_use_registry_not_buggy_resource(filename):
    configured = resources(ROOT / filename)
    assert not [
        r for r in configured if r["resource"] == "Microsoft.Windows.Developer/Taskbar"
    ]
    advanced = (
        "HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\CurrentVersion"
        "\\Explorer\\Advanced"
    )
    search = (
        "HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\CurrentVersion\\Search"
    )
    expected = {
        "TaskbarSearchIconOnly": (search, "SearchboxTaskbarMode", 1),
        "TaskbarAlignmentMiddle": (advanced, "TaskbarAl", 1),
        "TaskbarHideLabelsAlways": (advanced, "TaskbarGlomLevel", 0),
        "TaskbarTaskViewShow": (advanced, "ShowTaskViewButton", 1),
        "TaskbarWidgetsHide": (advanced, "TaskbarDa", 0),
    }
    by_id = {r.get("id"): r for r in configured}
    for rid, (key, name, value) in expected.items():
        r = by_id[rid]
        assert r["resource"] == "PSDscResources/Registry"
        assert r["settings"] == {
            "Key": key,
            "ValueName": name,
            "ValueData": value,
            "ValueType": "DWord",
            "Force": True,
            "Ensure": "Present",
        }


@pytest.mark.parametrize("filename", ["start-menu.dsc.yaml", "configuration.dsc.yaml"])
def test_start_menu_size_is_forced_small(filename):
    matches = [
        r for r in resources(ROOT / filename) if r.get("id") == "StartMenuSizeSmall"
    ]
    assert len(matches) == 1
    settings = matches[0]["settings"]
    assert settings["Key"] == (
        "HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\CurrentVersion\\Start"
    )
    assert settings["ValueName"] == "StartMenuSize"
    assert settings["ValueType"] == "DWord"
    assert settings["ValueData"] == 1


@pytest.mark.parametrize("filename", ["start-menu.dsc.yaml", "configuration.dsc.yaml"])
def test_start_menu_sections_are_configured(filename):
    expected = {
        "AllAppsViewMode": 2,
        "ShowRecentSection": 0,
        "ShowPinnedSection": 1,
        "ShowFrequentList": 0,
        "ShowAllAppsSection": 1,
    }
    configured = {
        r["settings"]["ValueName"]: r["settings"]["ValueData"]
        for r in resources(ROOT / filename)
        if r.get("id", "").startswith("StartMenuShow")
        or r.get("id") == "StartMenuAllAppsViewMode"
    }
    assert configured == expected


@pytest.mark.parametrize("filename", ["explorer.dsc.yaml", "configuration.dsc.yaml"])
def test_customizable_context_menu_overrides(filename):
    overrides = [
        r for r in resources(ROOT / filename)
        if r.get("id", "").startswith("ContextMenu")
    ]
    prefix = (
        "HKEY_LOCAL_MACHINE\\SYSTEM\\CurrentControlSet\\Control"
        "\\FeatureManagement\\Overrides\\8\\"
    )
    expected = {
        (prefix + encoded_id, name): value
        for encoded_id in ("4055089295", "156965516", "1853201550")
        for name, value in (("EnabledState", 2), ("EnabledStateOptions", 0))
    }
    assert len(overrides) == len(expected)
    assert {
        (r["settings"]["Key"], r["settings"]["ValueName"]): r["settings"]["ValueData"]
        for r in overrides
    } == expected
    for r in overrides:
        assert r["resource"] == "PSDscResources/Registry"
        assert r["settings"]["ValueType"] == "DWord"
        assert r["settings"]["Ensure"] == "Present"
        assert r["settings"]["Force"] is True
    minimum = load(ROOT / filename)["properties"]["assertions"][0]["settings"]["MinVersion"]
    assert tuple(map(int, minimum.split("."))) >= (10, 0, 26200, 9818)


@pytest.mark.parametrize("filename", ["explorer.dsc.yaml", "configuration.dsc.yaml"])
def test_user_profile_is_pinned_to_explorer_navigation_pane(filename):
    matches = [
        r for r in resources(ROOT / filename)
        if r.get("id") == "UserProfileNavigationPane"
    ]
    assert len(matches) == 1
    assert matches[0]["resource"] == "PSDscResources/Registry"
    assert matches[0]["settings"] == {
        "Key": (
            "HKEY_CURRENT_USER\\Software\\Classes\\CLSID"
            "\\{59031a47-3f72-44a7-89c5-5595fe6b30ee}"
        ),
        "ValueName": "System.IsPinnedToNameSpaceTree",
        "ValueData": 1,
        "ValueType": "DWord",
        "Force": True,
        "Ensure": "Present",
    }


@pytest.mark.parametrize("filename", ["explorer.dsc.yaml", "configuration.dsc.yaml"])
def test_explorer_full_path_titlebar(filename):
    matches = [
        r for r in resources(ROOT / filename) if r.get("id") == "FullPathTitlebar"
    ]
    assert len(matches) == 1
    resource = matches[0]
    assert resource["resource"] == "PSDscResources/Registry"
    assert resource["settings"] == {
        "Key": (
            "HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\CurrentVersion"
            "\\Explorer\\CabinetState"
        ),
        "ValueName": "FullPath",
        "ValueData": 1,
        "ValueType": "DWord",
        "Force": True,
        "Ensure": "Present",
    }


@pytest.mark.parametrize("filename", ["explorer.dsc.yaml", "configuration.dsc.yaml"])
def test_explorer_compact_view(filename):
    matches = [
        r for r in resources(ROOT / filename) if r.get("id") == "ExplorerCompactView"
    ]
    assert len(matches) == 1
    resource = matches[0]
    assert resource["resource"] == "PSDscResources/Registry"
    assert resource["settings"] == {
        "Key": (
            "HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\CurrentVersion"
            "\\Explorer\\Advanced"
        ),
        "ValueName": "UseCompactMode",
        "ValueData": 1,
        "ValueType": "DWord",
        "Force": True,
        "Ensure": "Present",
    }


def test_modern_boot_animation_override():
    filename = "boot-animation.dsc.yaml"
    configured = resources(ROOT / filename)
    prefix = (
        "HKEY_LOCAL_MACHINE\\SYSTEM\\CurrentControlSet\\Control"
        "\\FeatureManagement\\Overrides\\8\\4172144782"
    )
    expected = {
        (prefix, "EnabledState"): 2,
        (prefix, "EnabledStateOptions"): 0,
    }
    assert {
        (r["settings"]["Key"], r["settings"]["ValueName"]): r["settings"]["ValueData"]
        for r in configured
    } == expected
    for resource in configured:
        assert resource["resource"] == "PSDscResources/Registry"
        assert resource["settings"]["ValueType"] == "DWord"
        assert resource["settings"]["Ensure"] == "Present"
        assert resource["settings"]["Force"] is True
    minimum = load(ROOT / filename)["properties"]["assertions"][0]["settings"]["MinVersion"]
    assert minimum == "10.0.26200"


def test_feature_61014711_override():
    configured = resources(ROOT / "explorer.dsc.yaml")
    key = (
        "HKEY_LOCAL_MACHINE\\SYSTEM\\CurrentControlSet\\Control"
        "\\FeatureManagement\\Overrides\\8\\1852553359"
    )
    expected = {
        ("Feature61014711Enabled", key, "EnabledState"): 2,
        ("Feature61014711Options", key, "EnabledStateOptions"): 0,
    }
    assert {
        (r["id"], r["settings"]["Key"], r["settings"]["ValueName"]): r["settings"]["ValueData"]
        for r in configured
        if r.get("id", "").startswith("Feature61014711")
    } == expected


def test_hevc_download_instructions_use_current_product_id():
    script = next(
        r["settings"]["SetScript"]
        for r in resources(ROOT / "software.dsc.yaml")
        if r.get("id") == "hevc-video-extensions-from-device-manufacturer"
    )
    assert "HEVC Video Extensions from Device Manufacturer: type ProductId, value 9n4wgh0z6vhq" in script
