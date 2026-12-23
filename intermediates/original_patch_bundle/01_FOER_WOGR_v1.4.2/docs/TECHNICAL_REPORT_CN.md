# FOER v1.4.2 与 WOGR v1.4.2 简体中文补丁技术报告

## 当前结论

**整体状态：部分完成。** FOER 与 WOGR 的原有文本汉化补丁已加入英文电影字幕可判条目及新增字形。四个 xdelta 补丁均由指定原始基底生成；应用补丁后的文件与已构建候选逐字节一致。游戏运行时字幕显示尚未实机验证，且 WOGR 有 1 条只见于 transcript 的字幕缺口。

本交付仅含四个差分补丁、技术报告、审计/复现材料；不含完整改好游戏目录或完整候选 EXE/`data.win`。原始 ZIP 保持未修改。

## 电影字幕逐场景审核

| 游戏 | 新译 | 精确复用 | 排除非字幕候选 | 可写入 |
|---|---:|---:|---:|---:|
| FOER | 146 | 16 | 69 | 162 |
| WOGR | 128 | 29 | 327 | 157 |
| **合计** | **274** | **45** | **396** | **319** |

- `reuse` 仅用于英文脚本 literal 与旧简中 cue 精确相符，并且 transcript/场景上下文已核验的条目；相似度或弱匹配不能单独作为复用依据。
- 译表逐行对照英文 `cs_sub` 脚本、transcript 和旧 cue；新译与精确复用行的 UTF-8 字节数均不超过源 literal 容量。PE 写入器核对源字节、目标位置及 NUL 终止符，保留 literal 首尾空白，不扩展 EXE 文件长度。
- 396 条排除项是调试/菜单/输入系统、其他语言资源或其他非电影字幕候选，不应作为“暂缺字幕”计数。
- **WOGR 暂缺 1 条**：约 534.04–535.44 秒的 “Thanks for watching!” 仅存在于 transcript；在 EN `cs_sub` literal、EXE 与 `data.win` 可读字符串中均未找到，未伪造写入目标。
- 译表、场景 cue 审计及逐项排除原因见 `docs/subtitles/`；摘要见 `docs/MOVIE_SUBTITLE_COVERAGE_CN.md`。

## 补丁与字库校验

- 最终 EXE 长度保持不变：FOER 13,470,720 bytes（PE offset 304），WOGR 13,646,336 bytes（PE offset 288）。字幕写入器报告 FOER 写入 162 个 literal、WOGR 写入 157 个 literal；目标 SHA-256 与 `manifest.json` 一致。
- `data.win` 候选分别为 FOER 20,450,908 bytes、WOGR 19,092,580 bytes；目标 SHA-256 见 `manifest.json`。新字幕字符已加入原字库图集，保留现有未映射字形及原有俄语槽汉化。
- 新图集 2048×512：FOER 映射 965 个 glyph cells（857 个汉字），WOGR 920 个（812 个汉字）；图集容量 1458 个字形。UTMT 回读后 FOER `Texture 149` 共 984 字形，WOGR `Texture 134` 共 951 字形，Default texture group 均为 6 页。回读 PNG 与生成图逐像素一致。
- 对最终 `data.win` 的 STRG 扫描：FOER 3424 条、WOGR 3397 条；两者西里尔字符条目均为 0。扫描日志在 `work/subtitle_audit/`。
- 四个差分已解码回目标，并经 `apply_patches.py` 对干净原始基底端到端应用；每个输出 SHA-256 与目标一致。基底、目标及补丁大小/哈希均记录在 `manifest.json`。

## 应用和语言设置

将原始 FOER/WOGR v1.4.2 ZIP 解压到不同目录，在套件根目录运行：

```bash
python3 apply_patches.py --foer "/path/to/FOER-original" --wogr "/path/to/WOGR-original" --out "/path/to/new-output"
```

需要 Python 3 与 `xdelta3`。脚本先核对源文件及补丁 SHA-256，再将四个结果写入新的输出目录，不覆盖输入。语言槽 `0` 保留英文；槽 `6` 为简体中文。

## 验收边界

本次完成的是 PE 安全写入、xdelta 往返与应用校验、UTMT 字库替换/回读、资源字符串扫描和离线排版检核。**没有运行时启动/游玩或电影字幕实机显示验证**，因此不能将补丁标为完成。WOGR transcript-only 的 1 条缺口也仍待获得可写入源资源后处理。

从原始 `data.win` 复建字库需要 UndertaleModTool Linux CLI v0.9.2.0；该工具本体不随包提供。Fusion Pixel 字体文件与 OFL 1.1 许可证随包提供。
