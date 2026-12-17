/* 采购公告拆账台 + 台账 */
(function () {
  var P = window.Procure, L = window.LEDGER, $ = function (s) { return document.querySelector(s); };
  var KEY = "procure-mine-v1", mine = []; try { mine = JSON.parse(localStorage.getItem(KEY) || "[]"); } catch (e) { mine = []; }
  var cur = null;
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  var KIND = { award: "中标/成交", budget: "预算/限价", bid: "报价", ceiling: "合同上限" };
  var LV = { ok: "可用", warn: "注意", stop: "不能当单价", info: "说明" };
  // 拆账
  var box = $("#p-text"), out = $("#p-out");
  (window.SAMPLES || []).forEach(function (s) { var b = document.createElement("button"); b.type = "button"; b.className = "smp"; b.textContent = s.name; b.addEventListener("click", function () { box.value = s.text; run(); }); $("#p-samples").appendChild(b); });
  function run() {
    var t = box.value.trim(); if (!t) { out.innerHTML = '<p class="empty">把公告正文或「主要标的信息」表格贴进左边，或点一个示例。</p>'; cur = null; return; }
    var a = P.analyze(t); cur = a;
    var m = a.main;
    var h = '<div class="voucher"><div class="vh"><span>拆账结果</span><span class="seal ' + (a.flags.some(function (f) { return f.level === "stop"; }) ? "s-stop" : "s-ok") + '">' + (a.flags.some(function (f) { return f.level === "stop"; }) ? "整包" : "可拆") + '</span></div>';
    h += '<table class="kv"><tbody>' + [["项目", a.project], ["采购方", a.buyer], ["供应商", a.winner || (m && m.kind === "budget" ? "尚未定标（预算阶段）" : "")], ["期限", a.period]].map(function (r) { return "<tr><th>" + r[0] + "</th><td>" + (r[1] ? esc(r[1]) : '<span class="dim">未识别</span>') + "</td></tr>"; }).join("") +
      "<tr><th>主金额</th><td>" + (m ? '<b class="amt">' + esc(P.fmtMoney(m.value, m.cur)) + '</b> <span class="k k-' + m.kind + '">' + KIND[m.kind] + "</span>" : '<span class="dim">未识别</span>') + "</td></tr></tbody></table>";
    if (a.amounts.length > 1) h += '<p class="small">公告里一共识别到 ' + a.amounts.length + " 处金额：" + a.amounts.map(function (x) { return esc(x.label) + " " + esc(P.fmtMoney(x.value, x.cur)); }).join("；") + "</p>";
    if (a.items.length) h += '<table class="items"><thead><tr><th>标的</th><th>数量</th><th>单价</th></tr></thead><tbody>' + a.items.map(function (i) { return "<tr><td>" + esc(i.name || "（未识别名称）") + "</td><td class=n>" + i.qty + " " + esc(i.unit) + "</td><td class=n>" + (i.unitPrice ? esc(P.fmtMoney(i.unitPrice, m ? m.cur : "CNY")) : '<span class="dim">公告没给</span>') + "</td></tr>"; }).join("") + "</tbody></table>";
    if (a.unit) h += '<p class="unit">单价：<b>' + esc(P.fmtMoney(a.unit.value, a.unit.cur)) + "</b> / " + esc(a.unit.unit) + '　<span class="small">' + esc(a.unit.how) + "</span></p>";
    h += '<ul class="flags">' + a.flags.map(function (f) { return '<li class="f-' + f.level + '"><b>' + LV[f.level] + "</b>" + esc(f.text) + "</li>"; }).join("") + "</ul>";
    h += '<div class="btns"><button type="button" id="p-add">记入我的台账</button></div></div>';
    out.innerHTML = h;
    $("#p-add").addEventListener("click", function () {
      if (!cur || !cur.main) return;
      mine.push({ id: "M" + String(mine.length + 1).padStart(2, "0"), ind: $("#p-ind").value, region: cur.main.cur === "USD" ? "US" : "CN", btype: "（我粘贴的）", buyer: cur.buyer, project: cur.project || "（未识别）", winner: cur.winner, amount: cur.main.value, cur: cur.main.cur, stage: KIND[cur.main.kind], items: cur.items.map(function (i) { return [i.name, i.qty, i.unit, i.unitPrice]; }), delivery: cur.period, verify: "我粘贴的公告", note: cur.flags.map(function (f) { return f.text; }).join(" "), unitOK: !!cur.unit || (cur.items.length > 1 && cur.items.every(function (i) { return i.unitPrice; })) });
      try { localStorage.setItem(KEY, JSON.stringify(mine)); } catch (e) {}
      draw(); $("#p-add").textContent = "已记入 ✓"; $("#p-add").disabled = true;
    });
  }
  box.addEventListener("input", run); run();
  // 台账
  function rowsAll() {
    var base = L.rows.map(function (r) { var o = {}; L.fields.forEach(function (f, i) { o[f] = r[i]; }); var its = o.items || []; o.unitOK = (its.length === 1 && its[0][1] > 0) || (its.length > 1 && its.every(function (i) { return i[3]; })); return o; });
    return base.concat(mine);
  }
  function vcls(v) { return /原文核对/.test(v) ? "v-ok" : /检索到/.test(v) ? "v-mid" : /我粘贴/.test(v) ? "v-mine" : "v-no"; }
  function vshort(v) { return /原文核对/.test(v) ? "原文核对" : /检索到/.test(v) ? "检索到标题" : /我粘贴/.test(v) ? "我粘贴的" : "未核验"; }
  function median(a) { if (!a.length) return null; a = a.slice().sort(function (x, y) { return x - y; }); var k = a.length >> 1; return a.length % 2 ? a[k] : (a[k - 1] + a[k]) / 2; }
  function draw() {
    var ind = $("#l-ind").value, reg = $("#l-reg").value, ver = $("#l-ver").value, only = $("#l-unit").checked;
    var rs = rowsAll().filter(function (r) { return (!ind || r.ind === ind) && (!reg || r.region === reg) && (!ver || vshort(r.verify) === ver) && (!only || r.unitOK); });
    $("#l-body").innerHTML = rs.map(function (r) {
      var its = (r.items || []).map(function (i) { return esc(i[0]) + " ×" + i[1] + esc(i[2]) + (i[3] ? "（" + esc(P.fmtMoney(i[3], r.cur)) + "）" : ""); }).join("<br>");
      return "<tr><td class=n>" + esc(r.id) + "</td><td>" + esc(r.ind) + "</td><td><b>" + esc(r.buyer) + "</b><br><span class=small>" + esc(r.project) + "</span></td><td>" + esc(r.winner) + "</td><td class=n>" + (r.amount == null ? "—" : esc(P.fmtMoney(r.amount, r.cur))) + "<br><span class=small>" + esc(r.stage) + "</span></td><td>" + (its || '<span class="dim">无分项</span>') + "</td><td>" + (r.unitOK ? '<span class="pill p-ok">可算</span>' : '<span class="pill p-no">' + (/预算|招标/.test(r.stage) ? "仅预算" : /上限/.test(r.stage) ? "仅上限" : "整包") + '</span>') + '</td><td><span class="vs ' + vcls(r.verify) + '" title="' + esc(r.verify) + '">' + vshort(r.verify) + "</span></td><td class=small>" + esc(r.note) + "</td></tr>";
    }).join("") || '<tr><td colspan="9" class="dim">没有符合条件的记录</td></tr>';
    var cny = rs.filter(function (r) { return r.cur === "CNY" && r.amount != null && !/预算|招标/.test(r.stage); }).map(function (r) { return r.amount; });
    $("#l-sum").textContent = "共 " + rs.length + " 条 · 能算单价 " + rs.filter(function (r) { return r.unitOK; }).length + " 条 · 人民币成交/候选整包中位数 " + (cny.length ? P.fmtMoney(median(cny), "CNY") : "—") + " · 原文核对 " + rs.filter(function (r) { return vshort(r.verify) === "原文核对"; }).length + " 条";
    var bt = {}; rs.forEach(function (r) { bt[r.btype] = (bt[r.btype] || 0) + 1; });
    var mx = Math.max.apply(null, Object.keys(bt).map(function (k) { return bt[k]; }).concat([1]));
    $("#l-bt").innerHTML = Object.keys(bt).sort(function (a, b) { return bt[b] - bt[a]; }).map(function (k) { return '<div class="bar"><span>' + esc(k) + '</span><i style="width:' + (bt[k] / mx * 100) + '%"></i><b>' + bt[k] + "</b></div>"; }).join("");
    window.__rows = rs;
  }
  ["#l-ind", "#l-reg", "#l-ver", "#l-unit"].forEach(function (s) { $(s).addEventListener("change", draw); });
  $("#l-csv").addEventListener("click", function () {
    var cols = ["id", "ind", "region", "btype", "buyer", "project", "winner", "amount", "cur", "stage", "unitOK", "verify", "note"];
    var q = function (v) { v = v == null ? "" : String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
    var csv = "\ufeff" + cols.join(",") + "\n" + (window.__rows || []).map(function (r) { return cols.map(function (c) { return q(r[c]); }).join(","); }).join("\n");
    var a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" })); a.download = "procurement-ledger.csv"; document.body.appendChild(a); a.click(); setTimeout(function () { a.remove(); }, 300);
  });
  $("#l-clear").addEventListener("click", function () { mine = []; try { localStorage.removeItem(KEY); } catch (e) {} draw(); });
  draw();
})();
