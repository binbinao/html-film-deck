#!/usr/bin/env python3
"""打包 dist/html-film-deck.skill；--check 只校验现有包是否与源码一致。

用法:
  pack.py           重新生成 dist/html-film-deck.skill
  pack.py --check   比对现有 dist 与源码，不一致则退出 1
"""
import argparse
import io
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dist" / "html-film-deck.skill"
FILES = ["SKILL.md", "README.md", "LICENSE"]
DIRS = ["assets", "references", "scripts"]
FIXED_TIME = (2026, 1, 1, 0, 0, 0)


def collect():
    files = [ROOT / name for name in FILES]
    for name in DIRS:
        base = ROOT / name
        if base.is_dir():
            files.extend(
                p for p in base.rglob("*")
                if p.is_file() and "__pycache__" not in p.parts and not p.name.endswith(".pyc")
            )
    return sorted(p for p in files if p.is_file())


def build():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in collect():
            arcname = "html-film-deck/" + path.relative_to(ROOT).as_posix()
            info = zipfile.ZipInfo(arcname, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if path.suffix == ".py" else 0o644) << 16
            zf.writestr(info, path.read_bytes())
    return buf.getvalue()


def main():
    parser = argparse.ArgumentParser(description="打包 html-film-deck 技能")
    parser.add_argument("--check", action="store_true", help="只检查 dist 是否与源码一致")
    args = parser.parse_args()

    data = build()
    if args.check:
        if not OUT.is_file():
            print(f"FAIL 缺少打包产物: {OUT}")
            return 1
        if OUT.read_bytes() != data:
            print("FAIL dist/html-film-deck.skill 与源码不一致，请运行 python3 scripts/pack.py")
            return 1
        print("PASS 打包产物与源码一致")
        return 0

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(data)
    print(f"已生成: {OUT}  ({len(data):,} 字节, {len(collect())} 个文件)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
