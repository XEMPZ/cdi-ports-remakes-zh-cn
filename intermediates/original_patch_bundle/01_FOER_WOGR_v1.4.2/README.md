# FOER / WOGR v1.4.2 简体中文补丁套件

**状态：部分完成。** 本套件包含游戏文本补丁、英文电影字幕译文写入与字幕所需字库更新的差分补丁，以及逐场景审计和复核材料。没有运行时实机字幕验证；WOGR 仍有 1 条 transcript-only 暂缺。覆盖数字见 [`docs/MOVIE_SUBTITLE_COVERAGE_CN.md`](docs/MOVIE_SUBTITLE_COVERAGE_CN.md)。

本套件只交付 xdelta 差分、技术报告、翻译与字库材料、校验记录及复现脚本；**不包含完整改好的游戏目录，也不含完整候选 EXE 或 `data.win`**。

## 应用补丁

1. 将你持有的 FOER v1.4.2 与 WOGR v1.4.2 原始 ZIP 分别解压到独立目录。保留 ZIP 和原始游戏目录不动。
2. 安装 Python 3 与 `xdelta3`，确保 `xdelta3` 在 PATH 中。
3. 在本套件根目录运行：

   ```bash
   python3 apply_patches.py --foer "/path/to/FOER-original" --wogr "/path/to/WOGR-original" --out "/path/to/FOER-WOGR-zh-CN-output"
   ```

   Windows PowerShell 示例：

   ```powershell
   py .\apply_patches.py --foer "C:\Games\FOER-original" --wogr "C:\Games\WOGR-original" --out "C:\Games\FOER-WOGR-zh-CN-output"
   ```

应用器会先按 `manifest.json` 核对原始文件与补丁 SHA-256，再将四个修改文件写入新输出目录并核对输出 SHA-256。它不会修改输入目录；已有输出文件也不会被覆盖。若原文件不是指定的 v1.4.2 基底，应用会停止。

## 选择中文

英文语言槽 `0` 保持英文；原俄语槽 `6` 已替换为简体中文。按游戏随附 ReadMe 的说明，在 `language.ini` 的 `[settings]` 下设置 `language="6"`。ReadMe 指出该配置与 `savedata.ini` 同目录，位于 AppData 的 `Local/WOGR` 文件夹。

## 文件导航

- `patches/`：FOER、WOGR 的 EXE 与 `data.win` 四个差分补丁。
- `manifest.json`：原始 ZIP/文件、目标文件及补丁的 SHA-256、长度和版本记录。
- `docs/TECHNICAL_REPORT_CN.md`、`docs/MOVIE_SUBTITLE_COVERAGE_CN.md`：技术状态与字幕覆盖。
- `docs/subtitles/`：两作逐条英文字幕译表、逐场景 cue 审计和译表说明。
- `docs/translations/`、`docs/extract/`：原俄语资源汉化表与 PE 字符串/偏移材料。
- `work/font_atlas/`：包含字幕新增字形的 2048×512 字库图集、坐标表及生成参数。
- `work/patch_evidence/`：PE 与字幕写入报告、UTMT 字库回读、STRG 扫描和排版证据。
- `work/subtitle_audit/`：字幕写入报告、图集回读图与日志；不含完整候选游戏文件。
- `tools/`：补丁应用、PE/字幕写入、字库生成/注入/回读与检核脚本。

复跑离线排版模拟需要 Python Pillow；从 `data.win` 重新生成字库资源需要 UndertaleModTool Linux CLI v0.9.2.0。UTMT CLI 本体不包含在此套件中。Fusion Pixel 字体原文件随包提供，许可证见 `LICENSE-FUSION-PIXEL-OFL.txt`。
