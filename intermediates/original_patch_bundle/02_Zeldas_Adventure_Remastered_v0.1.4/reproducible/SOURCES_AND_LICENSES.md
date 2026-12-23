# 来源与许可证

- **游戏与目标版本**：用户上传的 Windows 发行包 `ZeldasAdventurev0.1.4.zip`；本补丁的 base SHA-256 写在包根目录 `README.md` 与 `PATCH_MANIFEST.json` 中。发行包本身未复制进补丁。
- **上游重制工程与图层来源**：JappaWakka 的 `ZeldasAdventureRemastered` 源码仓库（https://github.com/JappaWakka/ZeldasAdventureRemastered）。本次源仓库只用于多语言结构、PSD 图层和术语/资源定位；补丁仍针对用户上传的 v0.1.4 编译版。
- **GB 中文对照**：由用户提供的《Zelda’s Adventure DX》汉化包中的 `译文/zh_all.json`，收录于 `refs/`。经唯一规范化匹配复用 19 条。
- **CD-i 对照**：由用户提供的 CDI 译文及配套技术报告。只有经过具体行语义复核的 38 条作为直接复用译文；补丁内 `build/translations/cdi_matches_final.json` 记录审核结果。
- **简体字库**：Fusion Pixel 12px Proportional zh-Hans，版本 `2026.11.10`（https://github.com/TakWolf/fusion-pixel-font），字体按 SIL Open Font License 1.1 许可；本包附上所用 TTF 和对应 `OFL.txt`。原始上游字体压缩包不重复打包。
- **GameMaker 数据工具**：UndertaleModTool Linux CLI nightly `0.9.2.0+d73b2cbe89675cc197033f5572c5eb635e67089a`，SHA-256 `4853b28552bcf9e2d4dd2b8d7ed1daed676e1bfcf9bb4f9fab4ebb1d8d2061ae`。CLI 不随补丁打包；本包附注入和回读 C# 脚本。
- **署名**：`overlay/CREDITS.md` 保留上游重制作者、素材贡献者与英/荷/德/法译者名单，并新增“简体中文翻译与资源整合：Cue”。
