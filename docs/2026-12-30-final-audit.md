# CD-i PC / GameMaker / GB·GBC 八作 · 2026-12-30 终审发布

本次发布覆盖既有八作移植/复刻工程；GB/GBC 为同一款双制式，不另计一作。四款 Philips CD-i 原版汉化补丁使用独立仓库，不可混用这些 PC 地图补丁。

| 作品 | 最新内容 | 复验状态 |
|---|---|---|
| Hotel Mario 社区重编译 | 保留 1.0.3 现有源码补丁；可达语音 63/63，另 5 条不可达素材已有翻译 | 标准/HD 两个正式 EXE 的冷启动、6 存档及原始 EOR 音频时钟验证 |
| Link: Faces of Evil 社区重编译 | 新增原英文主标签 + 小号中文的 15 地点地图差分；程序、字幕、音频不改 | 实际正式 EXE 无头运行 18000 fields，地图教程及部分地点；114 个原盘地图扇区改动 |
| Zelda: Wand of Gamelon 社区重编译 | 同上，15 地点地图差分 | 实际正式 EXE 无头运行 18000 fields，地图教程及部分地点；114 个地图扇区改动 |
| Zelda's Adventure 社区重编译 | edge38：35 入口边界/语义修订，再修 5 句；987 PC 字幕含 104 电影对白 | 两正式 EXE 片头、55 句教程、字形核验 |
| FOER v1.4.2 GameMaker | 合并 6 处旧漏译、1 处误译、2 条正常奖励语音译义及 5 处地图名称统一 | 52 原语音组、169 字面文本；真实 YYC CPU 执行及独立窗口地图测试 |
| WOGR v1.4.2 GameMaker | 合并 22 处旧漏译、2 条正常奖励语音译义及 1 处地图名称统一 | 50 原语音组、178 字面文本；真实 YYC CPU 执行及独立窗口地图测试 |
| ZAR v0.1.4 GameMaker | 原补丁保持不变；99 有效对白资源均有字幕、四电影104句，唯一未映射资源为静音 | 已有游戏测试和本轮静态资源审查，未在所有场景逐条自然触发 |
| ZeldaDX v2.2.0 GB/GBC | edge35：纠正四个语义事件、十个文本页，从原 ROM 直接生成新版两 BPS | 双 ROM 冷启动与自然魔杖对白回归，四个修改后的中后段场景未自然遍历 |

## 从现有项目重建

- 四社区重编译版：依次执行 README 中 `tools/apply_static_patches.py`。源版本不更换；此次新一轮独立从四个固定上游提交应用源码补丁，85 个被覆盖源码/数据文件逐项比较，与正式 RAR 对应内容相等（文本忽略 CRLF 差别）。未在此发布步骤重新编译/宣称 EXE 位级可复现。可核查的上游提交、正式 EXE/光盘/字幕 SHA 在 [源文件回放报告](static-source-replay-20261230.json)。
- Link/Wand 地图：使用 `tools/apply_map_patch.py link 原盘.bin 新盘.bin` 或 `wand`，须匹配 [地图 manifest](../patches/static-recomp/map-bilingual/manifest.json)。可加 `--undo` 恢复成完全匹配的原盘。新文件不要覆盖唯一原件，按上游要求的盘名放入 `rom/`。两作地图地名对照：[place_names.csv](../patches/static-recomp/map-bilingual/place_names.csv)。独立验证四个应用/撤销差分逐字节重建与正式发布包目标一致。
- ZA 边界/语义终审的新 `subtitles.txt`：可直接用于完全匹配的已安装汉化社区版；正式目标 SHA-256 为 `09adbc1a872e87bdee07351d622ecb4d3c34b2425724aa024f61ca402417264a`。升级建议从本仓库固定版本清洁应用。
- GameMaker：使用 README 标准 `tools/apply_xdelta_patches.py`，不需要旧中文 EXE；两新 EXE 差分从原英文作品直接生成。全部五个 xdelta 的原始输入、输出及目标大小已独立验证，并核对 ZAR 原有 21 个本地化文件与正式 RAR。
- GB/GBC：新版 BPS 从相同原版直接恢复最新版，详见 [manifest](../patches/gb-gbc-demake/latest_manifest_20261230.json)。另附十文本页的 [定址源数据](../patches/gb-gbc-demake/patch_manifest.json) 和 `apply_edge35.py`（仅用于匹配的旧中文版升级/回退）。另附通用 `tools/revise_bps.py`，使用自备原盘、上一版 BPS、修订后的目标生成新差分。新 BPS 已独立解码回放，精确等同正式 GB/GBC ROM。原源项目工程路径/节点/页码、旧新文本与编码均记录于定址清单，避免整包原版资源发布。

## 已知语音/测试边界

- ZA PC 仍有 15 条难辨外语片段（去重 13 段）保留旧标记。标记中的“斯瓦西里语”不等于已逐段确认语言身份；无法可靠译解，不编造全文。
- FOER/WOGR 仅特殊作弊失败的短语音反馈及未证实的清洁盘提示属于已知限制；移植版没有原作教程资源及调用路径，不将其计为漏翻。实际 CPU 测试用了宿主属性接口 stub，不等于 GameMaker 全程 GUI 实玩。双语地图测试使用独立存档/已解锁位置，非全地点自然通关。
- Hotel Mario 和 ZAR 未发现可信新漏译；原游戏内音效、音乐、静音不是对白。整体并非完整通关，也非所有场景、语音与真实硬件全面验收。
- GB/GBC 无原版语音机制，源文本/字库已核查并修上述错译，仍不保证全游戏所有组合均已测试。

仅发布汉化差分、合法可分发的原创源码及技术资料。完整 ROM/BIN、原游戏 EXE/完整数据包、原始语音与音乐不得随补丁分发；自行准备合法游戏基线。项目权利人原创成果采用 MITNC-1.0；第三方/上游资源和代码保持原许可。
