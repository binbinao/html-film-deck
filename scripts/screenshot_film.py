#!/usr/bin/env python3
"""逐幕截图 HTML 情景短片：自动查找 Chrome / Chromium / Edge。

用法:
  screenshot_film.py <file.html> [--scene N] [--clean] [-o shot.png]
环境变量:
  CHROME_BIN  指定浏览器可执行文件路径（优先级最高）
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

NAMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
         "microsoft-edge", "microsoft-edge-stable", "chrome")


def find_browser():
    env = os.environ.get("CHROME_BIN")
    if env and Path(env).is_file():
        return env
    for name in NAMES:
        found = shutil.which(name)
        if found:
            return found
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        "/snap/bin/chromium",
    ]
    for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(var)
        if base:
            candidates.extend([
                str(Path(base) / "Google/Chrome/Application/chrome.exe"),
                str(Path(base) / "Microsoft/Edge/Application/msedge.exe"),
            ])
    for candidate in candidates:
        if Path(candidate).is_file():
            return candidate
    return None


def main():
    parser = argparse.ArgumentParser(description="用无头 Chrome/Chromium 截取情景短片画面")
    parser.add_argument("file", help="HTML 文件路径")
    parser.add_argument("--scene", type=int, help="直达第 N 幕（隐含 pause）")
    parser.add_argument("--clean", action="store_true", help="隐藏控制条")
    parser.add_argument("-o", "--output", default="/tmp/shot.png", help="输出 PNG 路径")
    parser.add_argument("--budget", type=int, default=1200, help="virtual-time-budget 毫秒")
    parser.add_argument("--window", default="1440,900", help="窗口尺寸，默认 1440,900")
    args = parser.parse_args()

    path = Path(args.file).resolve()
    if not path.is_file():
        print(f"FAIL 文件不存在: {path}", file=sys.stderr)
        return 2
    browser = find_browser()
    if not browser:
        print("FAIL 未找到 Chrome/Chromium/Edge；请安装浏览器或设置 CHROME_BIN 后重试。", file=sys.stderr)
        return 2

    params = []
    if args.scene:
        params.extend([f"scene={args.scene}", "pause"])
    if args.clean:
        params.append("clean=1")
    url = path.as_uri() + ("?" + "&".join(params) if params else "")
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        browser, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
        f"--window-size={args.window}", f"--virtual-time-budget={args.budget}",
        f"--screenshot={out}", url,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0 or not out.exists():
        detail = (proc.stderr or proc.stdout).strip().splitlines()
        print("FAIL 截图失败: " + (detail[-1][:200] if detail else "浏览器返回非零"), file=sys.stderr)
        return 1
    print(f"已截图: {out}  (browser: {browser})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
