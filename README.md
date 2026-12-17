# chat-08-procurement-signals

采购公告拆账台

机器人、汽车 HMI、游戏、设计服务、AI 应用五个行业的公开采购：把整包金额、分项单价、预算、合同上限分开记，看清哪些需求真有钱

- 在线：https://wulinjun007.github.io/chat-08-procurement-signals/
- 报告：report.md
- 台账：data/ledger.json；OCDS 导出：data/ocds-releases.json
- 页面检查：trials/v2_result.json（34/34，axe WCAG 2.1 AA 0 违规）

## v2 视觉与结构（2026-12-17）

- 设计参考 appleslides.com 的 Apple Slides 风格：深色 Bento 幻灯片、大字号、每屏只说一件事；浅色「信号」页作为节奏切换。
- 信息结构：首屏拆账示例 → 8 条结论 + 五行业对数刻度分布 → 拆账收据 + 本地拆账台 → 职校 5 次信号与 HMI 判断 → 29 条可筛选台账 → 全球采购数据坐标 + 20 个 GitHub 仓库评分榜 → 方法/风险 → 5 轮修改与验证。
- 可视化全部是内联 SVG 与 HTML/CSS，无外部 CDN、无 AI 生成装饰插图；动效只使用 opacity / transform / filter，并支持 `prefers-reduced-motion`。
- 无障碍：语义化标题与地图替代文本、键盘可聚焦滚动区域、原生控件、对比度达到 WCAG 2.1 AA。

## 构建与检查

```bash
python3 _gen_site.py                 # 重新生成 index.html / media/favicon.svg
node trials/t1_parse.mjs             # 拆账规则单测 14/14
PLAYWRIGHT_CORE_DIR=/path/to/node_modules AXE_PATH=/path/to/axe.min.js \
  node trials/v2_check.mjs http://127.0.0.1:4873/ trials/v2_result.json
```

旧版生成器与模板保留在 `_gen_site_legacy.py` / `_page.html` / `_tool.html`。Pages 只从 `gh-pages` 分支根目录发布，带 `.nojekyll`，不用 Actions。代码 MIT。台账大部分条目来源于用户 Grok 对话，未独立核验，见每条 `verify` 字段。
