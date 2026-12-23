# html-film-deck

把叙事型动效宣传做成**单文件 HTML 情景短片**的 agent skill：1440×810 固定舞台、按秒排镜头、一条 `requestAnimationFrame` 时间轴统一驱动进场与状态变化，支持证据/概念回跳，可直接导入 WorkBuddy 空间做可视化编辑。

一句话分清边界：**这不是「一叠可翻的幻灯片」，是「一条按秒剪好的胶片」。**

## 什么时候用

- 年度展望、趋势判断、产品/方案动效宣传、需要控制节奏的情景短片式汇报。
- 需要「点结论回看依据/定义」的叙事演示。
- 要求零外部依赖、断网可开、文字能被可视化编辑器直接改。

**不适合**：需要导出 `.pptx` 二次编辑，或纯数据看板。

## 目录

| 路径 | 用途 |
|---|---|
| `SKILL.md` | 六条硬规则 + 六步制作流程（触发入口） |
| `assets/film-template.html` | **主题中立三幕起步模板**，含完整引擎、控制条、快捷键、移动端与 URL 参数 |
| `assets/examples/ai2027-prospectus.html` | 12 幕 / 155 秒完整成品示例（6 个脚本化钩子、4 个回跳按钮），**只学结构不沿用叙事** |
| `references/engine-spec.md` | 引擎公式、四类可复用钩子模式、视觉体系、视觉与移动端检查清单 |
| `scripts/validate_film.py` | 静态自检脚本 |
| `dist/html-film-deck.skill` | 可直接导入的打包产物（zip 格式） |

## 快速开始

1. 先出分镜表：幕名 / `data-len` 秒数 / 画面主物件 / `data-at` 秒点 / 是否脚本化 / 回跳目标，确认后再写代码。
2. 复制 `assets/film-template.html`，改文案与图解；先改页眉页脚，避免残留 `OUTLINE / 样板`。
3. 按 `scenes[i].dataset.name` 在 `draw()` 里分发 `sceneHook(name, local)`，用「阈值数组 → 当前步 → 更新 class/属性」写按秒状态机；四种可复用模式见 `references/engine-spec.md` 第 3 节。
4. 自检：

```bash
python3 scripts/validate_film.py your-film.html
# 提取 <script> 后 node --check 校验语法
```

5. 逐幕截图核对（静态校验查不出装饰压标题、辅助线穿卡片）：

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --headless=new --no-sandbox --disable-gpu --hide-scrollbars \
  --window-size=1440,900 --virtual-time-budget=1200 \
  --screenshot=/tmp/shot.png "file:///abs/path/your-film.html?scene=3&pause"
```

URL 参数：`?scene=3&pause&clean=1`（直达第 3 幕、暂停、隐藏控制条）。快捷键：空格播放/暂停、←/→ 切幕、H 净屏、R 重播本幕。

## 换主题别换皮

引擎、缩放与纸墨视觉可以复用；主隐喻、叙事结构、图解、示例和回跳标签必须按新主题重新设计。实测教训：只替换标题和行业词，会把旧主题的「口径」残留 30 次、「交接单」残留 11 次。

## 安装到 WorkBuddy / Claude Code

复制整个目录到 `~/.workbuddy/skills/html-film-deck/`（或对应 harness 的 skills 目录），或解压 `dist/html-film-deck.skill`。重启会话后即可按技能名调用。导入 WorkBuddy 空间 Page 时，**不要手写 `data-page-node-id`、`<!--pnid:-->` 或 `/page/page_comm/inject.js`**，平台会自动注入可视化编辑器锚点。

## License

MIT © 2026 binbinao
