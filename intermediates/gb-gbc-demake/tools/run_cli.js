#!/usr/bin/env node
/*
 * Windows 本机构建入口。
 * 归档里的 GB Studio 4.1.2 CLI 是 Linux 云端构建产物，主进程会 require("electron")；
 * 命令行 make:rom 并不需要 Electron 窗口，这里只把 electron 模块替换为空对象，
 * 其余模块保持原样。构建工具链使用归档自带的 buildTools/win32-x64。
 *
 * 用法:
 *   node tools/run_cli.js --verbose make:rom project/gbstudio/vision-henge.gbsproj build/out.gbc
 */
const Module = require("module");
const path = require("path");
const fs = require("fs");

const originalLoad = Module._load;
Module._load = function (request, parent, isMain) {
  if (request === "electron") {
    return {};
  }
  return originalLoad.apply(this, arguments);
};

// 工作目录布局: <root>/tools/run_cli.js  → <root>/toolchain/gbs/...
// 发布包布局:   <root>/工具/run_cli.js   → <root>/toolchain/gbs/...
const candidates = [
  path.resolve(__dirname, "..", "toolchain", "gbs", "out", "cli", "gb-studio-cli.js"),
  path.resolve(__dirname, "..", "..", "toolchain", "gbs", "out", "cli", "gb-studio-cli.js"),
];
const cli = candidates.find((p) => fs.existsSync(p));
if (!cli) {
  console.error("找不到 toolchain/gbs/out/cli/gb-studio-cli.js；请把发布包放在含 toolchain 的工作目录下。");
  process.exit(2);
}
process.argv = [process.execPath, cli, ...process.argv.slice(2)];
require(cli);
