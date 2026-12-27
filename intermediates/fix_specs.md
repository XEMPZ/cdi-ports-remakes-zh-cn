# 玩家自制三作汉化二次修补参数表（便于社区复现与排查）

## FOER 和 WOGR 的窗口设置

1.4.2 的窗口逻辑在 YYC 编译的 EXE 里。原版遇到 5、6 倍会退回小窗口。两份 EXE 差分扩展了三个画面比例分支，按 384×240、320×240 或宽屏 430×240 乘以所选倍率，调用游戏的窗口居中函数。只更新 data.win 无法启用新倍率。

[中文设置工具](../tools/GameSettings.cs) 读取各作 savedata.ini 中的 `[options]`，根据主屏可用区域和当前画面比例预选倍率。缺省值为 2，允许选择 1 至 6，超出建议值时先询问。全屏由 `fullscreen` 单独控制。调试开关只解锁原有奖励菜单，恢复时保留玩家原有的解锁状态。

## 1. FOER v1.4.2 (`FOER.exe` + `data.win`)
- **`data.win` 字库与排版修补**：
  - `FONT[4]` (`font_kurale`) 指针重定向至 `FONT[0]` (`font_mashanzheng`) @ `0x27738`（解决 `language="6"` 菜单 `□□□□` 缺字方块）。
  - `font_mashanzheng` 95 个 ASCII 字形（`0x20..0x7E`）从等宽 `w=18, shift=16` 收紧为按实际墨宽等比排列。
  - 所有字形单元顶部裁剪 3px 空留白（`gy += 3, gh = 18`；共 984 字形）。
  - 分隔线精灵原点偏移：`spr_underline_big.yorigin = -9`，`spr_underline_small(_1).yorigin = -10`。
- **`FOER.exe` 原地等长 UTF-8 修补**（NUL 填充，严禁超槽长）：
  - `0x32b21c` 处奖励菜单标题布局常量的引用从 165 改用 145，与加梅隆的同类布局一致。原始英文标题与“奖励”不会再重叠。
  - `0xa732cc`: `Нет` → `否`
  - `0xa78248`: `Люпей` → `卢比`
  - `0xa7b5d0`: `Вау!` → `哇!`
  - `0xa7329c`: `Yes` → `是`
  - `0xa97ac8`: `Options` → `选项`
  - `0xa743b8`: `（民乐）干得好，林克！` → `（宫殿音乐）干得好，林克！`（原英文 `(regal folk music) Well done Link!`，39/59 B，零缺字）
  - `0xa9b868`: `（民乐）天啊，这里真无聊。` → `（宫殿音乐）天啊，这里真无聊。`（原英文 `(regal folk music) Gee, it sure is boring around here.`，45/63 B，零缺字）
  - `0xa8f768`: `合成音：你输了！（抽鼻声）` → `（合成音）你输了！（抽鼻声）`（42/47 B，零缺字）
  - 另对 57 条长中文对话/提示卷轴按标点优先 + 专有词保护（`max_u=17.0`）插入 `\n`。

> 已知未改项：`font_otsutome` 若在极少数后段画面出现 `□`，可按同样 4 字节指针方式重定向至 `font_mashanzheng`；通关尾句 `Thanks for playing!` 位于 `0xac1b10`。
> 字库缺字避坑：`FOER` 已烘焙字库（984 字形）不含 `廷`、`曲`、`皇`、`室`、`典`、`笛`、`琴` 等字，若改字幕需先校验是否在图集内，否则显示为 `□`。

## 2. WOGR v1.4.2 (`WOGR.exe` + `data.win`)
- **`data.win` 字库与排版修补**：
  - `FONT[5]` (`font_kurale`) 指针重定向至 `FONT[7]` (`font_mashanzheng`) @ `0x34b7c`。
  - `font_mashanzheng` 95 个 ASCII 字形按实际墨宽等比收紧；顶部裁剪 3px 空留白（951 字形）。
  - 分隔线精灵原点偏移：`spr_underline_big.yorigin = -9`，`spr_underline_small(_1).yorigin = -10`。
- **`WOGR.exe` 原地等长 UTF-8 修补**：
  - `0xa8fef4`: `Да.` → `是.` (4/5 B)
  - `0xa93444`: `Нет` → `否`
  - `0xa93f64`: `Эй!` → `喂!`
  - `0xa96d84`: `Эй!` → `喂!`
  - `0xaa25b4`: `Фей` → `仙女`
  - `0xa93494`: `Yes` → `是`
  - `0xab7578` / `0xae2200`: `Options` → `选项`
  - 另对 49 条长中文提示卷轴/对话（含 `Impa's Wisdom`）插入智能 `\n` 换行。

> 已知未改项：通关尾句 `Thanks for playing!` 位于 `0xadf1f8`；原补丁 `apply_patch.bat`（ZAR）第 49 行 `attrib -R` 多参数触发 CMD 非致命错误提示。

## 3. ZeldasAdventure v0.1.4 (`data.win` + `Localization/`)
- `Localization/StringsCN.json` Line 237：`Shurmak：我是沙玛克，你的向导。` → `沙玛克：我是沙玛克，你的向导。`（498 键对齐，仅剩 `NPC`/`Esc`/`Enter`）。
- `Localization/AvailableLanguages.json`：`UseSmallerFont_MainMenu_Exit` 设为 `"true"`。
- `data.win` 上游经典模式（`RemasteredMode=0`）崩溃修复：见 `../patches/fan-remakes/ZAR_classic_mode_fix.gml.diff`。
- 内置开发者调试模式：存档名设为 `MVBARICKMAN`（全大写）→ 小键盘 `0` 满血、`5` +250 卢比、`7` 全部宝物、`8` 2 倍速、`9` 切换 0..8 号地图、`/` 点亮托莱马克全部 470 个探索格。
