#!/usr/bin/env pwsh
# Apply all DSC configurations

param(
    [switch]$Local,
    [switch]$SkipSoftware
)

$configs = @(
    "ui-theme.dsc.yaml",
    "taskbar.dsc.yaml",
    "start-menu.dsc.yaml",
    "search.dsc.yaml",
    "desktop.dsc.yaml",
    "explorer.dsc.yaml",
    "boot-animation.dsc.yaml"
)

if (-not $SkipSoftware) {
    $configs += "software.dsc.yaml"
}

$baseUrl = "https://raw.githubusercontent.com/kmj251/computer-dsc/refs/heads/main"

Write-Host "Starting DSC configuration..." -ForegroundColor Green

$ready = $true

if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    Write-Host "winget was not found. Install App Installer from the Microsoft Store first." -ForegroundColor Red
    $ready = $false
}

if ($ready) {
    $isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    if (-not $isAdmin) {
        Write-Host "Enabling 'winget configure' requires an administrator PowerShell. Re-run as administrator." -ForegroundColor Red
        $ready = $false
    }
}

# Prerequisite PowerShell provider and modules, installed when missing
if ($ready) {
    try {
        $nugetMinimumVersion = [version]'2.8.5.201'
        $nugetProvider = Get-PackageProvider -Name NuGet -ListAvailable -ErrorAction SilentlyContinue |
            Where-Object { [version]$_.Version -ge $nugetMinimumVersion } |
            Select-Object -First 1
        if (-not $nugetProvider) {
            Write-Host "Installing the NuGet package provider..." -ForegroundColor Cyan
            Install-PackageProvider -Name NuGet -MinimumVersion $nugetMinimumVersion -Scope CurrentUser -Force -Confirm:$false -ErrorAction Stop | Out-Null
        }

        Import-PackageProvider -Name NuGet -MinimumVersion $nugetMinimumVersion -Force -ErrorAction Stop | Out-Null

        $module = 'Microsoft.WinGet.Client'
        if (-not (Get-Module -ListAvailable -Name $module)) {
            Write-Host "Installing prerequisite module $module from PSGallery..." -ForegroundColor Cyan
            $gallery = Get-PSRepository -Name PSGallery -ErrorAction Stop
            $restoreGalleryPolicy = $gallery.InstallationPolicy -ne 'Trusted'
            try {
                if ($restoreGalleryPolicy) {
                    Set-PSRepository -Name PSGallery -InstallationPolicy Trusted -ErrorAction Stop
                }
                Install-Module -Name $module -Repository PSGallery -Scope CurrentUser -Force -AllowClobber -Confirm:$false -ErrorAction Stop
            } finally {
                if ($restoreGalleryPolicy) {
                    Set-PSRepository -Name PSGallery -InstallationPolicy $gallery.InstallationPolicy -ErrorAction Stop
                }
            }
        }
    } catch {
        Write-Host "Could not install PowerShell prerequisites: $($_.Exception.Message)" -ForegroundColor Red
        $ready = $false
    }
}

# 'winget configure' is not always enabled on a new PC
if ($ready) {
    Write-Host "Enabling 'winget configure'..." -ForegroundColor Cyan
    winget configure --enable
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Failed to enable 'winget configure' (exit code $LASTEXITCODE)" -ForegroundColor Red
        $ready = $false
    }
}

# Skip all configs on failure; 'exit' would close the window when run via 'irm | iex'
if (-not $ready) {
    $configs = @()
}

foreach ($config in $configs) {
    Write-Host "`nApplying $config..." -ForegroundColor Cyan
    
    if ($Local) {
        $filePath = Join-Path $PSScriptRoot $config
        winget configure --file $filePath --accept-configuration-agreements
    } else {
        $url = "$baseUrl/$config"
        winget configure --file $url --accept-configuration-agreements
    }
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Failed to apply $config" -ForegroundColor Red
    } else {
        Write-Host "Successfully applied $config" -ForegroundColor Green
    }
}

if ($ready) {
    Write-Host "`nConfiguration complete!" -ForegroundColor Green
} else {
    Write-Host "`nConfiguration aborted." -ForegroundColor Red
}
