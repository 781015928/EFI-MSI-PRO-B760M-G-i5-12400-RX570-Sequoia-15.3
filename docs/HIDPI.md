# 远程屏幕共享清晰度（HiDPI）

## 问题
在 1080P 物理显示器上通过 macOS 自带的「屏幕共享.app」（VNC）从 Retina 客户端远程，画面看起来明显模糊。原因：
- 12400 这台 macOS 在 1080P 屏上默认是 LoDPI 渲染（每个像素 1×）
- Retina 客户端要在自己屏上 1:1 显示，但服务端只给了 1080P 像素，等于客户端要把每个像素放大显示
- 字体抗锯齿在 Sequoia 默认还是关的，雪上加霜

## 解决（两步）

### 1. 启用 HiDPI 1080P
让 macOS 内部以 3840×2160 渲染再缩放到 1080P 输出。需要给显示器注入 EDID Override。

最简单的办法：
```bash
# 安装 BetterDisplay 一次（用完可以删，但 EDID Override 要保留）
curl -L -o /tmp/bd.dmg "https://github.com/waydabber/BetterDisplay/releases/download/v4.3.4/BetterDisplay-v4.3.4.dmg"
hdiutil attach -nobrowse /tmp/bd.dmg
sudo cp -R "/Volumes/BetterDisplay/BetterDisplay.app" /Applications/
hdiutil detach "/Volumes/BetterDisplay"

# 打开 BetterDisplay → 选你的显示器 → 启用 "目标为默认的 HiDPI 分辨率"
# 重启
# 系统设置 → 显示器 → 选 1920×1080 (HiDPI)
```

或者直接用本仓库 `extras/DisplayProductID-c156`（仅针对 PHL 273V7）：
```bash
sudo mkdir -p /Library/Displays/Contents/Resources/Overrides/DisplayVendorID-410c
sudo cp extras/DisplayProductID-c156 /Library/Displays/Contents/Resources/Overrides/DisplayVendorID-410c/
sudo chown root:wheel /Library/Displays/Contents/Resources/Overrides/DisplayVendorID-410c/DisplayProductID-c156
# 重启或注销重新登录
```

### 2. 启用字体抗锯齿
```bash
defaults -currentHost write -g AppleFontSmoothing -int 2
defaults write -g CGFontRenderingFontSmoothingDisabled -bool NO
# 注销重新登录或重启
```
