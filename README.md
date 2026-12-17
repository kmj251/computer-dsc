# computer-dsc

Windows configuration files using DSC (Desired State Configuration).

## Configuration Files

- **ui-theme.dsc.yaml** - Dark mode settings
- **taskbar.dsc.yaml** - Taskbar configuration and icon size
- **start-menu.dsc.yaml** - Start menu settings and forced enablement of the new size and section controls (Windows 11 build 26200.9278 or newer)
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
```powershell
winget configure --file https://raw.githubusercontent.com/kmj251/computer-dsc/refs/heads/main/ui-theme.dsc.yaml --accept-configuration-agreements
winget configure --file https://raw.githubusercontent.com/kmj251/computer-dsc/refs/heads/main/taskbar.dsc.yaml --accept-configuration-agreements
winget configure --file https://raw.githubusercontent.com/kmj251/computer-dsc/refs/heads/main/start-menu.dsc.yaml --accept-configuration-agreements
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

To apply the local changes, run in an administrator PowerShell:

```powershell
winget configure --file .\start-menu.dsc.yaml --accept-configuration-agreements
```

After restarting, open **Settings > Personalization > Start** and confirm the
Small/Large size options and Pinned, Recent, and All section toggles are present.
The configuration enables the controls without choosing a size or hiding sections.
These are undocumented Windows feature overrides, not a supported policy;
future updates may change or ignore them.

To return these two flags to Windows-managed rollout behavior, first remove the
four `StartMenuRollout*` / `StartMenuCustomization*` resources from any configuration
you continue applying. Then remove only their override keys in an administrator
PowerShell and restart:

```powershell
Remove-Item -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Control\FeatureManagement\Overrides\8\940684430' -Recurse -ErrorAction Stop
Remove-Item -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Control\FeatureManagement\Overrides\8\3539182222' -Recurse -ErrorAction Stop
```
