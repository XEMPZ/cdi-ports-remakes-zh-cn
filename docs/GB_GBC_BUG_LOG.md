# Bug Log — Zelda's Adventure DX v2.2.0 简体中文版（v4 QA 修订）

日期：2026-12-22  
工程：`project/gbstudio`（GB Studio 4.1.2 + 自定义 12×12 C 字库引擎）  
测试环境：**MesenCE 2.2.1-CN**（GBC `0xC0` / DMG `0x00` 双模式实测） + 全量静态扫描（`qa_report/scripts/static_audit.py`）

严重级别：P0 阻断 / P1 严重视觉或文本 / P2 一般本地化缺陷。

---

## 一、本轮新增修复（v2 → v4）

### F-008（P1）语言选择界面“简体中文”样式突兀且与原版木纹牌匾不一致

- **现象**：旧版 `language.png` 第四行“简体中文”缺少与前三种语言一致的木纹牌匾与边框质感。
- **修复**：重绘 `project/gbstudio/assets/backgrounds/language.png`（106 个唯一 8×8 图块），复用原版斜纹木牌纹理新增第 4 块 `80×16` 牌匾（`x=40..119, y=112..127`），居中绘制 Fusion Pixel 12px `简体中文`（1px 亮色描边增强对比度），沿用 `00` 号棕色木纹调色板。
- **回归**：MesenCE v4 GBC/DMG 实测清晰美观（`qa_report/screenshots/mesen_v4/gbc_cn/01_language_cn.png`、`.../dmg_cn/01_language_cn.png`）。
- **状态**：已修复。

### F-009（P1）静态菜单底图串用、标签互换、轮盘破损与 `Ξ` 残影

- **现象**：
  - `inventory.png` 标签互换、中央星象轮盘被破坏；
  - `save-quit.png` 未擦净原版 `SAVE & CONTINUE` 的 `E`，留下 `Ξ` 残影；
  - `game-over.png` 与 `thank-you.png` 布局不居中。
- **修复**：
  - 恢复原版英文 `inventory.png`、`save-quit.png`、`game-over.png`、`thank-you.png`（110 / 47 / 46 / 45 图块）；
  - 新建中文专属底图 `inventory-zh.png`（143 图块）、`save-quit-zh.png`（84 图块）、`game-over-zh.png`（46 图块）、`thank-you-zh.png`（40 图块），全部 `<192` 图块；
  - 修复 `inventory-zh` 标签（`任务状态 / 地图 / 保存 / 宝物 / 武器`）并完整还原星象轮盘；
  - 清空 `save-quit-zh` 文本区重排左对齐 `保存并继续 / 保存并退出 / 不保存继续`，彻底清除 `Ξ` 残影；
  - `game-over-zh` 保留灰底云纹横幅居中“游戏结束”；`thank-you-zh` 羊皮纸内居中“感谢 / 游玩”。
- **回归**：MesenCE v4 GBC/DMG 实测 `04_inventory_cn.png`、`05_save_options_cn.png` 全部清晰锐利、无残影（`game-over-zh`、`thank-you-zh` 已完成静态及图块校验，未动态跑到结局/死亡）。
- **状态**：已修复（`inventory_zh`/`save_options_zh` 动态通过）。

### F-010（P1 / 原 QA-002）英文与中文共用静态菜单底图

- **现象**：旧版选择 `ENGLISH` 时，道具栏与存档菜单仍显示中文。
- **修复**：新建独立中文场景 `inventory_zh`、`save_options_zh`、`game_over_zh`、`thank_you_zh` 及对应背景资源，在 `pause/inventory`、`player_take_damage`、`ending/actors/actor`、`credits` 的 `true2` 分支路由至 `*_zh`，并在 `zh/tools/retranslate.py` 增加永久 `ZH_SCENE_MAP` 防止重跑覆盖。
- **回归**：MesenCE v4 实测英文模式道具栏 `en_04_inventory_en.png` 与 `SAVE` 进入后的 `en_05_save_options_en.png` 均为纯英文。
- **状态**：**已修复（QA-002 关闭）**。

### F-011（P1）`*_zh` 场景因码表增加 `\u3000` 导致旧索引偏移乱码（**实测重大捕获**）

- **现象**：`gen_cjk.py` 加入 `\u3000` 后字符索引整体偏移，而旧 `retranslate.py` 跳过了 `_(fr|de|zh)/`，导致 v3 实测时 `save_options_zh` 弹出 **“游戏远度已便存、”**、`inventory_zh` 内 **41 条武器/宝物名**全部错字（如 `魔杖`→`鲁杖`、`弓箭`→`弓精`、`阔剑`→`防前`、`骨头`→`高头`）。
- **修复**：
  - 将 `retranslate.py` 跳过规则从 `_(fr|de|zh)/` 改为 `_(fr|de)/`，重跑后重建全部 252 个文件 / 449 个语言开关 / 453 个节点；
  - 在 `qa_report/scripts/static_audit.py` 新增永久 `stale_encoding` 全工程校验（覆盖所有非 `_fr/_de` 场景含 `*_zh`）。
- **回归**：全工程 411 处 `EVENT_TEXT` 开关校验 `stale_encoding = 0`；MesenCE v4 GBC/DMG 实测 `s2_saved_dialog.png` 准确显示 **“游戏进度已保存。”**，`inventory_zh` 解码确认 `魔杖 / 弓箭 / 阔剑 / 平静 / 羽灵` 等全部准确。
- **状态**：已修复。

### F-012（P1）`credits/scene.gbsres` 双重弹出保存退出菜单

- **现象**：`true2` 与 `false` 分支在 `EVENT_MENU` 前多了一个失效的 `EVENT_CHOICE`，导致连续两次提示且丢弃首次选择。
- **修复**：删除两处多余 `EVENT_CHOICE`，保留单个 `EVENT_MENU`（中文标签“保存并退出 / 不存档退出”），`true2` 不存档退出路由至 `game_over_zh`。
- **回归**：静态扫描与解码通过（动态未通关至 Credits）。
- **状态**：已修复（静态通过，动态待测）。

### F-013（P2）孤字分页、全角冗余空格与 4 处跨页残句/错译

- **现象**：
  - 魔杖拾取对话显示为 `按   B   键挥一` + 孤字页 `下！`（ASCII 两侧空格在中文模式下占 12px 全角宽）；
  - `fs_entrance` 出现“接受无情的考验沃班……热情才战胜”，另有 `ds_maze_east_2`、`ending`、`old_sailor` 错译/重字；
  - 此前 41 条译文修正（`招牌`→`徽记`、地精主语错误、`开船啦`误译、统一`神殿`、7 座神殿入口 `\u3000` 居中横幅等）。
- **修复**：
  - 改造 `retranslate.py` 的 `zh_text_node()` 合并同节点连续正文页（保留 `\u3000` 横幅 / `卢比\n` / `$` 调试串换行）；
  - 更新 `zh_all.json` 34 条（清除 26 处 ASCII 冗余空格 + 修复 `fs_entrance` / `ds_maze_east_2` / `ending` / `old_sailor`）。
- **回归**：活跃中文分页从 `924 → 803`（减少 121 页），`<=3 字` 短页从 `201 → 113`（主要为道具名）；MesenCE v4 GBC/DMG 实测 `07_wand_dialog_cn.png` 单页显示 **“你的魔杖回来了，/ 按B键挥一下！”**，无孤字分页、无宽空格。
- **状态**：已修复。

### F-014（P2）选项光标过紧与奇数字逐字显示滞后

- **修复**：
  - `plugins/Chinese UI/events/eventTextChoice.js` 文本起始列从 `\003\003` 移至 `\003\004`；`eventMenu.js` 从 `goto(3,...)` 移至 `goto(4,...)`；
  - `assets/engine/src/core/ui.c` 新增 `cjk_preview_pair()`，在 `cjk_ofs && cjk_ofs < 8` 时即时预览右 4px 半字，不推进指针。
- **回归**：MesenCE v4 GBC/DMG 标题选项 `02_title_choice_cn.png` 光标间距舒适清晰。
- **状态**：已修复。

---

## 二、上一轮已修复项（F-001 ~ F-007，本轮无回归）

- **F-001（P1）**：中文分支 34 个选项（68 个标签）与 1 个菜单（2 个标签）全部汉化，静态 0 英文、0 超长。
- **F-002（P1）**：行首标点 45 → 0。
- **F-003（P1）**：地图提示 `SELE/CT` 断词已修复为“按选择键查看！”。
- **F-004（P1）**：两行中文框高自动设为 `max(6, textY+5)`，无裁切。
- **F-005（P1）**：CJK 渲染器 VRAM bank、边界保护、ASCII 前缀、gotoxy 重基、逐字节奏修复。
- **F-006（P2）**：重复事件 ID 44 → 0。
- **F-007（P2）**：字库生成器硬拦截空字形；当前 1,164 字（95 ASCII + 1,069 CJK），3 个 bank，余量 372 字。

---

## 三、原 QA-001 核查结论（**已证伪/关闭**）

### QA-001（原报 P1）对话框打开时顶部 HUD 露出字体图块

- **根因查明**：`vision-henge.png` 背景第 0 行自带 20 个道具占位图标，依赖场景初始化脚本 `Swap tiles` 替换为地面/HUD 图块。旧轮 `test_project` 与 `test_en` **误将测试 `EVENT_TEXT` 插入在 `Swap tiles` 执行之前**，因此中英文测试截图顶部都露出了未替换的占位图标。
- **实测验证**：在 MesenCE v4 正式版 ROM 的真实游戏流程中（进入 `Strength Altar` → `Swap tiles` 已执行 → 拾取魔杖弹出中文对话），GBC 与 DMG 双模式截图（`07_wand_dialog_cn.png`）**顶部 `000` 卢比与 3 颗心形 HUD 均 100% 干净，无任何碎片或花屏**。
- **状态**：**已证伪并关闭**（非正式 ROM 缺陷）。

---

## 四、仍保留的限制与覆盖缺口

| ID | 级别 | 说明 |
|---|---|---|
| QA-003 | P2（设计取舍） | 中文 12×12 两行选项框高 6 格，底部留白略多，无裁切重叠，属字模物理高度取舍。 |
| QA-004 | P2（设计约束） | 字库为当前译文子集（1,164 / 1,536）；后续增改译文出现新字时需先重跑 `gen_cjk.py`，且务必重跑 `retranslate.py`（现已覆盖 `*_zh`）。 |
| QA-005 | 覆盖缺口 | 已动态实测：启动、语言菜单、标题选项、Vision Henge、Strength Altar 拾取魔杖及真实对白、装备魔杖、中文道具栏、中文存档菜单、“保存并继续/保存并退出”、**保留 `.ram` 冷启动读档往返**、英文隔离（道具栏 + `SAVE`）。**未动态覆盖**：商店购买、世界地图传送、神殿深入探索与 Boss 战、Game Over 实机触发、Thank You / Credits 通关实机播放、长时软锁监控。 |
| QA-006 | P2（待动态测） | `credits` 单 `EVENT_MENU` 修复与 `game_over_zh` / `thank_you_zh` 已通过静态及资源校验，未动态游玩至对应界面。 |
| QA-007 | 覆盖备注 | `04c_inv_on_wand.png` 自动化脚本鼠标悬停偏差约 1px 未点开武器名弹窗，`inventory_zh` 内全部 41 条物品名已通过字节解码与 `static_audit.py` 校验确认准确。 |
