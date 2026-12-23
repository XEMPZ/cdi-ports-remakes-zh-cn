# QA 脚本

| 脚本 | 用途 | 命令 |
|---|---|---|
| `static_audit.py` | Phase 1 全量静态扫描：4,894 个 `.gbsres`、355 文本节点、940 页、35 选项、1 菜单、字库覆盖、排版、PNG 图块、ROM/变量 | `python qa_report/scripts/static_audit.py` |
| `qa_pyboy.py` | Phase 2 GBC/DMG 无头截图：语言菜单、标题、标题选项、新游戏、道具栏 | `python qa_report/scripts/qa_pyboy.py <rom> <outdir> [--dmg]` |
| `verify_cn_release.py` | 正式 ROM 的启动/语言/标题/道具栏冒烟（单模式，默认 GBC） | `python qa_report/scripts/verify_cn_release.py <rom> <outdir>` |
| `make_savestates.py` | 生成 GBC/DMG 四个 PyBoy 即时存档（语言/标题/地图/道具栏） | `python qa_report/scripts/make_savestates.py <rom> <outdir> [--dmg]` |
| `load_state.py` | 载入 PyBoy `.state`，可开窗口或只导出截图 | `python qa_report/scripts/load_state.py <rom> <state> [--dmg] [--headless] [--screenshot out.png]` |

## 关键时序

- 语言菜单是点选场景，不是普通光标菜单；必须 `button_press("down")` 持续约 105 帧，
  再 `button_release`、按 A。`pyboy.button()` 只按 1 帧，会导致“怎么按都不动”。
- 标题 LOGO 出现后按 START 才弹出“新游戏/继续”选项框。
- DMG 道具栏打开后约 90 帧才结束白场过渡；截图等待 120 帧更稳。

## 输出

- `qa_report/static_audit.json`：静态扫描原始结果。
- `qa_report/screenshots/gbc|dmg`：正式 ROM 截图。
- `qa_report/screenshots/dialogue_test`：独立测试工程注入的两页中文对白（不进入正式 ROM）。
- `qa_report/screenshots/hud_control`：纯英文对白对照，用于证明顶部 HUD 花屏为原版既有。
