#!/usr/bin/env python3
"""validate_film.py / 模板回归测试。运行: python3 -m unittest discover -s tests"""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VALIDATOR = ROOT / "scripts" / "validate_film.py"
TEMPLATE = ROOT / "assets" / "film-template.html"
EXAMPLE = ROOT / "assets" / "examples" / "ai2027-prospectus.html"


def run_validator(html, *args):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "film.html"
        path.write_text(html, encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(VALIDATOR), str(path), *args],
            capture_output=True, text=True,
        )


class ValidateFilmTests(unittest.TestCase):
    def test_template_and_example_pass(self):
        for path in (TEMPLATE, EXAMPLE):
            proc = subprocess.run(
                [sys.executable, str(VALIDATOR), str(path), "--check-js"],
                capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("PASS 校验通过", proc.stdout)
        tpl = subprocess.run([sys.executable, str(VALIDATOR), str(TEMPLATE)], capture_output=True, text=True)
        self.assertIn("WARN 发现模板占位符", tpl.stdout)
        ex = subprocess.run([sys.executable, str(VALIDATOR), str(EXAMPLE)], capture_output=True, text=True)
        self.assertNotIn("WARN 发现模板占位符", ex.stdout)

    def test_external_dependencies_fail(self):
        html = TEMPLATE.read_text(encoding="utf-8")
        html = html.replace("</style>", "body{background:url(bg.png)}@import url('x.css');</style>", 1)
        html = html.replace(
            "<body>",
            '<body><link rel="stylesheet" href="theme.css"><img src="x.png"><iframe src="x.html"></iframe>',
            1,
        )
        proc = run_validator(html)
        self.assertEqual(proc.returncode, 1)
        for needle in ("外部 CSS 资源依赖", "外部 <link> 依赖", "外部图片依赖", "<iframe>", "@import"):
            self.assertIn(needle, proc.stdout)

    def test_js_injected_chrome_fails(self):
        html = TEMPLATE.read_text(encoding="utf-8").replace(
            "</body>",
            "<script>document.body.insertAdjacentHTML('beforeend','<p>x</p>')</script></body>",
            1,
        )
        proc = run_validator(html)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("insertAdjacentHTML", proc.stdout)

    def test_css_animation_fails(self):
        html = TEMPLATE.read_text(encoding="utf-8").replace(
            "</head>", "<style>@keyframes spin{to{transform:rotate(1turn)}}</style></head>", 1
        )
        proc = run_validator(html)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("@keyframes", proc.stdout)

    def test_scene_name_logic_fails(self):
        html = TEMPLATE.read_text(encoding="utf-8").replace(
            "</body>", "<script>if(scenes[0].dataset.name==='开场'){}</script></body>", 1
        )
        proc = run_validator(html)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("data-id", proc.stdout)

    def test_data_jump_by_name_fails(self):
        html = TEMPLATE.read_text(encoding="utf-8").replace('data-jump="open"', 'data-jump="开场"', 1)
        proc = run_validator(html)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("data-jump 目标不是已定义的 data-id", proc.stdout)

    def test_renamed_scene_still_passes(self):
        html = TEMPLATE.read_text(encoding="utf-8").replace('data-name="三段推进"', 'data-name="新的幕名"', 1)
        proc = run_validator(html)
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_stage_size_required(self):
        html = TEMPLATE.read_text(encoding="utf-8").replace(
            "width:1440px;height:810px", "width:100%;height:100%", 1
        )
        proc = run_validator(html)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("1440px × 810px", proc.stdout)

    def test_large_base64_warns(self):
        html = TEMPLATE.read_text(encoding="utf-8").replace(
            "</body>", '<img src="data:image/webp;base64,' + "A" * 80000 + '"></body>', 1
        )
        proc = run_validator(html)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("超过 50 KB", proc.stdout)

    def test_js_syntax_check_catches_error(self):
        html = TEMPLATE.read_text(encoding="utf-8").replace(
            "</body>", "<script>const = ;</script></body>", 1
        )
        proc = run_validator(html, "--check-js")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("JS 语法检查失败", proc.stdout)

    def test_static_chrome_present(self):
        for path in (TEMPLATE, EXAMPLE):
            text = path.read_text(encoding="utf-8")
            shots = len(re.findall(r'<section\b[^>]*\bclass="[^"]*\bshot\b', text))
            self.assertGreater(shots, 0)
            self.assertNotIn("insertAdjacentHTML", text)
            self.assertEqual(text.count('<header class="mast">'), shots)
            self.assertEqual(text.count('<footer class="folio">'), shots)

    def test_dist_matches_source(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "pack.py"), "--check"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
