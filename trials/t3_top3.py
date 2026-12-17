# t3：Top 3 实测。cn2an（中文金额）、ocdskit（OCDS 发布合并）；kingfisher-collect 见 t3_kingfisher.sh
import json, subprocess, sys, pathlib, datetime
ROOT = pathlib.Path(__file__).resolve().parent.parent
out = {"at": datetime.datetime.now(datetime.timezone.utc).isoformat()}
import cn2an
out["cn2an_version"] = getattr(cn2an, "__version__", "?")
cases = [("陆佰贰拾陆万陆仟", 6266000), ("贰亿叁仟伍佰玖拾贰万", 235920000), ("伍拾捌万肆仟肆佰", 584400), ("二百四十九万七千", 2497000), ("一亿四千九百六十万", 149600000)]
res = []
for s, want in cases:
    try: got = cn2an.cn2an(s, "smart")
    except Exception as e: got = "ERR " + str(e)[:60]
    res.append({"in": s, "want": want, "got": got, "ok": got == want})
out["cn2an_cases"] = res
try: out["cn2an_transform"] = cn2an.transform("中标金额陆佰贰拾陆万陆仟元，交付期九十日历日", "cn2an")
except Exception as e: out["cn2an_transform"] = "ERR " + str(e)[:80]
# 本站 JS 解析器对同一组大写金额
js = subprocess.run(["node", "-e", "require('%s/lib/parse.js'); const c=%s; console.log(JSON.stringify(c.map(s=>Procure.cnToNum(s+'元整'))))" % (ROOT, json.dumps([c[0] for c in cases], ensure_ascii=False))], capture_output=True, text=True)
out["site_parser"] = json.loads(js.stdout)
out["site_parser_ok"] = sum(1 for a, (s, w) in zip(out["site_parser"], cases) if a == w)
# ocdskit：把台账转成 OCDS 风格发布（award.value 与 items.unit.value 分开），再用 ocdskit 合并成记录
L = json.loads((ROOT / "data/ledger.json").read_text(encoding="utf-8"))
F = L["fields"]
rels = []
for r in L["rows"]:
    o = dict(zip(F, r))
    if o["amount"] is None: continue
    ocid = "ocds-demo08-" + o["id"]
    items = [{"id": str(i + 1), "description": it[0], "quantity": it[1], "unit": {"name": it[2], **({"value": {"amount": it[3], "currency": o["cur"]}} if len(it) > 3 and it[3] else {})}} for i, it in enumerate(o["items"])]
    tag = "planning" if o["stage"] == "预算" else "award"
    rel = {"ocid": ocid, "id": ocid + "-01", "date": "2026-12-17T00:00:00+08:00", "tag": [tag], "initiationType": "tender",
           "buyer": {"name": o["buyer"]}, "tender": {"id": ocid + "-tender", "title": o["project"], **({"items": items} if items else {})}}
    if tag == "planning": rel["planning"] = {"budget": {"amount": {"amount": o["amount"], "currency": o["cur"]}}}
    else: rel["awards"] = [{"id": "1", "status": "pending" if "候选" in o["stage"] else "active", "value": {"amount": o["amount"], "currency": o["cur"]}, "suppliers": [{"name": o["winner"]}], **({"items": items} if items else {})}]
    rels.append(rel)
pkg = {"uri": "https://wulinjun007.github.io/chat-08-procurement-signals/data/ocds-releases.json", "publishedDate": "2026-12-17T00:00:00+08:00", "version": "1.1", "publisher": {"name": "chat-08 demo（数据来自用户 Grok 对话，大部分未核验）"}, "releases": rels}
(ROOT / "data/ocds-releases.json").write_text(json.dumps(pkg, ensure_ascii=False, indent=1), encoding="utf-8")
p = subprocess.run([sys.executable, "-m", "ocdskit.__main__", "compile"], input=json.dumps(pkg, ensure_ascii=False), capture_output=True, text=True)
if p.returncode != 0:
    p = subprocess.run(["ocdskit", "compile"], input=json.dumps(pkg, ensure_ascii=False), capture_output=True, text=True)
recs = [json.loads(l) for l in p.stdout.splitlines() if l.strip()]
nrec = sum(len(x.get("records", [])) if isinstance(x, dict) and "records" in x else 1 for x in recs)
out["ocdskit"] = {"releases": len(rels), "compiled_outputs": len(recs), "records": nrec, "stderr": p.stderr[-300:], "rc": p.returncode}
try:
    first = recs[0]["records"][0]["compiledRelease"] if "records" in recs[0] else recs[0].get("compiledRelease", recs[0])
    out["ocdskit"]["sample_compiled_keys"] = sorted(first.keys())
    x = [c for c in recs if c.get("ocid", "").endswith("R16")][0]
    out["ocdskit"]["R16_award_value"] = x["awards"][0]["value"]
    out["ocdskit"]["R16_item_unit_values"] = [i["unit"].get("value") for i in x["awards"][0]["items"]]
except Exception as e:
    out["ocdskit"]["sample_err"] = str(e)[:100]
import importlib.metadata as md
out["versions"] = {k: md.version(k) for k in ("cn2an", "ocdskit")}
(ROOT / "trials/t3_result.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: out[k] for k in ("cn2an_cases", "cn2an_transform", "site_parser_ok", "ocdskit", "versions")}, ensure_ascii=False)[:2500])
