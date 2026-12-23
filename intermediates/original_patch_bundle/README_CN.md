# 三作简体中文补丁与复核材料（合并包）

此压缩包把 FOER v1.4.2、WOGR v1.4.2 和 Zelda’s Adventure Remastered v0.1.4 的补丁、技术报告及复核/重建材料集中整理。每个项目目录内的原有文件结构均予保留，补丁脚本可在各自项目目录中运行。包内不含完整改版游戏目录，也不含完整游戏文件。

## 先看这里

| 项目 | 目录 | 状态与重点 |
|---|---|---|
| FOER / WOGR v1.4.2 | `01_FOER_WOGR_v1.4.2/` | 部分完成。319 条可写电影字幕已写入；WOGR 另有 1 条仅存在于 transcript、没有可安全写入源的字幕。没有进行游戏运行时字幕验证。详见 `docs/TECHNICAL_REPORT_CN.md` 与 `docs/MOVIE_SUBTITLE_COVERAGE_CN.md`。 |
| Zelda’s Adventure Remastered v0.1.4 | `02_Zeldas_Adventure_Remastered_v0.1.4/` | 496 条文本已翻译；差分回放和 Linux/macOS 应用脚本检查通过。未进行游戏内运行时验证；Windows 批处理脚本未在 Windows 实测。详见 `DELIVERY_REPORT.md`。 |

## 应用补丁

- **FOER/WOGR**：需要 Python 3 和 `xdelta3`。在 `01_FOER_WOGR_v1.4.2/` 运行 `apply_patches.py`，按其中 README 的命令分别提供你自己的 FOER/WOGR v1.4.2 原版目录和一个新的输出目录。脚本校验基底与补丁哈希，不修改原版目录；语言槽 `6` 为简体中文。
- **Zelda’s Adventure Remastered**：需要 `xdelta3`。Windows 用 `02_Zeldas_Adventure_Remastered_v0.1.4/apply_patch.bat`；Linux/macOS 用 `apply_patch.sh`。先阅读该目录的 `README.md`，脚本会校验原版 `data.win` 并将结果写入新目录。

## 项目材料

FOER/WOGR 包含独立命名的 FOER、WOGR 差分补丁，字幕译表与逐场景审计、俄文到中文资源、字体图集/坐标、贴图与字库回读、验证记录及生成/检查脚本。Zelda’s Adventure 包含差分补丁、简中语言文件与 19 张汉化贴图、分组译稿、CD-i/GB 对照审核、字体 atlas/坐标、校验结果、构建和验证脚本及许可证。细节及工具依赖见各项目 README。

单独提供的 ZAR `data.win` xdelta 与总包中 `02_Zeldas_Adventure_Remastered_v0.1.4/patch/data.win.xdelta` 为同一文件；为避免重复，仅保留一份。各项目原有报告、清单、许可证和校验文件随包保留。根目录的 `SHA256SUMS.txt` 列出合并包内每个文件的 SHA-256（不含该校验清单自身）。
