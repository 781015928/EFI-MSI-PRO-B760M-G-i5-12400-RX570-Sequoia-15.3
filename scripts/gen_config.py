#!/usr/bin/env python3
"""
Generate OpenCore config.plist for:
  - CPU: Intel i5-12400 (Alder Lake, 6P+0E, no E-core)
  - MB:  MSI PRO B760M-G (MS-7D90), no Wi-Fi/Bluetooth
  - GPU: AMD RX 570 (Polaris 10)
  - RAM: 32GB DDR5 5600
  - Target: macOS Sequoia (15.3) — image: macOS_Sequoia_15.3_24D60_OC_PE_ZD.dmg
  - SMBIOS: MacPro7,1

Re-run this script whenever a kext/SSDT/setting changes.
Output: efi-final/EFI/OC/config.plist
"""
import plistlib
import pathlib
import sys
from collections import OrderedDict

ROOT = pathlib.Path(__file__).resolve().parent.parent
EFI_OC = ROOT / "efi-final" / "EFI" / "OC"
OUT = EFI_OC / "config.plist"

# ---- SMBIOS (iMacPro1,1) ----
# ⚠️  请用 OpenCore 的 macserial 生成你自己的，不要直接用占位值！
#     ./macserial -m iMacPro1,1 -g -n 1
#     uuidgen
#     openssl rand -hex 6
SMBIOS_PRODUCT     = "iMacPro1,1"
SMBIOS_SERIAL      = "REPLACE_ME_SERIAL"      # macserial 输出第一段
SMBIOS_MLB         = "REPLACE_ME_MLB"         # macserial 输出第二段
SMBIOS_UUID        = "REPLACE_ME_UUID"        # uuidgen
SMBIOS_ROM_HEX     = "AABBCCDDEEFF"           # openssl rand -hex 6 (大写)

# ---- Boot args ----
# Aligned with old 13.6 EFI (which worked on this exact machine):
#   alcid=12, watchdog=0, npci=0x2000, agdpmod=pikera, dk.e1000=0 e1000=0
# Plus debug flags for verbose install:
BOOT_ARGS = " ".join([
    "-v",                       # verbose (remove after install works)
    "keepsyms=1",               # keep panic symbols
    "debug=0x100",              # do not reboot on panic
    "alcid=12",                 # AppleALC: ALC897 layout (old EFI used 12)
    "watchdog=0",               # disable watchdog (old EFI)
    "agdpmod=pikera",           # WhateverGreen: avoid Polaris DP black-screen
    "npci=0x2000",              # CRITICAL: PCI config-space access for 12-gen
    "dk.e1000=0",               # disable DriverKit e1000 (avoid hang on no-Intel-NIC)
    "e1000=0",                  # disable e1000 driver (old EFI)
])

def b(x):
    return plistlib.Data(x) if hasattr(plistlib, "Data") else x

def hexd(s):
    """Build a bytes payload from hex (used by plistlib for <data>)."""
    return bytes.fromhex(s.replace(" ", ""))

# Auto-discover kexts under EFI/OC/Kexts
# Order matters — parents (Lilu, VirtualSMC) must come before plugins.
KEXT_PRIORITY = {
    "Lilu.kext": 0,
    "VirtualSMC.kext": 1,
    "WhateverGreen.kext": 2,
    "AppleALC.kext": 3,
    "RestrictEvents.kext": 4,
    "CpuTscSync.kext": 5,
    "CryptexFixup.kext": 6,        # Sequoia: cryptex
    "NVMeFix.kext": 7,             # NVMe power mgmt
    "SMCProcessor.kext": 8,
    "SMCSuperIO.kext": 9,
    "LucyRTL8125Ethernet.kext": 10,
    "USBToolBox.kext": 11,
    "UTBDefault.kext": 12,
}

def kext_sort_key(name):
    return (KEXT_PRIORITY.get(name, 99), name)

def list_kexts():
    kexts_dir = EFI_OC / "Kexts"
    names = [k.name for k in kexts_dir.iterdir() if k.name.endswith(".kext")]
    names.sort(key=kext_sort_key)

    entries = []
    for name in names:
        k = kexts_dir / name
        info_plist = k / "Contents" / "Info.plist"
        if not info_plist.exists():
            continue
        with open(info_plist, "rb") as f:
            ip = plistlib.load(f)
        exec_name = ip.get("CFBundleExecutable", "")
        exec_path = ""
        if exec_name:
            exec_path = f"Contents/MacOS/{exec_name}"
            if not (k / exec_path).exists():
                exec_path = ""
        entries.append({
            "Arch":          "Any",
            "BundlePath":    name,
            "Comment":       "",
            "Enabled":       True,
            "ExecutablePath": exec_path,
            "MaxKernel":     "",
            "MinKernel":     "",
            "PlistPath":     "Contents/Info.plist",
        })
    return entries

# Auto-discover SSDTs under EFI/OC/ACPI
def list_acpis():
    acpi_dir = EFI_OC / "ACPI"
    out = []
    for a in sorted(acpi_dir.iterdir()):
        if not a.name.endswith(".aml"):
            continue
        out.append({
            "Comment":  "",
            "Enabled":  True,
            "Path":     a.name,
        })
    return out

# Auto-discover Drivers under EFI/OC/Drivers
def list_drivers():
    drv_dir = EFI_OC / "Drivers"
    out = []
    for d in sorted(drv_dir.iterdir()):
        if not d.name.endswith(".efi"):
            continue
        out.append({
            "Arguments": "",
            "Comment":   "",
            "Enabled":   True,
            "LoadEarly": False,    # only OpenVariableRuntimeDxe needs True
            "Path":      d.name,
        })
    return out

# Auto-discover Tools
def list_tools():
    t_dir = EFI_OC / "Tools"
    out = []
    if not t_dir.exists():
        return out
    for t in sorted(t_dir.iterdir()):
        if not t.name.endswith(".efi"):
            continue
        out.append({
            "Arguments":      "",
            "Auxiliary":      True,
            "Comment":        "",
            "Enabled":        True,
            "Flavour":        "Auto",
            "FullNvramAccess": False,
            "Name":           t.stem,
            "Path":           t.name,
            "RealPath":       False,
            "TextMode":       False,
        })
    return out

config = {
    # ============================== ACPI ==============================
    "ACPI": {
        "Add": list_acpis(),    # MaLd0n.aml (all-in-one ACPI from old 13.6 EFI)
        "Delete": [],
        "Patch": [
            # From old 13.6 EFI: rename ADBG to XDBG to fix debug crash
            {
                "Base":           "",
                "BaseSkip":       0,
                "Comment":        "ADBG to XDBG",
                "Count":          1,
                "Enabled":        True,
                "Find":           bytes.fromhex("41444247"),       # "ADBG"
                "Limit":          0,
                "Mask":           b"",
                "OemTableId":     b"",
                "Replace":        bytes.fromhex("58444247"),       # "XDBG"
                "ReplaceMask":    b"",
                "Skip":           0,
                "TableLength":    0,
                "TableSignature": b"",
            },
        ],
        "Quirks": {
            "FadtEnableReset":   True,    # old EFI: true
            "NormalizeHeaders":  False,
            "RebaseRegions":     True,    # old EFI: true
            "ResetHwSig":        False,
            "ResetLogoStatus":   True,
            "SyncTableIds":      False,
        },
    },

    # ============================== Booter ==============================
    # 12th-gen Alder Lake quirks set per OpenCore install guide
    "Booter": {
        "MmioWhitelist": [],
        "Patch": [],
        # Quirks aligned with old 13.6 EFI (proven on this exact machine)
        "Quirks": {
            "AllowRelocationBlock":   False,
            "AvoidRuntimeDefrag":     True,
            "ClearTaskSwitchBit":     False,
            "DevirtualiseMmio":       True,
            "DisableSingleUser":      False,
            "DisableVariableWrite":   False,
            "DiscardHibernateMap":    False,
            "EnableSafeModeSlide":    True,
            "EnableWriteUnprotector": False,   # 12th-gen: OFF
            "FixupAppleEfiImages":    True,
            "ForceBooterSignature":   False,
            "ForceExitBootServices":  False,
            "ProtectMemoryRegions":   False,
            "ProtectSecureBoot":      False,
            "ProtectUefiServices":    True,    # old EFI: TRUE (changed)
            "ProvideCustomSlide":     True,
            "ProvideMaxSlide":        0,
            "RebuildAppleMemoryMap":  True,
            "ResizeAppleGpuBars":     0,       # old EFI: 0 (changed from -1)
            "SetupVirtualMap":        True,    # old EFI: TRUE — CRITICAL for this board
            "SignalAppleOS":          False,
            "SyncRuntimePermissions": True,
        },
    },

    # ============================== DeviceProperties ==============================
    # Aligned with old 13.6 EFI: empty — IGPU handled by MaLd0n.aml at ACPI layer.
    "DeviceProperties": {
        "Add": {},
        "Delete": {},
    },

    # ============================== Kernel ==============================
    "Kernel": {
        "Add": list_kexts(),
        "Block": [],
        "Emulate": {
            # 12th-gen CPU does NOT need CPUID spoof when ProvideCurrentCpuInfo=true
            "Cpuid1Data": hexd(""),
            "Cpuid1Mask": hexd(""),
            "DummyPowerManagement": False,
            "MaxKernel":           "",
            "MinKernel":           "",
        },
        "Force": [],
        "Patch": [],
        # Kernel Quirks aligned with old 13.6 EFI
        "Quirks": {
            "AppleCpuPmCfgLock":            False,  # old EFI: false (use Xcpm only)
            "AppleXcpmCfgLock":             True,   # CFG Lock soft-fix
            "AppleXcpmExtraMsrs":           False,
            "AppleXcpmForceBoost":          False,
            "CustomPciSerialDevice":        False,
            "CustomSMBIOSGuid":             False,
            "DisableIoMapper":              True,
            "DisableIoMapperMapping":       True,   # old EFI: TRUE (changed)
            "DisableLinkeditJettison":      True,
            "DisableRtcChecksum":           True,   # old EFI: TRUE (changed)
            "ExtendBTFeatureFlags":         False,
            "ExternalDiskIcons":            False,
            "ForceAquantiaEthernet":        False,
            "ForceSecureBootScheme":        False,
            "IncreasePciBarSize":           False,
            "LapicKernelPanic":             False,
            "LegacyCommpage":               False,
            "PanicNoKextDump":              True,
            "PowerTimeoutKernelPanic":      True,
            "ProvideCurrentCpuInfo":        True,   # 12th-gen Alder Lake: REQUIRED
            "SetApfsTrimTimeout":           -1,
            "ThirdPartyDrives":             False,
            "XhciPortLimit":                True,   # old EFI: TRUE (changed)
        },
        "Scheme": {
            "CustomKernel":   False,
            "FuzzyMatch":     True,
            "KernelArch":     "x86_64",
            "KernelCache":    "Auto",
        },
    },

    # ============================== Misc ==============================
    "Misc": {
        "BlessOverride": [],
        "Boot": {
            "ConsoleAttributes":  0,
            "HibernateMode":      "None",
            "HibernateSkipsPicker": False,
            "HideAuxiliary":      True,
            "InstanceIdentifier": "",
            "LauncherOption":     "Disabled",
            "LauncherPath":       "Default",
            "PickerAttributes":   17,
            "PickerAudioAssist":  False,
            "PickerMode":         "External",       # use OpenCanopy GUI
            "PickerVariant":      "Auto",
            "PollAppleHotKeys":   False,
            "ShowPicker":         True,
            "TakeoffDelay":       0,
            "Timeout":            5,
        },
        "Debug": {
            "AppleDebug":       True,
            "ApplePanic":       True,
            "DisableWatchDog":  True,
            "DisplayDelay":     0,
            "DisplayLevel":     2147483650,
            "LogModules":       "*",
            "SysReport":        False,
            "Target":           67,                  # log to screen + on-disk + serial
        },
        "Entries": [],
        "Security": {
            "AllowSetDefault":   True,
            "ApECID":            0,
            "AuthRestart":       False,
            "BlacklistAppleUpdate": True,
            "DmgLoading":        "Signed",
            "EnablePassword":    False,
            "ExposeSensitiveData": 6,
            "HaltLevel":         2147483648,
            "PasswordHash":      hexd(""),
            "PasswordSalt":      hexd(""),
            "ScanPolicy":        0,                  # allow all bootable
            "SecureBootModel":   "Disabled",         # disable for hackintosh install
            "Vault":             "Optional",
        },
        "Serial": {
            "Init":              False,
            "Override":          False,
            "Custom": {
                "BaudRate":              115200,
                "ClockRate":             1843200,
                "DetectCable":           False,
                "ExtendedTxFifoSize":    64,
                "FifoControl":           7,
                "LineControl":           3,
                "PciDeviceInfo":         hexd("FF"),
                "RegisterAccessWidth":   8,
                "RegisterBase":          1016,
                "RegisterStride":        1,
                "UseHardwareFlowControl": False,
                "UseMmio":               False,
            },
        },
        "Tools": list_tools(),
    },

    # ============================== NVRAM ==============================
    "NVRAM": {
        "Add": {
            "4D1FDA02-38C7-4A6A-9CC6-4BCCA8B30102": {
                "rtc-blacklist": hexd(""),
            },
            "4D1EDE05-38C7-4A6A-9CC6-4BCCA8B38C14": {
                "DefaultBackgroundColor": hexd("00000000"),
                "UIScale":                hexd("01"),
            },
            "7C436110-AB2A-4BBB-A880-FE41995C9F82": {
                "ForceDisplayRotationInEFI": 0,
                "boot-args":          BOOT_ARGS,
                "csr-active-config":  hexd("000FFF00"),    # aligned with old EFI (full SIP off)
                "prev-lang:kbd":      b"en-US:0",
                "run-efi-updater":    b"No",
            },
        },
        "Delete": {
            "4D1EDE05-38C7-4A6A-9CC6-4BCCA8B38C14": [
                "UIScale",
                "DefaultBackgroundColor",
            ],
            "7C436110-AB2A-4BBB-A880-FE41995C9F82": [
                "boot-args",
                "csr-active-config",
                "prev-lang:kbd",
            ],
        },
        "LegacyOverwrite": False,
        "LegacySchema": {},
        "WriteFlash": True,
    },

    # ============================== PlatformInfo ==============================
    "PlatformInfo": {
        "Automatic":         True,
        "CustomMemory":      False,
        "Generic": {
            "AdviseFeatures":      False,
            "MaxBIOSVersion":      False,
            "MLB":                 SMBIOS_MLB,
            "ProcessorType":       0,
            "ROM":                 hexd(SMBIOS_ROM_HEX),
            "SpoofVendor":         True,
            "SystemMemoryStatus":  "Auto",
            "SystemProductName":   SMBIOS_PRODUCT,
            "SystemSerialNumber":  SMBIOS_SERIAL,
            "SystemUUID":          SMBIOS_UUID,
        },
        "UpdateDataHub":     True,
        "UpdateNVRAM":       True,
        "UpdateSMBIOS":      True,
        "UpdateSMBIOSMode":  "Create",
        "UseRawUuidEncoding": False,
    },

    # ============================== UEFI ==============================
    "UEFI": {
        "APFS": {
            "EnableJumpstart": True,
            "GlobalConnect":   False,
            "HideVerbose":     True,
            "JumpstartHotPlug": False,
            "MinDate":         -1,
            "MinVersion":      -1,
        },
        "AppleInput": {
            "AppleEvent":              "Builtin",
            "CustomDelays":            False,
            "GraphicsInputMirroring":  True,
            "KeyInitialDelay":         50,
            "KeySubsequentDelay":      5,
            "PointerDwellClickTimeout": 0,
            "PointerDwellDoubleClickTimeout": 0,
            "PointerDwellRadius":      0,
            "PointerPollMask":         -1,
            "PointerPollMax":          80,
            "PointerPollMin":          10,
            "PointerSpeedDiv":         1,
            "PointerSpeedMul":         1,
        },
        "Audio": {
            "AudioCodec":          0,
            "AudioDevice":         "",
            "AudioOutMask":        -1,
            "AudioSupport":        False,
            "DisconnectHda":       False,
            "MaximumGain":         -15,
            "MinimumAssistGain":   -30,
            "MinimumAudibleGain":  -55,
            "PlayChime":           "Auto",
            "ResetTrafficClass":   False,
            "SetupDelay":          0,
        },
        "ConnectDrivers":       True,
        "Drivers":              list_drivers(),
        "Input": {
            "KeyFiltering":        False,
            "KeyForgetThreshold":  5,
            "KeySupport":          True,
            "KeySupportMode":      "Auto",
            "KeySwap":             False,
            "PointerSupport":      False,
            "PointerSupportMode":  "ASUS",
            "TimerResolution":     50000,
        },
        "Output": {
            "ClearScreenOnModeSwitch": False,
            "ConsoleFont":             "",
            "ConsoleMode":             "",
            "DirectGopRendering":      False,
            "ForceResolution":         False,
            "GopBurstMode":            False,
            "GopPassThrough":          "Disabled",
            "IgnoreTextInGraphics":    False,
            "InitialMode":             "Auto",
            "ProvideConsoleGop":       True,
            "ReconnectGraphicsOnConnect": False,
            "ReconnectOnResChange":    False,
            "ReplaceTabWithSpace":     False,
            "Resolution":              "Max",
            "SanitiseClearScreen":     False,
            "TextRenderer":            "BuiltinGraphics",
            "UIScale":                 -1,
            "UgaPassThrough":          False,
        },
        "ProtocolOverrides": {
            "AppleAudio":           False,
            "AppleBootPolicy":      False,
            "AppleDebugLog":        False,
            "AppleEg2Info":         False,
            "AppleFramebufferInfo": False,
            "AppleImageConversion": False,
            "AppleImg4Verification": False,
            "AppleKeyMap":          False,
            "AppleRtcRam":          False,
            "AppleSecureBoot":      False,
            "AppleSmcIo":           False,
            "AppleUserInterfaceTheme": False,
            "DataHub":              False,
            "DeviceProperties":     False,
            "FirmwareVolume":       True,
            "HashServices":         False,
            "OSInfo":               False,
            "PciIo":                False,
            "UnicodeCollation":     False,
        },
        "Quirks": {
            "ActivateHpetSupport":      False,
            "DisableSecurityPolicy":    False,
            "EnableVectorAcceleration": True,
            "EnableVmx":                False,
            "ExitBootServicesDelay":    0,
            "ForceOcWriteFlash":        False,
            "ForgeUefiSupport":         False,
            "IgnoreInvalidFlexRatio":   False,
            "ReleaseUsbOwnership":      True,
            "ReloadOptionRoms":         False,
            "RequestBootVarRouting":    True,
            "ResizeGpuBars":            -1,
            "ResizeUsePciRbIo":         False,
            "ShimRetainProtocol":       False,
            "TscSyncTimeout":           0,
            "UnblockFsConnect":         False,
        },
        "ReservedMemory":        [],
        "Unload":                [],
    },
}

# Use plistlib XML format (binary plist is also valid but XML is what OpenCore expects)
with open(OUT, "wb") as f:
    plistlib.dump(config, f, sort_keys=False)

print(f"Wrote {OUT}")
print(f"  ACPI:    {len(config['ACPI']['Add'])} entries")
print(f"  Kexts:   {len(config['Kernel']['Add'])} entries")
print(f"  Drivers: {len(config['UEFI']['Drivers'])} entries")
print(f"  Tools:   {len(config['Misc']['Tools'])} entries")
