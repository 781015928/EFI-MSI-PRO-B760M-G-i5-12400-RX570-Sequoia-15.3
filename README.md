# EFI for MSI PRO B760M-G + i5-12400 + RX 570 on macOS Sequoia 15.3

OpenCore EFI 配置，适用于以下硬件组合，已在实机上长期运行 macOS Sequoia 15.3。

![macOS](https://img.shields.io/badge/macOS-Sequoia%2015.3-blue)
![OpenCore](https://img.shields.io/badge/OpenCore-0.9.x-orange)
![CPU](https://img.shields.io/badge/CPU-i5--12400-green)
![GPU](https://img.shields.io/badge/GPU-RX%20570-red)

## 硬件配置

| 部件 | 型号 | 备注 |
|---|---|---|
| **主板** | MSI PRO B760M-G (MS-7D90) | BIOS `E7D90IMS.A10` 2023-03-23 |
| **CPU** | Intel Core i5-12400 | Alder Lake, 6P+0E, 12 线程 |
| **核显** | UHD 730 | BIOS 屏蔽（PEG 模式 + IGD Multi-Monitor Disabled） |
| **独显** | AMD Radeon RX 570 4GB | Polaris 10，伪装成 Navi14 (RX 5500 XT) 借用驱动 |
| **内存** | 32 GB DDR5 5600MHz (2× 16GB) | Samsung |
| **网卡** | Realtek RTL8125B (2.5GbE) | LucyRTL8125Ethernet.kext |
| **声卡** | Realtek ALC897 | layout-id = 12 (`alcid=12`) |
| **Wi-Fi/蓝牙** | 无（主板自带不支持） | — |
| **存储** | NVMe SSD | VMD Disabled |

## 实测状态

- ✅ Turbo Boost 4.0 GHz 全核满载实测
- ✅ ALC897 完整 5 输出 + 2 输入（前面板耳机 / Line Out / S/PDIF / 麦克风 / Line In）
- ✅ HDMI 音频
- ✅ Metal 3 GPU 加速
- ✅ 2.5GbE 有线网络
- ✅ 关于本机正确显示 "6-Core Intel Core i5"
- ⚠️ 内存类型字符串显示 "RAM" 而不是 "DDR5"（macOS boot.efi 自身不识别 SMBIOS type=34，无法修复）

## BIOS 必备设置

| 路径 | 选项 | 值 |
|---|---|---|
| Settings → Advanced → Integrated Graphics Configuration | Initiate Graphic Adapter | **PEG** |
|  | IGD Multi-Monitor | **Disabled** |
| Settings → Advanced → Integrated Peripherals → RAID Configuration (Intel VMD) | VMD Controller | **Disabled** |
| Settings → Advanced → PCIe/PCI Sub-system Settings | Above 4G Decoding | **Enabled** |
|  | Re-Size BAR Support | Enabled (可选) |
| Settings → Advanced → USB Configuration | XHCI Hand-off | **Enabled** |
| Settings → Advanced → Power Management Setup | ErP Ready | **Disabled** |
| Settings → Advanced → Windows OS Configuration | Secure Boot | **Disabled** |
|  | MSI Fast Boot | **Disabled** |
| Settings → Boot | CSM / Launch CSM | **Disabled** |
|  | Boot mode select | **UEFI** |
| OC → Advanced CPU Configuration | Intel VT-d | **Disabled** |
|  | Intel SGX | **Disabled** |

> 显示器线必须从 **RX 570 独显**输出，不要插主板的 HDMI。

## 使用方法

### 1. 克隆此仓库

```bash
git clone https://github.com/781015928/EFI-MSI-PRO-B760M-G-i5-12400-RX570-Sequoia-15.3.git
cd EFI-MSI-PRO-B760M-G-i5-12400-RX570-Sequoia-15.3
```

### 2. ⚠️ 生成你自己的 SMBIOS（关键！不要用我的）

仓库里 `EFI/OC/config.plist` 的 SMBIOS 三码是**随机生成的占位值**。直接用会跟其他 fork 撞号，可能让你的 iCloud / iMessage / FaceTime 不可用。

用 OpenCore 自带的 `macserial` 生成自己的（iMacPro1,1）：

```bash
# 从 OpenCorePkg release 下载 macserial（Utilities/macserial/）
./macserial -m iMacPro1,1 -g -n 1
# 输出例如：F5KL20T2P7QM | F5K328902QXK3F7UE

# 生成新 UUID
uuidgen   # 例如：1E80985E-CCD5-4F65-BAE1-5C41FF8E0252

# 生成新 ROM（6 字节随机十六进制）
openssl rand -hex 6 | tr 'a-f' 'A-F'
```

然后修改 `EFI/OC/config.plist` 里这些位置（**4 处都要改**）：
- `PlatformInfo.Generic.{SystemSerialNumber, MLB, SystemUUID, ROM}`
- `PlatformInfo.DataHub.{SystemSerialNumber, SystemUUID}`
- `PlatformInfo.PlatformNVRAM.{SystemSerialNumber, MLB, SystemUUID, ROM}`
- `PlatformInfo.SMBIOS.{SystemSerialNumber, SystemUUID, BoardSerialNumber, ChassisSerialNumber}`

### 3. 部署 EFI

#### 方案 A：制作启动 U 盘（首次安装）
1. 准备 16GB+ USB 3.0 U 盘
2. 用 `asr restore` 写入完整 macOS Sequoia 安装镜像到 U 盘（不在此仓库内）
3. 挂载 U 盘的 EFI 分区，把本仓库的 `EFI/` 目录整体复制进去
4. 12400 主机插上 U 盘，开机按 `F11` 选 `UEFI: USB...`

#### 方案 B：替换现有 EFI（已经能进系统）
1. macOS 中执行 `sudo diskutil mount /dev/disk0s1`（挂载 SSD 的 EFI 分区）
2. 备份原 `/Volumes/EFI/EFI/`
3. 把本仓库的 `EFI/` 复制到 `/Volumes/EFI/`
4. 清掉 macOS 元数据：`find /Volumes/EFI/EFI -name "._*" -delete`
5. 重启

### 4. 远程屏幕共享清晰度（可选）

如果你也用 1080P 显示器 + Apple Screen Sharing 远程，画面会模糊。安装 [BetterDisplay](https://github.com/waydabber/BetterDisplay)，让它生成 EDID Override，然后系统设置 → 显示器 选 **HiDPI 1080×1080** 分辨率即可，详见 `docs/HIDPI.md`。

或者保留本仓库 `extras/DisplayProductID-c156` 文件（针对 PHL 273V7 的 HiDPI Override），放到：
```
/Library/Displays/Contents/Resources/Overrides/DisplayVendorID-410c/DisplayProductID-c156
```

## 仓库结构

```
.
├── EFI/                              ← 主体：开箱即用的 EFI（SMBIOS 已脱敏）
│   ├── BOOT/BOOTx64.efi
│   └── OC/
│       ├── ACPI/MaLd0n.aml           ← 集成的 ACPI 补丁（来自 OLARILA 风格）
│       ├── Drivers/                   ← HfsPlus / OpenCanopy / OpenRuntime / ResetNvramEntry
│       ├── Kexts/                     ← 15 个 kext（见下方清单）
│       ├── Resources/                 ← OpenCanopy 主题资源
│       ├── OpenCore.efi
│       └── config.plist
├── extras/
│   └── DisplayProductID-c156         ← PHL 273V7 HiDPI Override（可选）
├── scripts/
│   └── gen_config.py                  ← 重新生成 config.plist 的脚本（可选）
├── docs/
│   └── HIDPI.md                       ← 远程显示清晰度说明
├── LICENSE
└── README.md
```

## 包含的 Kext 清单

| Kext | 版本 | 作用 |
|---|---|---|
| Lilu | 1.7.2 | 基础补丁框架（所有 vit9696 系 kext 依赖） |
| VirtualSMC | 1.3.x | SMC 模拟（macOS 启动必需） |
| WhateverGreen | 1.6.x | 显卡补丁（RX 570 + 屏蔽核显） |
| AppleALC | 1.9.7 | 声卡注入（ALC897 layout 12） |
| RestrictEvents | 1.1.x | 屏蔽不必要的 GPU / CPU 警告 |
| CryptexFixup | 1.0.3 | Sequoia 15 必备（Cryptex 子系统修复） |
| NVMeFix | 1.1.x | NVMe SSD 电源管理 |
| LucyRTL8125Ethernet | 1.1.0 | Realtek 2.5GbE 网卡 |
| IntelMausi | — | Intel 网卡（备用） |
| RealtekRTL8111 | — | Realtek 1G 网卡（备用） |
| AppleIGC | — | Intel I225/I226 网卡（备用） |
| AtherosE2200Ethernet | — | Killer/Atheros 网卡（备用） |
| AirportBrcmFixup | — | 博通 Wi-Fi 卡（如果你后期加） |
| USBInjectAll | — | USB 端口注入（建议后期定制 USBMap） |
| XHCI-unsupported | — | XHCI 端口扩展 |

## 致谢

- 本 EFI 基于 [Acidanthera](https://github.com/acidanthera) 的 OpenCore + Lilu + WhateverGreen + AppleALC + VirtualSMC 等核心组件
- ACPI 集成补丁 `MaLd0n.aml` 来自 **MaLd0n / OLARILA** 大神的定制服务
- 参考了 [@luchina-gabriel/EFI-AsRock-B760M-PRO-RS-INTEL-i5-12400F-DDR5-RX570-4GB-WITHOUTWIFI-PUBLIC](https://github.com/luchina-gabriel/EFI-AsRock-B760M-PRO-RS-INTEL-i5-12400F-DDR5-RX570-4GB-WITHOUTWIFI-PUBLIC) 的硬件配对方案
- [CryptexFixup](https://github.com/acidanthera/CryptexFixup) 让 Sequoia 在非 Apple Silicon 上能跑

## License

MIT — 见 [LICENSE](LICENSE) 文件。

## 免责声明

黑苹果（Hackintosh）违反 Apple EULA，本仓库仅供学习研究使用。使用本配置造成的任何硬件损坏、数据丢失或服务封禁均由使用者自行承担。
