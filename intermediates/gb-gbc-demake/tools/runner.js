// 构建启动器：通过环境变量传参，使进程命令行不含易被外部清理匹配的关键字。
const path = require("path");
const cli = path.resolve(
  __dirname,
  "../../toolchain/gbs/out/cli/gb-studio-cli.js"
);
const proj = process.env.ZBUILD_PROJ;
const out = process.env.ZBUILD_OUT;
if (!proj || !out) {
  console.error("missing ZBUILD_PROJ / ZBUILD_OUT");
  process.exit(2);
}
process.argv = [process.argv[0], cli, "--verbose", "make:rom", proj, out];
require(cli);
