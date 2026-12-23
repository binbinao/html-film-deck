#!/usr/bin/env python3
"""静态校验 html-film-deck 生成的单文件情景短片。用法: validate_film.py <file.html>"""
import re
import sys
from pathlib import Path

ENTRANCE = 0.64
JUMP_OFFSET = 6.0
SHOT_MIN, SHOT_MAX = 8, 19
REQUIRED_IDS = ["screen", "film", "nav", "prev", "play", "next", "time", "scrub", "chapter", "hide", "restore"]

def main():
    if len(sys.argv) != 2:
        print("Usage: validate_film.py <file.html>")
        return 2
    path = Path(sys.argv[1])
    if not path.is_file():
        print(f"FAIL 文件不存在: {path}")
        return 2
    raw = path.read_text(encoding="utf-8")
    clean = re.sub(r'<!--.*?-->', '', raw, flags=re.S)
    errors, warnings = [], []

    shots = re.findall(r'<section\b[^>]*\bclass="[^"]*\bshot\b[^"]*"[^>]*>', clean)
    if not shots:
        errors.append("未找到任何 <section class='shot'> 镜头")
        shots = []

    names, lens = [], []
    for i, tag in enumerate(shots, 1):
        m_len = re.search(r'\bdata-len="([^"]+)"', tag)
        m_name = re.search(r'\bdata-name="([^"]+)"', tag)
        if not m_len:
            errors.append(f"第 {i} 幕缺少 data-len")
            lens.append(0)
        else:
            try:
                v = float(m_len.group(1))
                if v <= 0:
                    raise ValueError
                lens.append(v)
                if v < SHOT_MIN or v > SHOT_MAX:
                    warnings.append(f"第 {i} 幕时长 {v:g}s 超出建议区间 {SHOT_MIN}-{SHOT_MAX}s")
            except ValueError:
                errors.append(f"第 {i} 幕 data-len 非正数: {m_len.group(1)}")
                lens.append(0)
        if not m_name:
            errors.append(f"第 {i} 幕缺少 data-name")
        else:
            names.append(m_name.group(1))
    if len(set(names)) != len(names):
        errors.append("data-name 有重复，会影响 data-jump 定位")

    shot_blocks = re.split(r'(?=<section\b[^>]*\bclass="[^"]*\bshot\b)', clean)[1:]
    for i, block in enumerate(shot_blocks, 1):
        end_tag = block.find('</section>')
        body = block[:end_tag] if end_tag != -1 else block
        limit = lens[i - 1] if i - 1 < len(lens) else 0
        for at in re.findall(r'\bdata-at="([^"]+)"', body):
            try:
                v = float(at)
            except ValueError:
                errors.append(f"第 {i} 幕 data-at 非数字: {at}")
                continue
            if v < 0 or v >= limit:
                errors.append(f"第 {i} 幕 data-at={v:g} 超出幕长 {limit:g}s（进场永远不可见）")
            elif v + ENTRANCE > limit:
                warnings.append(f"第 {i} 幕 data-at={v:g} 的 {ENTRANCE}s 进场窗口被切幕截断")
        for mv in re.findall(r'\bdata-move="([^"]+)"', body):
            if mv != "right":
                warnings.append(f"第 {i} 幕 data-move={mv} 非引擎支持的 right")

    name_to_len = dict(zip(names, lens))
    for target in re.findall(r'\bdata-jump="([^"]+)"', clean):
        if target not in name_to_len:
            errors.append(f"data-jump 目标幕不存在: {target}")
        elif name_to_len[target] < JUMP_OFFSET:
            errors.append(f"data-jump 目标幕「{target}」仅 {name_to_len[target]:g}s，+{JUMP_OFFSET:g}s 会跳进下一幕")

    ids = set(re.findall(r'\bid="([^"]+)"', clean))
    for needed in REQUIRED_IDS:
        if needed not in ids:
            errors.append(f"缺少播放器控件 #{needed}")

    css_blocks = re.findall(r'<style[^>]*>(.*?)</style>', clean, re.S)
    css = "\n".join(re.sub(r'/\*.*?\*/', '', b, flags=re.S) for b in css_blocks)
    if re.search(r'@keyframes\b', css):
        errors.append("发现 @keyframes：本方案要求动效全部由时间轴驱动")
    if re.search(r'\btransition\s*:|\banimation\s*:', css):
        errors.append("发现 CSS transition/animation：请改用 data-at + draw()")
    for style_attr in re.findall(r'\bstyle="([^"]*)"', clean):
        if re.search(r'\btransition\s*:|\banimation\s*:', style_attr):
            errors.append("发现行内 transition/animation：请改用 data-at + draw()")

    scripts = "\n".join(re.findall(r'<script\b[^>]*>(.*?)</script>', clean, re.S))
    if 'requestAnimationFrame' not in scripts:
        errors.append("未找到 requestAnimationFrame 时间轴引擎")
    if re.search(r'\bsetInterval\s*\(|\bsetTimeout\s*\(', scripts):
        errors.append("发现 setInterval/setTimeout：本方案禁止第二套计时器")
    if 'sceneHook(' not in scripts:
        warnings.append("未找到 sceneHook(name, local) 分发入口")

    urls = re.findall(r'https?://[^\s"\'<>]+', clean)
    for u in urls:
        if u.rstrip('/') != 'http://www.w3.org/2000/svg':
            errors.append(f"发现外部 URL 依赖: {u[:100]}")
    for src in re.findall(r'<script[^>]*\bsrc="([^"]+)"', clean):
        if src != '/page/page_comm/inject.js':
            errors.append(f"发现外部脚本依赖: {src}")

    encoded = "".join(re.findall(r'data:[^;]+;base64,([A-Za-z0-9+/=]+)', clean))
    ratio = len(encoded) / max(len(raw), 1)
    if ratio > 0.30:
        warnings.append(f"内嵌 base64 占全文 {ratio:.1%}，建议压缩或改用图片托管")

    total = sum(lens)
    print(f"镜头数: {len(shots)}   总时长: {total:g}s ({int(total)//60:02d}:{int(total)%60:02d})")
    for i, (name, ln) in enumerate(zip(names, lens), 1):
        print(f"  {i:02d}. {name}  {ln:g}s")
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
