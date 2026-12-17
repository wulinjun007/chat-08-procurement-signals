# -*- coding: utf-8 -*-
"""python3 _gen_site.py → index.html / media/favicon.svg

v2 站点生成器：Apple Slides 式深色 Bento 数据叙事。
旧版生成器保留在 _gen_site_legacy.py（可重新生成旧版 report.md 与 SVG）。
数据来源：data/ledger.json、samples/ranked-repos.json、trials/*.json，以及 _content.py / _repos.py / _rounds.py。
"""
import json, html, pathlib, datetime, math

from _content import *
from _repos import REPOS, PORT, EXCLUDED
try:
    from _rounds import ROUNDS
except Exception:
    ROUNDS = []

ROOT = pathlib.Path(__file__).parent
E = lambda s: html.escape(str(s), quote=True)
TZ = datetime.timezone(datetime.timedelta(hours=8))


def J(p):
    f = ROOT / p
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def sh(iso):
    if not iso:
        return "未知"
    return datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(TZ).strftime("%Y-%m-%d %H:%M")


LED = J("data/ledger.json")
FIELDS = LED["fields"]
ROWS = [dict(zip(FIELDS, r)) for r in LED["rows"]]
RANKED = J("samples/ranked-repos.json")
REPO_ROWS = RANKED["repos"]
RAW = J("samples/raw-info.json")
T1 = J("trials/t1_result.json")
T3 = J("trials/t3_result.json")
TK = J("trials/t3_kingfisher.json")
T5 = J("trials/t5_result.json")
V2 = J("trials/v2_result.json")
HEAD_TXT = (ROOT / "trials/head_check.txt").read_text(encoding="utf-8") if (ROOT / "trials/head_check.txt").exists() else ""

INDUSTRIES = [
    ("机器人", "robot", "#64d2ff", "10 条 · 含 1 条美元上限"),
    ("汽车HMI", "hmi", "#ff9f0a", "6 条 · 职校 5 次"),
    ("游戏", "game", "#ff6482", "3 条 · 全是实训室"),
    ("设计服务", "design", "#ffd60a", "5 条 · 1 条未给金额"),
    ("AI应用", "ai", "#30d158", "5 条 · 含 2 条美元"),
]
IND_CLASS = {"机器人": "ind-robot", "汽车HMI": "ind-hmi", "游戏": "ind-game", "设计服务": "ind-design", "AI应用": "ind-ai"}
STATUS_CLASS = {"实测通过": "pass", "实测受限": "limited", "源码或文档可见": "docs", "官方演示可见": "docs", "待核验": "docs"}
STATUS_TAG = {"pass": "tag-pass", "limited": "tag-limited", "docs": "tag-docs"}


def py_money(v, cur):
    if v is None:
        return "—"
    if cur == "USD":
        if v >= 1e6:
            return "$" + format(v / 1e6, ",.2f").rstrip("0").rstrip(".") + "M"
        return "$" + format(v, ",.0f")
    if v >= 1e8:
        return format(v / 1e8, ",.4f").rstrip("0").rstrip(".") + " 亿元"
    if v >= 1e4:
        return format(v / 1e4, ",.2f").rstrip("0").rstrip(".") + " 万元"
    return format(v, ",.0f") + " 元"


def fmt_wan(x):
    return format(x / 1e4, ",.2f").rstrip("0").rstrip(".")


def unit_ok(r):
    its = r.get("items") or []
    return (len(its) == 1 and its[0][1] > 0) or (len(its) > 1 and all(len(i) > 3 and i[3] for i in its))


def vcat(v):
    return "原文核对" if "原文核对" in v else "检索到标题" if "检索到" in v else "未核验"


def vcls(v):
    return "ok" if "原文核对" in v else "mid" if "检索到" in v else "plain"


def status_key(s):
    return STATUS_CLASS.get(s, "docs")


VERIFY_COUNTS = {
    "原文核对": sum(1 for r in ROWS if vcat(r["verify"]) == "原文核对"),
    "检索到标题": sum(1 for r in ROWS if vcat(r["verify"]) == "检索到标题"),
    "未核验": sum(1 for r in ROWS if vcat(r["verify"]) == "未核验"),
}
UNIT_COUNT = sum(1 for r in ROWS if unit_ok(r))
CNY_DEALS = sorted(r["amount"] for r in ROWS if r["cur"] == "CNY" and r["amount"] is not None and r["stage"] not in ("预算", "招标"))


def median(a):
    if not a:
        return None
    a = sorted(a)
    k = len(a) // 2
    return a[k] if len(a) % 2 else (a[k - 1] + a[k]) / 2


def verify_bars_html(rows):
    counts = {"ok": 0, "mid": 0, "plain": 0}
    for r in rows:
        counts[vcls(r["verify"])] += 1
    return "".join('<span class="v-bar %s"></span>' % k for k, n in counts.items() for _ in range(n))


# ---------- SVG：五行业对数刻度分布图 ----------
def industry_chart_svg(rows):
    W, H = 780, 390
    left, right = 138, 748
    xmin, xmax = 35.0, 30000.0
    lg_min, lg_max = math.log10(xmin), math.log10(xmax)
    xp = lambda v: left + (math.log10(max(v, xmin)) - lg_min) / (lg_max - lg_min) * (right - left)
    centers = [66, 132, 198, 264, 330]
    out = []
    out.append('<svg class="chart-svg" viewBox="0 0 %d %d" role="img" aria-label="五个行业人民币整包金额分布，对数刻度。机器人 10 条，38.47 万至 2.3592 亿元；汽车HMI 6 条，77.6 万至 626.6 万元；游戏 3 条，87.6 万至 236.24 万元；设计服务 5 条，40 万至 400 万元；AI 应用 5 条，58.44 万至 1.496 亿元。">' % (W, H))
    ticks = [(50, "50"), (100, "100"), (500, "500"), (1000, "1,000"), (5000, "5,000"), (10000, "1 亿"), (20000, "2 亿")]
    for v, lab in ticks:
        x = xp(v)
        out.append('<line x1="%.1f" y1="34" x2="%.1f" y2="346" stroke="rgba(255,255,255,.065)" stroke-width="1"/>' % (x, x))
        out.append('<line x1="%.1f" y1="344" x2="%.1f" y2="350" stroke="rgba(255,255,255,.2)" stroke-width="1"/>' % (x, x))
        out.append('<text class="chart-num" x="%.1f" y="372" text-anchor="middle" font-size="10.5" fill="#8e8e93">%s</text>' % (x, lab))
    out.append('<line x1="%d" y1="344" x2="%d" y2="344" stroke="rgba(255,255,255,.18)" stroke-width="1"/>' % (left, right))

    delay = 0.18
    for i, (ind, cls, color, sub) in enumerate(INDUSTRIES):
        cy = centers[i]
        g = [r for r in rows if r["ind"] == ind]
        deals = sorted([r for r in g if r["cur"] == "CNY" and r["amount"] is not None and r["stage"] not in ("预算", "招标")], key=lambda r: r["amount"])
        out.append('<text x="0" y="%d" font-size="15" font-weight="600" fill="#f5f5f7">%s</text>' % (cy - 2, E(ind)))
        out.append('<text x="0" y="%d" font-size="10.5" fill="#8e8e93">%s</text>' % (cy + 17, E(sub)))
        if not deals:
            continue
        x1, x2 = xp(deals[0]["amount"] / 1e4), xp(deals[-1]["amount"] / 1e4)
        out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s" stroke-opacity=".32" stroke-width="2" stroke-linecap="round"/>' % (x1, cy, x2, cy, color))
        for r in deals:
            x = xp(r["amount"] / 1e4)
            tip = "%s · %s · %s · %s" % (r["buyer"], r["project"], py_money(r["amount"], r["cur"]), r["stage"])
            out.append('<circle class="chart-dot" cx="%.1f" cy="%d" r="5" fill="%s" stroke="#141417" stroke-width="1.5" style="--d:%.2fs"><title>%s</title></circle>' % (x, cy, color, delay, E(tip)))
            delay += 0.045

    # 标注：汽车HMI 职校 5 次
    hmi_cy = centers[1]
    hx1, hx2 = xp(77.6), xp(249.7)
    hm = (hx1 + hx2) / 2
    out.append('<path d="M%.1f %.1f V %.1f H %.1f V %.1f" fill="none" stroke="rgba(255,255,255,.3)" stroke-width="1.2" stroke-linecap="round"/>' % (hx1, hmi_cy - 19, hmi_cy - 25, hx2, hmi_cy - 19))
    out.append('<text x="%.1f" y="%d" text-anchor="middle" font-size="10.5" fill="#c7c7cc">职校 5 次 · 77.6–249.7 万</text>' % (hm, hmi_cy - 32))

    def cy_of(amount_wan):
        if 10000 < amount_wan < 30000:
            return centers[0] if amount_wan > 20000 else centers[4]
        return centers[1]

    def highlight(amount_wan, label, anchor="end"):
        x = xp(amount_wan)
        cy = cy_of(amount_wan)
        tx = x - 13 if anchor == "end" else x + 13
        out.append('<circle class="chart-ring" cx="%.1f" cy="%d" r="9.5" fill="none" stroke="#ffffff" stroke-opacity=".85" stroke-width="1.3"/>' % (x, cy))
        out.append('<text x="%.1f" y="%d" text-anchor="%s" font-size="10.5" font-weight="550" fill="#f5f5f7" paint-order="stroke" stroke="#141417" stroke-width="4" stroke-linejoin="round">%s</text>' % (tx, cy + 4, anchor, E(label)))

    highlight(626.6, "西工大 626.6 万 · 原文核对", anchor="start")
    highlight(23592, "宜宾 2.36 亿 · 候选 · 未核验", anchor="end")
    highlight(14960, "武清 1.50 亿 · 6 年 · 候选", anchor="end")
    out.append("</svg>")
    return "".join(out)


# ---------- 通用片段 ----------
def split_finding(text):
    candidates = []
    for sep in ("：", "，", "；"):
        idx = text.find(sep)
        if idx >= 5:
            candidates.append((idx, sep))
    if not candidates:
        return text, ""
    idx, sep = min(candidates)
    return text[:idx + len(sep)], text[idx + len(sep):]


def findings_html():
    items = []
    for i, f in enumerate(KEY_FINDINGS, 1):
        lead, rest = split_finding(f)
        items.append('<li class="finding"><span class="finding-num">%02d</span><p class="finding-text"><strong>%s</strong>%s</p></li>' % (i, E(lead), E(rest)))
    return "".join(items)


def industry_summary_html():
    inds = ["机器人", "汽车HMI", "游戏", "设计服务", "AI应用"]
    out = []
    for ind in inds:
        g = [r for r in ROWS if r["ind"] == ind]
        cny = sorted(r["amount"] for r in g if r["cur"] == "CNY" and r["amount"] and r["stage"] not in ("预算", "招标"))
        usd = [r for r in g if r["cur"] == "USD"]
        unit = sum(1 for r in g if unit_ok(r))
        bt = {}
        for r in g:
            bt[r["btype"]] = bt.get(r["btype"], 0) + 1
        rng = ("%s – %s 万元" % (fmt_wan(cny[0]), fmt_wan(cny[-1]))) if cny else "—"
        bt_txt = "、".join("%s %d" % (k, v) for k, v in sorted(bt.items(), key=lambda x: -x[1]))
        out.append(
            "<tr><th>%s</th><td class='n'>%d</td><td class='n'>%s</td><td class='n'>%d</td><td class='n'>%d</td><td class='n'>%d</td><td>%s</td></tr>"
            % (E(ind), len(g), E(rng), len(usd), unit, sum(1 for r in g if vcat(r["verify"]) == "原文核对"), E(bt_txt))
        )
    return (
        '<div class="tbl" tabindex="0" role="region" aria-label="五个行业汇总表"><table class="sumt"><thead><tr>'
        "<th>行业</th><th>条数</th><th>人民币整包（成交/候选）范围</th><th>美元条目</th><th>能算单价</th><th>原文核对</th><th>主要采购方类型</th>"
        "</tr></thead><tbody>" + "".join(out) + "</tbody></table></div>"
    )


def buyer_counts(rows):
    bt = {}
    for r in rows:
        bt[r["btype"]] = bt.get(r["btype"], 0) + 1
    return sorted(bt.items(), key=lambda x: (-x[1], x[0]))


def buyer_list_html():
    bt = buyer_counts(ROWS)
    mx = max(n for _, n in bt)
    colors = ["#2997ff", "#64d2ff", "#30d158", "#ff9f0a", "#ffd60a", "#ff6482", "#98989d", "#7c7c82"]
    out = []
    for i, (k, n) in enumerate(bt):
        out.append(
            '<div class="buyer-row"><span>%s</span><span class="buyer-track"><i class="buyer-fill" style="width:%.1f%%;--c:%s;--d:%.2fs"></i></span><b>%d</b></div>'
            % (E(k), n / mx * 100, colors[i % len(colors)], 0.12 + i * 0.06, n)
        )
    return "".join(out)


def t3_text(name):
    if not T3:
        return "待跑"
    try:
        if name == "open-contracting/ocdskit":
            units = " / ".join(py_money(v["amount"], "CNY") for v in T3["ocdskit"]["R16_item_unit_values"])
            return "实测通过：ocdskit %s，%d 条发布 compile 成 %d 条记录；西工大一条 awards.value = %s，分项单价 %s" % (
                T3["versions"]["ocdskit"], T3["ocdskit"]["releases"], T3["ocdskit"]["records"],
                py_money(T3["ocdskit"]["R16_award_value"]["amount"], "CNY"), units)
        if name == "Ailln/cn2an":
            okc = sum(1 for c in T3["cn2an_cases"] if c["ok"])
            return "实测通过：cn2an %s，%d/%d 个大写金额转对；句内转换「%s」；本站 JS 解析器同一组 %d/%d" % (
                T3["versions"]["cn2an"], okc, len(T3["cn2an_cases"]), T3["cn2an_transform"], T3["site_parser_ok"], len(T3["cn2an_cases"]))
        if name == "open-contracting/standard":
            return "实测通过：release-schema 1.1.5 校验本站导出 %d/%d 条通过（首次 0/28，见 R1）" % (
                T3["ocds_schema"]["valid"], T3["ocds_schema"]["releases"])
    except Exception:
        return "实测结果见 trials/t3_result.json"
    return "待跑"


T3_CMDS = {
    "open-contracting/ocdskit": "cd trials && python3 -m venv .venv && . .venv/bin/activate && pip install cn2an ocdskit jsonschema && python t3_top3.py",
    "Ailln/cn2an": "python -c \"import cn2an; print(cn2an.cn2an('陆佰贰拾陆万陆仟','smart'))\"",
    "open-contracting/standard": "cd trials && . .venv/bin/activate && python t3_schema.py",
}


def repo_top_html():
    out = []
    for i, r in enumerate(REPO_ROWS[:3]):
        name = r["name"]
        tag_cls = STATUS_TAG[status_key(r["status"])]
        out.append(
            '<article class="card repo-top reveal%s" style="--d:%.2fs">'
            '<div class="rt-head"><span class="rt-rank">#%02d / 20</span><span class="tag %s">%s</span></div>'
            '<a class="rt-name" href="https://github.com/%s" target="_blank" rel="noopener noreferrer">%s<span aria-hidden="true">↗</span></a>'
            '<p class="rt-meta">★ %s · %s · %s</p>'
            '<div class="rt-score"><b>%d</b><span>/ 100</span></div>'
            '<div class="score-bar" role="img" aria-label="适配 %d/40，协同 %d/30，追踪恢复 %d/20，维护许可 %d/10">'
            '<i class="s-fit" style="width:%d%%"></i><i class="s-col" style="width:%d%%"></i><i class="s-run" style="width:%d%%"></i><i class="s-mt" style="width:%d%%"></i></div>'
            '<ul class="score-legend"><li>适配 <b>%d/40</b></li><li>协同 <b>%d/30</b></li><li>追踪恢复 <b>%d/20</b></li><li>维护许可 <b>%d/10</b></li></ul>'
            '<p class="rt-mech"><b>可借机制</b>%s</p>'
            '<p class="rt-note">%s</p>'
            '</article>'
            % (
                " is-first" if i == 0 else "", i * 0.08, i + 1, tag_cls, E(r["status"]), E(name), E(name),
                E(r["stars"]), E(r["lic"]), E(r["sha"]), r["score"],
                r["fit"], r["col"], r["run"], r["mt"], r["fit"], r["col"], r["run"], r["mt"],
                r["fit"], r["col"], r["run"], r["mt"], E(r["mech"]), E(r["note"])
            )
        )
    return "".join(out)


def repo_board_html():
    items = []
    for r in REPO_ROWS:
        sk = status_key(r["status"])
        items.append(
            '<details class="repo-item" data-status="%s">'
            '<summary>'
            '<span class="ri-rank">%02d</span>'
            '<span class="ri-name">%s<small>★ %s · %s</small></span>'
            '<span class="ri-bar" aria-hidden="true"><i class="s-fit" style="width:%d%%"></i><i class="s-col" style="width:%d%%"></i><i class="s-run" style="width:%d%%"></i><i class="s-mt" style="width:%d%%"></i></span>'
            '<span class="ri-score">%d</span>'
            '<span class="tag %s">%s</span>'
            '<svg class="chev" viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M4 6l4 4 4-4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
            '</summary>'
            '<div class="ri-body"><div class="ri-grid">'
            '<div><h5>可借机制</h5><p>%s</p></div>'
            '<div><h5>备注</h5><p>%s</p></div>'
            '</div><div class="ri-meta"><span>%s · %s</span><span>最新提交 %s</span><a href="https://github.com/%s" target="_blank" rel="noopener noreferrer">在 GitHub 打开 ↗</a></div></div>'
            '</details>'
            % (
                sk, r["rank"], E(r["name"]), E(r["stars"]), E(r["lic"]),
                r["fit"], r["col"], r["run"], r["mt"], r["score"], STATUS_TAG[sk], E(r["status"]),
                E(r["mech"]), E(r["note"]), E(r["lic"]), E(r["stars"]), E(r["sha"] + " " + r["date"]), E(r["name"])
            )
        )
    counts = {"all": len(REPO_ROWS), "pass": 0, "limited": 0, "docs": 0}
    for r in REPO_ROWS:
        counts[status_key(r["status"])] += 1
    buttons = [
        ("all", "全部 %d" % counts["all"]),
        ("pass", "实测通过 %d" % counts["pass"]),
        ("limited", "实测受限 %d" % counts["limited"]),
        ("docs", "源码可见 %d" % counts["docs"]),
    ]
    filter_html = "".join(
        '<button type="button" class="filter-btn%s" data-filter="%s" aria-pressed="%s">%s</button>'
        % (" is-active" if k == "all" else "", k, "true" if k == "all" else "false", E(lbl))
        for k, lbl in buttons if counts.get(k, 0) > 0
    )
    return (
        '<article class="card repo-board reveal">'
        '<div class="board-head"><div><h4>完整评分榜</h4><span class="mini">点击任一行展开可借机制、备注与提交信息</span></div>'
        '<div class="repo-filters" role="group" aria-label="按实测状态筛选仓库">' + filter_html + '</div></div>'
        '<div class="repo-rows">' + "".join(items) + '</div></article>'
    )


def commands_html():
    out = []
    for i, r in enumerate(REPO_ROWS[:3]):
        name = r["name"]
        out.append(
            '<div class="cmd-item"><div class="cmd-head"><b>%s</b>'
            '<button type="button" class="copy-btn" data-copy="cmd-code-%d" aria-label="复制 %s 的试跑命令">复制</button></div>'
            '<p class="cmd-result">%s</p>'
            '<div class="cmd-code"><code id="cmd-code-%d">%s</code></div></div>'
            % (E(name), i, E(name), E(t3_text(name)), i, E(T3_CMDS.get(name, "")))
        )
    return "".join(out)


RISK_GROUPS = [
    ("金额怎么读", [4, 5, 6, 7]),
    ("证据够不够", [3, 14, 11, 17]),
    ("范围偏没偏", [1, 2, 15, 13]),
    ("口径与合规", [12, 16, 8, 9]),
    ("工具与传播", [10, 18, 19, 20]),
]


def risks_html():
    out = []
    for gname, idxs in RISK_GROUPS:
        items = []
        for idx in idxs:
            a, b, c = RISKS[idx - 1]
            items.append('<div class="risk-item"><h5><i>%02d</i>%s</h5><p>%s</p><span class="risk-fix"><b>处理</b>%s</span></div>' % (idx, E(a), E(b), E(c)))
        out.append('<article class="card risk-card reveal"><div class="risk-head"><h4>%s</h4><span>%d 条</span></div><div class="risk-list">%s</div></article>' % (E(gname), len(idxs), "".join(items)))
    return "".join(out)


def models_html():
    all_models = [("M", a, b) for a, b in MODELS] + [("+", a, b) for a, b in MODELS_EXTRA]
    out = []
    for i, (kind, name, use) in enumerate(all_models, 1):
        num = ("%02d" % i) if kind == "M" else ("+%d" % (i - 20))
        out.append('<div class="model-item"><span>%s</span><div><h5>%s</h5><p>%s</p></div></div>' % (E(num), E(name), E(use)))
    return "".join(out)


def verify_checks_rows():
    rows = []
    if T1:
        rows.append(("t1 拆账规则单测（node）", "%d/%d 通过" % (T1["passed"], T1["total"]), "trials/t1_result.json"))
        for c in T1["cases"]:
            rows.append(("　" + c["name"], ("通过" if c["ok"] else "未通过") + ("：" + c["detail"] if c.get("detail") else ""), ""))
    if T3:
        rows.append(("t3 Top 3 实测", "cn2an %d/%d；ocdskit %d→%d 条记录；OCDS schema %d/%d" % (
            sum(1 for c in T3["cn2an_cases"] if c["ok"]), len(T3["cn2an_cases"]), T3["ocdskit"]["releases"], T3["ocdskit"]["records"],
            T3["ocds_schema"]["valid"], T3["ocds_schema"]["releases"]), "trials/t3_result.json"))
    if TK:
        rows.append(("t3 kingfisher-collect", TK["status"] + "：" + TK["reason"], "trials/t3_kingfisher.json"))
    page_src = V2 or T5
    if page_src:
        label = "v2 页面与工具检查（无头 Chrome）" if V2 else "t5 页面与工具检查"
        rows.append((label, "%d/%d 通过" % (page_src["passed"], page_src["total"]), "trials/" + ("v2_result.json" if V2 else "t5_result.json")))
        for c in page_src.get("checks", []):
            rows.append(("　" + c["name"], ("通过" if c["ok"] else "未通过") + ("：" + c.get("detail", "") if c.get("detail") else ""), ""))
    if HEAD_TXT:
        lines = [l for l in HEAD_TXT.strip().splitlines() if l.strip()]
        ok = sum(1 for l in lines if l.startswith("200 "))
        rows.append(("curl HEAD 线上文件", "%d/%d 返回 200" % (ok, len(lines)), "trials/head_check.txt"))
    return rows


def audit_stats_data():
    t1 = ("%d/%d" % (T1["passed"], T1["total"])) if T1 else "—"
    t3s = ("%d/%d" % (T3["ocds_schema"]["valid"], T3["ocds_schema"]["releases"])) if T3 else "—"
    page_src = V2 or T5
    vp = ("%d/%d" % (page_src["passed"], page_src["total"])) if page_src else "—"
    page_label = "新版页面与工具检查" if V2 else "页面与工具检查"
    axe = None
    if page_src:
        for c in page_src.get("checks", []):
            if "axe" in c["name"]:
                axe = "0" if c["ok"] else "有违规"
    return [
        (t1, "拆账规则单测", "Node 规则测试 · 14 个公告边界用例", "var(--green)"),
        (t3s, "OCDS 1.1 schema 校验", "release-schema 1.1.5 · 官方结构", "var(--cyan)"),
        (vp, page_label, "无头 Chrome · 桌面 + 390px 移动端", "var(--blue)"),
        (axe if axe is not None else "—", "axe 可访问性违规", "WCAG 2.1 A / AA · 键盘可聚焦", "var(--green)"),
    ]


# ---------- HTML 组装 ----------
def build():
    total = len(ROWS)
    verify_bar = verify_bars_html(ROWS)
    hero_stats = (
        '<div class="hero-stat"><b>%d</b><span>条采购记录</span></div>'
        '<div class="hero-stat"><b>5</b><span>个行业赛道</span></div>'
        '<div class="hero-stat"><b>%d</b><span>个开源项目</span></div>'
        '<div class="hero-stat is-warn"><b>%d</b><span>条按原文核对</span></div>'
        % (total, len(REPO_ROWS), VERIFY_COUNTS["原文核对"])
    )

    hero = f'''
<main id="main">
<section class="hero" id="top">
  <div class="container hero-grid">
    <div class="hero-copy">
      <p class="eyebrow reveal"><span class="pulse-dot" aria-hidden="true"></span>对话 08 · 五行业公开采购研究 · 2026.12</p>
      <h1 class="reveal" style="--d:.06s">先拆账，<br><span class="grad">再谈需求。</span></h1>
      <p class="hero-lede reveal" style="--d:.12s">机器人、汽车 HMI、游戏、设计服务、AI 应用——把<b>整包金额、分项单价、预算和合同上限</b>分开记，才能看清哪些需求真的有钱。</p>
      <div class="hero-actions reveal" style="--d:.18s">
        <a class="btn btn-primary" href="#tool">开始拆账 <svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M3 8h9M8.5 3.5L13 8l-4.5 4.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></a>
        <a class="btn btn-ghost" href="#overview">先看 8 条结论</a>
      </div>
      <div class="hero-stats reveal" style="--d:.24s">{hero_stats}</div>
    </div>

    <div class="hero-visual reveal" style="--d:.18s">
      <div class="hv-inner" aria-label="核心示例：西北工业大学 626.6 万元采购拆账">
        <article class="audit-ticket">
          <div class="ticket-top"><span class="mono-tag">R16 · 中国政府采购网 · 中标公告</span><span class="status-pill status-ok">原文核对</span></div>
          <p class="ticket-kicker">西北工业大学 · 无锡泛太科技</p>
          <h2 class="ticket-project">多形态智能机器人集群<br>与鸿蒙智能座舱实验台</h2>
          <div class="ticket-total"><span>整包金额</span><strong>626.6<small>万元</small></strong></div>
          <div class="split-bar" role="img" aria-label="整包 626.6 万元中，机器人集群 315 万元占 50.3%，座舱实验台 311.6 万元占 49.7%">
            <i class="seg seg-robot" style="width:50.3%"></i><i class="seg seg-hmi" style="width:49.7%"></i>
          </div>
          <div class="split-legend">
            <div><span class="dot robot"></span><small>多形态智能机器人集群 · 1 套</small><b>315 万</b></div>
            <div><span class="dot hmi"></span><small>鸿蒙智能座舱实验台 · 1 套</small><b>311.6 万</b></div>
          </div>
          <p class="ticket-note"><b>只看整包</b>，会把座舱实验台算贵一倍。</p>
        </article>

        <aside class="float-card float-yibin">
          <div class="float-label"><span>宜宾 · 具身智能</span><span class="status-pill" style="color:#ff8a80;background:rgba(255,69,58,.12)">候选</span></div>
          <div class="float-value"><b>2.3592</b><small>亿元</small></div>
          <p class="float-meta"><b>4 类产品</b> · 500 台套混合<br>整包 ÷ 总数不是单价</p>
          <div class="mini-chip-row"><span class="mini-chip">轮式 380</span><span class="mini-chip">重载 80</span><span class="mini-chip">机器狗 10</span><span class="mini-chip">零售舱 30</span></div>
        </aside>

        <aside class="float-card float-huatai">
          <div class="float-label"><span>华泰证券 · AI 代码助手</span><span class="status-pill" style="color:#79e297;background:rgba(48,209,88,.12)">唯一标的</span></div>
          <div class="float-value"><b>487</b><small>元 / 许可 · 首年</small></div>
          <p class="float-meta"><b>58.44 万元</b> ÷ 1,200 个许可（推算）</p>
        </aside>
      </div>
    </div>
  </div>

  <div class="container hero-foot reveal" style="--d:.3s">
    <div class="trust-line">
      <span>证据等级</span>
      <div class="verify-bar" role="img" aria-label="29 条记录中，1 条原文核对，6 条检索到标题，22 条未核验">{verify_bar}</div>
      <ul class="verify-legend">
        <li><span class="dot" style="background:var(--green)"></span><span>原文核对</span><b>{VERIFY_COUNTS["原文核对"]}</b></li>
        <li><span class="dot" style="background:var(--orange)"></span><span>检索到标题</span><b>{VERIFY_COUNTS["检索到标题"]}</b></li>
        <li><span class="dot" style="background:rgba(255,255,255,.28)"></span><span>未核验</span><b>{VERIFY_COUNTS["未核验"]}</b></li>
      </ul>
    </div>
    <p class="hero-note">整包 / 单价 / 预算 / 上限分开记；未核验数字只作线索，不进入结论。本站未登录任何采购平台，未批量抓取。</p>
  </div>
</section>
'''

    chart = industry_chart_svg(ROWS)
    unit_pct = (UNIT_COUNT / total * 100) if total else 0
    overview = f'''
<section class="slide" id="overview" style="--accent:#2997ff">
  <div class="container">
    <header class="slide-head reveal">
      <div class="slide-meta"><span class="slide-num">01</span><span class="slide-kicker">全景 / Landscape</span></div>
      <h2>五个行业，<span class="soft">钱先落在哪里？</span></h2>
      <p class="slide-sub">台账 {total} 条，来自公开渠道与对话整理；逐条标注证据等级。先看结论，再看分布。</p>
    </header>

    <div class="findings-panel reveal">
      <div class="panel-head"><h3>先看 8 条结论</h3><span>每条都能回到台账或公告</span></div>
      <ol class="findings-grid">{findings_html()}</ol>
    </div>

    <div class="bento">
      <article class="card span-8 reveal">
        <div class="card-head">
          <div><span class="card-kicker">人民币整包 · 对数刻度</span><h3>五行业，钱落在哪</h3></div>
          <div class="legend-inline"><span><i style="background:#64d2ff"></i>单条记录</span><span>○ 重点样本</span></div>
        </div>
        <div class="chart-scroll" tabindex="0" role="group" aria-label="行业整包金额分布图，可横向滚动">{chart}</div>
        <p class="chart-note"><span>横轴：人民币万元 · 对数刻度</span><span>圆点：单条成交 / 中标候选人整包</span><span>未绘入：预算 1 条、招标 1 条、美元 3 条</span></p>
      </article>

      <div class="col-stack span-4">
        <article class="card verify-card reveal" style="--d:.08s">
          <span class="card-kicker">证据等级 · {total} 条</span>
          <div class="verify-bars" role="img" aria-label="{total} 条记录中，{VERIFY_COUNTS["原文核对"]} 条原文核对，{VERIFY_COUNTS["检索到标题"]} 条检索到标题，{VERIFY_COUNTS["未核验"]} 条未核验">{verify_bar}</div>
          <ul class="verify-legend">
            <li><span><span class="dot" style="background:var(--green)"></span>原文核对</span><b>{VERIFY_COUNTS["原文核对"]}</b></li>
            <li><span><span class="dot" style="background:var(--orange)"></span>检索到标题</span><b>{VERIFY_COUNTS["检索到标题"]}</b></li>
            <li><span><span class="dot" style="background:rgba(255,255,255,.28)"></span>未核验</span><b>{VERIFY_COUNTS["未核验"]}</b></li>
          </ul>
          <p class="card-foot" style="margin-top:14px!important;padding-top:12px">未核验数字只作线索，不进入结论。</p>
        </article>
        <article class="card reveal" style="--d:.16s">
          <div class="stat-row">
            <div class="ring" style="--p:{unit_pct:.1f}" role="img" aria-label="{total} 条中 {UNIT_COUNT} 条可算单价"><b>{UNIT_COUNT}</b></div>
            <div>
              <h3>能算出单价</h3>
              <p>只有单一标的，或公告逐项给价；其余一律记「整包」。</p>
            </div>
          </div>
        </article>
      </div>

      <article class="card span-5 reveal">
        <div class="card-head"><div><span class="card-kicker">谁在买 · 采购方类型</span><h3>职校与高校，占了一半</h3></div></div>
        <div class="buyer-list">{buyer_list_html()}</div>
        <p class="card-foot">按台账 {total} 条统计；采购方类型取自记录字段，不代表全国分布。</p>
      </article>

      <article class="card span-7 reveal" style="--d:.08s">
        <div class="card-head"><div><span class="card-kicker">三个可行动信号</span><h3>信号 / 噪声 / 可用单价</h3></div></div>
        <div class="signal-list">
          <div class="signal-row"><span class="signal-tag t-signal">信号</span><p><b>职校 · 智能座舱实训</b>——在 5 个省市重复出现，整包 <b>77.6–249.7 万元</b>；同类需求最明确。</p></div>
          <div class="signal-row"><span class="signal-tag t-noise">噪声</span><p><b>宜宾 · 具身智能</b>——<b>2.3592 亿元</b>候选人报价、4 类产品 500 台套；总价 ÷ 总数不是任何一种产品的单价。</p></div>
          <div class="signal-row"><span class="signal-tag t-unit">单价</span><p><b>华泰 · AI 代码助手</b>——<b>58.44 万元 ÷ 1,200 许可 ≈ 487 元</b>（推算）；唯一标的才可以这样算。</p></div>
          <div class="signal-row"><span class="signal-tag t-gap">空白</span><p><b>游戏 · 公开采购</b>——只见到实训室建设（工作站、软件、手绘板），<b>没有商业游戏外包</b>。</p></div>
        </div>
      </article>
    </div>

    <details class="fold reveal">
      <summary><span>五个行业汇总表</span><span class="fold-count">5 行 · 按台账 {total} 条</span></summary>
      <div class="fold-body">
        <p class="mini" style="margin-bottom:12px">按台账 {total} 条统计；金额为整包，美元条目不与人民币混算。</p>
        {industry_summary_html()}
      </div>
    </details>
  </div>
</section>
'''

    split = '''
<section class="slide" id="split" style="--accent:#ff9f0a">
  <div class="container">
    <header class="slide-head reveal">
      <div class="slide-meta"><span class="slide-num">02</span><span class="slide-kicker">拆账 / Split the number</span></div>
      <h2>整包不是单价，<span class="soft">先看性质。</span></h2>
      <p class="slide-sub">同一笔 626.6 万元，按整包读和按分项读差一倍。把公告贴进拆账台：先判断<b>金额性质</b>，再看<b>能不能算单价</b>。</p>
    </header>

    <div class="proof-grid">
      <article class="paper-card reveal">
        <div class="receipt-head"><span class="mono-tag">R16 · 中国政府采购网 · 2026-10-29 中标公告</span><span class="status-pill status-ok">原文核对</span></div>
        <h3 class="receipt-title">多形态智能机器人集群<br>与鸿蒙智能座舱实验台</h3>
        <p class="receipt-meta">采购方：西北工业大学　·　供应商：无锡泛太科技有限公司</p>
        <div class="receipt-lines">
          <div class="receipt-row"><span class="rname">多形态智能机器人集群<small>公告「主要标的信息」分项</small></span><span class="rqty">1 套</span><span class="rprice">¥3,150,000</span></div>
          <div class="receipt-row"><span class="rname">鸿蒙智能座舱实验台<small>公告「主要标的信息」分项</small></span><span class="rqty">1 套</span><span class="rprice">¥3,116,000</span></div>
        </div>
        <div class="receipt-total"><span>整包合计</span><b>626.6 万元</b></div>
        <div class="receipt-split">
          <div class="split-bar" role="img" aria-label="机器人集群 315 万元占 50.3%，座舱实验台 311.6 万元占 49.7%"><i class="seg seg-robot" style="width:50.3%"></i><i class="seg seg-hmi" style="width:49.7%"></i></div>
          <div class="receipt-split-labels"><span>机器人集群 <b>315 万</b> · 50.3%</span><span>座舱实验台 <b>311.6 万</b> · 49.7%</span></div>
        </div>
        <div class="receipt-callout">
          <div class="callout-box callout-bad"><small>只看整包</small><b>座舱 ≈ 626.6 万</b>会把座舱实验台算贵一倍</div>
          <div class="callout-box callout-good"><small>按公告分项</small><b>座舱 = 311.6 万</b>另一半是机器人集群</div>
        </div>
      </article>

      <div class="type-grid reveal" style="--d:.08s">
        <article class="type-tile type-award"><span class="type-tag">A · 成交 / 候选</span><b class="type-val">626.6 万</b><p><b>西工大 · 中标</b><br>候选阶段仍可能变。</p></article>
        <article class="type-tile type-budget"><span class="type-tag">B · 预算 / 限价</span><b class="type-val">260 万</b><p><b>人民银行征信中心</b><br>这是预算，不是成交价。</p></article>
        <article class="type-tile type-ceiling"><span class="type-tag">C · 合同上限</span><b class="type-val">$605.7M</b><p><b>美陆军 ATV-S · IDIQ</b><br>不是一次性支付。</p></article>
        <article class="type-tile type-potential"><span class="type-tag">D · 潜在上限</span><b class="type-val">$9.45M</b><p><b>CFTC · 按用量结算</b><br>不是已付金额。</p></article>
      </div>
    </div>

    <div class="rules-row">
      <div class="rule-step reveal"><span class="rule-num">01</span><div><h4>先判性质</h4><p>成交、预算、报价、合同上限，先分清再引用。</p></div></div>
      <div class="rule-step reveal" style="--d:.06s"><span class="rule-num">02</span><div><h4>再看标的</h4><p>只有一类标的，或公告逐项给价，才算单价。</p></div></div>
      <div class="rule-step reveal" style="--d:.12s"><span class="rule-num">03</span><div><h4>多类只记整包</h4><p>总价 ÷ 总数量，不等于任何一类产品的单价。</p></div></div>
    </div>

    <div class="card tool-shell reveal" id="tool">
      <div class="tool-grid">
        <div class="tool-input">
          <div class="tool-bar">
            <label for="p-text">公告文字</label>
            <div class="tool-meta"><span>本地运行</span><span>不上传</span><span>自动遮盖电话 / 联系人</span></div>
          </div>
          <textarea id="p-text" rows="13" placeholder="例：采购项目名称 | …&#10;中标（成交）金额：…（万元）&#10;主要标的信息 | …"></textarea>
          <div class="sample-row"><span class="lab-inline">示例</span><div id="p-samples" class="smps"></div></div>
          <div class="tool-options">
            <label for="p-ind">记入台账时归到</label>
            <select id="p-ind"><option>机器人</option><option selected>汽车HMI</option><option>游戏</option><option>设计服务</option><option>AI应用</option></select>
          </div>
        </div>
        <div class="tool-output">
          <div class="out-head"><span>拆账结果</span><span class="live-pill"><i aria-hidden="true"></i>实时</span></div>
          <div id="p-out" aria-live="polite"><div class="empty-state">把公告正文或「主要标的信息」表格贴进左边，或点一个示例。</div></div>
        </div>
      </div>
    </div>
  </div>
</section>
'''

    locs = [
        ("深圳", "鹏城技师学院", 249.7, 249.7),
        ("福州", "福州职业技术学院", 144.0, 249.7),
        ("湘西", "湘西民族职业技术学院", 77.6, 249.7),
        ("河南", "河南交通职业技术学院", 123.2, 249.7),
        ("天津", "天津现代职业技术学院", 112.0, 249.7),
    ]
    locs_html = ""
    for i, (city, school, val, mx) in enumerate(locs):
        cls = " is-hi" if i == 0 else ""
        locs_html += (
            '<div class="loc-row"><span class="loc-name">%s<small>%s</small></span>'
            '<span class="loc-track"><i class="loc-fill%s" style="width:%.1f%%;--d:%.2fs"></i></span>'
            '<span class="loc-val">%.1f 万</span></div>' % (city, school, cls, val / mx * 100, 0.1 + i * 0.07, val)
        )
    fp_html = "".join(
        '<div class="fp-item"><h4><span>%02d</span>%s</h4><p>%s</p></div>' % (i + 1, E(q), E(a))
        for i, (q, a) in enumerate(FP7)
    )
    signals = f'''
<section class="slide slide--light" id="signals" style="--accent:#b25000">
  <div class="container">
    <header class="slide-head reveal">
      <div class="slide-meta"><span class="slide-num">03</span><span class="slide-kicker">信号 / Signal vs noise</span></div>
      <h2>反复出现，<span class="soft">才是信号。</span></h2>
      <p class="slide-sub">单个大单可能是噪声；同类采购方在不同地区重复购买，才说明预算真实存在。</p>
    </header>

    <div class="signal-hero">
      <article class="signal-quote reveal">
        <div>
          <span class="kicker">对 HMI 主线的判断</span>
          <blockquote style="margin-top:16px">公开采购里的「座舱」预算，主要买的是<em>实训设备</em>——不是主机厂的 HMI 设计外包。</blockquote>
        </div>
        <div class="signal-quote-foot"><span class="infer-pill">推断</span><span>来自台账 5 次职校重复采购 + 西工大分项核对</span></div>
      </article>

      <article class="card signal-locations reveal" style="--d:.08s">
        <div class="card-head"><div><span class="card-kicker">职校 · 智能座舱实训 · 5 次</span><h3>整包 77.6–249.7 万元</h3></div><span class="mini">按金额排序</span></div>
        <div class="loc-bars">{locs_html}</div>
        <p class="signal-loc-foot">除深圳一条检索到合同公示标题外，其余职校 4 条均未核验。另有西工大高校项目：座舱实验台 311.6 万元（原文核对）。</p>
      </article>
    </div>

    <div class="contrast-grid">
      <article class="contrast-card contrast-card--yes reveal">
        <span class="kicker">公开采购看得到</span>
        <h3>职校 / 高校的智能座舱<br>实训台、实训中心</h3>
        <p>采购标的是硬件 + 教学软件。台账里职校 5 次重复出现，西工大 1 条给出分项单价：座舱实验台 311.6 万元。</p>
        <span class="contrast-tag">公开采购 · 金额可检索</span>
      </article>
      <article class="contrast-card contrast-card--no reveal" style="--d:.08s">
        <span class="kicker">公开采购看不到</span>
        <h3>主机厂的 HMI<br>设计外包</h3>
        <p>多走企业内部采购，公开渠道不可见；不能把公开采购当成全部市场，需要换招聘、供应商名录等信号（推断）。</p>
        <span class="contrast-tag">推断 · 不在公开采购口径里</span>
      </article>
    </div>

    <article class="actions-card reveal">
      <div class="card-head"><div><span class="card-kicker">所以，下一步</span><h3>只做这 3 件事</h3></div></div>
      <ol class="action-list">
        <li class="action-item"><span class="action-num">1</span><p><b>先过一遍拆账台。</b>以后引用任何采购金额，先判断性质和单价，再写进结论。</p></li>
        <li class="action-item"><span class="action-num">2</span><p><b>回原平台核对 3 条。</b>职校座舱实训类挑 3 条核对原文与技术参数，补进台账。</p></li>
        <li class="action-item"><span class="action-num">3</span><p><b>只让核对过的条目进入判断。</b>未核验数字只作线索，不用于方向决策。</p></li>
      </ol>
    </article>

    <details class="fold reveal">
      <summary><span>第一性原理 7 问</span><span class="fold-count">7 条 · 判断依据</span></summary>
      <div class="fold-body"><div class="fp-grid">{fp_html}</div></div>
    </details>
  </div>
</section>
'''

    buyer_bars = buyer_counts(ROWS)
    mx = max(n for _, n in buyer_bars)
    bt_static = "".join('<div class="bar"><span>%s</span><i style="width:%.1f%%"></i><b>%d</b></div>' % (E(k), n / mx * 100, n) for k, n in buyer_bars)
    med_static = py_money(median(CNY_DEALS), "CNY")
    summary_static = "共 %d 条 · 能算单价 %d 条 · 人民币成交/候选整包中位数 %s · 原文核对 %d 条" % (total, UNIT_COUNT, med_static, VERIFY_COUNTS["原文核对"])
    ledger = f'''
<section class="slide" id="ledger" style="--accent:#30d158">
  <div class="container">
    <header class="slide-head reveal">
      <div class="slide-meta"><span class="slide-num">04</span><span class="slide-kicker">台账 / Verified ledger</span></div>
      <h2>{total} 条记录，<span class="soft">按证据等级读。</span></h2>
      <p class="slide-sub">可按行业、地区、核验状态筛选；金额性质与能否算单价分开标记。我粘贴的条目只保存在这台浏览器。</p>
    </header>

    <div class="ledger-shell reveal">
      <div class="ctrl">
        <label class="ctrl-field"><span>行业</span><select id="l-ind"><option value="">全部</option><option>机器人</option><option>汽车HMI</option><option>游戏</option><option>设计服务</option><option>AI应用</option></select></label>
        <label class="ctrl-field"><span>地区</span><select id="l-reg"><option value="">全部</option><option value="CN">中国</option><option value="US">美国</option></select></label>
        <label class="ctrl-field"><span>核验</span><select id="l-ver"><option value="">全部</option><option>原文核对</option><option>检索到标题</option><option>未核验</option><option>我粘贴的</option></select></label>
        <label class="switch"><input type="checkbox" id="l-unit"> 只看能算单价</label>
      </div>

      <div class="ledger-stats">
        <div class="stat-tile"><span>当前记录</span><b id="stat-count">{total}</b></div>
        <div class="stat-tile"><span>能算单价</span><b id="stat-unit">{UNIT_COUNT}</b></div>
        <div class="stat-tile"><span>人民币整包中位数</span><b id="stat-median">{E(med_static)}</b></div>
        <div class="stat-tile"><span>原文核对</span><b id="stat-verified">{VERIFY_COUNTS["原文核对"]}</b></div>
      </div>

      <div class="ledger-sub">
        <p class="sum" id="l-sum" aria-live="polite">{E(summary_static)}</p>
        <div class="legend-inline">
          <span><span class="v-dot" style="background:#6ee08a"></span>原文核对</span>
          <span><span class="v-dot" style="background:#ffb340"></span>检索到标题</span>
          <span><span class="v-dot" style="background:#98989d"></span>未核验</span>
        </div>
      </div>

      <div class="buyer-chart">
        <div><h4>采购方类型分布（随筛选变化）</h4><div class="bt" id="l-bt" aria-label="采购方类型分布">{bt_static}</div></div>
        <div><h4>怎么读这张表</h4><div class="signal-list" style="gap:6px">
          <p class="small" style="margin:0"><b style="color:#ececf0">单价列</b>：只有「可算」才代表算得出单价；「仅预算」「仅上限」「整包」都不能当单价。</p>
          <p class="small" style="margin:0"><b style="color:#ececf0">核验列</b>：悬停可看完整来源说明；未核验数字只作线索。</p>
          <p class="small" style="margin:0"><b style="color:#ececf0">只看能算单价</b>：单一标的，或公告逐项给价。</p>
        </div></div>
      </div>

      <div class="ledger-wrap">
        <div class="btns"><button type="button" id="l-csv">导出当前筛选 CSV</button><button type="button" class="ghost" id="l-clear">清空我记入的条目</button></div>
        <p class="scroll-hint">表格较宽，左右滑动查看完整 9 列 →</p>
        <div class="tbl" tabindex="0" role="region" aria-label="采购台账，可横向滚动">
          <table class="ledger"><thead><tr><th>编号</th><th>行业</th><th>采购方 / 项目</th><th>供应商</th><th>金额</th><th>分项</th><th>单价</th><th>核验</th><th>备注</th></tr></thead><tbody id="l-body"></tbody></table>
        </div>
      </div>
    </div>
  </div>
</section>
'''

    global_sec = f'''
<section class="slide" id="global" style="--accent:#64d2ff">
  <div class="container">
    <header class="slide-head reveal">
      <div class="slide-meta"><span class="slide-num">05</span><span class="slide-kicker">全球开源 / Open contracting</span></div>
      <h2>全球采购数据，<span class="soft">同一套语法。</span></h2>
      <p class="slide-sub">中国政府采购网、欧盟 TED、美国 SAM.gov 与 USAspending：先把整包、单价、预算、上限的字段语义对齐，再谈抓取和分析。</p>
    </header>

    <div class="bento global-bento">
      <article class="card span-7 reveal">
        <div class="card-head"><div><span class="card-kicker">全球数据坐标</span><h3>三个市场，一个字段问题</h3></div><span class="mini">公开采购口径</span></div>
        <div class="region-row">
          <a class="region-tile" href="https://www.ccgp.gov.cn/" target="_blank" rel="noopener noreferrer">
            <span class="region-code">CN</span><h4>中国</h4><p>中国政府采购网<br>全国公共资源交易平台</p><span class="region-tag">中标金额 · 供应商 · 主要标的</span>
          </a>
          <a class="region-tile" href="https://ted.europa.eu/" target="_blank" rel="noopener noreferrer">
            <span class="region-code">EU</span><h4>欧盟</h4><p>TED · eForms</p><span class="region-tag">合同价值 · 批次 · 框架上限</span>
          </a>
          <a class="region-tile" href="https://sam.gov/" target="_blank" rel="noopener noreferrer">
            <span class="region-code">US</span><h4>美国</h4><p>SAM.gov · USAspending</p><span class="region-tag">obligated vs potential</span>
          </a>
        </div>
        <div class="flow-arrow" aria-hidden="true"><span></span>统一字段语义<span></span></div>
        <div class="ocds-bar">
          <div><span class="ocds-kicker">标准层</span><strong>OCDS 1.1</strong></div>
          <ul class="ocds-list"><li><code>awards[].value</code> 整包</li><li><code>items[].unit.value</code> 分项单价</li><li><code>planning.budget</code> 预算</li></ul>
        </div>
        <p class="card-foot">本站导出用同一结构，官方 release-schema 1.1.5 校验 <b>{T3["ocds_schema"]["valid"] if T3 else "—"}/{T3["ocds_schema"]["releases"] if T3 else "—"}</b> 通过。</p>
      </article>

      <div class="col-stack span-5">
        <article class="card code-card reveal" style="--d:.08s">
          <span class="card-kicker">最值得移植的机制</span>
          <h3>让「整包当单价」<br>在结构里写不进去。</h3>
          <pre class="code-block" tabindex="0" role="region" aria-label="OCDS 字段映射示例"><code>awards[].value        <em>626.6 万</em>
items[].unit.value    <em>315 万 / 311.6 万</em>
planning.budget       <em>预算 ≠ 成交价</em></code></pre>
          <a class="text-link" href="https://github.com/open-contracting/standard" target="_blank" rel="noopener noreferrer">open-contracting/standard <span aria-hidden="true">↗</span></a>
        </article>
        <article class="card warn-card reveal" style="--d:.14s">
          <span class="card-kicker" style="color:var(--orange)">实测提醒 · kingfisher-collect</span>
          <p><b>109</b> 个爬虫文件里，没有中国政府采购网、TED、SAM.gov 的专用爬虫。</p>
          <span class="mini">依赖安装也受限：psycopg2 需要 pg_config；按限速规则不实际抓取第三方平台。</span>
        </article>
      </div>
    </div>

    <div class="repos-head reveal">
      <div><span class="kicker">GitHub 调研 · 2026-12-17</span><h3 class="subhead">20 个开源项目，<span class="soft">3 个实测跑通。</span></h3></div>
      <p>{E(RANKED.get("queried", ""))}。{E(RANKED.get("via", ""))}。评分：适配 40 / 协同 30 / 追踪恢复 20 / 维护许可 10。</p>
    </div>

    <div class="top-repos">{repo_top_html()}</div>
    {repo_board_html()}

    <details class="fold reveal">
      <summary><span>Top 3 试跑结果与可复制命令</span><span class="fold-count">3 条</span></summary>
      <div class="fold-body"><div class="cmd-list">{commands_html()}</div></div>
    </details>
  </div>
</section>
'''

    qa_html = "".join('<div class="qa-item"><h4>%s</h4><p>%s</p></div>' % (E(q), E(a)) for q, a in Q4)
    rewrite_html = "".join('<div class="rewrite-item"><b>%s</b><p>%s</p></div>' % (E(k), E(v)) for k, v in REWRITE)
    tier_html = ""
    for i, (level, how, rest) in enumerate(AI_TIERS):
        bars = "".join('<i class="%s"></i>' % ("on" if j <= i else "") for j in range(4))
        lis = ""
        for part in rest.split("；"):
            if "：" in part:
                lab, val = part.split("：", 1)
                lis += "<li><b>%s</b>%s</li>" % (E(lab), E(val))
            elif part.strip():
                lis += "<li>%s</li>" % E(part)
        tier_html += (
            '<article class="tier-card reveal" style="--d:%.2fs"><div class="tier-level">%s</div><div class="tier-bars" aria-hidden="true">%s</div>'
            '<h4>年薪档（推断）· 怎么做</h4><p class="tier-how">%s</p><ul class="tier-list">%s</ul></article>'
            % (i * 0.07, E(level), bars, E(how), lis)
        )
    BR_STEPS = ["人工检索公告", "单页读取原文", "拆账：性质 / 单价", "核验分级", "记入台账"]
    BR = [("正常", "ok", "金额性质清楚、原文核对一致 → 记「原文核对」，可用于结论"),
          ("超时", "time", "平台无响应或拒绝读取 → 3 秒后最多再试 1 次；仍失败记「检索到标题」或「未核验」，不重试绕过"),
          ("人工退回", "back", "抽检发现整包当单价、候选当中标 → 退回改性质，重新拆账")]
    flow_steps = "".join('<div class="flow-step"><span>%d</span>%s</div>' % (i + 1, E(s)) for i, s in enumerate(BR_STEPS))
    flow_branches = "".join('<div class="branch branch-%s"><b>%s</b><p>%s</p></div>' % (k, E(lbl), E(txt)) for lbl, k, txt in BR)
    scale_html = "".join(
        '<article class="scale-card reveal%s" style="--d:%.2fs"><span class="kicker">Scale %02d</span><h4>%s</h4><p>%s</p></article>'
        % (" scale-card--warn" if i == len(SCALE100) - 1 else "", i * 0.05, i + 1, E(a), E(b))
        for i, (a, b) in enumerate(SCALE100)
    )
    method = f'''
<section class="slide" id="method" style="--accent:#ffd60a">
  <div class="container">
    <header class="slide-head reveal">
      <div class="slide-meta"><span class="slide-num">06</span><span class="slide-kicker">方法 / Method &amp; risks</span></div>
      <h2>别让 AI <span class="soft">替你下结论。</span></h2>
      <p class="slide-sub">从专家 4 问到 20 个风险：先定金额性质和证据等级，再让 AI 放大产能。</p>
    </header>

    <div class="brief-grid">
      <article class="card reveal">
        <div class="card-head"><div><span class="card-kicker">专家 4 问 · 需求定义</span><h3>先把问题问对</h3></div></div>
        <div class="qa-list">{qa_html}</div>
      </article>
      <article class="card reveal" style="--d:.08s">
        <div class="card-head"><div><span class="card-kicker">重写后的需求 · 交付标准</span><h3>五条验收线</h3></div></div>
        <div class="rewrite-list">{rewrite_html}</div>
      </article>
    </div>

    <div class="card-head reveal" style="margin-top:34px;margin-bottom:12px"><div><span class="card-kicker" style="color:var(--muted-2)">年薪四档 · 全部为推断</span><h3 style="font-size:clamp(22px,2.4vw,30px);letter-spacing:-.03em">同样用 AI，差别在评估闭环</h3></div></div>
    <div class="tier-grid">{tier_html}</div>

    <article class="card flow-card reveal">
      <div class="card-head"><div><span class="card-kicker">一条记录的入账路径</span><h3>正常 / 超时 / 人工退回</h3></div></div>
      <div class="flow-steps">{flow_steps}</div>
      <div class="flow-branches">{flow_branches}</div>
    </article>

    <div class="card-head reveal" style="margin-top:44px;margin-bottom:0"><div><span class="card-kicker" style="color:var(--muted-2)">100 倍放大 · 只分析，不改代码</span><h3 style="font-size:clamp(22px,2.4vw,30px);letter-spacing:-.03em">放大 100 倍，瓶颈会落在哪</h3></div></div>
    <div class="scale-grid">{scale_html}</div>

    <div class="card-head reveal" style="margin-top:44px;margin-bottom:0"><div><span class="card-kicker" style="color:var(--muted-2)">对照 HMI 主线 · 20 个风险</span><h3 style="font-size:clamp(22px,2.4vw,30px);letter-spacing:-.03em">先知道哪里会读错</h3></div></div>
    <div class="risk-grid">{risks_html()}</div>

    <details class="fold reveal">
      <summary><span>20 个思维模型 + 3 个补充模型</span><span class="fold-count">23 条 · 速查</span></summary>
      <div class="fold-body"><div class="models-grid">{models_html()}</div></div>
    </details>
  </div>
</section>
'''

    stats = audit_stats_data()
    audit_stats_html = "".join(
        '<div class="audit-stat reveal" style="--ac:%s;--d:%.2fs"><b>%s</b><span>%s</span><small>%s</small></div>' % (color, i * 0.05, E(v), E(label), E(sub))
        for i, (v, label, sub, color) in enumerate(stats)
    )
    round_html = ""
    for rid, when, problem, discovery, fix, check in ROUNDS:
        round_html += (
            '<div class="round-item"><div class="round-meta"><b>%s</b><time>%s</time></div>'
            '<div class="round-body"><h4>%s</h4><p><span>发现</span>%s</p><p class="round-fix"><span>改法</span>%s</p><p class="round-check"><span>验证</span>%s</p></div></div>'
            % (E(rid), E(when), E(problem), E(discovery), E(fix), E(check))
        )
    vrows = verify_checks_rows()
    vtable_html = ""
    for a, b, c in vrows:
        cls = "ok" if ("通过" in b and not b.startswith("未通过")) else ("no" if b.startswith("未通过") else "")
        vtable_html += '<tr><td>%s</td><td class="%s">%s</td><td>%s</td></tr>' % (E(a), cls, E(b), E(c))
    files = [
        ("MD", "完整报告", "report.md", ""),
        ("JSON", "台账 %d 条" % total, "data/ledger.json", ""),
        ("JSON", "OCDS 1.1 导出", "data/ocds-releases.json", ""),
        ("MD", "5 轮修改记录", "iterations/ROUND_LOG.md", ""),
        ("JSON", "20 个仓库评分", "samples/ranked-repos.json", ""),
        ("GH", "GitHub 仓库", "wulinjun007/chat-08-procurement-signals", " target=\"_blank\" rel=\"noopener noreferrer\""),
    ]
    files_html = ""
    for ext, title, fname, attrs in files:
        size = ""
        fp = ROOT / fname
        if fp.exists():
            size = " · %.1f KB" % (fp.stat().st_size / 1024)
        href = ("https://github.com/" + fname) if ext == "GH" else fname
        files_html += (
            '<a class="file-card" href="%s"%s><span class="file-ext">%s</span><span class="file-arrow" aria-hidden="true">↗</span>'
            '<b>%s</b><small>%s%s</small></a>' % (E(href), attrs, E(ext), E(title), E(fname), size)
        )

    audit = f'''
<section class="slide" id="audit" style="--accent:#30d158">
  <div class="container">
    <header class="slide-head reveal">
      <div class="slide-meta"><span class="slide-num">07</span><span class="slide-kicker">验证 / Audit trail</span></div>
      <h2>每个结论，<span class="soft">都能回查。</span></h2>
      <p class="slide-sub">5 轮修改、规则单测、OCDS 官方 schema 校验与页面检查。做不到的地方，也写在页面上。</p>
    </header>

    <div class="audit-stats">{audit_stats_html}</div>

    <div class="round-list reveal">{round_html}</div>

    <details class="fold reveal">
      <summary><span>完整验证记录</span><span class="fold-count">{len(vrows)} 行</span></summary>
      <div class="fold-body"><div class="tbl verify-table" tabindex="0" role="region" aria-label="完整验证记录"><table><thead><tr><th>检查</th><th>结果</th><th>记录</th></tr></thead><tbody>{vtable_html}</tbody></table></div></div>
    </details>

    <div class="files-head reveal"><h3>文件与下载</h3></div>
    <div class="files-grid reveal">{files_html}</div>
  </div>
</section>
</main>
'''

    header = '''
<a class="skip-link" href="#main">跳到主要内容</a>
<div class="scroll-progress" aria-hidden="true"><i id="scroll-bar"></i></div>
<header class="site-header" id="site-header">
  <div class="nav-shell">
    <a class="brand" href="#top" aria-label="采购公告拆账台 首页">
      <span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 24 24"><rect x="3" y="3" width="8" height="18" rx="3" fill="#111"/><rect x="13" y="3" width="8" height="9" rx="3" fill="#FF9F0A"/><rect x="13" y="14" width="8" height="7" rx="3" fill="#30D158"/></svg></span>
      <span class="brand-text"><b>采购公告拆账台</b><small>PROCUREMENT SIGNALS</small></span>
    </a>
    <nav class="nav-links" id="primary-nav" aria-label="章节导航">
      <a href="#overview">全景</a>
      <a href="#tool">拆账台</a>
      <a href="#signals">信号</a>
      <a href="#ledger">台账</a>
      <a href="#global">全球开源</a>
      <a href="#method">方法</a>
      <a href="#audit">验证</a>
    </nav>
    <div class="nav-actions">
      <a class="nav-cta" href="#tool">打开拆账台</a>
      <button type="button" class="menu-toggle" aria-label="打开章节导航" aria-controls="primary-nav" aria-expanded="false">
        <svg class="icon-menu" viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M2 4h12M2 8h12M2 12h12" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>
        <svg class="icon-close" viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M3.5 3.5l9 9M12.5 3.5l-9 9" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>
      </button>
    </div>
  </div>
</header>
'''

    footer = '''
<footer class="site-footer">
  <div class="container">
    <div class="footer-top">
      <h2>先拆账，<span>再谈需求。</span></h2>
      <p class="footer-note">台账只记机构，不记个人。大部分金额来源于用户 Grok 对话、未独立核验，每条都标了核验状态；未核验数字不要直接引用。阈值为建议值，判断标推断。时间为上海时间。</p>
    </div>
    <div class="footer-bottom">
      <p>代码 MIT · 数据截至 2026-12-17 · 采购公告拆账台 · 对话 08</p>
      <div class="footer-links">
        <a href="report.md">完整报告</a>
        <a href="data/ocds-releases.json">OCDS 导出</a>
        <a href="data/ledger.json">台账 JSON</a>
        <a href="https://github.com/wulinjun007/chat-08-procurement-signals" target="_blank" rel="noopener noreferrer">GitHub 仓库 ↗</a>
      </div>
    </div>
  </div>
</footer>
'''

    desc = TITLE + "：" + SUB
    html_doc = f'''<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <title>采购公告拆账台 · 先拆账，再谈需求</title>
  <meta name="description" content="{E(desc)}">
  <meta name="theme-color" content="#060607">
  <meta property="og:type" content="website">
  <meta property="og:title" content="采购公告拆账台 · 先拆账，再谈需求">
  <meta property="og:description" content="{E(desc)}">
  <meta property="og:url" content="https://wulinjun007.github.io/chat-08-procurement-signals/">
  <meta property="og:image" content="https://wulinjun007.github.io/chat-08-procurement-signals/media/og-cover.png">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="采购公告拆账台 · 先拆账，再谈需求">
  <meta name="twitter:description" content="{E(desc)}">
  <meta name="twitter:image" content="https://wulinjun007.github.io/chat-08-procurement-signals/media/og-cover.png">
  <link rel="canonical" href="https://wulinjun007.github.io/chat-08-procurement-signals/">
  <link rel="icon" href="media/favicon.svg" type="image/svg+xml">
  <script>document.documentElement.classList.add('js');</script>
  <link rel="stylesheet" href="styles.css">
</head>
<body>
{header}
{hero}
{overview}
{split}
{signals}
{ledger}
{global_sec}
{method}
{audit}
{footer}
<script src="data/ledger.js"></script>
<script src="data/samples.js"></script>
<script src="lib/parse.js"></script>
<script src="app.js"></script>
</body>
</html>
'''
    (ROOT / "index.html").write_text(html_doc, encoding="utf-8")
    (ROOT / "media").mkdir(exist_ok=True)
    favicon = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="16" fill="#0b0b0c"/><rect x="12" y="12" width="17" height="40" rx="6" fill="#f5f5f7"/><rect x="34" y="12" width="18" height="20" rx="6" fill="#ff9f0a"/><rect x="34" y="37" width="18" height="15" rx="5" fill="#30d158"/></svg>'
    (ROOT / "media/favicon.svg").write_text(favicon, encoding="utf-8")
    print("ok: index.html", len(html_doc), "bytes; repos", len(REPO_ROWS), "rows", total)


if __name__ == "__main__":
    build()
