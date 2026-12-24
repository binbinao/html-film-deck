# html-film-deck

把叙事型动效宣传做成**单文件 HTML 情景短片**的 agent skill：1440×810 固定舞台、按秒排镜头、一条 `requestAnimationFrame` 时间轴统一驱动进场与状态变化，支持证据/概念回跳，可直接导入 WorkBuddy 空间做可视化编辑。

一句话分清边界：**这不是「一叠可翻的幻灯片」，是「一条按秒剪好的胶片」。交付物是单文件 HTML，不导出 `.pptx` 或 `.mp4`。**

## 什么时候用

- 年度展望、趋势判断、产品/方案动效宣传、需要控制节奏的情景短片式汇报。
- 需要「点结论回看依据/定义」的叙事演示。
- 要求零外部依赖、断网可开、文字能被可视化编辑器直接改。

**不适合**：需要导出 `.pptx` 或 `.mp4` 二次编辑，或纯数据看板。

## 目录

| 路径 | 用途 |
|---|---|
| `SKILL.md` | 六条硬规则 + 制作流程（触发入口） |
| `assets/film-template.html` | **主题中立三幕起步模板**，含完整引擎、静态页眉页脚、控制条、快捷键、移动端与 URL 参数 |
| `assets/examples/ai2027-prospectus.html` | 12 幕 / 155 秒完整成品示例（6 个脚本化钩子、4 个回跳按钮），**只学结构不沿用叙事**；它是精简重写版，不是附录原版页面 |
| `references/engine-spec.md` | 引擎公式、四类可复用钩子模式、视觉体系、视觉与移动端检查清单 |
| `references/workbuddy.md` | WorkBuddy 空间导入、编辑态注入、`library` 缺失兜底与图片托管 |
| `scripts/validate_film.py` | 静态自检脚本（`--check-js` 同时做 JS 语法检查） |
| `scripts/screenshot_film.py` | 跨平台逐幕截图，自动查找 Chrome/Chromium/Edge |
| `scripts/pack.py` | 重建 `dist/html-film-deck.skill`；`--check` 检查打包物是否与源码一致 |
| `tests/test_validate_film.py` | 校验器与模板回归测试 |
| `evals/evals.json` | 技能触发/输出质量评测提示 |
| `dist/html-film-deck.skill` | 可直接导入的打包产物（zip 格式） |

## 快速开始

1. 先确认 brief：受众、目标时长与投放场景、必须引用的证据/来源。再出分镜表：`data-id` / `data-name` / `data-len` / 画面主物件 / `data-at` 秒点 / 是否脚本化 / 回跳目标。
2. 复制 `assets/film-template.html`，替换全部 `〔替换：…〕` 占位符（页眉、页脚、注解）与图解；页眉页脚必须是静态 HTML，不要用 JS 注入。
3. 脚本化钩子按 `scenes[i].dataset.id` 分发到 `sceneHook(id, local)`；回跳按钮写 `data-jump="目标 data-id"`。`data-name` 只做展示，改幕名不影响逻辑。四种可复用模式见 `references/engine-spec.md` 第 3 节。
4. 自检：

```bash
python3 scripts/validate_film.py your-film.html --check-js
```

校验范围：幕元数据、`data-at` 进场窗口、`data-jump` 目标、1440×810 舞台与 `--scale`、外部 `<link>`/图片/CSS 资源、CSS 动画与 `@import`、JS 语法、`data-name` 逻辑耦合、模板占位符和 base64 体积（>50 KB 告警）。

5. 逐幕截图核对（静态校验查不出装饰压标题、辅助线穿卡片）：

```bash
python3 scripts/screenshot_film.py your-film.html --scene 3 -o /tmp/shot.png
```

脚本会自动查找 Chrome/Chromium/Edge，找不到时设置 `CHROME_BIN`。URL 参数：`?scene=3&pause&clean=1`（直达第 3 幕、暂停、隐藏控制条）。快捷键：空格播放/暂停、←/→ 切幕、H 净屏、R 重播本幕。

## 换主题别换皮

引擎、缩放与纸墨视觉可以复用；主隐喻、叙事结构、图解、示例和回跳标签必须按新主题重新设计。实测教训：只替换标题和行业词，会把旧主题的「口径」残留 30 次、「交接单」残留 11 次。

## 开发与验证

```bash
python3 -m unittest discover -s tests   # 校验器 + 模板回归测试
python3 scripts/pack.py                 # 重建 dist/html-film-deck.skill
python3 scripts/pack.py --check         # CI：检查 dist 与源码一致
```

## 安装到 WorkBuddy / Claude Code

复制整个目录到 `~/.workbuddy/skills/html-film-deck/`（或对应 harness 的 skills 目录），或解压 `dist/html-film-deck.skill`。重启会话后即可按技能名调用。导入 WorkBuddy 空间 Page 的细节见 `references/workbuddy.md`；没有 `library` 技能时直接把单文件 HTML 交付给用户即可。

## License

MIT © 2026 binbinao
