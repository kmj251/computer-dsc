# computer-dsc

Windows configuration files using DSC (Desired State Configuration).

## Configuration Files

- **ui-theme.dsc.yaml** - Dark mode settings
- **taskbar.dsc.yaml** - Taskbar configuration and icon size
- **start-menu.dsc.yaml** - Start menu settings and forced enablement of the new size and section controls (Windows 11 build 26200.9278 or newer)
- **search.dsc.yaml** - Forced enablement of the new WinUI taskbar Search (Windows 11 build 26200.10248 or newer)
- **desktop.dsc.yaml** - Desktop icon settings and layout
- **explorer.dsc.yaml** - Windows Explorer settings
- **software.dsc.yaml** - Software installation via WinGet, including the GitHub Copilot app and CLI

## Usage

Open PowerShell as Administrator and run:

### Quick Setup (Recommended)
```powershell
# From GitHub
irm https://raw.githubusercontent.com/kmj251/computer-dsc/refs/heads/main/apply-config.ps1 | iex

# Or download and run locally
.\apply-config.ps1 -Local

# Skip software installation
.\apply-config.ps1 -SkipSoftware
```

### Individual configurations
`winget configure` may be disabled on a new PC; the script installs the NuGet
package provider and `Microsoft.WinGet.Client` PowerShell module if missing, then
enables it automatically. It suppresses the NuGet confirmation prompts and
temporarily trusts PSGallery for the module install, restoring its previous policy
afterward. When running commands manually, enable it first:
```powershell
winget configure --enable
winget configure --file https://raw.githubusercontent.com/kmj251/computer-dsc/refs/heads/main/ui-theme.dsc.yaml --accept-configuration-agreements
winget configure --file https://raw.githubusercontent.com/kmj251/computer-dsc/refs/heads/main/taskbar.dsc.yaml --accept-configuration-agreements
winget configure --file https://raw.githubusercontent.com/kmj251/computer-dsc/refs/heads/main/start-menu.dsc.yaml --accept-configuration-agreements
winget configure --file https://raw.githubusercontent.com/kmj251/computer-dsc/refs/heads/main/search.dsc.yaml --accept-configuration-agreements
winget configure --file https://raw.githubusercontent.com/kmj251/computer-dsc/refs/heads/main/desktop.dsc.yaml --accept-configuration-agreements
winget configure --file https://raw.githubusercontent.com/kmj251/computer-dsc/refs/heads/main/explorer.dsc.yaml --accept-configuration-agreements
winget configure --file https://raw.githubusercontent.com/kmj251/computer-dsc/refs/heads/main/software.dsc.yaml --accept-configuration-agreements
```

### Legacy (all-in-one, including the GitHub Copilot app and CLI)
```powershell
winget configure --file https://raw.githubusercontent.com/kmj251/computer-dsc/refs/heads/main/configuration.dsc.yaml --accept-configuration-agreements
```

### New Start menu controls

Both `start-menu.dsc.yaml` and the legacy `configuration.dsc.yaml` require
Windows 11 build **26200.9278 or newer**. They persistently enable feature IDs
**61161244** (rollout prerequisite) and **61754985** (Start menu customization),
corresponding to `vivetool /enable /id:61161244,61754985`. See the
[build-specific instructions](https://www.windowslatest.com/2026/09/02/windows-11-users-were-right-about-the-giant-start-menu-and-microsoft-now-lets-you-shrink-it-using-these-steps/).
The prerequisite may also enable other features in the same rollout bundle.

No ViVeTool download is needed: DSC writes the persistent user-priority
FeatureManagement registry overrides, using encoded feature IDs
`940684430` and `3539182222`, respectively. The encoding and priority follow
[ViVe's feature configuration implementation](https://github.com/thebookisclosed/ViVe/blob/master/ViVe/FeatureManager.cs).
Each override sets DWORD `EnabledState` to `2` and `EnabledStateOptions` to `0`.
Unlike ViVeTool's runtime update, these registry changes require a **Windows
restart**; the configuration does not restart the PC automatically.
The configuration also sets the current user's
`HKCU\Software\Microsoft\Windows\CurrentVersion\Start\StartMenuSize` DWORD to
`1`, which forces the Start menu size to **Small**.
It also sets `AllAppsViewMode=2`, `ShowRecentSection=0`,
`ShowPinnedSection=1`, `ShowFrequentList=0`, and `ShowAllAppsSection=1` as
DWORD values under the same key.

To apply the local changes, run in an administrator PowerShell:

```powershell
winget configure --file .\start-menu.dsc.yaml --accept-configuration-agreements
```

After restarting, open **Settings > Personalization > Start** and confirm the
Small size is selected, the Pinned and All Apps sections are shown, and the
Recent section and frequent list are hidden. These are undocumented Windows
feature overrides, not a supported policy; future updates may change or ignore
them.

To return these two flags to Windows-managed rollout behavior, first remove the
four `StartMenuRollout*` / `StartMenuCustomization*` resources from any configuration
you continue applying. Then remove only their override keys in an administrator
PowerShell and restart:

```powershell
Remove-Item -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Control\FeatureManagement\Overrides\8\940684430' -Recurse -ErrorAction Stop
Remove-Item -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Control\FeatureManagement\Overrides\8\3539182222' -Recurse -ErrorAction Stop
```
To stop forcing the size, also remove the `StartMenuSizeSmall` resource from any
configuration you continue applying.
To stop forcing the section settings, remove the `StartMenuAllAppsViewMode` and
`StartMenuShow*` resources as well.

### New taskbar Search

`search.dsc.yaml` and the legacy `configuration.dsc.yaml` require Windows 11
build **26200.10248 or newer** (25H2) or 26300.10248 (26H2). They persistently
enable feature IDs **58381341** (new WinUI Search) and **61161304** (December
update feature bundle, which may enable other features), corresponding to
`vivetool /enable /id:58381341,61161304`. See the
[instructions](https://www.windowslatest.com/2026/12/14/windows-11s-modern-taskbar-search-released-how-to-enable-it-right-now/).

As with the Start menu controls, DSC writes the registry overrides directly
(encoded IDs `1002834574` and `2953950350`), so ViVeTool is not needed, but a
**Windows restart** is required. To revert, remove the `SearchBundle*` /
`ModernSearch*` resources, then delete those two override subkeys under
`HKLM:\SYSTEM\CurrentControlSet\Control\FeatureManagement\Overrides\8\`.
