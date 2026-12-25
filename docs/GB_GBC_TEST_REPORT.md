# 《Zelda's Adventure DX v2.2.0》简体中文版 QA 测试报告

## v5 字库与文本修订

本次保留 v4 的字形编号及脚本长度。旧检测只查空白，漏掉了有像素的缺字符号。Fusion Pixel 12px 缺少 U+8F98“辘”，现已单独补画 12×12 字形，并检查全部 1,164 个字位。修正旅店外乞丐跨页对话，保留“他们饥肠辘辘，被寒风冻得发抖。”两个版本都在临时测试副本中用实际文字引擎检查了“辘”的显示。没有走到旅店重放整段对话。

使用自备原版 ROM 和 [README 中的 BPS](../README.md)。两份补丁经 Floating IPS 回放，输出与本轮目标 ROM 逐字节一致。已有下方 v4 中文 ROM 时，也可运行 `python intermediates/gb-gbc-demake/tools/upgrade_v4.py <v4输入文件> <新文件>` 生成相同的 v5 结果。保留原文件并先备份存档。

| 版本 | BPS 字节数 | 输出 ROM 的 SHA-256 |
| --- | ---: | --- |
| DMG | 207,609 | `eb49c5df5a13ba650c4de50bfecdaedbdf6d67638aa8e9af261e5cf30726ab91` |
| GBC | 204,080 | `eac3ce4d3d809b61026c56a5e13cf7464e2c7109b0c05038b380955129161e90` |

## v4 历史记录

以下文件大小、哈希、即时存档和静态审计结果均对应 v4。当时的静态检测无法识别空心方框。

- 日期：2026-12-22
- 工程：`project/gbstudio`（GB Studio 4.1.2 + 自定义 12×12 C 字库引擎；`project_dmg` 仅 `settings.colorMode="mono"` 不同）
- 测试工具：**MesenCE 2.2.1-CN**（GBC / DMG 双模式实测与原生 `.mss` 回载校验） + `qa_report/scripts/static_audit.py`
- 正式产物（v4）：
  - GBC：`build/Zeldas_Adventure_DX_v2.2.0_CN_fixed.gbc`（SHA-256：`280F0A83B4BD11644F4930426C0E85D2520AAC88C4F92F3A0AA0E6392CAEFE62`）
  - DMG：`build/Zeldas_Adventure_DX_v2.2.0_CN_DMG_fixed.gb`（SHA-256：`195D80C11DD49646DAE801A955DA3C14CE9D92DFED3DD5E4F4A14D596E71D59B`）
  - GBC BPS：`patches/gb-gbc-demake/Zeldas_Adventure_DX_v2.2.0_CN_fixed.bps`（204,080 字节，SHA-256：`F539274B9F66C60A32FBB2F55D3ECA4599D2179EC96302B1CEBB381237C94237`，回放 `2097152 / 2097152` 一致）
  - DMG BPS：`patches/gb-gbc-demake/Zeldas_Adventure_DX_v2.2.0_CN_DMG_fixed.bps`（207,616 字节，SHA-256：`4BB23C5F06A87210B5999C263061FABB538A9D7C39EFF974991E2CF2414FFF7F`，回放 `2097152 / 2097152` 一致）
- 结论摘要：
  - 静态全量扫描：**P0=0、P1=0、P2=0**，`stale_encoding=0`（4,924 资源，含 `*_zh` 全量码表校验）。
  - MesenCE 2.2.1-CN 动态实测：**GBC/DMG 启动 → 仿原版木牌“简体中文” → 标题选项 → 新游戏 → 力量祭坛拾取魔杖与单页实时对话 → 装备魔杖 → `inventory_zh` → `save_options_zh` → “游戏进度已保存。” → 冷启动 SRAM 读档往返（保留魔杖） → 英文模式隔离** 全部通过。
  - **原 QA-001（顶行 HUD 花屏）已证伪关闭**；**原 QA-002（中英文菜单共用）已修复关闭**；**本轮实测捕获并彻底修复 `*_zh` 旧码表偏移导致的 47 处乱码（F-011）**。
  - **16 个 MesenCE 原生 `.mss` 即时存档**（GBC/DMG 各 8 个）均在新会话中逐像素回载验证，`MAD = 0.0000`。
  - 商店、神殿深处、Boss、Game Over / Thank You / Credits 动态实机播放仍未覆盖，详见第 4 节。

---

## 1. 静态全量扫描结果（v4）

脚本：`qa_report/scripts/static_audit.py`；输出：`qa_report/static_audit.json`。

| 指标 | 结果 |
|---|---|
| 工程资源 | **4,924** 个（509 场景、2,057 actor、1,338 trigger、501 background、138 script、381 其他） |
| 解析错误 / 重复 ID | **0 / 0** |
| 字库 | **1,164 字**（95 ASCII + 1,069 CJK），3 个 ROM bank，容量 1,536，余量 372 |
| 语言开关（变量 23） | 449 个（445 活动，0 空 `true2`） |
| 活跃中文文本 | 401 节点 / **803 页**（合并正文页前 924 页），单页最多 2 行 |
| 缺字 / 超宽 / 超行 / 行首标点 / 控制码残留 | **全部 0** |
| `stale_encoding`（含 `*_zh` 全部 411 处） | **0**（修复前 v3 检出 47 处错字） |
| 选项 / 菜单 | 34 个 `EVENT_CHOICE`（68 标签）+ 1 个 `EVENT_MENU`（2 标签），问题 0 |
| 静态菜单图块数（全部 `<192`） | `language.png` **106**、`inventory.png` 110、`inventory-zh.png` **143**、`save-quit.png` 47、`save-quit-zh.png` **84**、`game-over.png` 46、`game-over-zh.png` **46**、`thank-you.png` 45、`thank-you-zh.png` **40** |
| GBC ROM 头 | 2,097,152 字节，`CGB=0xC0`，`MBC=0x1E`（MBC5+RAM+BATTERY），头校验 `0xFB` OK |
| DMG ROM 头 | 2,097,152 字节，`CGB=0x00`，`MBC=0x1E`（MBC5+RAM+BATTERY），头校验 `0xBB` OK |
| 汇总 | **`p0=0, p1=0, p2=0`** |

---

## 2. MesenCE 2.2.1-CN 动态实测结果（v4）

截图目录：`qa_report/screenshots/mesen_v4/`。

### 2.1 GBC 彩色模式

| 测试项 | 截图 | 实测结果 |
|---|---|---|
| 语言菜单 | `gbc_cn/01_language_cn.png` | 4 块一致斜纹木牌：`ENGLISH / FRANÇAIS / DEUTSCH / 简体中文`，对比清晰 |
| 标题选项 | `gbc_cn/02_title_choice_cn.png` | `新游戏 / 继续`，12×12 清晰，光标间距舒适 |
| 新游戏起始地图 | `gbc_cn/03_new_game_map.png` | 正常，HUD `000` 与 3 心干净 |
| 力量祭坛魔杖前 | `gbc_cn/06_strength_altar_wand.png` | 场景切换与角色正常 |
| 拾取魔杖实时对白 | `gbc_cn/07_wand_dialog_cn.png` | 单页显示 **`你的魔杖回来了，/ 按B键挥一下！`**，无孤字分页/无宽空格；**顶行 HUD 干净无花屏（证伪 QA-001）** |
| 已装备魔杖 | `gbc_cn/08_wand_equipped.png` | 魔杖消失进入装备状态 |
| 中文道具栏 | `gbc_cn/04_inventory_cn.png` | `任务状态 / 地图 / 轮盘完整 / 保存 / 宝物 / 武器`，武器栏与装备槽正确显示魔杖 |
| 中文存档菜单 | `gbc_cn/05_save_options_cn.png` | `保存并继续 / 保存并退出 / 不保存继续`，**无 `Ξ` 残影**，左对齐工整 |
| 保存成功提示 | `gbc_cn/s2_saved_dialog.png`、`s6_save_quit_dialog.png` | 准确显示 **`游戏进度已保存。`**（修复了 v3 的 `游戏远度已便存、`） |
| 保存并退出返回标题 | `gbc_cn/s7_after_save_quit.png` | 正常返回开场塔楼画面并写入 `.ram` |
| 冷启动 SRAM 读档往返 | `gbc_rt/rt_03_loaded_game.png`、`rt_04_loaded_inventory.png` | 保留 `.ram` 冷启动 → `简体中文` → `继续` 后成功读回，**魔杖完整保留** |
| 英文隔离（QA-002） | `gbc_en/en_04_inventory_en.png`、`en_05_save_options_en.png` | 英文模式下道具栏与 `SAVE` 菜单均为纯英文 |

### 2.2 DMG 黑白模式

| 测试项 | 截图 | 实测结果 |
|---|---|---|
| 语言菜单 | `dmg_cn/01_language_cn.png` | 四阶灰度清晰，“简体中文”木牌与原版一致 |
| 标题选项 | `dmg_cn/02_title_choice_cn.png` | `新游戏 / 继续` 清晰无裁切 |
| 拾取魔杖实时对白 | `dmg_cn/07_wand_dialog_cn.png` | 单页 **`你的魔杖回来了，/ 按B键挥一下！`**，顶行 HUD 干净无花屏 |
| 中文道具栏 | `dmg_cn/04_inventory_cn.png` | 标签清晰、星象轮盘完整、魔杖正常显示 |
| 中文存档菜单与保存提示 | `dmg_cn/05_save_options_cn.png`、`s2_saved_dialog.png` | 无 `Ξ` 残影，准确显示 **`游戏进度已保存。`** |

---

## 3. 原生即时存档（16 / 16 像素级回载校验通过）

部署位置：`即时存档-MesenCE/GBC/`、`即时存档-MesenCE/DMG/`、`即时存档-MesenCE/SaveStates/`，并已同步安装到本机 `D:\手簿软件研究\老游戏机理研究\MesenCE\SaveStates\`（按 **F1–F8** 直接读档）。

- **GBC 8 个状态**（`01_language_cn` ~ `08_wand_equipped`）：新 MesenCE 会话逐一 `loadState` 校验，**全部 `MAD = 0.0000`**。
- **DMG 8 个状态**（`01_language_cn` ~ `08_wand_equipped`）：新 MesenCE 会话逐一 `loadState` 校验，**全部 `MAD = 0.0000`**。

详细校验值与帧号见 `即时存档-MesenCE/GBC/states.json` 与 `即时存档-MesenCE/DMG/states.json`。

---

## 4. 覆盖率与未覆盖声明

| 维度 | 状态 |
|---|---|
| 静态全量（文本/选项/菜单/ID/PNG/码表一致性） | **100%**（4,924 资源，0 错误） |
| 语言菜单 / 标题 / 新游戏 / 魔杖拾取与实时对白 | **GBC + DMG 双模式通过** |
| 中文道具栏 / 存档菜单 / 保存并继续 / 保存并退出 | **GBC + DMG 双模式通过** |
| SRAM 冷启动读档往返（保留 `.ram`） | **GBC 实测通过** |
| 中英文菜单隔离（QA-002） | **GBC 实测通过** |
| 道具栏悬停显示武器名弹窗 | 字节解码与 `static_audit.py` 校验确认正确，自动化指针偏差约 1px 未点开弹窗 |
| 商店购买、世界地图传送、神殿深入探索与 Boss 战 | **未动态覆盖**（不声称通过） |
| Game Over / Thank You / Credits 实机播放 | **静态及路由已验证，未动态播放** |
| 长时间游玩 / 全场景软锁监控 | **未执行** |

---

## 5. 环境配置备注（MesenCE MCP）

已在 Antigravity 全局配置 `C:\Users\evilbaby\.gemini\config\mcp_config.json` 中添加 `mesen-ce` MCP 条目（复用本机适配好的 `D:\手簿软件研究\老游戏机理研究\MesenCE\mesen-for-ai`）。重启或重载 Antigravity 后即可在后续会话中直接挂载 `mesen-ce` MCP 工具。本次测试通过同一套 `mesen_mcp` Python API 驱动 `MesenCE-2.2.1-CN.exe` 完成。
