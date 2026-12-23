# CD-i 作品的 PC 重编译版 / 玩家重制版 / GB·GBC 移植版 汉化补丁与工具合集

> **重要说明 / Important Notice**  
> 本仓库针对的是 **CD-i 四作的社区重编译 PC 版、GameMaker Studio 玩家重制版与 GB Studio（GB/GBC）玩家移植版**，**并非 Philips CD-i 原版光盘镜像（原版 CD-i ISO/BIN 尚未汉化）**。  
> **版权声明**：本仓库**不包含任何受版权保护的原版 ROM、ISO、完整 `.exe`、完整 `data.win`、音频或视频文件**；所有补丁仅以 **`xdelta3` / `BPS` 差分补丁、`git diff` 源码补丁、JSON/PNG 覆盖层及中间脚本产物**形式发布。使用者须自备合法原版文件并核对 SHA-256。

---

## 收录作品与上游项目 / 下载地址一览

### A. 4 款 CD-i 静态重编译 PC 版（68000 → C，MSVC 原生运行）

将原版 CD-i 光盘程序静态重编译为原生 Windows 程序（需自备合法光盘镜像提供音视频数据流）：

| 游戏 | 上游开源项目与地址 | 简介 | 本仓库补丁位置 |
| --- | --- | --- | --- |
| **Hotel Mario**（马里奥宾馆） | [tools81/hotel-mario-static-recomp](https://github.com/tools81/hotel-mario-static-recomp) | 原生 Windows 静态重编译版，支持 CD-RTOS/MCD212/D3D11 与 Cartoon HD 滤波 | `patches/static-recomp/hotel-mario-static-recomp/` |
| **Link: The Faces of Evil**（林克：邪恶之颜） | [tools81/link-faces-of-evil-static-recomp](https://github.com/tools81/link-faces-of-evil-static-recomp) | 原生 Windows 静态重编译版，支持实时 D3D11 渲染与外挂中文 UI/字幕 | `patches/static-recomp/link-faces-of-evil-static-recomp/` |
| **Zelda: The Wand of Gamelon**（塞尔达：加梅隆之杖） | [tools81/zelda-wand-of-gamelon-static-recomp](https://github.com/tools81/zelda-wand-of-gamelon-static-recomp) | 原生 Windows 静态重编译版，重编译 `cdi_zelda` 与 `cdi_bumper` 模块 | `patches/static-recomp/zelda-wand-of-gamelon-static-recomp/` |
| **Zelda's Adventure**（塞尔达的冒险） | [tools81/zelda-adventures-static-recomp](https://github.com/tools81/zelda-adventures-static-recomp) | 原生 Windows 静态重编译版（基于 PAL/欧版），支持 D3D11 透明图层叠加 | `patches/static-recomp/zelda-adventures-static-recomp/` |

### B. 4 款玩家自制重制版 / GB·GBC 移植版

| 游戏 / 版本 | 引擎 | 上游项目 / 下载地址 | 本仓库补丁内容 |
| --- | --- | --- | --- |
| **The Faces of Evil Remastered (`FOER v1.4.2`)** | GameMaker Studio 2 (YYC) | [Internet Archive 归档 (`foer-wogr-patched-12-9-20`)](https://archive.org/details/foer-wogr-patched-12-9-20)（原发布页已下架） | `xdelta3` 差分：修补缺字方块、ASCII 墨宽、分隔线偏移、俄语/UI 残留、57 条智能换行、`（民乐）`→`（宫殿音乐）`、`合成音：`→`（合成音）` |
| **The Wand of Gamelon Remastered (`WOGR v1.4.2`)** | GameMaker Studio 2 (YYC) | [Internet Archive 归档 (`foer-wogr-patched-12-9-20`)](https://archive.org/details/foer-wogr-patched-12-9-20)（原发布页已下架） | `xdelta3` 差分：修补缺字方块、ASCII 墨宽、分隔线偏移、俄语/UI 残留、49 条智能换行（实测 `Impa's Wisdom` 与背包） |
| **Zelda's Adventure Remastered (`ZAR v0.1.4`)** | GameMaker Studio 2 (VM) | [JappaWakka/ZeldasAdventureRemastered](https://github.com/JappaWakka/ZeldasAdventureRemastered) | `xdelta3` 差分 + `Localization/` JSON/PNG：**修复上游 `v0.1.4` 经典模式（`RemasteredMode=0`）`OriginX` 必崩 Bug**、修正 `Shurmak` 残留、实测全 7 座神庙地图与教程 WebM 字幕 |
| **Zelda's Adventure DX (`v2.2.0`, GB / GBC 双版)** | GB Studio 4.x | 源码：[john-lay/zeldas-adventure](https://github.com/john-lay/zeldas-adventure)<br>试玩/下载：[john-lay.itch.io/zeldas-adventure](https://john-lay.itch.io/zeldas-adventure) | **BPS 差分补丁**（DMG 黑白 & GBC 彩色双版）：1,164 字 12×12 字库、401 节点/803 页文本、静态审计 `p0=0,p1=0,p2=0`、MesenCE 16/16 即时存档 `MAD=0.0000` |

---

## 目录结构

```text
cdi-ports-remakes-zh-cn/
├── patches/
│   ├── static-recomp/        # 四作 PC 静态重编译版 git diff 与新增汉化源码/图集
│   ├── fan-remakes/          # FOER / WOGR / ZAR 的 xdelta3 差分、manifest.json、ZAR_Localization 与经典模式修复 diff
│   └── gb-gbc-demake/        # Zelda's Adventure DX v2.2.0 的 DMG (.gb) 与 GBC (.gbc) BPS 补丁
├── intermediates/
│   ├── fix_specs.md          # FOER / WOGR / ZAR 二次修补偏移、字库重定向与排版参数表
│   ├── original_patch_bundle/# 玩家自制三作原整合包文本/脚本/翻译映射
│   └── gb-gbc-demake/        # GB/GBC 全套脚本、字库 C 表、静态审计报告 static_audit.json 与 QA 脚本
├── tools/
│   ├── apply_xdelta_patches.py
│   ├── gm_capture.py         # Win32 自动截图与按键驱动脚本（PrintWindow + BitBlt 回退）
│   └── undertale-mod-mcp-fixes.patch  # Genouka/UndertaleModTool MCP 3 处上游 Bug 修复补丁
├── docs/
│   ├── 技术报告.md            # CD-i PC 重编译版 + 玩家自制三作完整技术与验收报告（含 30+ 截图）
│   ├── GB_GBC_TEST_REPORT.md # GB/GBC DX v2.2.0 QA 实测报告
│   ├── GB_GBC_BUG_LOG.md     # GB/GBC 历史缺陷与修复记录
│   └── screenshots/          # 全部实机验证截图（含 gb_gbc/dmg 与 gb_gbc/gbc 对比图）
└── guides/CD-i/              # 四作独立离线单文件 HTML 攻略 + 名词对照.txt + Markdown 源稿
```

---

## 快速应用补丁

### 1. 玩家自制 GameMaker 三作（`xdelta3`）
安装 `xdelta3`（Windows 推荐 `scoop install xdelta`），执行：

```powershell
python tools/apply_xdelta_patches.py --game FOER --src "FOER v1.4.2 (Windows)" --dst "FOER v1.4.2 (zh-CN)"
python tools/apply_xdelta_patches.py --game WOGR --src "WOGR v1.4.2 (Windows)" --dst "WOGR v1.4.2 (zh-CN)"
python tools/apply_xdelta_patches.py --game ZAR  --src "ZeldasAdventure v0.1.4" --dst "ZeldasAdventure v0.1.4 (zh-CN)"
```

- `FOER` / `WOGR`：在 `%LOCALAPPDATA%\FOER\language.ini` 与 `%LOCALAPPDATA%\WOGR\language.ini` 写入 `[settings]` + `language="6"`。
- `ZAR`：启动后在设置 → 语言选「简体中文」，并开启字幕。

### 2. GB / GBC `Zelda's Adventure DX v2.2.0`（`BPS`）
使用 Flips / Floating IPS 或任意 BPS 补丁工具，将 `patches/gb-gbc-demake/` 下对应补丁打到自备原版 ROM（基线 SHA-256：`4eff20602acae5629814c93d9f8b363906654f94fefde2cfc50632f521335f23`）：
- GBC 彩色版：`Zeldas_Adventure_DX_v2.2.0_CN_fixed.bps`（SHA-256：`2e2f9c7443383cbf5a7cf310cb51c1c48b9979ca9115639406ba4711e989525b`）
- DMG 黑白版：`Zeldas_Adventure_DX_v2.2.0_CN_DMG_fixed.bps`（SHA-256：`26d72c843fc71a1e7bc5700f435858b52c072a2f51f7944a9bab8682c6766bff`）

### 3. 四作 PC 静态重编译版（源码补丁）
拉取上方 `tools81/*` 对应源码仓库后，应用 `patches/static-recomp/<game>/changes.patch` 并拷入同目录新增的 `font_atlas.*`、`runtime/*`、`subtitles.txt`、`ui_strings.txt` 等文件，再按上游 CMake/MSVC 流程编译（需自备合法光盘镜像）。

---

## 自行修补与调试指南

- **`ZAR` 代码与地图调试**：为 `Genouka/UndertaleModTool` 的 `UndertaleModMcp` 应用 `tools/undertale-mod-mcp-fixes.patch` 后编译，即可通过 MCP 直接反编译修改 `ZAR` 全部 2,268 条 GML 代码。
- **`ZAR` 内置调试模式**：存档名设为 `MVBARICKMAN`（全大写）→ 小键盘 `0` 满血、`5` +250 卢比、`7` 全部宝物、`8` 2 倍速、`9` 切换 0..8 号地图、`/` 点亮托莱马克全部 470 个探索格（大地图本身为探索迷雾机制，非空白 Bug）。
- **`FOER` / `WOGR` 改字避坑**：二作为 YYC 原生编译，文本在 `.exe` 内且须严格等长原地替换；修改中文字幕前先核查字符是否位于 `font_mashanzheng` 烘焙图集内，避免 `□`。
- **GB/GBC 源码重编译**：参考 `intermediates/gb-gbc-demake/` 内脚本与 `GB_GBC_TEST_REPORT.md`（若需重编字库请自行下载开源字体 `fusion-pixel-12px-monospaced-zh_hans.ttf`）。
- **诚实局限说明**：各版本未遍历的后段关卡/商店/Boss 与尾句均已如实记录在 `docs/技术报告.md` 与 `docs/GB_GBC_TEST_REPORT.md`，欢迎提交 Issue / PR 共建完善！
