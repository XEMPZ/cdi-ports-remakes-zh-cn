# CD-i 四作汉化补丁、中间产物、技术报告与攻略合集

> **声明 / Legal Notice**  
> 本仓库**不包含任何受版权保护的原版 ROM、ISO、完整游戏可执行文件（`.exe`）、完整 `data.win`、音频或视频文件**。  
> 所有玩家自制重制版补丁均以 **xdelta3 二进制差分（`.xdelta`）** 与 JSON/PNG 覆盖层形式提供；所有静态重编译版补丁均以 **`git diff` 补丁 + 新增汉化源码/字库生成脚本** 形式提供。使用者须自备合法原版文件并核对 SHA-256。

---

## 收录范围

### A. 4 款 CD-i 静态重编译 PC 版源码补丁（`patches/static-recomp/`）
- **Hotel Mario**（`hotel-mario-static-recomp`）：Plane A/B 分离无损擦除标题与子菜单（`单人游戏/双人游戏/最高分/演示`、`玩家 1/新游戏/读取存档`）、55 条动态 UI 汉化与字幕管线。
- **Link: The Faces of Evil**（`link-faces-of-evil-static-recomp`）：3 点羊皮纸卷轴展开防闪烁判定、中文菜单/OSD/字幕管线、`make_font_atlas.py`。
- **Zelda: The Wand of Gamelon**（`zelda-wand-of-gamelon-static-recomp`）：同上，含 HD 滤镜适配。
- **Zelda's Adventure**（`zelda-adventures-static-recomp`）：D3D11 `psrgba` 着色器透明叠加石板中文菜单（`za_menu_zh.rgba`）、字形特征存档名识别与语音字幕回归修复。

### B. 3 款玩家自制 GameMaker 重制版差分补丁（`patches/fan-remakes/`）
- **FOER v1.4.2 (zh-CN)**：修复 `font_kurale` → `font_mashanzheng` 缺字方块、英文过宽裁切、分隔线穿过文字、俄语/英文 UI 残留、57 条长文本智能换行，并将 `（民乐）` 误译修正为 **`（宫殿音乐）`**（全字库内零缺字）、`合成音：` → `（合成音）`。
- **WOGR v1.4.2 (zh-CN)**：同款字库/分隔线/俄语与 UI 残留修复、49 条长文本智能换行（已实测 `Impa's Wisdom` 与背包）。
- **ZeldasAdventure v0.1.4 (zh-CN)**：修复 `StringsCN.json` 残留人名，并修复**上游 `v0.1.4` 经典模式（`RemasteredMode=0`）进图必崩 Bug**（`Entity_Parent_NPC_Solid` / `Entity_TempObject_EarthBossDoor_North` 等缺失 `OriginX`/`OriginY`，详见 `patches/fan-remakes/ZAR_classic_mode_fix.gml.diff`）。

### C. 中间产物、工具与报告
- `intermediates/`：原整合包文本/脚本与本次二次修补偏移/参数详表（`fix_specs.md`），方便社区发现 Bug 后自行修补。
- `tools/apply_xdelta_patches.py`：带 SHA-256 严格校验的一键打补丁脚本。
- `tools/gm_capture.py`：Win32 自动截图与按键测试脚本（`PrintWindow` + `BitBlt` 回退）。
- `tools/undertale-mod-mcp-fixes.patch`：针对 `Genouka/UndertaleModTool` `UndertaleModMcp` 的 3 处上游 Bug 修复补丁（stdout JSON-RPC 污染、YYC `data.win` 加载崩溃、Windows `FileStream` 共享冲突）。
- `docs/技术报告.md` + `docs/screenshots/`：完整逆向、汉化、排错与实机验收报告（含 30 张实机截图）。
- `guides/CD-i/`：四作独立单文件离线 HTML 攻略 + `名词对照.txt` + Markdown 源稿（左侧固定目录，零外部依赖）。

---

## 快速应用玩家自制版补丁

1. 安装 `xdelta3`（Windows 推荐 `scoop install xdelta`）。
2. 执行（不会修改原版目录，会自动复制到 `--dst`）：

```powershell
python tools/apply_xdelta_patches.py --game FOER --src "FOER v1.4.2 (Windows)" --dst "FOER v1.4.2 (zh-CN)"
python tools/apply_xdelta_patches.py --game WOGR --src "WOGR v1.4.2 (Windows)" --dst "WOGR v1.4.2 (zh-CN)"
python tools/apply_xdelta_patches.py --game ZAR  --src "ZeldasAdventure v0.1.4" --dst "ZeldasAdventure v0.1.4 (zh-CN)"
```

3. 启动中文：
   - `FOER` / `WOGR`：在 `%LOCALAPPDATA%\FOER\language.ini` 与 `%LOCALAPPDATA%\WOGR\language.ini` 写入：
     ```ini
     [settings]
     language="6"
     ```
   - `ZeldasAdventure`：启动后在设置 → 语言选「简体中文」，并开启字幕。

> **提示**：全部 `.xdelta` 与基线/目标 SHA-256 见 `patches/fan-remakes/manifest.json`，所有 5 个差分补丁均已通过 round-trip 逐字节一致校验。

---

## 自行排查与修补 Bug 指引

- **核查 `ZAR` 代码 / 地图 / 崩溃**：使用 `Genouka/UndertaleModTool` 的 `UndertaleModMcp`（打上 `tools/undertale-mod-mcp-fixes.patch` 后编译）可直接反编译与修改 `ZAR` 全部 `2,268` 条 GML 代码。
- **`ZAR` 内置开发者调试模式**：存档栏位名设为 `MVBARICKMAN`（全大写）：小键盘 `0` 满血免疫死亡、`5` +250 卢比、`7` 全宝物、`8` 2 倍速、`9` 切换 0..8 号地图、`/` 点亮全部 470 个探索格（大地图本身是“探索迷雾”机制，开局仅亮出生格属正常设计）。
- **`FOER` / `WOGR` 改字避坑**：二作是 **GMS2 YYC 原生编译**（`data.win` 无 `CODE` 块），文本位于 `.exe` 内且须严格等长原地替换（NUL 填充）；改动中文字幕前务必检查字符是否在 `font_mashanzheng` 烘焙图集内，避免出现 `□`。
- **已知未改项与诚实局限**：详见 `docs/技术报告.md` 第 11–12 节。欢迎提 Issue / PR 继续完善后段关卡与 `Thanks for playing!` 等尾句。
