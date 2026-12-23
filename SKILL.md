---
name: html-film-deck
description: "制作叙事型动效宣传「HTML 情景短片」：单文件、零外部依赖，1440×810 固定舞台按秒排镜头，requestAnimationFrame 时间轴统一驱动进场与状态变化，支持证据或概念回跳和 WorkBuddy 空间可视化编辑。当用户要做年度展望、趋势判断、动效宣传页、情景短片式 PPT、可交互 HTML 演示或带出处回看的汇报，且不需要真实 .pptx 文件时优先使用。"
---

# HTML 情景短片（动效宣传 PPT）

## 核心判断

这套方案做的不是「一叠可翻的幻灯片」，而是「一条按秒剪好的胶片」。适合有明确叙事线、要控制节奏、需要点击结论回看依据的宣传/汇报片；不适合需要导出 .pptx 二次编辑、或纯数据看板的场景。

零第三方库（不用 reveal.js / GSAP / React / Swiper），全部动效由一个 `requestAnimationFrame` 时钟算出来。断网可开、逐帧可控、文字保持静态 HTML 因而能被 WorkBuddy 空间编辑器直接点选修改。

## 六条硬规则

1. **单文件自包含**：HTML + CSS + JS 写在一个文件里；不引 CDN、外链字体或第三方图片。装饰用内联 SVG；单张位图压缩到 WebP、宽 ≤400px 再内嵌，超过 50 KB 优先走空间图片托管，别让 base64 吃掉半壁体积。
2. **固定舞台等比缩放**：`#film` 固定 `1440×810`，`--scale = min(#screen宽/1440, #screen高/810)`，居中 `translate(-50%,-50%) scale(var(--scale))`。桌面端绝不做流式重排，否则每幕排版漂移。
3. **镜头即数据**：每个 `<section class="shot" data-len="秒数" data-name="幕名">` 是一幕；同时只有一幕带 `.on`（`display:block`）。总时长 = 所有 `data-len` 之和，单幕建议 8–19 秒。
4. **时间轴是唯一真相**：禁止 `@keyframes`、`transition`、`animation` 和第二套计时器（`setInterval`/`setTimeout`）。所有入场靠 `data-at="秒数"` + `draw()` 每帧计算；所有会变化的内容由当前秒数或用户点击决定。
5. **文字留在 HTML**：静态标题、正文、链接直接写在标签里，JS 只改 `opacity`/`transform` 或局部状态文案，不整块 `innerHTML` 覆写——导入 WorkBuddy 空间后可视化编辑器仍能直接改字。未进场的按钮同步设 `inert`。
6. **换主题必须换骨架**：引擎、缩放与纸墨视觉可复用，但主隐喻、叙事结构、图解、示例和回跳标签必须按新主题从零设计。只替换标题和行业词会造出「换皮版」（实测教训：把车企核价片改成 AI 展望时，「口径」残留 30 次、「交接单」11 次；连本技能初版模板都残留了旧主题词）。

## 制作流程

1. **先出分镜表再写代码**：逐幕列出「幕名 / `data-len` / 画面主物件 / 元素 `data-at` 秒点 / 是否脚本化 / 回跳目标」。确认分镜后再全量生成，不要边写边改叙事。
2. **从模板起步**：复制 `assets/film-template.html`（主题中立三幕样板），替换文案与图解，保留引擎与控制条；先改页眉页脚文案，避免残留 `OUTLINE / 样板`。需要看 12 幕完整实现（脚本化钩子、内联 SVG 图解、证据回跳、移动端规则）时参考 `assets/examples/ai2027-prospectus.html`，**只学结构和写法，不沿用它的叙事、隐喻与文案**（硬规则 6）。
3. **按需挂剧本钩子**：普通进场用 `data-at`；需要阶梯高亮、路径推进、层理堆叠、三态对照等「按秒状态机」时，在 `draw()` 里按 `scenes[i].dataset.name` 分发到 `sceneHook(name, local)`，写法见 `references/engine-spec.md` 第 3 节。
4. **静态自检**：`python3 scripts/validate_film.py <file.html>`，再跑 `node --check` 检查提取出的 `<script>` 语法。脚本会查幕长、`data-at` 进场窗口、回跳目标幕长、外部依赖、CSS 动画和图片体积。
5. **逐幕视觉核对**：用 Chrome 无头截图逐幕验，不要只信静态校验：
   ```bash
   "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --no-sandbox --disable-gpu --hide-scrollbars --window-size=1440,900 --virtual-time-budget=1200 --screenshot=/tmp/shot.png "file://<abs.html>?scene=3&pause"
   ```
   重点查三类高频问题：装饰 SVG 与大标题重叠、SVG 辅助线穿过文字或卡片、移动端单列塌陷后图解消失且无替代内容。新增带图解的幕后，必须同步补 `html.mobile` 规则或替代列表。
6. **落地 WorkBuddy 空间**：确认后按 `library` 技能的 `page` 流程导入。**不要手写 `data-page-node-id`、`<!--pnid:-->` 或 `/page/page_comm/inject.js`**，这些是平台编辑态自动注入的可视化编辑器锚点。

## 资源

- `assets/film-template.html`：主题中立三幕样板，含完整引擎、控制条、快捷键、移动端兜底与 URL 参数——**新项目从这里起步**。
- `assets/examples/ai2027-prospectus.html`：12 幕 / 155 秒完整成品示例（主隐喻「地层剖面 / 可见度下沉」，6 个脚本化钩子，4 个回跳按钮）——**只作结构与写法参考，不要换皮复用**。
- `references/engine-spec.md`：引擎公式、可复用钩子模式、视觉变量、可访问性、视觉与移动端检查清单，以及原版拆解附录。
- `scripts/validate_film.py`：生成后静态校验脚本。
