# Zelda’s Adventure Remastered v0.1.4 简体中文补丁

本包面向上传的 Windows v0.1.4 原版发行包。它不是完整游戏：仅包含 `data.win` 差分补丁、简中外置语言文件、重绘贴图、构建脚本、翻译材料与校验记录。

## 应用补丁

先将原版 ZIP 解压到一个目录，并保留该目录不动。补丁只接受其中 `data.win` 的 SHA-256 为：

`7a924cf9bec27abc421fcd0076c3baa0fd8abbed70f54f35c1b3d24e1140d3ea`

确保 `xdelta3`（Windows 为 `xdelta3.exe`）可从命令行调用，然后将补丁包中的 `apply_patch.bat`（Windows）或 `apply_patch.sh`（Linux/macOS）用于创建新副本：

- Windows：`apply_patch.bat "D:\\ZAR_v0.1.4_original" "D:\\ZAR_v0.1.4_CN"`
- Linux/macOS：`bash apply_patch.sh "$HOME/ZAR_v0.1.4_original" "$HOME/ZAR_v0.1.4_CN"`

脚本先校验原版 `data.win`，再复制原版目录到一个新的输出目录，应用 `patch/data.win.xdelta`，并覆盖/新增 `Localization` 里的简中语言表、`SpritesCN` 贴图及根目录的署名文件。原版目录不会被修改。输出路径必须不存在。

也可手动应用 `data.win.xdelta`：

```sh
xdelta3 -d -s <原版目录>/data.win patch/data.win.xdelta <输出目录>/data.win
```

随后将 `overlay/Localization/` 下的文件复制到输出副本的 `Localization/` 中，并将 `overlay/CREDITS.md` 复制到输出副本根目录。

## 包内文件

- `patch/data.win.xdelta`：从指定原版 `data.win` 到本次汉化 `data.win` 的差分；大小 2,017,767 字节。
- `overlay/Localization/`：`AvailableLanguages.json`、`StringsCN.json`、14 张地图标牌 PNG 和 5 张物品/拾取 PNG；`overlay/CREDITS.md` 保留上游作者/译者署名并新增简中汉化署名。
- `DELIVERY_REPORT.md`：技术报告、关键验证结果与已知测试状态。
- `PATCH_MANIFEST.json`：版本、哈希、差分回放和验证摘要。
- `SHA256SUMS.txt`：包内文件校验和（不包含清单自身）。
- `reproducible/`：译稿来源表、字库 atlas/坐标数据、Fusion Pixel 字体与许可说明、注入/验证/贴图构建脚本、验证 JSON 和预览图。

## 基础要求

这是针对 `ZeldasAdventurev0.1.4.zip` 的补丁；其他版本的 `data.win` 会因校验值不符而被拒绝。补丁包不含游戏程序或完整改版目录。详细验证请看 `DELIVERY_REPORT.md`。
