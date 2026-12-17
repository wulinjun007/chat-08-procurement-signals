# t3：用 open-contracting/standard 的 release-schema.json（1.1.5，经 GitHub 连接器读取）校验本站导出的 OCDS 发布
import json, pathlib, datetime
from jsonschema import Draft4Validator
ROOT = pathlib.Path(__file__).resolve().parent.parent
schema = json.loads((ROOT / "trials/release-schema.json").read_text(encoding="utf-8"))
pkg = json.loads((ROOT / "data/ocds-releases.json").read_text(encoding="utf-8"))
v = Draft4Validator(schema)
errs = {}
for r in pkg["releases"]:
    e = sorted(v.iter_errors(r), key=lambda x: list(x.path))
    if e: errs[r["ocid"]] = [("/".join(map(str, x.path)) or "(root)") + ": " + x.message[:120] for x in e[:5]]
res = {"at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "schema": schema.get("id"), "releases": len(pkg["releases"]), "valid": len(pkg["releases"]) - len(errs), "errors": errs}
p = ROOT / "trials/t3_result.json"; d = json.loads(p.read_text(encoding="utf-8")); d["ocds_schema"] = res; p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False)[:1500])
