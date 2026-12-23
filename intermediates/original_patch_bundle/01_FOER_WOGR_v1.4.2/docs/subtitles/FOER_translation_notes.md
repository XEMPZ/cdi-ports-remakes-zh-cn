# FOER 英文电影字幕译表说明

- 审核范围：231 条候选行，来自 51 个含字幕候选的英文脚本；保留原脚本与行序。
- 当前状态：`new` 146 条、`reuse` 16 条、`exclude` 69 条；可写入共 162 条。
- `reuse` 仅用于英文脚本字面量、旧简中 cue 与相邻场景/transcript 均已核实一致的行。弱匹配不能单独作为复用依据；`en_serigon_caves_2:4`（curser/cursor）和 `en_glutko_2:3`（Don'/Don't）按英文脚本重新翻译，标为 `new`。
- `new` 按英文 `cs_sub` 字面量，结合 transcript 和前后场景翻译。`exclude` 为调试、菜单、输入系统或其他非电影字幕资源。
- 所有 `new`/`reuse` 的 `source_bytes` 与 `zh_bytes` 按 UTF-8 逐行核算，译文不超过对应源 literal 容量；PE 补丁器保留原 literal 首尾空白和 NUL 终止符，并仅在源字节与脚本位置精确匹配时写入。
- 逐场景证据见 `FOER_cue_scene_audit.tsv`；最终覆盖汇总见 `MOVIE_SUBTITLE_COVERAGE_CN.md`。没有运行时实机字幕验证，项目状态仍为“部分完成”。
