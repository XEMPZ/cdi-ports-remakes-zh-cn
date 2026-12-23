# 可复核材料与重建说明

这些材料对应 `Zelda’s Adventure Remastered v0.1.4`。本包不含完整游戏或原版 `data.win`；在 `reproducible/` 中运行脚本时，应把本目录作为工作树根目录，并从用户原版发行包和授权的上游源码中补齐下列输入：

- 将 v0.1.4 原版发行包解压为 `orig/ZAR_v0.1.4/`。
- 字体抽取/注入需 UndertaleModCli；提供的 `tools/dump_fonts.csx` 与注入、回读脚本可在原版数据文件上执行。
- 如需重新构建地图和物品贴图，需将上游源码中的相关 `Localization/#Source (Photoshop)/*.psd` 放到上述原版路径。PSDs 与完整游戏目录未重复打包；本包已提供最终 19 张简中贴图、贴图生成脚本、验证报告和预览。

## 已提供的输入和中间产物

- `build/ZAR_CN/Localization/StringsCN.json` 与 `AvailableLanguages.json`：本次最终文本和语言槽配置。
- `build/translations/`：UI/过场/对白分段译稿，以及 CDI 匹配的审核记录。
- `refs/DX_CN_unar/Zeldas_Adventure_DX_CN_汉化包/译文/zh_all.json`：随本包提供的 GB 版《塞尔达大冒险》对照表。
- `build/metadata/font_export/`：原版字体指标导出；`build/font_assets/`：最终字形图集、坐标清单和码点清单。
- `work/fonts/`：Fusion Pixel 12px 比例简体字体与随附许可证。

## 建议重建顺序

从原版文件建立隔离工作副本后，按此顺序使用 `tools/` 下脚本：

1. `python3 tools/build_translation.py` 生成外置 StringsCN 与语言清单。
2. `python3 tools/build_cjk_fonts.py` 构建或更新 17 张字库图集和码点坐标。
3. `python3 tools/build_map_sprites.py` 与 `python3 tools/localize_item_sprites.py` 生成地图、道具和拾取贴图。
4. 用 UndertaleModCli 运行 `tools/inject_cjk_fonts.csx` 写入字体，再运行 `tools/verify_cjk_fonts.csx` 回读检查。
5. 最后运行 `python3 tools/validate_layout.py --apply` 写入必要折行，然后以不带 `--apply` 的方式再运行一次，生成只读布局检查结果。

`build_translation.py` 已调整为只补齐缺失英文贴图，不覆盖已存在的简中地图/物品 PNG。运行时仍应只使用隔离副本。
