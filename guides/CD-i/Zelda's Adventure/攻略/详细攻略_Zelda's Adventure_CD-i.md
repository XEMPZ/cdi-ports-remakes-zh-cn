# Zelda's Adventure（塞尔达的冒险）— CD-i 详细攻略

> 机种：Philips CD-i（兼容 PC 静态重编译版 `zelda.exe` 与玩家自制重制版 `ZAR v0.1.4 (zh-CN)`）
> 原文名：`Zelda's Adventure` | 发售年：1994（部分地区 1995） | 开发：Viridis Corporation | 发行：Philips Interactive Media
> 玩法类型：俯视角探索动作冒险 | 译名标准：以同级《名词对照.txt》为准
> 资料来源：ZeldaWiki、ZeldaFandom、StrategyWiki、本地 `ZAR v0.1.4 (zh-CN)` 双语字符串与 MCP 反编译源码核对（共 4 组）

---

## 第 1 章 基本操作

### 1.1 石板主菜单与子菜单（ZAR v0.1.4 实机与源码双核对）

| 原文 | 中文 | 说明 |
| --- | --- | --- |
| `PLAY` | 开始游戏 | 进入选中的存档（离散索引 3） |
| `DELETE` | 删除 | 删除存档（二次确认：`确定吗？`） |
| `SETTINGS` | 设置 | 进入 `游戏 / 音量 / 控制 / 重置设置 / 保存设置 / 返回` |
| `TUTORIAL` | 教程 | 播放教程动画（带中文字幕） |
| `Exit` | 退出 | 退出游戏（离散索引 7） |
| `Save & Quit` / `Quit Without Save` / `Return To Game` | 保存并退出 / 不保存并退出 / 返回游戏 | 游戏中按 `ESC` 呼出退出菜单 |

### 1.2 默认键位（ZAR `KeyBindings.json`）
- 方向键移动（主菜单为严格离散移动 `0..7`，需逐次点击 `DOWN/UP/LEFT/RIGHT`，不可鼠标直点）
- `Z`（action1）/ `ENTER`（accept）：使用法杖/确认
- `X`（action2）：重制模式下单独使用宝物（经典模式为单物品槽）
- `C`：打开背包（`宝物` / `武器` / `地图` / `退出`）
- `V`：打开大地图（`托莱马克` / 神庙地图）
- `ESC`：跳过开场动画 / 游戏中呼出退出菜单

### 1.3 大地图机制（源码实锤解答！）
- **大地图初期几乎全空是正常的“探索迷雾”机制，绝非汉化 Bug！**
- 经 `UndertaleModMcp` 反编译 `Obj_WorldMapManager_Draw_64` 验证：
  - 大地图（`TitleIndex = 0`，`托莱马克`）逐格检查 `WorldMap_HasVisitedTile(tile_id) == true` 才会绘制红色地图格；新开存档只站在出生格，因此只能看到 **1 个小方块**。
  - 神庙地图（`TitleIndex = 1..7`，如 `大地神殿`）同样只有走过的格子或持有对应**地下地图（UnderworldMapItem）**时才会显现；持有**罗盘（Compass）**后还会标出关键宝物房。
- **卢比即魔力**：托莱马克只有蓝卢比（5）与黄卢比（10），法术消耗卢比施放；在商店买东西前需先在背包中选中卢比。

---

## 第 2 章 流程概述

加农窃取七枚星座印记（Celestial Signs）并囚禁林克，塞尔达在沙玛克与加斯普拉指引下探索七座地下神庙，最后在 **Vision Henge（幻视石阵）** 展开连战并击败加农：

| 序号 | 神庙（原文 / 中文） | 小 Boss | Boss | 核心前置道具 / 特点 |
| --- | --- | --- | --- | --- |
| 1 | `Shrine of Earth`（大地神殿） | Sardaks | Llort | `Ladder`（梯子）过裂谷、`Candle` 照明；产 `Jade Ring` 与 `Red Boots` |
| 2 | `Shrine of Illusion`（幻象神殿） | Pols Voice | Pasquinade | `Knife` 割开画布墙、`Black Orb` 开门机关 |
| 3 | `Shrine of Air`（空气神殿） | Vapora | Aviana | `Rug`（地毯）防滑 |
| 4 | `Shrine of Water`（水之神殿） | Kelpi | Malmord | `Empty Bottle` → `Water Bottle` → `Vial of Winds` + `Raft` + `Plank` |
| 5 | `Shrine of Strength`（力量神殿） | Knights | Agwanda | `Ticket`（20 卢比×2）入场券 + `Red Bow`（50 卢比）引出红骑士 |
| 6 | `Shrine of Fire`（火焰神殿） | Maxus | Ursore / Warbane | 取得最后印记时触发幻视石阵决战 |
| 7 | `Shrine of Destiny` / `Vision Henge`（命运神殿/幻视石阵） | — | Shrine Keepers 连战 + Ganon | `Map` 由文多斯沼泽的林克向导给予；终战击败 Ganon |

---

## 第 3 章 关卡与关键支线触发详解

### 3.1 开局：Vision Henge → Forest of Ogbam → Shrine of Earth（大地神殿）
1. 从起点 **Vision Henge（幻视石阵）** **向东走**拿到主武器 **`Wand`（法杖）**。
2. 前往 **Forest of Ogbam（奥格巴姆森林）**：
   - 在树旁拾取 **`Ladder`（梯子）**；
   - 可在森林商人处花 500 卢比购买 **`Magic Shield`（魔法盾）**（站立面向攻击可挡绝大多数投射物）。
3. 进入森林南部红柳树旁的洞窟 → **`Shrine of Earth`（大地神殿）**：
   - 在第一大厅用 **`Ladder`（梯子）** 跨过深渊裂谷；
   - 岔路击败 Tektites 得 **地图**，向南击败 Keese 得 **罗盘**；
   - 北厅黑暗洞窟使用 **`Candle`（蜡烛）** 照明；
   - 击败三只 `Sardaks`（建议使用 3 卢比/次的 Jade Ring）与 Boss `Llort` → 取得 **Red Boots（红靴，可自动踏过河流浅滩）** 与星座印记。

### 3.2 常用大地图关键物品交换链（切勿省略触发步骤！）
- **大温比奇镇（Great Wimbich）铁匠线**：拿到 **`Coal`（煤炭）** → 交给铁匠 → 换取 **`Diamond`（钻石）** 并**自动获得 999 卢比**。
- **伊冯娜（Yvonne）长笛线**：从 Yvonne 获得 **`Flute`（长笛）** → 对镇外蛇使用 → 掉落 Pyros 法术。
- **口渴女子格莱布（Glebb）航海线**：从西南部 Glebb 处拿 **`Empty Bottle`（空瓶）** → 去河源池装水变为 **`Water Bottle`（水瓶）** → 交还 Glebb → 获 **`Vial of Winds`（风之瓶）** → 在 `Meadow of Skotness` 池边拿 **`Raft`（木筏）** → 到海岸平原港口付 2 卢比配合风之瓶出海。
- **文多斯沼泽（Vendoss Swamp）**：拾取 **`Golden Boots`（金靴，自动生效）** 才能进入 Sirram Bew 的圆顶屋；向沼泽商人买 **`Repellent`（驱虫剂，100 卢比）** 驱赶 Swamp Zola。

### 3.3 其余神庙重点触发
- **`Shrine of Illusion`（幻象神殿）**：取得 **`Knife`（小刀）** 割开墙壁画布；取得 **`Black Orb`（黑球）** 放入凹槽解除通道封锁。
- **`Shrine of Water`（水之神殿）**：乘 **`Raft`（木筏）** 渡水；在神庙内找到 **`Plank`（木板）** 修补断桥。
- **`Shrine of Strength`（力量神殿）**：花 20 卢比×2 买 **`Ticket`（入场券，共两张）** 通行；在神庙商人处花 50 卢比买回被盗的 **`Red Bow`（红弓）** 方可引出红骑士。
- **`Shrine of Air`（空气神殿）**：击败 Vapora 取得 **`Rug`（地毯）** 减少冰面打滑。

---

## 第 4 章 数据整理

### 4.1 主要道具（据 ZeldaWiki，节选核心）

| 原文 | 中文名 | 效果 / 获取 |
| --- | --- | --- |
| Wand | 法杖 | 起点东侧获取，配合法术使用 |
| Ladder | 梯子 | 奥格巴姆森林树旁，跨越大厅裂谷 |
| Red Boots / Golden Boots | 红靴 / 金靴 | 自动生效；红靴过河，金靴进圆顶屋 |
| Magic Shield | 魔法盾 | 500 卢比购买，站立面向可格挡投射物 |
| Candle | 蜡烛 | 消耗品，照亮黑暗房间 |
| Harp | 竖琴 | 旅店北侧洞穴，吹奏传回神庙入口 |
| Compass / Map | 罗盘 / 地图 | 标出当前位置与神庙房间（罗盘在神庙外用可传回对应神庙） |
| Life Potion | 生命药水 | 200 卢比，同时只能带 1 瓶，全回血 |
| Crystal Heart | 水晶之心 | 全图共 4 枚，每枚增加 1 格生命上限 |
| Coal → Diamond | 煤炭 → 钻石 | 交大温比奇铁匠，获 999 卢比 |
| Empty Bottle → Water Bottle → Vial of Winds | 空瓶 → 水瓶 → 风之瓶 | 格莱布交换链，配合木筏航海 |
| Knife / Plank / Black Orb / Rug / Ticket / Red Bow | 小刀 / 木板 / 黑球 / 地毯 / 入场券 / 红弓 | 各神庙解谜与推进必需道具 |

---

## 第 5 章 秘籍技巧

### 5.1 ZAR v0.1.4 内置开发者调试模式（源码实锤！）

将存档栏位命名为 **`MVBARICKMAN`**（全大写）后进入游戏，即激活 `global.DebugMode = true`，可用以下小键盘快捷键加速测试：

| 小键盘按键 | VK | 功能（来自 `Obj_GameManager` / `Obj_WorldMapManager` 反编译代码） |
| --- | --- | --- |
| `Numpad 0` | 96 | 补满生命（且 `DebugMode=true` 时免疫死亡） |
| `Numpad 1 / 2` | 97 / 98 | 减少 / 增加当前生命 |
| `Numpad 3 / 4` | 99 / 100 | 减少 / 增加生命上限 |
| `Numpad 5` | 101 | 增加 250 卢比 |
| `Numpad 6` | 102 | 赋予特定道具（索引 38） |
| `Numpad 7` | 103 | **赋予全部宝物** |
| `Numpad 8` | 104 | **切换 2 倍移动速度** |
| `Numpad 9` | 105 | 打开大地图时切换查看 `0..8` 号地图（大地图 + 7 神庙） |
| `Numpad /` | 111 | **一键点亮托莱马克全部 470 个地图探索格！** |

### 5.2 上游经典模式崩溃修复说明
- `ZeldasAdventure v0.1.4` 原版存在**经典模式（`RemasteredMode=0`）固有 Bug**：`Entity_Parent_NPC_Solid` 与 `Entity_TempObject_EarthBossDoor_North` 等对象漏设 `OriginX`/`OriginY`，进大地图必弹 `Code Error`。
- 本次 `ZeldasAdventure v0.1.4 (zh-CN)` 已通过 `UndertaleModMcp` 修复该 Bug（`IsPlayerOnSameTile_EnemyOrNPC` 兜底 + `Entity_Parent_NPC_Solid_Create_0` 初始化），经典模式与重制模式均已实测可正常进图游玩。
