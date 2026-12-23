#!/usr/bin/env python3
"""用 Floating IPS 创建标准 BPS，并从原版回放到临时目录逐字节验证。"""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory


def make_bps(src, dst, out, flips="flips"):
    src, dst, out = map(Path, (src, dst, out))
    if out.resolve() in (src.resolve(), dst.resolve()):
        raise ValueError("补丁不能覆盖输入文件")
    tool = shutil.which(flips)
    if not tool:
        raise FileNotFoundError("请安装 Floating IPS，或通过 --flips 指定程序路径")
    # ASCII names also work with CLI builds using the Windows ANSI code page.
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copyfile(src, root / "base.gb")
        shutil.copyfile(dst, root / "target.gb")
        subprocess.run([str(Path(tool).resolve()), "--create", "--exact", "--bps",
                        "base.gb", "target.gb", "patch.bps"], cwd=root, check=True)
        subprocess.run([str(Path(tool).resolve()), "--apply", "--exact",
                        "patch.bps", "base.gb", "check.gb"], cwd=root, check=True)
        if (root / "check.gb").read_bytes() != dst.read_bytes():
            raise ValueError("BPS 回放结果与目标文件不一致")
        shutil.copyfile(root / "patch.bps", out)
    print(f"{out}  {out.stat().st_size} bytes  SHA-256 {hashlib.sha256(out.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument("--flips", default="flips")
    args = parser.parse_args()
    make_bps(args.source, args.target, args.output or args.target.with_suffix(".bps"), args.flips)
