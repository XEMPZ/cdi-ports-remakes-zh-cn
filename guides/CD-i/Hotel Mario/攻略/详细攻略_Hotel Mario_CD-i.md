# Hotel Mario（马里奥宾馆）— CD-i 详细攻略

> 机种：Philips CD-i（兼容 PC 静态重编译版 `hotelmario.exe` / `hotelmario_hd.exe`）
> 原文名：`Hotel Mario` | 发售年：1994 | 开发：Fantasy Factory | 发行：Philips Interactive Media
> 玩法类型：多层横向平台关门益智动作 | 译名标准：以同级《名词对照.txt》为准
> 资料来源：MarioWiki、StrategyWiki、本地 `ui_strings.txt`（共 3 组，GameFAQs 403 未抓取）

---

## 第 1 章 基本操作

### 1.1 标题与菜单项（实机核对）

| 原文 | 中文 | 说明 |
| --- | --- | --- |
| `1 PLAYER` | 单人游戏 | 进入单人流程选择 |
| `2 PLAYER` | 双人游戏 | 双人轮流（马里奥/路易吉） |
| `HI SCORES` | 最高分 | 查看最高分榜 |
| `DEMO` | 演示 | 自动演示关卡 |
| `PLAYER 1` / `NEW` / `RESTORE` | 玩家 1 / 新游戏 / 读取存档 | 单人子菜单（可从 NVRAM 读取进度） |

### 1.2 关卡操作（来源：StrategyWiki / MarioWiki）

| 操作 | 功能 |
| --- | --- |
| 方向键 左 / 右 | 移动马里奥或路易吉 |
| 方向键 上 / 下（在电梯或楼梯口） | 切换楼层 |
| 按键 1（Jump） | 跳跃（长按跳得更高），可踩踏敌人 |
| 按键 2（Open/Close） | 关门 / 开门（也可进门躲避部分敌人） |
| 按键 1 + 按键 2（火球马里奥状态） | 投掷火球 |

### 1.3 本作特有系统

- **核心过关目标**：在倒计时归零（`TIME UP`）前，**关闭所有楼层上的每一扇门**。若屏幕提示 `ALL DOORS OPEN`（所有房门已开启），需加快补关。
- **敌人开门干扰**：绝大多数敌人会主动把已经关好的门重新推开，因此推荐按楼层集中清理 + 关门。
- **房门道具触发机制**：道具会随机从**开启的门**中走出，产出种类取决于当前形态：
  - 小马里奥 → 走出 `Super Mushroom`（超级蘑菇）变大；
  - 超级马里奥 → 走出 `Fire Flower`（火之花）变火球马里奥；
  - 火球马里奥 → 走出 `Toad`（外观类似蘑菇但移动更快，拾取奖 1 命）；
  - 任意形态 → 概率走出 `Star Man`（无敌星）。
- **躲避机制**：面对难以避开的敌人时，可按方向/开门键**进入房门内暂时隐藏**。
- **酒店专属机关**：除第 1 座（莫顿）与第 7 座（酷霸王）外，其余 5 座酒店各有全酒店通用的场地干扰机关，且均可通过**进入特定房门/击败特定敌人**解除（详见第 3 章）。

---

## 第 2 章 流程概述

全作共 **7 座酒店、75 个关卡**（前 6 座各 10 关，第 7 座 15 关），每座酒店最后一关为库巴七人众或酷霸王 Boss 战：

| 酒店序号 | 原文酒店名 | 中文名 | 关卡数 | 专属机关与解除触发 | Boss 关原文名 |
| --- | --- | --- | --- | --- | --- |
| 1 | Morton's Wood Door Hysteria Hotel | 莫顿木门狂躁酒店 | 10 | 无特殊机关（教学型） | Morton's Tree House o' Pain |
| 2 | Roy's HardBrick Hotel | 罗伊硬砖酒店 | 10 | 停电/电涌 → 进入有闪电特效的烤面包机房恢复电力 | Roy's Rowdy Rooftop |
| 3 | Larry's Chillton Hotel | 拉里寒顿酒店 | 10 | 黑暗洞穴仅可见当前层 → 击败眼睛闪烁的库巴并拾取“灯光” | Larry's Scary Lair |
| 4 | Lemmy's High-ate Regency Hotel | 莱米高空丽晶酒店 | 10 | 遮挡视线的飞云 → 进入飘出小云的门，按下 `I'M YOUR BIGGEST FAN` 开关 | Lemmy's Sky-Hideout |
| 5 | Ludwig's Thump Castle Hotel | 路德维格重锤城堡酒店 | 10 | 房门会周期性短暂消失 → 在第 9 关中央隐藏门取得酷霸王幽灵古龙水解除魔法 | Ludwig's Frantic Lab |
| 6 | Wendy's Blitz Snarlton Hotel | 温蒂闪耀咆哮酒店 | 10 | 邪恶金币伪装成真金币 → 同层出现收银机音效的未开门内有存钱罐，进入后显形真伪 | Wendy's Sweet Suite |
| 7 | Bowser's Seizures Palace Hotel | 酷霸王皇宫酒店 | 15 | 综合前 6 座酒店的多种敌人组合 | Bowser's Barbecue Room |

> 敌人 HP 数值说明：MarioWiki 与 StrategyWiki 均未公开具体 HP 数字；常规小怪大多可通过跳跃踩踏或火球击退。

---

## 第 3 章 关卡详解

### 3.1 第 1 座：莫顿木门狂躁酒店（Morton's Wood Door Hysteria Hotel）
- **流程路线**：第 1–9 关为树屋标准关门教学 → 第 10 关 `Morton's Tree House o' Pain`。
- **关键要点**：没有场地负面机制；先利用电梯上下巡逻，优先踩踏会反复开门的敌人，再逐层连关房门；保持火球形态刷出 `Toad` 攒命。

### 3.2 第 2 座：罗伊硬砖酒店（Roy's HardBrick Hotel）
- **触发型机制**：酒店会频繁发生电涌/断电。
- **操作顺序**：先观察各楼层哪扇门闪烁闪电特效 → **前往并进入该烤面包机房** → 触发电力恢复 → 继续正常关门完成第 1–9 关 → 第 10 关 `Roy's Rowdy Rooftop` 击败罗伊。

### 3.3 第 3 座：拉里寒顿酒店（Larry's Chillton Hotel）
- **触发型机制**：位于洞穴中，视野受限，只能看到当前所在楼层。
- **操作顺序**：逐层寻找**眼睛闪烁**的特殊库巴 → **击败它并拾取其掉落的“灯光”（Light）** → 照亮楼层视野 → 趁照明期间迅速完成所有房门关闭。第 10 关为 `Larry's Scary Lair`。

### 3.4 第 4 座：莱米高空丽晶酒店（Lemmy's High-ate Regency Hotel）
- **触发型机制**：带脸的 `Cloud`（遮挡云）会在空中飘荡挡住视野（本身不致死）。
- **操作顺序**：留意哪扇门往外飘出小云朵 → **进入该房门找到标注 `I'M YOUR BIGGEST FAN` 的按钮房间** → 触发风扇驱散遮挡云 → 正常清怪关门推进至第 10 关 `Lemmy's Sky-Hideout`。

### 3.5 第 5 座：路德维格重锤城堡酒店（Ludwig's Thump Castle Hotel）
- **触发型机制**：部分房门会周期性消失数秒，期间无法交互。
- **关键触发点**：推进至 **第 9 关** → 前往**关卡中央的隐藏门** → **进入获取 Bowser's Ghost Cologne（酷霸王幽灵古龙水）** → 中和魔法干扰，避免门消失拖垮倒计时。第 10 关为 `Ludwig's Frantic Lab`。

### 3.6 第 6 座：温蒂闪耀咆哮酒店（Wendy's Blitz Snarlton Hotel）
- **触发型机制**：`Evil coin`（邪恶金币）伪装成普通金币，盲目捡金币容易受伤。
- **操作顺序**：击败或发现邪恶金币后，留意**同一楼层发出收银机音效的未开门** → **进入存钱罐房间** → 揭露真假金币区别 → 再安全收集金币并关门推进至第 10 关 `Wendy's Sweet Suite`。

### 3.7 第 7 座：酷霸王皇宫酒店（Bowser's Seizures Palace Hotel）
- **流程长度**：共 **15 关**（第 1–14 关 + 第 15 关 `Bowser's Barbecue Room`）。
- **关键要点**：集大成关卡，多种前作敌人同时出现。善用“进门躲避 + 火球清场 + 攒满 `Toad` 生命”策略稳步推进至最终战救出碧琪公主。

---

## 第 4 章 数据整理

### 4.1 道具表

| 原文 | 中文名 | 出现条件与效果 |
| --- | --- | --- |
| Coin | 金币 | 从门内或关卡获取；累计 30 枚奖 1 命 |
| Rainbow Coin（未命名变体） | 彩虹金币 | 等值于 10 枚普通金币 |
| Super Mushroom | 超级蘑菇 | 小马里奥状态下从开启的门走出，变为超级马里奥 |
| Fire Flower | 火之花 | 超级马里奥状态下从开启的门走出，变为火球马里奥 |
| Toad | 奇诺比奥 | 火球马里奥状态下从开启的门走出（外观似蘑菇但移速更快），奖 1 命 |
| Star Man | 无敌星 | 任意形态随机从门走出，短时间无敌 |

### 4.2 主要敌人（据 MarioWiki 已收录条目）

| 原文 | 中文名 | 行为特征（原资料未列 HP） |
| --- | --- | --- |
| Banzai Bill | 大炮弹刺客 | 沿对角线向马里奥发射（有时在击败飞行栗宝宝后出现） |
| Bellhop Goomba | 门童栗宝宝 | 穿制服的栗宝宝，可随时掉头，踩踏或火球击败 |
| Boo Buddy | 害羞幽灵 | 平时半透明随机飘动，发现玩家后变实并追击 |
| Big Boo | 大害羞幽灵 | 玩家背对时靠近，面对时捂眼停止 |
| Buzzy Beetle | 钢盔虫 | 玩家乘电梯到其楼层时会朝玩家走来，踩踏或火球击败 |
| Cloud | 遮挡云 | 无害，仅遮挡视线；进入风扇房解除 |
| Evil coin | 邪恶金币 | 伪装成真金币袭击玩家（第 6 座重点） |

---

## 第 5 章 秘籍技巧

### 5.1 原版 CD-i 节日彩蛋启动文本（来源：MarioWiki & 本地 `ui_strings.txt`）

在特定日期加载或开始新游戏时，`HERE WE GO!` 启动画面会变为节日专属文案：

| 日期 | 英文原文 | 中文映射（已收录） |
| --- | --- | --- |
| 12 月 31 日 / 1 月 1 日 | `HAPPY NEW YEAR` | 新年快乐 |
| 2 月 14 日 | `HAPPY VALENTINES DAY` | 情人节快乐 |
| 2 月 17 日 | `ITS HOLLIES BIRTHDAY` | 致敬测试顾问 Hollie S. Lohff（美版独占） |
| 5 月指定周日 / 5 月 31 日 | `DO NOT FORGET MOTHERS DAY` / `SCHOOLS ALMOST OUT` | 母亲节 / 暑假将至 |
| 6 月指定周日 / 7 月 4 日 | `HAPPY FATHERS DAY` / `HAPPY FOURTH OF JULY` | 父亲节 / 美国独立日（美版） |
| 8 月 31 日 / 10 月 31 日 | `READY TO GO BACK TO SCHOOL` / `BOOOOOOOOO` | 开学 / 万圣节（美版） |
| 11 月第 4 个周四 / 12 月 | `HAPPY TURKEY DAY GOBBLE GOBBLE` / `HAPPY HOLIDAYS` | 感恩节（美版） / 节日快乐 |

### 5.2 PC 静态重编译版调试与测试说明
- 在重编译版中可使用 `--turbo`（若启用）或保存即时存档减少重复跑前序酒店的时间。
- 若发现未汉化的关卡内字符串，可检查 `saves/recomp.log` 中的 `ui_str:` 去重记录并追加至 `ui_strings.txt`。
