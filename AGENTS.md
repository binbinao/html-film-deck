# AGENTS.md

本仓库既是一个可安装的 agent skill（`html-film-deck`），也是该技能的源码、模板、校验工具与示例。先判断任务属于哪条路径：

- **做一支成片**：按「制作成片」流程走，规则以 `SKILL.md` 为准。
- **改技能 / 模板 / 脚本 / 文档**：按「维护技能仓库」流程走，改完同步打包产物并验证。
- **把成片导入 WorkBuddy 空间**：只在需要时读 `references/workbuddy.md`。

一句话边界：交付物是**单文件 HTML 情景短片**，不导出 `.pptx` 或 `.mp4`；纯数据看板不属于本技能。

## 使用这个技能

安装到 WorkBuddy / Claude Code 或任意 harness 的方式见 `README.md`「安装到 WorkBuddy / Claude Code」。安装后按技能名 `html-film-deck` 触发；在本仓库内直接工作时，从 `SKILL.md` 开始读。

常用入口：

- `SKILL.md`：六条硬规则、制作流程与资源清单（规则唯一权威来源）
- `assets/film-template.html`：主题中立三幕起步模板
- `references/engine-spec.md`：舞台缩放、时间轴公式、脚本化钩子模式、视觉与移动端检查清单
- `references/workbuddy.md`：WorkBuddy 导入、平台注入、`library` 缺失兜底、图片托管

## 制作成片

1. **先确认 brief 与分镜表**：问清受众、目标时长与投放场景、必须引用的证据/来源；再逐幕列出 `data-id`（稳定逻辑锚点）、`data-name`（展示幕名）、`data-len`、画面主物件、元素 `data-at` 秒点、是否脚本化、回跳目标。完成标准：用户确认分镜后才开始全量生成。
2. **从模板起步**：复制 `assets/film-template.html`，替换全部 `〔替换：…〕` 占位符（页眉、页脚、注解）与图解；页眉页脚保持静态 HTML，不要用 JS 注入。需要 12 幕完整写法时参考 `assets/examples/ai2027-prospectus.html`，只学结构与模式，不沿用其叙事、隐喻或文案（硬规则 6：换主题必须换骨架）。
3. **按需挂脚本钩子**：普通进场用 `data-at`；按秒状态机在 `draw()` 里按 `scenes[i].dataset.id` 分发到 `sceneHook(id, local)`；回跳按钮写 `data-jump="目标 data-id"`。`data-name` 只做展示，不得用于逻辑判断。可复用模式见 `references/engine-spec.md` 第 3 节。
4. **静态自检**：
   ```bash
   python3 scripts/validate_film.py your-film.html --check-js
   ```
   完成标准：输出 PASS，且没有模板占位符警告；若有 WARN 需逐条判断是否接受。校验覆盖单文件自包含、1440×810 舞台与 `--scale`、幕元数据、`data-at` 进场窗口、`data-jump` 目标、CSS 动画、`data-name` 耦合、占位符与 base64 体积。
5. **逐幕视觉核对**：用无头浏览器逐幕截图，优先检查带图解的幕与窄屏移动端：
   ```bash
   python3 scripts/screenshot_film.py your-film.html --scene 3 -o /tmp/shot.png
   ```
   脚本自动查找 Chrome/Chromium/Edge，找不到时设置 `CHROME_BIN`。URL 参数 `?scene=3&pause&clean=1`；快捷键空格播放/暂停、←/→ 切幕、H 净屏、R 重播本幕。重点查：装饰 SVG 压标题、辅助线穿文字/卡片、移动端图解消失且无替代内容。
6. **交付**：把成片 HTML 路径与验证结果告诉用户；需要 WorkBuddy 落地时再读 `references/workbuddy.md`。没有 `library` 技能时直接交付单文件 HTML，不要手写平台注入锚点（`data-page-node-id`、`<!--pnid:-->`、`/page/page_comm/inject.js`）。

成片完成标准：`validate_film.py --check-js` PASS、无占位符残留、关键幕截图目检通过、含图解的幕具备 `html.mobile` 规则或替代列表、无外部依赖。

## 维护技能仓库

- 改行为前先看 `SKILL.md` 与 `references/engine-spec.md`；规则与实现冲突时同步更新文档与校验器，不引入第二套约定。
- 不要手改 `dist/html-film-deck.skill`（打包产物）；修改 `SKILL.md`、`README.md`、`LICENSE`、`assets/`、`references/`、`scripts/` 后运行：
  ```bash
  python3 scripts/pack.py        # 重建 dist
  python3 scripts/pack.py --check
  ```
- 修改校验器、模板或引擎行为后运行回归测试：
  ```bash
  python3 -m unittest discover -s tests
  ```
- `tests/` 与 `evals/` 不在打包产物中；`reports/` 是已生成的成片样例，不是模板或技能源码；`.omp/` 是本机工作区配置，不属于仓库内容。
- 模板必须保持主题中立，占位符统一使用 `〔替换：…〕` 格式，便于校验器识别。

仓库完成标准：相关测试通过、`pack.py --check` PASS、文档与实际行为一致。

## 硬规则速查（详见 `SKILL.md`）

1. 单文件自包含：HTML + CSS + JS 在一个文件；不引 CDN、外链字体或第三方图片；位图压成 WebP、宽 ≤400px，超过 50 KB 优先走空间图片托管。
2. 固定 1440×810 舞台等比缩放；桌面端不做流式重排。
3. 镜头即数据：每幕有稳定 `data-id`、展示 `data-name`、`data-len`；同时只有一幕带 `.on`。
4. 时间轴唯一真相：只用一个 `requestAnimationFrame` 时钟；不用 `@keyframes`、`transition`、`animation`、`setInterval`、`setTimeout`。
5. 文字留在静态 HTML：JS 只改 `opacity`/`transform` 或局部状态文案，不整块覆写 `innerHTML`。
6. 换主题必须换骨架：主隐喻、叙事结构、图解、示例与回跳标签按新主题重新设计。
