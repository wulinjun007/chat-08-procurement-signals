# -*- coding: utf-8 -*-
"""python3 _gen_site.py → index.html / report.md / media/*.svg / samples/*.json / iterations/ROUND_LOG.md / README.md"""
import json, html, pathlib, datetime, re
from _content import *
from _repos import REPOS, PORT, EXCLUDED
try:
    from _rounds import ROUNDS
except Exception:
    ROUNDS = []
BT = chr(96)
ROOT = pathlib.Path(__file__).parent
E = lambda s: html.escape(str(s), quote=True)
TZ = datetime.timezone(datetime.timedelta(hours=8))
def sh(iso):
    if not iso: return "未知"
    return datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(TZ).strftime("%Y-%m-%d %H:%M")
def J(p):
    f = ROOT / p
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
RAW = J("samples/raw-info.json"); META = {r["name"]: r for r in RAW["repos"]}
LED = J("data/ledger.json")
T1, T3, T5, T5L, TK = J("trials/t1_result.json"), J("trials/t3_result.json"), J("trials/t5_result.json"), J("trials/t5_live_result.json"), J("trials/t3_kingfisher.json")
def lic(m):
    n = m.get("licNote") or ""
    if "UNICODE LICENSE V3" in n: return "Unicode-3.0"
    if "Old MIT" in n: return "Old MIT"
    if n.startswith("LICENSE :: MIT License"): return "MIT"
    if "Unicode, Inc." in n: return "Unicode 自定义条款"
    if "Apache" in n and m.get("lic") in (None, "NOASSERTION"): return "Apache-2.0（附加条款）" if "additional terms" in n else "Apache-2.0"
    if n == "NO_LICENSE_FILE": return "未找到许可证文件"
    return m.get("lic") or "未知"
rows = []
for name, fit, col, run, mt, st, mech, note in REPOS:
    m = META[name]
    rows.append(dict(name=name, stars=m.get("stars"), lic=lic(m), sha=m.get("sha"), date=sh(m.get("date")), msg=m.get("msg"), archived=m.get("archived"), fit=fit, col=col, run=run, mt=mt, score=fit+col+run+mt, status=st, mech=mech, note=note))
rows.sort(key=lambda r: -r["score"])
for i, r in enumerate(rows): r["rank"] = i + 1
(ROOT / "samples/ranked-repos.json").write_text(json.dumps({"queried": sh(RAW["queriedFrom"]) + " – " + sh(RAW["queriedTo"])[11:] + "（上海时间）", "via": RAW["via"], "weights": {"适配": 40, "协同": 30, "追踪恢复": 20, "维护许可": 10}, "repos": rows}, ensure_ascii=False, indent=1), encoding="utf-8")

BG, PANEL, INK, DIM, Y, CY, G, M, R = "#eef3e6", "#fbfdf7", "#1d2b4a", "#4f5f52", "#b8322a", "#2f6f57", "#2f6f57", "#8a5a00", "#b8322a"
SANS = "Songti SC, STSong, Noto Serif CJK SC, SimSun, serif"
MONO = "Menlo, Consolas, Liberation Mono, monospace"
def wrap(t, n):
    out, cur, w = [], "", 0.0
    for tk in re.findall(r"[A-Za-z0-9_.\-/+:()×@#%]+ ?|.", t):
        tw = sum(0.55 if ord(c) < 128 else 1 for c in tk)
        if w + tw > n and cur: out.append(cur.rstrip()); cur, w = "", 0.0
        cur += tk; w += tw
    if cur: out.append(cur.rstrip())
    return out
STC = {"实测通过": G, "实测受限": R, "官方演示可见": CY, "源码或文档可见": DIM, "待核验": M}
def repo_svg(r):
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 300" role="img" aria-label="%s：%d 分，%s">' % (E(r["name"]), r["score"], E(r["status"])),
         '<rect width="560" height="300" fill="%s"/>' % BG]
    o.append('<rect x="0.5" y="0.5" width="559" height="299" fill="none" stroke="%s"/>' % CY)
    for yy in range(70, 300, 26): o.append('<line x1="0" y1="%d" x2="560" y2="%d" stroke="#cfdcc6"/>' % (yy, yy))
    o.append('<line x1="80" y1="0" x2="80" y2="300" stroke="%s"/><line x1="84" y1="0" x2="84" y2="300" stroke="%s"/>' % (R, R))
    o.append('<text x="20" y="48" font-family="%s" font-size="30" font-weight="700" fill="%s">#%02d</text>' % (MONO, Y, r["rank"]))
    o.append('<text x="92" y="38" font-family="%s" font-size="18" font-weight="700" fill="%s">%s</text>' % (MONO, INK, E(r["name"])))
    o.append('<text x="92" y="60" font-family="%s" font-size="13" fill="%s">★ %s · %s · %s · %s</text>' % (MONO, DIM, r["stars"], E(r["lic"]), r["sha"], r["date"][:10]))
    for i, (lab, v, mx, c) in enumerate([("适配", r["fit"], 40, Y), ("协同", r["col"], 30, CY), ("追踪恢复", r["run"], 20, G), ("维护许可", r["mt"], 10, M)]):
        y = 84 + i * 26
        o.append('<text x="20" y="%d" font-family="%s" font-size="13" fill="%s">%s</text>' % (y + 13, SANS, INK, lab))
        o.append('<rect x="100" y="%d" width="300" height="16" fill="%s"/>' % (y, PANEL))
        o.append('<rect x="100" y="%d" width="%.1f" height="16" fill="%s"/>' % (y, 300 * v / mx, c))
        o.append('<text x="410" y="%d" font-family="%s" font-size="13" fill="%s">%d/%d</text>' % (y + 13, MONO, INK, v, mx))
    o.append('<text x="540" y="140" text-anchor="end" font-family="%s" font-size="40" font-weight="700" fill="%s">%d</text>' % (MONO, Y, r["score"]))
    o.append('<text x="540" y="160" text-anchor="end" font-family="%s" font-size="12" fill="%s">总分 / 100</text>' % (SANS, DIM))
    o.append('<rect x="20" y="194" width="%d" height="22" fill="none" stroke="%s"/>' % (len(r["status"]) * 14 + 16, STC[r["status"]]))
    o.append('<text x="28" y="210" font-family="%s" font-size="13" font-weight="700" fill="%s">%s</text>' % (SANS, STC[r["status"]], E(r["status"])))
    for j, ln in enumerate(wrap("可借机制：" + r["mech"], 36)[:3]):
        o.append('<text x="20" y="%d" font-family="%s" font-size="13.5" fill="%s">%s</text>' % (240 + j * 20, SANS, INK, E(ln)))
    o.append("</svg>")
    return "".join(o)
(ROOT / "media/repos").mkdir(parents=True, exist_ok=True)
for r in rows: (ROOT / ("media/repos/%02d.svg" % r["rank"])).write_text(repo_svg(r), encoding="utf-8")
def branches_svg(title, steps, br):
    W, H = 900, 330
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" role="img" aria-label="%s">' % (W, H, E(title)), '<rect width="%d" height="%d" fill="%s"/>' % (W, H, BG)]
    o.append('<text x="24" y="36" font-family="%s" font-size="18" font-weight="700" fill="%s">%s</text>' % (SANS, INK, E(title)))
    x = 24
    for s in steps:
        o.append('<rect x="%d" y="60" width="150" height="46" fill="%s" stroke="%s"/>' % (x, PANEL, DIM))
        for j, ln in enumerate(wrap(s, 10)[:2]): o.append('<text x="%d" y="%d" text-anchor="middle" font-family="%s" font-size="13" fill="%s">%s</text>' % (x + 75, 80 + j * 17, SANS, INK, E(ln)))
        x += 170
    sx = 24 + 170 * (len(steps) - 1) + 75
    for i, (lab, col, txt) in enumerate(br):
        y = 140 + i * 62
        o.append('<path d="M%d 106 L%d %d L%d %d" fill="none" stroke="%s" stroke-width="2"/>' % (sx, sx, y + 20, sx + 40, y + 20, col))
        o.append('<rect x="%d" y="%d" width="86" height="40" fill="%s"/>' % (sx + 40, y, col))
        o.append('<text x="%d" y="%d" text-anchor="middle" font-family="%s" font-size="15" font-weight="700" fill="#ffffff">%s</text>' % (sx + 83, y + 26, SANS, E(lab)))
        for j, ln in enumerate(wrap(txt, 26)[:2]): o.append('<text x="%d" y="%d" font-family="%s" font-size="13" fill="%s">%s</text>' % (sx + 138, y + 16 + j * 18, SANS, INK, E(ln)))
    o.append("</svg>")
    return "".join(o)
BR_STEPS = ["人工检索公告", "单页读取原文", "拆账：性质/单价", "核验分级", "记入台账"]
BR = [("正常", G, "金额性质清楚、原文核对一致 → 记「原文核对」，可用于结论"), ("超时", M, "平台无响应或拒绝读取 → 3 秒后最多再试 1 次；仍失败记「检索到标题」或「未核验」，不重试绕过"), ("人工退回", R, "抽检发现整包当单价、候选当中标 → 退回改性质，重新拆账")]
(ROOT / "media/branches.svg").write_text(branches_svg("一条采购记录的入账路径：正常 / 超时 / 人工退回", BR_STEPS, BR), encoding="utf-8")

def heat():
    F = LED["fields"]; rs = [dict(zip(F, r)) for r in LED["rows"]]
    inds = ["机器人", "汽车HMI", "游戏", "设计服务", "AI应用"]
    h = ['<div class="tbl" tabindex="0" role="region" aria-label="五个行业一览"><table class="sumt"><thead><tr><th>行业</th><th>条数</th><th>人民币整包（成交/候选）范围</th><th>美元条目</th><th>能算单价</th><th>原文核对</th><th>主要采购方类型</th></tr></thead><tbody>']
    for ind in inds:
        g = [r for r in rs if r["ind"] == ind]
        cny = sorted(r["amount"] for r in g if r["cur"] == "CNY" and r["amount"] and r["stage"] not in ("预算", "招标"))
        usd = [r for r in g if r["cur"] == "USD"]
        unit = sum(1 for r in g if (len(r["items"]) == 1 and r["items"][0][1]) or (len(r["items"]) > 1 and all(len(i) > 3 and i[3] for i in r["items"])))
        bt = {}
        for r in g: bt[r["btype"]] = bt.get(r["btype"], 0) + 1
        rng = ("%s – %s 万元" % (format(cny[0] / 1e4, ",.2f").rstrip("0").rstrip("."), format(cny[-1] / 1e4, ",.2f").rstrip("0").rstrip("."))) if cny else "—"
        h.append("<tr><th>%s</th><td class=n>%d</td><td class=n>%s</td><td class=n>%d</td><td class=n>%d</td><td class=n>%d</td><td>%s</td></tr>" % (E(ind), len(g), rng, len(usd), unit, sum(1 for r in g if "原文核对" in r["verify"]), E("、".join("%s %d" % (k, v) for k, v in sorted(bt.items(), key=lambda x: -x[1])))))
    h.append("</tbody></table></div>")
    return "".join(h)

def tag(st):
    c = {"实测通过": "t-pass", "实测受限": "t-lim", "官方演示可见": "t-demo", "源码或文档可见": "t-doc", "待核验": "t-wait"}[st]
    return '<span class="tag %s">%s</span>' % (c, E(st))
def tbl(head, body):
    return '<div class="tbl" tabindex="0" role="region" aria-label="%s 表格"><table><thead>' % E(head[0]) + '<!-- --><tr>' + "".join("<th>%s</th>" % E(h) for h in head) + "</tr></thead><tbody>" + "".join("<tr>" + "".join("<td>%s</td>" % c for c in row) + "</tr>" for row in body) + "</tbody></table></div>"
def sec(n, title, body, sid=None):
    return '<section class="sec" id="%s"><div class="wrap"><div class="sh"><b>%s</b><h2>%s</h2></div>%s</div></section>' % (sid or "s" + n, n, E(title), body)

TOP3 = rows[:3]
T3TXT = {
 "open-contracting/ocdskit": lambda: "实测通过：ocdskit %s，%d 条发布 compile 成 %d 条记录；西工大一条 awards.value = %s，分项单价 %s" % (T3["versions"]["ocdskit"], T3["ocdskit"]["releases"], T3["ocdskit"]["records"], T3["ocdskit"]["R16_award_value"]["amount"], " / ".join(str(v["amount"]) for v in T3["ocdskit"]["R16_item_unit_values"])),
 "Ailln/cn2an": lambda: "实测通过：cn2an %s，%d/%d 个大写金额转对；句内转换「%s」；本站 JS 解析器同一组 %d/%d" % (T3["versions"]["cn2an"], sum(1 for c in T3["cn2an_cases"] if c["ok"]), len(T3["cn2an_cases"]), T3["cn2an_transform"], T3["site_parser_ok"], len(T3["cn2an_cases"])),
 "open-contracting/standard": lambda: "实测通过：release-schema 1.1.5 校验本站导出 %d/%d 条通过（首次 0/28，见 R1）" % (T3["ocds_schema"]["valid"], T3["ocds_schema"]["releases"]),
}
CMDS = {
 "open-contracting/ocdskit": "cd trials && python3 -m venv .venv && . .venv/bin/activate && pip install cn2an ocdskit jsonschema && python t3_top3.py",
 "Ailln/cn2an": "python -c \"import cn2an; print(cn2an.cn2an('陆佰贰拾陆万陆仟','smart'))\"",
 "open-contracting/standard": "cd trials && . .venv/bin/activate && python t3_schema.py",
}
p_rows = [[str(r["rank"]), "<b>%s</b><br><small>%s</small>" % (E(r["name"]), E(r["msg"] or "")), '<span class="num">%s</span>' % r["stars"], E(r["lic"]), "%s<br><small>%s</small>" % (r["sha"], r["date"]), "%d / %d / %d / %d" % (r["fit"], r["col"], r["run"], r["mt"]), "<b>%d</b>" % r["score"], tag(r["status"]), E(r["mech"]), E(r["note"])] for r in rows]

finds = "".join("<li>%s</li>" % E(f) for f in KEY_FINDINGS)
s1 = "<h3>专家 4 问</h3>" + tbl(["问题", "回答"], [[E(a), E(b)] for a, b in Q4]) + "<h3>重写后的需求</h3>" + tbl(["", "内容"], [["<b>%s</b>" % E(a), E(b)] for a, b in REWRITE]) + '<p class="note">' + E(SRC_NOTE) + "</p>"
s2 = '<p class="note">以下四档全部为推断，用来对照不同经验层级的人会怎样用 AI 做这件事。</p>' + tbl(["年薪档（推断）", "怎么做", "评估闭环 / 对抗检查 / 目标函数"], [["<b>%s</b>" % E(a), E(b), E(c)] for a, b, c in AI_TIERS])
s3 = ("<p>核验时间：%s – %s（上海时间）。%s。打分：适配 40 / 协同 30 / 追踪恢复 20 / 维护许可 10。</p>" % (sh(RAW["queriedFrom"]), sh(RAW["queriedTo"])[11:], E(RAW["via"]))
      + tbl(["#", "仓库 / 最新提交说明", "★", "许可", "最新提交", "分项", "总分", "状态", "可借机制", "备注"], p_rows)
      + "<h3>每仓一张图</h3><div class=\"repos\">" + "".join('<img loading="lazy" src="media/repos/%02d.svg" alt="%s 评分卡" width="560" height="300">' % (r["rank"], E(r["name"])) for r in rows) + "</div>"
      + '<h3>三分支：正常 / 超时 / 人工退回</h3><figure><img src="media/branches.svg" alt="一条采购记录从检索到入账的三种走向" width="900" height="330"></figure>'
      + "<h3>Top 3 试跑</h3>" + tbl(["仓库", "结果", "可复制命令"], [["<b>%s</b>" % E(r["name"]), E(T3TXT[r["name"]]()) if r["name"] in T3TXT and T1 and T3 else "待跑", "<code>%s</code>" % E(CMDS.get(r["name"], ""))] for r in TOP3])
      + "<h3>最值得移植的机制</h3><p><b>%s</b>：%s</p>" % (E(PORT[0]), E(PORT[1])))
s4 = tbl(["#", "问题", "回答"], [[str(i + 1), "<b>%s</b>" % E(a), E(b)] for i, (a, b) in enumerate(FP7)]) + '<p class="note">' + E(FP_ACTION) + "</p>"
TOOL = open(ROOT / "_tool.html", encoding="utf-8").read()
s5 = (TOOL + "<h3>五个行业一览</h3><p>按台账 %d 条统计；金额为整包，美元条目不与人民币混算。</p>" % len(LED["rows"]) + heat()
      + '<figure style="margin-top:28px;max-width:760px"><img src="media/lab-ai.svg" alt="职业院校智能座舱实训室示意图" width="1248" height="832" loading="lazy"><figcaption><span class="ai">AI 生成</span>示意：职业院校的智能座舱实训台。不是任何一个中标项目的实拍。</figcaption></figure>'
      + "<h3>文件</h3><ul><li><a href=\"report.md\">report.md</a>：完整报告</li><li><a href=\"data/ledger.json\">data/ledger.json</a>：台账 29 条</li><li><a href=\"data/ocds-releases.json\">data/ocds-releases.json</a>：OCDS 1.1 格式导出（官方 schema 校验通过）</li><li><a href=\"iterations/ROUND_LOG.md\">iterations/ROUND_LOG.md</a>：5 轮修改记录</li><li><a href=\"samples/ranked-repos.json\">samples/ranked-repos.json</a>：仓库评分</li><li><a href=\"https://github.com/wulinjun007/chat-08-procurement-signals\">GitHub 仓库</a></li></ul>")
s6 = '<p class="note">只分析，不改代码。</p>' + tbl(["放大方向", "会发生什么"], [["<b>%s</b>" % E(a), E(b)] for a, b in SCALE100])
s7 = "<p>对照主线：你正在转向汽车 HMI / 智能座舱。下面 20 条看这项研究会不会拖累或误导主线。</p>" + tbl(["#", "风险", "说明", "处理"], [[str(i + 1), "<b>%s</b>" % E(a), E(b), E(c)] for i, (a, b, c) in enumerate(RISKS)])
s8 = tbl(["#", "模型", "在这里怎么用"], [[str(i + 1), "<b>%s</b>" % E(a), E(b)] for i, (a, b) in enumerate(MODELS)]) + "<h3>额外模型</h3>" + tbl(["模型", "在这里怎么用"], [["<b>%s</b>" % E(a), E(b)] for a, b in MODELS_EXTRA])
s9 = tbl(["轮次", "时间（上海）", "问题", "怎么发现", "怎么改", "怎么验证"], [[E(c) for c in r] for r in ROUNDS]) if ROUNDS else "<p>进行中。</p>"
def vrows():
    out = []
    if T1:
        out.append(["t1 拆账规则单测（node）", "%d/%d 通过" % (T1["passed"], T1["total"]), "trials/t1_result.json"])
        for c in T1["cases"]: out.append(["　" + c["name"], ("通过" if c["ok"] else "未通过") + ("：" + c["detail"] if c.get("detail") else ""), ""])
    if T3: out.append(["t3 Top 3 实测", "cn2an %d/%d；ocdskit %d→%d 条记录；OCDS schema %d/%d" % (sum(1 for c in T3["cn2an_cases"] if c["ok"]), len(T3["cn2an_cases"]), T3["ocdskit"]["releases"], T3["ocdskit"]["records"], T3["ocds_schema"]["valid"], T3["ocds_schema"]["releases"]), "trials/t3_result.json"])
    if TK: out.append(["t3 kingfisher-collect", TK["status"] + "：" + TK["reason"], "trials/t3_kingfisher.json"])
    for nm, T, fn in (("t5 页面与工具检查（本地）", T5, "t5_result.json"), ("t5 页面与工具检查（线上 GitHub Pages）", T5L, "t5_live_result.json")):
        if T:
            out.append([nm, "%d/%d 通过" % (T["passed"], T["total"]), "trials/" + fn])
            for c in T["checks"]: out.append(["　" + c["name"], ("通过" if c["ok"] else "未通过") + ("：" + c["detail"] if c.get("detail") else ""), ""])
    hc = ROOT / "trials/head_check.txt"
    if hc.exists():
        lines = hc.read_text().strip().splitlines(); ok = sum(1 for l in lines if l.startswith("200 "))
        out.append(["curl HEAD 线上文件", "%d/%d 返回 200" % (ok, len(lines)), "trials/head_check.txt"])
    return out
VR = vrows()
s10 = tbl(["检查", "结果", "记录"], [[E(a), E(b), E(c)] for a, b, c in VR]) if VR else "<p>待验证。</p>"

page = open(ROOT / "_page.html", encoding="utf-8").read()
NAV = [("s01", "01 方案"), ("s02", "02 AI 思维"), ("s03", "03 仓库"), ("s04", "04 第一性"), ("tool", "05 拆账台"), ("s06", "06 100×"), ("s07", "07 风险"), ("s08", "08 模型"), ("s09", "09 去 AI 味"), ("verify", "10 验证")]
body = sec("01", "方案：专家 4 问与重写需求", s1) + sec("02", "年薪四档的 AI 思维（推断）", s2) + sec("03", "GitHub 仓库调研（20 个）", s3) + sec("04", "第一性原理 7 问", s4) + sec("05", "网站与工具：采购公告拆账台 + 台账", s5, "s05") + sec("06", "100 倍放大（只分析）", s6) + sec("07", "对照 HMI 主线的 20 个风险", s7) + sec("08", "20 个思维模型 + 额外模型", s8) + sec("09", "5 轮去 AI 味", s9) + sec("10", "验证", s10, "verify")
for k, v in {"{{TITLE}}": E(TITLE), "{{SUB}}": E(SUB), "{{NAV}}": "".join('<a href="#%s">%s</a>' % (a, E(b)) for a, b in NAV), "{{FINDS}}": finds, "{{BODY}}": body}.items(): page = page.replace(k, v)
(ROOT / "index.html").write_text(page, encoding="utf-8")

def mt(head, body):
    s = "| " + " | ".join(head) + " |\n|" + "---|" * len(head) + "\n"
    for r in body: s += "| " + " | ".join(str(c).replace("|", "／").replace("\n", " ") for c in r) + " |\n"
    return s
URL = "https://wulinjun007.github.io/chat-08-procurement-signals/"
md = "# 对话 08｜%s — 完整报告\n\n在线页面：%s  \n拆账台：%s#tool  \n仓库：https://github.com/wulinjun007/chat-08-procurement-signals\n\n> %s 价格、阈值为建议值；判断标推断；时间为上海时间。\n\n" % (TITLE, URL, URL, SRC_NOTE)
md += "## 要点\n\n" + "".join("- %s\n" % f for f in KEY_FINDINGS)
md += "\n## 01 方案\n\n### 专家 4 问\n\n" + mt(["问题", "回答"], Q4) + "\n### 重写后的需求\n\n" + "".join("- **%s** %s\n" % (a, b) for a, b in REWRITE)
md += "\n## 02 年薪四档的 AI 思维（推断）\n\n" + mt(["年薪档", "怎么做", "评估闭环 / 对抗检查 / 目标函数"], AI_TIERS)
md += "\n## 03 GitHub 仓库调研\n\n核验：%s – %s（上海时间），%s。\n\n" % (sh(RAW["queriedFrom"]), sh(RAW["queriedTo"])[11:], RAW["via"]) + mt(["#", "仓库", "★", "许可", "最新提交", "适配/协同/追踪/维护", "总分", "状态", "可借机制", "备注"], [[r["rank"], r["name"], r["stars"], r["lic"], "%s %s" % (r["sha"], r["date"]), "%d/%d/%d/%d" % (r["fit"], r["col"], r["run"], r["mt"]), r["score"], r["status"], r["mech"], r["note"]] for r in rows])
md += "\n每仓评分卡：media/repos/01.svg – %02d.svg；三分支图：media/branches.svg（正常 / 超时 / 人工退回）。\n\n### Top 3 试跑\n\n" % len(rows) + mt(["仓库", "结果", "命令"], [[r["name"], T3TXT[r["name"]]() if (T1 and T3 and r["name"] in T3TXT) else "待跑", BT + CMDS.get(r["name"], "") + BT] for r in TOP3])
md += "\n### 最值得移植的机制\n\n**%s**：%s\n" % PORT
md += "\n## 04 第一性原理 7 问\n\n" + mt(["#", "问题", "回答"], [[i + 1, a, b] for i, (a, b) in enumerate(FP7)]) + "\n" + FP_ACTION + "\n"
md += "\n## 05 网站与工具\n\n- 拆账台：贴公告正文或「主要标的信息」表格 → 识别项目、采购方、供应商、期限、所有金额及其性质（成交 / 预算 / 报价 / 合同上限），判断能否算单价，给出风险提示；自动遮盖电话和联系人姓名；可记入本机台账。\n- 台账：29 条，可按行业、地区、核验状态筛选，只看能算单价的条目，导出 CSV。\n- 数据：data/ledger.json、data/ocds-releases.json（OCDS 1.1，官方 schema 校验通过）。\n- 插图 2 张，均标「AI 生成」：media/hero-ai.svg、media/lab-ai.svg（JPEG 内嵌在 SVG 里，便于纯文本推送）。\n- Pages 只从 gh-pages 分支发布，带 .nojekyll；不用 Actions。\n"
md += "\n## 06 100 倍放大（只分析，不改代码）\n\n" + mt(["方向", "会发生什么"], SCALE100)
md += "\n## 07 对照 HMI 主线的 20 个风险\n\n" + mt(["#", "风险", "说明", "处理"], [[i + 1, a, b, c] for i, (a, b, c) in enumerate(RISKS)])
md += "\n## 08 思维模型\n\n" + mt(["#", "模型", "怎么用"], [[i + 1, a, b] for i, (a, b) in enumerate(MODELS)]) + "\n额外模型：\n\n" + mt(["模型", "怎么用"], MODELS_EXTRA)
md += "\n## 09 5 轮去 AI 味\n\n" + (mt(["轮次", "时间", "问题", "发现", "修改", "验证"], ROUNDS) if ROUNDS else "进行中。\n")
md += "\n## 10 验证\n\n" + (mt(["检查", "结果", "记录"], VR) if VR else "待验证。\n")
md += "\n## 需要你本人确认\n\n- 未核验的 22 条是否要逐条回原平台核对（部分地方平台需要登录，需你本人操作）\n- 是否继续追踪职校座舱实训台的招标文件技术部分\n- 台账是否保持公开（只含机构信息，不含个人信息）\n"
(ROOT / "report.md").write_text(md, encoding="utf-8")
if ROUNDS:
    rl = "# ROUND_LOG — 对话 08 五轮去 AI 味（上海时间）\n\n" + "".join("## %s｜%s\n\n- 问题：%s\n- 怎么发现：%s\n- 怎么改：%s\n- 怎么验证：%s\n\n" % tuple(r) for r in ROUNDS)
    (ROOT / "iterations/ROUND_LOG.md").write_text(rl, encoding="utf-8")
(ROOT / "README.md").write_text("# chat-08-procurement-signals\n\n%s\n\n%s\n\n- 在线：%s\n- 报告：report.md\n- 台账：data/ledger.json；OCDS 导出：data/ocds-releases.json\n\nPages 只从 gh-pages 分支根目录发布。代码 MIT。台账大部分条目来源于用户 Grok 对话，未独立核验，见每条 verify 字段。\n" % (TITLE, SUB, URL), encoding="utf-8")
print("ok", len(rows), "repos;", len(VR), "verify rows")
