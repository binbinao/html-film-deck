# HTML 情景短片 · 引擎规格

本文件定义引擎契约与可复用图解模式。原版实测数据放在文末附录，仅作溯源，不是新项目的业务规范。

## 1. 舞台与缩放

```
#film { position:absolute; top:50%; left:50%; width:1440px; height:810px;
        transform:translate(-50%,-50%) scale(var(--scale,1)); }
--scale = min(#screen.clientWidth/1440, #screen.clientHeight/810)
```

`ResizeObserver(#screen)` + `resize` 同时触发重算。移动端判定 `innerWidth<650 && innerHeight>innerWidth`，给 `<html>` 加 `.mobile`：桌面绝对定位与网格全部改为相对流式单列。桌面端绝不做流式重排。

## 2. 时间轴与进场公式

```
lens   = scenes.map(s => +s.dataset.len)
starts = 前缀和；total = sum(lens)
locate(t) = 最大的满足 t >= starts[i] 的 i
local = time - starts[i]
draw(): 仅 scenes[i] 有 .on；其余 display:none；aria-hidden 同步
```

对每个 `[data-at]` 元素：

```
p = clamp((local - Number(el.dataset.at)) / 0.64, 0, 1)
v = 1 - (1-p)**3                      // easeOutCubic
offset = (1-v) * (data-move==='right' ? 32 : 14)
opacity = v
transform = translateX(offset) 或 translateY(offset)
p < .01 时 pointerEvents='none'；button / .refs 同时设 inert=true
```

`frame(now)` 用 `time += (now-last)/1000` 推进，`requestAnimationFrame` 是唯一时钟。`document.hidden` 时自动暂停；`prefers-reduced-motion: reduce` 或 URL 带 `pause` 时初始不自动播放。进场窗口 `data-at + 0.64` 必须小于本幕 `data-len`，否则元素还没显露就被切走。

## 3. 脚本化镜头钩子（核心）

每个 `<section class="shot">` 必须同时具备：

- `data-id`：**稳定的逻辑锚点**，只用于 `sceneHook()` 分发与 `data-jump` 定位；导入 WorkBuddy 后即使改幕名也不能变。
- `data-name`：**展示文案**，只用于章节名与 `aria-valuetext`，可以随时改。
- `data-len`：本幕秒数。

普通元素只靠 `data-at` 进场；让片子「会讲事」的是按秒状态机。统一在 `draw()` 末尾按 `data-id` 分发：

```js
sceneHook(scenes[i].dataset.id, local);

function sceneHook(id, local) {
  if (id === 'steps') { /* 阶梯高亮 */ }
}
```

`sceneHook` 与 `data-jump` 都不得按中文 `data-name` 匹配，否则在可视化编辑器里改幕名会悄悄破坏状态机与回跳。通用写法是「阈值数组 → 当前步 → 更新 DOM 类名/属性」，不另起计时器：

```js
const step = [0, 3.2, 6.4, 9.6].filter(n => local >= n).length - 1;
items.forEach((el, j) => {
  el.classList.toggle('active', j === step);
  el.classList.toggle('done',   j < step);
});
```

四种可复用的图解模式（按叙事需要组合，不要照搬旧主题的业务内容）：

| 模式 | 视觉形状 | 状态更新 |
|---|---|---|
| 阶梯高亮 | 泳道 / 步骤卡 / 时间刻度 | 阈值切换当前项高亮色、已完成项浅色、连线透明度 |
| 路径推进 | 曲线 / 时间尺 / 进度轴 | 插值驱动 SVG `cx` 与 `stroke-dashoffset`，刻度文字同步 active |
| 层理堆叠 | 横带剖面 / 层级堆叠 | 逐层切换填充与描边，形成「从一层长成三层」的累积感 |
| 状态对照 | 三态按钮 / 对照表 / 闸门 | 纯函数按输入算结论并改写局部文案；`aria-pressed` 同步，按钮可手动覆盖并暂停 |

交互覆盖（如 `manualGrade` / `manualCase`）只在该幕生效，离开该幕立即清空。中文演示要让图解承担结构表达（剖面对比、层级堆叠、比例条、时序），别用文字分栏硬描述结构，也不要套通用科技渐变卡片。

四种模式的完整可运行实现见 `assets/examples/ai2027-prospectus.html` 的 `sceneHook` 分发（`data-id`：`curve` / `trigger` / `strata` / `grade` / `slope` / `fence` 对应 `curveTime` / `trackTime` / `strataTime` / `grade` / `slopeTime` / `fenceTime`）；示例仅演示写法，新项目必须按自身主题重设图解与阈值。

## 4. 交互与导航

- `data-jump="幕 data-id"` 按钮：`playing=false; jump(starts[幕索引]+6)`；**目标幕 `data-len` 必须 ≥6s**，否则会直接跳进下一幕。目标只写 `data-id`，不要写中文幕名。
- 状态按钮（`data-mode` / `data-grade` 等）：改状态 + 暂停 + `aria-pressed`。
- 控制条：`#prev/#play/#next/#time/#scrub/#chapter/#hide` 与 `#restore`；`clean` 类隐藏导航、右下角显示恢复按钮，点画面非按钮区域也可恢复。`#chapter` 预留 ≥210px 防止中文幕名截断。
- 快捷键：空格播放/暂停、←/→ 切幕、H 净屏、R 重播本幕；输入框与按钮焦点态下不截获空格/回车。
- URL 参数：`?scene=3`（从指定幕起）、`&pause`（暂停并前进最多 6 秒）、`&clean=1`（净屏）——用于逐幕截图核对与分享直达。

## 5. 视觉体系

- 先定**主隐喻**（如地层剖面、交接单、可逆性边界），再定每幕画面主物件；配色和字体是视觉语言，可以沿用，叙事与道具不可沿用旧主题。
- 颜色变量：`--night:#10211f` `--coal:#17221f` `--paper:#f3f0e6` `--sheet:#fffcf3` `--ink:#1e302d` `--muted:#526660` `--line:#b8c0b4` `--hot:#ae3c25` `--light:#ff9b78` `--mint:#b6dacf` `--g:#357462` `--rule:rgba(204,230,216,.27)`。
- 字体：`Songti SC`/`STSong` 中文大标题、`PingFang SC` 正文、`SFMono-Regular`/`Consolas` 标号与脚注、`Georgia` 大数字；不加载外部字体。
- 纸张颗粒：`.shot:before` 用 `data:image/svg+xml` 内嵌 `feTurbulence` 噪声，透明度 .14–.18，`z-index:-1`。
- 画面结构：每幕的 `.mast` 页眉与 `.folio` 页码必须**直接写在静态 HTML** 中（不要用 JS `insertAdjacentHTML` 注入），这样 WorkBuddy 编辑器才能点选改字；正文容器 `.body{top:106–118px}`，页脚 `bottom:26px`。

## 6. 可访问性

非当前幕 `aria-hidden="true"`；进度条 `aria-valuetext` 含时间与幕名；状态按钮 `aria-pressed`；图表内联 SVG 带 `role="img"` 与 `aria-label`；`:focus-visible` 焦点描边；未进场的 `button`/`.refs` 设 `inert`。

## 7. 视觉与移动端检查清单

静态校验过不等于画面可用，必须按幕截图核对：

1. 装饰 SVG 是否压住大标题或正文（尤其绝对定位的右侧图形与长标题）。
2. SVG 辅助线、水平刻度线是否穿过卡片文字（半透明填充会透出底下的线）。
3. 每幕 `data-at` 最大秒点 + 0.64s 是否留足阅读时间。
4. 移动端：新增图解后是否补了 `html.mobile` 规则；隐藏大 SVG 时是否给了替代列表或文字，避免手机端空白。
5. 改任何一幕 `data-len` 后，后续 `starts[]` 与绝对秒点全位移，需逐幕重验。
6. 页眉页脚与正文里的 `〔替换：…〕` 占位符是否全部替换；`data-id` 与 `data-jump` 是否使用稳定 id。
7. 运行 `python3 scripts/validate_film.py <file.html> --check-js`，确认无 FAIL，并处理占位符/体积 warning。

## 8. 落地 WorkBuddy 空间

平台导入路径、编辑态注入、`library` 技能缺失时的兜底、图片托管与可编辑性约定见 `references/workbuddy.md`。其他 harness 直接交付单文件 HTML，不需要本步骤。

## 附录：原版实测数据（溯源，非规范）

> 注：随仓库的 `assets/examples/ai2027-prospectus.html` 是 12 幕 / 155 秒的精简重写版（38,822 字节、0 base64、56 处 `data-at`），用于演示结构与写法，**不是**下面这份原版文件。

来源：WorkBuddy 空间 Page「市场洞察数字员工-动效宣传-v5」（nodeId `uwlLi1lCkzjb4xLlZg6nqL`）。177,374 字节、12 幕、163 秒、55 处 `data-at`、6 处 `data-move="right"`、4 处 `data-jump`、3 处 `data-mode`、4 处内联 SVG、1 张内嵌 base64 WebP（97,852 字符，占 57.1%），零 `@keyframes`、零 `transition`、零外部库。原版三种业务化钩子（角色泳道分步亮、多口径三态校验、价格标尺推进）是第 3 节四类模式的历史实例，新项目不要复制其行业内容。
