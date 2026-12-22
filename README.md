# computer-dsc

Windows configuration files using DSC (Desired State Configuration).

## Configuration Files

- **ui-theme.dsc.yaml** - Dark mode settings
- **taskbar.dsc.yaml** - Taskbar configuration and icon size
- **start-menu.dsc.yaml** - Start menu settings and forced enablement of the new size and section controls (Windows 11 build 26200.9278 or newer)
- **search.dsc.yaml** - Forced enablement of the new WinUI taskbar Search (Windows 11 build 26200.10248 or newer)
- **desktop.dsc.yaml** - Desktop icon settings and layout
- **explorer.dsc.yaml** - Windows Explorer settings and customizable context menu (Windows 11 build 26200.9818 or newer)
- **boot-animation.dsc.yaml** - Modern sign-in, shutdown, and restart animation (Windows 11 build 26200 or newer)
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

# Apply each file separately instead of one merged run
.\apply-config.ps1 -Individual
```

By default the script applies the single merged `configuration.dsc.yaml` (or
`configuration-no-software.dsc.yaml` with `-SkipSoftware`), so there is one
agreement prompt and Explorer restarts once at the end.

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
winget configure --file https://raw.githubusercontent.com/kmj251/computer-dsc/refs/heads/main/boot-animation.dsc.yaml --accept-configuration-agreements
```

### Merged (all files in one run)
```powershell
winget configure --file https://raw.githubusercontent.com/kmj251/computer-dsc/refs/heads/main/configuration.dsc.yaml --accept-configuration-agreements
```

`configuration.dsc.yaml` and `configuration-no-software.dsc.yaml` are
**generated** from the modular files; do not edit them. After changing any
`*.dsc.yaml` part, run `python build-config.py` (CI runs `--check`). The merged
files drop the per-file Explorer restart scripts and add a single one at the end.

### Taskbar settings

`taskbar.dsc.yaml` and the merged `configuration.dsc.yaml` set the taskbar
through per-user registry values instead of the
`Microsoft.Windows.Developer/Taskbar` resource, which failed while testing the
current state with `Cannot convert null to type "SearchBoxMode"` even for valid
values. The values are: search icon only (`SearchboxTaskbarMode=1`), centered
(`TaskbarAl=1`), labels always hidden (`TaskbarGlomLevel=0`), Task View shown
(`ShowTaskViewButton=1`), and Widgets hidden (`TaskbarDa=0`). The standalone
configuration restarts Explorer to apply them; the merged configuration restarts
Explorer once at the end.

### New Start menu controls

Both `start-menu.dsc.yaml` and the merged `configuration.dsc.yaml` require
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

### File size units in File Explorer

The legacy `configuration.dsc.yaml` persistently enables ViVeTool feature ID
**61014711**, which makes File Explorer's Details view show file sizes in
appropriate KB, MB, or GB units instead of only KB. Its encoded
FeatureManagement registry ID is `1852553359`; no ViVeTool download is needed.
A **Windows restart** is required for the override to take effect.

To revert to Windows-managed behavior, remove the `Feature61014711*` resources
from any configuration you continue applying, then delete the override subkey
and restart Windows:

```powershell
Remove-Item -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Control\FeatureManagement\Overrides\8\1852553359' -Recurse -ErrorAction Stop
```

### User profile in the File Explorer navigation pane

`explorer.dsc.yaml` and the merged `configuration.dsc.yaml` pin the current
user's profile folder to the left navigation pane. This adds only the profile
folder; it does not enable **Show all folders**.

Apply the standalone Explorer configuration from an administrator PowerShell:

```powershell
winget configure --file .\explorer.dsc.yaml --accept-configuration-agreements
```

Explorer is restarted by the configuration. To undo this setting, remove the
`UserProfileNavigationPane` resource from any configuration you continue applying,
then remove its per-user registry value and restart Explorer:

```powershell
Remove-ItemProperty -LiteralPath 'HKCU:\Software\Classes\CLSID\{59031a47-3f72-44a7-89c5-5595fe6b30ee}' -Name 'System.IsPinnedToNameSpaceTree' -ErrorAction Stop
```

### New taskbar Search

`search.dsc.yaml` and the merged `configuration.dsc.yaml` require Windows 11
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

### Customizable context menu

`explorer.dsc.yaml` and the merged `configuration.dsc.yaml` enable the new
Windows 11 context menu customization experience. The standalone Explorer
configuration requires build **26200.9818 or newer**; the merged configuration
retains its higher minimum build requirement for the new Search.

Both configurations also enable File Explorer's **Compact View**, including
the left navigation pane, by setting `UseCompactMode` to `1` for the current
user.

DSC persistently enables feature IDs **60813048**, **49453572**, and **61934903**,
including the additional flags needed on some builds, as described in the
[enablement instructions](https://pureinfotech.com/enable-customizable-context-menu-windows-11/).
Their encoded registry IDs are `4055089295`, `156965516`, and `1853201550`.
Each override sets DWORD `EnabledState=2` and `EnabledStateOptions=0` under
`HKLM:\SYSTEM\CurrentControlSet\Control\FeatureManagement\Overrides\8\`.
No ViVeTool download is needed.

Run in an administrator PowerShell, then **restart Windows**:

```powershell
winget configure --file .\explorer.dsc.yaml --accept-configuration-agreements
```

After restarting, right-click a file or folder and select **Customize menu**,
or open **Settings > Personalization > Context menu** to choose which commands
and app extensions appear. Restarting Explorer alone is not sufficient for
these persistent overrides. These are undocumented feature overrides, not a
supported policy; availability may vary with Windows updates.

To revert to Windows-managed rollout behavior, remove the six `ContextMenu*`
resources from any configuration you continue applying, then run in an
administrator PowerShell and restart:

```powershell
Remove-Item -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Control\FeatureManagement\Overrides\8\4055089295' -Recurse -ErrorAction Stop
Remove-Item -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Control\FeatureManagement\Overrides\8\156965516' -Recurse -ErrorAction Stop
Remove-Item -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Control\FeatureManagement\Overrides\8\1853201550' -Recurse -ErrorAction Stop
```

### Modern sign-in and shutdown animation

`boot-animation.dsc.yaml` requires Windows 11 build **26200 or newer** and
persistently enables ViVeTool feature ID **59728252**, replacing the legacy
spinning dots with the modern boot animation on sign-in, shutdown, and restart
screens. Its encoded FeatureManagement registry ID is `4172144782`; no ViVeTool
download is needed. A **Windows restart** is required for the override to take
effect.

Run in an administrator PowerShell:

```powershell
winget configure --file .\boot-animation.dsc.yaml --accept-configuration-agreements
```

To revert to Windows-managed behavior, remove the `BootAnimation*` resources
from any configuration you continue applying, then delete the override key and
restart Windows:

```powershell
Remove-Item -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Control\FeatureManagement\Overrides\8\4172144782' -Recurse -ErrorAction Stop
```
