#!/usr/bin/env python3
"""静态校验 html-film-deck 生成的单文件情景短片。

用法:
  validate_film.py <file.html> [--check-js]

检查: 幕元数据(data-id/data-name/data-len)、data-at 进场窗口、data-jump 目标、
1440×810 舞台与 --scale、外部依赖、CSS 动画/导入、JS 语法(--check-js)、
图片体积、模板占位符与 data-name 逻辑耦合。
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ENTRANCE = 0.64
JUMP_OFFSET = 6.0
SHOT_MIN, SHOT_MAX = 8, 19
BASE64_WARN_BYTES = 50 * 1024
ALLOWED_URLS = {
    "http://www.w3.org/2000/svg",
    "https://www.w3.org/2000/svg",
    "http://www.w3.org/1999/xlink",
    "https://www.w3.org/1999/xlink",
}
REQUIRED_IDS = ["screen", "film", "nav", "prev", "play", "next", "time", "scrub", "chapter", "hide", "restore"]
PLACEHOLDERS = ["〔替换", "OUTLINE / 样板", "主题中立样板", "样板 ·"]

SHOT_OPEN_RE = re.compile(r"<section\b[^>]*>", re.I)
SECTION_CLOSE_RE = re.compile(r"</section\s*>", re.I)
CLASS_ATTR_RE = re.compile(r'\bclass\s*=\s*(["\'])(.*?)\1', re.S | re.I)
DATA_ATTR_RE = re.compile(r'\b(data-[a-z0-9-]+)\s*=\s*(["\'])(.*?)\2', re.S | re.I)
CSS_URL_RE = re.compile(r'url\(\s*(["\']?)(.*?)\1\s*\)', re.S | re.I)


def find_shot_blocks(clean):
    """按嵌套深度找 <section class="... shot ..."> 及其正文，兼容单双引号与嵌套 section。"""
    blocks, pos = [], 0
    while True:
        m = SHOT_OPEN_RE.search(clean, pos)
        if not m:
            break
        cm = CLASS_ATTR_RE.search(m.group(0))
        if not cm or "shot" not in cm.group(2).split():
            pos = m.end()
            continue
        depth, scan, end, next_pos = 1, m.end(), None, m.end()
        while depth:
            o = SHOT_OPEN_RE.search(clean, scan)
            c = SECTION_CLOSE_RE.search(clean, scan)
            if not c:
                break
            if o and o.start() < c.start():
                depth += 1
                scan = o.end()
            else:
                depth -= 1
                if depth == 0:
                    end, next_pos = c.start(), c.end()
                scan = c.end()
        blocks.append((m.group(0), clean[m.end():end] if end is not None else clean[m.end():]))
        pos = next_pos
    return blocks


def data_attrs(tag):
    return {k: v for k, _, v in DATA_ATTR_RE.findall(tag)}


def strip_data_urls(css):
    return re.sub(r'url\(\s*(["\'])data:.*?\1\s*\)', "url(data:...)", css, flags=re.S | re.I)


def check_inline_js(scripts, errors):
    node = shutil.which("node")
    if not node:
        errors.append("指定了 --check-js，但未找到 node")
        return
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as f:
        f.write(scripts)
        tmp = Path(f.name)
    try:
        proc = subprocess.run([node, "--check", str(tmp)], capture_output=True, text=True)
        if proc.returncode != 0:
            lines = [ln for ln in (proc.stderr or proc.stdout).strip().splitlines() if ln.strip()]
            errors.append("JS 语法检查失败: " + (lines[0][:200] if lines else "node --check 返回非零"))
    finally:
        tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="校验 html-film-deck 单文件情景短片")
    parser.add_argument("file", help="待校验的 HTML 文件")
    parser.add_argument("--check-js", action="store_true", help="提取内联 <script> 并运行 node --check")
    args = parser.parse_args()

    path = Path(args.file)
    if not path.is_file():
        print(f"FAIL 文件不存在: {path}")
        return 2
    raw = path.read_text(encoding="utf-8")
    clean = re.sub(r"<!--.*?-->", "", raw, flags=re.S)
    errors, warnings = [], []

    blocks = find_shot_blocks(clean)
    if not blocks:
        errors.append("未找到任何 <section class='shot'> 镜头")

    names, ids, lens = [], [], []
    for i, (tag, body) in enumerate(blocks, 1):
        attrs = data_attrs(tag)
        sid, name, length = attrs.get("data-id", ""), attrs.get("data-name", ""), attrs.get("data-len", "")
        ids.append(sid)
        names.append(name)
        if not sid:
            errors.append(f"第 {i} 幕缺少 data-id（稳定逻辑锚点，data-jump/sceneHook 必须按它定位）")
        if not name:
            errors.append(f"第 {i} 幕缺少 data-name（仅用于展示，不要用于逻辑匹配）")
        if not length:
            errors.append(f"第 {i} 幕缺少 data-len")
            lens.append(0.0)
        else:
            try:
                v = float(length)
                if v <= 0:
                    raise ValueError
                lens.append(v)
                if v < SHOT_MIN or v > SHOT_MAX:
                    warnings.append(f"第 {i} 幕时长 {v:g}s 超出建议区间 {SHOT_MIN}-{SHOT_MAX}s")
            except ValueError:
                errors.append(f"第 {i} 幕 data-len 非正数: {length}")
                lens.append(0.0)

        limit = lens[-1]
        for at in re.findall(r'\bdata-at\s*=\s*["\']([^"\']+)["\']', body):
            try:
                v = float(at)
            except ValueError:
                errors.append(f"第 {i} 幕 data-at 非数字: {at}")
                continue
            if v < 0 or v >= limit:
                errors.append(f"第 {i} 幕 data-at={v:g} 超出幕长 {limit:g}s（进场永远不可见）")
            elif v + ENTRANCE > limit:
                warnings.append(f"第 {i} 幕 data-at={v:g} 的 {ENTRANCE}s 进场窗口被切幕截断")
        for mv in re.findall(r'\bdata-move\s*=\s*["\']([^"\']+)["\']', body):
            if mv != "right":
                warnings.append(f"第 {i} 幕 data-move={mv} 非引擎支持的 right")

    for label, values in (("data-id", ids), ("data-name", names)):
        present = [v for v in values if v]
        if len(set(present)) != len(present):
            errors.append(f"{label} 有重复，会影响 data-jump / sceneHook 定位")

    id_to_len = dict(zip(ids, lens))
    jumps = re.findall(r'\bdata-jump\s*=\s*["\']([^"\']+)["\']', clean)
    for target in jumps:
        if target not in id_to_len:
            errors.append(f"data-jump 目标不是已定义的 data-id: {target}")
        elif id_to_len[target] < JUMP_OFFSET:
            errors.append(f"data-jump 目标幕「{target}」仅 {id_to_len[target]:g}s，+{JUMP_OFFSET:g}s 会跳进下一幕")

    ids_present = set(re.findall(r'\bid\s*=\s*["\']([^"\']+)["\']', clean))
    for needed in REQUIRED_IDS:
        if needed not in ids_present:
            errors.append(f"缺少播放器控件 #{needed}")

    css_blocks = re.findall(r"<style[^>]*>(.*?)</style>", clean, re.S)
    css = "\n".join(re.sub(r"/\*.*?\*/", "", b, flags=re.S) for b in css_blocks)
    if re.search(r"@keyframes\b", css):
        errors.append("发现 @keyframes：本方案要求动效全部由时间轴驱动")
    if re.search(r"\btransition\s*:|\banimation\s*:", css):
        errors.append("发现 CSS transition/animation：请改用 data-at + draw()")
    if re.search(r"@import\b", css, re.I):
        errors.append("发现 CSS @import：外部样式必须内联进单文件")
    for style_attr in re.findall(r'\bstyle\s*=\s*["\']([^"\']*)["\']', clean):
        if re.search(r"\btransition\s*:|\banimation\s*:", style_attr):
            errors.append("发现行内 transition/animation：请改用 data-at + draw()")
    for q, value in CSS_URL_RE.findall(strip_data_urls(css)):
        value = value.strip()
        if value and not value.startswith(("data:", "#")):
            errors.append(f"发现外部 CSS 资源依赖: url({value[:80]})")

    for tag in re.findall(r"<link\b[^>]*>", clean, re.I):
        href = re.search(r'\bhref\s*=\s*["\']([^"\']*)["\']', tag, re.I)
        value = href.group(1) if href else ""
        if not value.startswith("data:"):
            errors.append(f"发现外部 <link> 依赖: {value[:80] or tag[:80]}")
    for tag in re.findall(r"<img\b[^>]*>", clean, re.I):
        src = re.search(r'\bsrc\s*=\s*["\']([^"\']*)["\']', tag, re.I)
        value = src.group(1) if src else ""
        if not value.startswith("data:"):
            errors.append(f"发现外部图片依赖: {value[:80] or tag[:80]}（位图请用 data: 内嵌）")
    for tag_name in ("iframe", "video", "audio", "source", "object", "embed"):
        if re.search(rf"<{tag_name}\b", clean, re.I):
            errors.append(f"发现外部媒体/嵌入标签 <{tag_name}>：单文件方案不允许")
    for src in re.findall(r'<script\b[^>]*\bsrc\s*=\s*["\']([^"\']+)["\']', clean, re.I):
        if not src.startswith("data:"):
            errors.append(f"发现外部脚本依赖: {src[:100]}（平台注入的 inject.js 请在导出复刻前剔除）")

    script_blocks = re.findall(r"<script\b([^>]*)>(.*?)</script>", clean, re.S | re.I)
    scripts = "\n".join(body for attrs, body in script_blocks if "src=" not in attrs.lower())
    if "requestAnimationFrame" not in scripts:
        errors.append("未找到 requestAnimationFrame 时间轴引擎")
    if re.search(r"\bsetInterval\s*\(|\bsetTimeout\s*\(", scripts):
        errors.append("发现 setInterval/setTimeout：本方案禁止第二套计时器")
    if re.search(r"\bfetch\s*\(|\bXMLHttpRequest\b|\bimport\s*\(", scripts):
        errors.append("发现 fetch/XMLHttpRequest/动态 import：单文件方案不允许网络依赖")
    if "sceneHook(" not in scripts:
        warnings.append("未找到 sceneHook(id, local) 分发入口")
    if re.search(r'\.dataset\.name\s*(?:===|!==|==|!=)|\.dataset\[["\']name["\']\]\s*(?:===|!==|==|!=)', scripts):
        errors.append("脚本仍按 data-name 做逻辑匹配：请改用稳定的 data-id")
    if re.search(r'\binsertAdjacentHTML\s*\(|\.innerHTML\s*=|document\.write\s*\(', scripts):
        errors.append("发现 JS 注入整块 HTML（insertAdjacentHTML/innerHTML/document.write）：静态文案必须留在 HTML 标签里")

    for url in re.findall(r"https?://[^\s\"'<>]+", clean):
        if url.rstrip("/") not in {u.rstrip("/") for u in ALLOWED_URLS}:
            errors.append(f"发现外部 URL 依赖: {url[:100]}")

    film_rule = re.search(r"#film\s*\{([^}]*)\}", css, re.S)
    if not film_rule:
        errors.append("缺少 #film 固定舞台样式")
    else:
        rule = film_rule.group(1)
        if not re.search(r"\bwidth\s*:\s*1440px", rule) or not re.search(r"\bheight\s*:\s*810px", rule):
            errors.append("#film 舞台不是固定的 1440px × 810px")
    if "--scale" not in scripts and "--scale" not in css:
        errors.append("未找到 --scale 舞台缩放变量")
    if "ResizeObserver" not in scripts:
        warnings.append("未找到 ResizeObserver：窗口尺寸变化时可能不会重算 --scale")

    for marker in PLACEHOLDERS:
        if marker in clean:
            warnings.append(f"发现模板占位符「{marker}」，交付前请全部替换为当前主题内容")

    encoded = "".join(re.findall(r"data:[^;]+;base64,([A-Za-z0-9+/=]+)", clean))
    ratio = len(encoded) / max(len(raw), 1)
    decoded_bytes = len(encoded) * 3 // 4
    if decoded_bytes > BASE64_WARN_BYTES:
        warnings.append(f"内嵌 base64 约 {decoded_bytes / 1024:.0f} KB，超过 {BASE64_WARN_BYTES // 1024} KB 建议压缩为 WebP ≤400px 或走空间图片托管")
    if ratio > 0.30:
        warnings.append(f"内嵌 base64 占全文 {ratio:.1%}，建议压缩或改用图片托管")

    if args.check_js:
        check_inline_js(scripts, errors)

    total = sum(lens)
    print(f"镜头数: {len(blocks)}   总时长: {total:g}s ({int(total)//60:02d}:{int(total)%60:02d})")
    for i, ln in enumerate(lens, 1):
        sid = ids[i - 1] or "?"
        name = names[i - 1] or "?"
        print(f"  {i:02d}. {sid} · {name}  {ln:g}s")
    print(f"文件大小: {path.stat().st_size:,} 字节   base64 占比: {ratio:.1%}")
    for w in warnings:
        print(f"WARN {w}")
    for e in errors:
        print(f"FAIL {e}")
    if errors:
        return 1
    print("PASS 校验通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
