# WorkBuddy 空间落地

仅当需要把成片导入 WorkBuddy 空间 Page 时读本文件。其他 harness 直接交付单文件 HTML 即可。

## 导入路径

- 优先按 `library` 技能的 `page` 流程导入，得到 `kind=web`、`ext=html` 的 Page 节点。
- 如果当前 harness 没有 `library` 技能或该流程不可用：不要阻塞交付，直接把单文件 HTML 交给用户，由用户在空间里手动新建 Page 并上传。
- 导入后确认编辑态与发布态分离；未发布时查询发布态可能返回 `56160 not published`。

## 编辑态注入（不要手写）

平台会在导入的 HTML 上自动注入 `/page/page_comm/inject.js`、`data-page-node-id`、`<!--pnid:-->` 注释与 `data-pnid-children`，供可视化编辑器定位节点。

作者不要手写这些锚点；导出复刻或重新校验前，先剔除平台注入的脚本与属性（`validate_film.py` 会把外部 `<script src>` 判为 FAIL）。

## 可编辑性约定

- 静态文案直接写在标签里（包括 `.mast` 页眉与 `.folio` 页脚），不要用 JS `insertAdjacentHTML` 注入，否则编辑器无法点选。
- `data-id` 是稳定的逻辑锚点，`sceneHook()` 与 `data-jump` 只认它；`data-name` 只用于展示（章节名、`aria-valuetext`），在编辑器里改幕名不会破坏状态机或回跳。
- JS 只改 `opacity` / `transform` 或局部状态文案，不整块覆写 `innerHTML`。

## 图片

位图不要直接塞大段 base64：压缩为 WebP、宽度 ≤400px 再内嵌；超过 50 KB 优先走空间图片托管，避免 base64 吃掉半壁体积。
