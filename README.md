# CD-i 作品的 PC 重编译版 / 玩家重制版 / GB·GBC 移植版 汉化补丁与工具合集

> **重要说明 / Important Notice**  
> 本仓库针对的是 **CD-i 四作的社区重编译 PC 版、GameMaker Studio 玩家重制版与 GB Studio（GB/GBC）玩家移植版**，**并非 Philips CD-i 原版光盘镜像（原版另见 [CD-i 四作原版汉化实验项目](https://github.com/XEMPZ/cdi-original-games-zh-cn)）**。
> **版权声明**：本仓库**不包含任何受版权保护的原版 ROM、ISO、完整 `.exe`、完整 `data.win`、音频或视频文件**；所有补丁仅以 **`xdelta3` / `BPS` 差分补丁、`git diff` 源码补丁、JSON/PNG 覆盖层及中间脚本产物**形式发布。使用者须自备合法原版文件并核对 SHA-256。


## 2026-12-30 最新补丁

八作现有正式版已重新核对：FOER/WOGR 的原版 EXE 直接差分合并语音补译与地图地名修订；社区重编译 Link/Wand 增加独立原盘地图双语差分；ZA 社区版升级 edge38 字幕（987 条）；GB/GBC 两个 BPS 升级 edge35。Hotel Mario 和 ZAR 已核查、原补丁无需变更。

详细变更、已知未解语音、测试范围与校验值见 [八作终审发布说明](docs/2026-12-30-final-audit.md)。原始游戏文件请自行准备，仓库不提供完整镜像或可执行游戏。

---

**[八作操作指南](docs/八作操作指南.md)**  ·  [离线网页版](docs/八作操作指南.html)  ·  [纯文本版](docs/八作操作指南.txt)

按启动程序名查找对应版本的键盘与手柄操作、快速存读档、作弊方法和新手玩法。HTML 版请下载后用浏览器打开。

本轮变更和验证范围见[八作回归记录](docs/回归测试.md)。DX 中文修订版 v5 补齐了“饥肠辘辘”的字形，修正了乞丐对话的分页。请用原版 ROM 应用新版 BPS。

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
| **Zelda's Adventure DX (`v2.2.0`, GB / GBC 双版)** | GB Studio 4.x | 源码：[john-lay/zeldas-adventure](https://github.com/john-lay/zeldas-adventure)<br>试玩/下载：[john-lay.itch.io/zeldas-adventure](https://john-lay.itch.io/zeldas-adventure) | **BPS 差分补丁**（DMG 黑白 & GBC 彩色双版）：1,164 字 12×12 字库、401 节点/803 页文本，已检查缺字占位符 |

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
│   ├── apply_static_patches.py  # 校验上游提交、应用源码补丁并复制运行时资源
│   ├── check_patches.py        # 离线检查汉化资源、差分与字幕时间
│   ├── make_font_atlas.py      # 四作共用的双通道字库生成器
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
安装 `xdelta3`（Windows 可用 `scoop install xdelta`）。目标目录须为空或尚未创建，源目录和目标目录不能互相嵌套。

```powershell
python tools/apply_xdelta_patches.py --game FOER --src "FOER v1.4.2 (Windows)" --dst "FOER v1.4.2 (zh-CN)"
python tools/apply_xdelta_patches.py --game WOGR --src "WOGR v1.4.2 (Windows)" --dst "WOGR v1.4.2 (zh-CN)"
python tools/apply_xdelta_patches.py --game ZAR  --src "ZeldasAdventure v0.1.4" --dst "ZeldasAdventure v0.1.4 (zh-CN)"
```

- **FOER / WOGR**　Windows 安装脚本会尝试用系统的 .NET Framework 4 编译附带的 [中文设置工具](tools/GameSettings.cs)。关闭游戏后，运行输出目录的 `中文设置.exe` 即可开启中文字幕、选择 1 至 6 倍窗口或全屏、设置自动保存或解锁奖励菜单。调试功能默认不解锁。要使用上帝模式或无限物品，请进游戏后在“奖励”里按 Z 切换。详见[八作操作指南](docs/八作操作指南.md)。
- 若没有生成工具，在各自的 `%LOCALAPPDATA%\FOER` 或 `%LOCALAPPDATA%\WOGR` 目录下，将 `language.ini` 的 `[settings]` 中的 `language` 设为 `"6"`。在 `savedata.ini` 的 `[options]` 中设置 `fullscreen="0"` 和 `window_scale="2"` 即可使用两倍窗口。倍率可填 1 至 6，窗口在启动小图结束后居中。设置前请备份原文件，保留已有存档区。
- `ZAR`：启动后在设置 → 语言选「简体中文」，并开启字幕。

### 2. GB / GBC `Zelda's Adventure DX v2.2.0`（`BPS`）
使用 Flips / Floating IPS 或任意 BPS 补丁工具，将 `patches/gb-gbc-demake/` 下对应补丁打到自备原版 ROM（基线 SHA-256：`4eff20602acae5629814c93d9f8b363906654f94fefde2cfc50632f521335f23`）：
- GBC 彩色版：`Zeldas_Adventure_DX_v2.2.0_CN_fixed.bps`（SHA-256：`983c7443b1ddbd63aad818e3e2aed30c1fdcb3394b5636df79643e27b226e469`）
- DMG 黑白版：`Zeldas_Adventure_DX_v2.2.0_CN_DMG_fixed.bps`（SHA-256：`1298ff768c1fa032aa5296585e9ee7402a8b4b244c41680c30f52efabf12fbf5`）

开局即可按 **Start** 打开或收起背包，**Select** 打开地图，**B** 使用当前武器或法术，**A** 用于交互和确认。模拟器的键盘映射可自行更改。[调试生命值和复位方法](docs/回归测试.md#操作与调试)。

### 3. 四作 PC 静态重编译版（源码补丁）
请使用下表对应的上游提交。脚本按提交号识别游戏，检查本地改动、同名文件与补丁，再一次性复制所需文件，包括共享的 `gpu_preference.h` 和林克、加梅隆的语音索引。

| 上游项目 | 测试提交 |
| --- | --- |
| hotel-mario-static-recomp | `119a70edcde8ff5644e66bd212b5ec66a51f8de5` |
| link-faces-of-evil-static-recomp | `67c1d8c3df091b5ea97461cc7a1151371d3e72f3` |
| zelda-adventures-static-recomp | `4f27deb971203c7ead00cb805810096c3f8b36a9` |
| zelda-wand-of-gamelon-static-recomp | `ea07346c21f617a6d67278c896181b9c6b267086` |

以《林克》为例，在汉化仓库根目录运行以下 PowerShell 命令。其余三作替换仓库名和提交号即可。

```powershell
git clone https://github.com/tools81/link-faces-of-evil-static-recomp.git ../link-zh
git -C ../link-zh checkout --detach 67c1d8c3df091b5ea97461cc7a1151371d3e72f3
python tools/apply_static_patches.py ../link-zh --check
python tools/apply_static_patches.py ../link-zh
# 按上游说明将自己的对应版本光盘文件放入 ../link-zh/rom/ 后编译
& ../link-zh/build.bat
```

- Link / Wand 的原盘地图双语修订在 `patches/static-recomp/map-bilingual/`。使用 Python 3.11+ 和精确匹配的自备原盘复制件：`python tools/apply_map_patch.py link "Link - The Faces of Evil (USA).bin" "Link-map-bilingual.bin"`（Wand 把 `link` 改成 `wand`）。把输出放到上游要求的 `rom/` 文件名下使用；也可用 `--undo` 选择新输出路径恢复原盘。该地图差分不适用于原版 CD-i 汉化镜像，不要将完整游戏文件上传。
- 需要 Git、Python 3、VS 2022 C++ 桌面开发组件、Windows SDK 及 CMake。汉化钩子随 `tools/gen.py` 生成，重新编译不需要手改 `gen/`。
- 运行时将 `font_atlas.rgba`、`ui_strings.txt`、`subtitles.txt` 以及对应游戏的 `voice_map.bin`、`za_menu_zh.rgba` 保留在程序旁。修改译文后用 `python tools/make_font_atlas.py --font <字体路径> --subs <字幕路径> <UI词表路径> --out <上游目录>` 重建字库并重新编译。需要 Pillow 和 Fusion Pixel 12px 简体中文等宽字体。
- 程序通过 DXGI 优先选择高性能硬件。可在启动前用 `$env:CDI_GPU = "Quadro P4000"` 指定显卡名称的一部分，区分大小写。未匹配时仍按性能选择。设为 `default` 可沿用系统默认。检查 `saves/recomp.log` 或 `saves_hd/recomp.log` 中的 `GPU:` 行确认实际设备。
- 在汉化仓库执行 `python tools/check_patches.py` 可离线校验资源。该检查不需要镜像，游戏内效果与回放结果见[回归记录](docs/回归测试.md)。

---

《邪恶之颜》和《加梅隆之杖》的帮助字幕同时依赖更新后的程序、字幕表和字库。从旧补丁升级时请在干净的上游版本重新应用补丁并编译。

## 自行修补与调试指南

- **`ZAR` 代码与地图调试**：为 `Genouka/UndertaleModTool` 的 `UndertaleModMcp` 应用 `tools/undertale-mod-mcp-fixes.patch` 后编译，即可通过 MCP 直接反编译修改 `ZAR` 全部 2,268 条 GML 代码。
- **`ZAR` 内置调试模式**：存档名设为 `MVBARICKMAN`（全大写）→ 小键盘 `0` 满血、`5` +250 卢比、`7` 全部宝物、`8` 2 倍速、`9` 切换 0..8 号地图、`/` 点亮托莱马克全部 470 个探索格（大地图本身为探索迷雾机制，非空白 Bug）。
- **`FOER` / `WOGR` 改字避坑**：二作为 YYC 原生编译，文本在 `.exe` 内且须严格等长原地替换；修改中文字幕前先核查字符是否位于 `font_mashanzheng` 烘焙图集内，避免 `□`。
- **GB/GBC 源码重编译**：参考 `intermediates/gb-gbc-demake/` 内脚本与 `GB_GBC_TEST_REPORT.md`（若需重编字库请自行下载开源字体 `fusion-pixel-12px-monospaced-zh_hans.ttf`）。
- **诚实局限说明**：各版本未遍历的后段关卡/商店/Boss 与尾句均已如实记录在 `docs/技术报告.md` 与 `docs/GB_GBC_TEST_REPORT.md`，欢迎提交 Issue / PR 共建完善！

## 许可证 / License

本仓库当前版本中项目权利人有权许可的原创成果采用 [MITNC-1.0（MIT + NO CLAUDE）](LICENSE)，不改变上游项目、原游戏、第三方字体、代码或资源的原始许可。详见 [LICENSE-SCOPE.md](LICENSE-SCOPE.md)。
