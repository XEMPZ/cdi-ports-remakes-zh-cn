#!/bin/bash
# 看守脚本：清理所有竞争构建进程（含 make:rom / zhbuild / cli 副本 mkNNN.js），
# 自身的隐形构建（node runner.js）不含这些关键字，不受影响。
while true; do
  ps -eo pid,cmd \
    | grep -E "make:rom|zhbuild|cli/mk[0-9]|cli/zhb" \
    | grep -vF "grep" \
    | grep -vF "guard" \
    | awk '{print $1}' \
    | while read -r p; do
        kill -9 "$p" 2>/dev/null
      done
  sleep 10
done
