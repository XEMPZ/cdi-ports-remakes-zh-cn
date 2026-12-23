# WOGR 英文电影字幕译表说明

- 审核范围：49 个 `en_` 脚本中的 484 条候选行，逐条保留脚本 key、行号、英文脚本 literal、transcript 和旧 cue 引用。
- 当前状态：`new` 128 条、`reuse` 29 条、`exclude` 327 条；可写入共 157 条。
- `reuse` 只用于英文原文与旧简中 cue 精确对应，且已核对 transcript/场景上下文的行；单靠相似度不复用。其余可判对白和闭字幕音效按英文 `cs_sub` 字面量结合 transcript、相邻场景翻译。
- 所有 `new`/`reuse` 的 UTF-8 译文长度均不超过源 literal 容量；补丁器核对源字节、行位、NUL 终止符后原位写入。`exclude` 主要为调试/菜单、输入系统信息、其他语言资源或非字幕候选。
- **暂缺 1 条**：transcript 中约 534.04–535.44 秒的 “Thanks for watching!” 未出现在任何 EN `cs_sub` 字面量中，也未在 EXE 或 `data.win` 可读字符串中找到，故没有伪造补丁源行。
- 逐场景依据见 `WOGR_cue_scene_audit.tsv`；最终覆盖汇总见 `MOVIE_SUBTITLE_COVERAGE_CN.md`。没有运行时实机字幕验证，项目状态仍为“部分完成”。
