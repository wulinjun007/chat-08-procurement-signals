/* 采购公告拆账：从公告文字里抽字段，并判断「整包金额能不能当单价用」。工具页和 node 测试共用。 */
(function (g) {
  var CN = { "零": 0, "〇": 0, "一": 1, "壹": 1, "二": 2, "贰": 2, "两": 2, "三": 3, "叁": 3, "四": 4, "肆": 4, "五": 5, "伍": 5, "六": 6, "陆": 6, "七": 7, "柒": 7, "八": 8, "捌": 8, "九": 9, "玖": 9 };
  var UNIT = { "十": 10, "拾": 10, "百": 100, "佰": 100, "千": 1000, "仟": 1000 };
  // 中文大写/小写金额 → 数字（元），如「陆佰贰拾陆万陆仟元整」→ 6266000
  function cnToNum(s) {
    s = s.replace(/^人民币/, "").replace(/[元圆]整?$|整$/, "");
    var jiao = 0, fen = 0, m;
    if ((m = s.match(/([零〇一壹二贰两三叁四肆五伍六陆七柒八捌九玖])角/))) { jiao = CN[m[1]]; }
    if ((m = s.match(/([零〇一壹二贰两三叁四肆五伍六陆七柒八捌九玖])分/))) { fen = CN[m[1]]; }
    s = s.replace(/[元圆].*$/, "").replace(/[零〇一壹二贰两三叁四肆五伍六陆七柒八捌九玖]角.*$/, "");
    function sec(t) { var total = 0, num = 0; for (var i = 0; i < t.length; i++) { var c = t[i]; if (c in CN) num = CN[c]; else if (c in UNIT) { total += (num || 1) * UNIT[c]; num = 0; } else return NaN; } return total + num; }
    var yi = 0, wan = 0, rest = s, p;
    if ((p = rest.indexOf("亿")) >= 0) { yi = sec(rest.slice(0, p)); rest = rest.slice(p + 1); }
    if ((p = rest.indexOf("万")) >= 0) { wan = sec(rest.slice(0, p)); rest = rest.slice(p + 1); }
    var v = yi * 1e8 + wan * 1e4 + (rest ? sec(rest) : 0) + jiao / 10 + fen / 100;
    return isNaN(v) ? null : Math.round(v * 100) / 100;
  }
  function norm(t) {
    return String(t || "").replace(/[\uFF10-\uFF19]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) - 0xFEE0); })
      .replace(/￥/g, "¥").replace(/，(?=\d{3}\b)/g, ",").replace(/\u00a0/g, " ").replace(/\r/g, "");
  }
  var PHONE = /(?:\+?86[- ]?)?1[3-9]\d{9}|\(?0\d{2,3}\)?[- ]?\d{7,8}(?:\s*转\s*\d{1,5})?|400-?\d{3}-?\d{4}/g;
  function mask(t) { var n = 0; var out = t.replace(PHONE, function () { n++; return "●●●●"; });
    out = out.replace(/((?:项目)?联系人|技术负责人|评审专家(?:名单)?|专家名单)(\s*[|:：]\s*)([^\n|]{1,60})/g, function (m0, a, b) { n++; return a + b + "●●"; });
    return { text: out, masked: n }; }
  var MULT = { "亿元": 1e8, "亿": 1e8, "万元": 1e4, "万": 1e4, "元": 1, "million": 1e6, "m": 1e6, "billion": 1e9, "b": 1e9 };
  function kindOf(label) {
    if (/预算|最高限价|控制价|估算|estimated/i.test(label)) return "budget";
    if (/报价|投标/.test(label)) return "bid";
    if (/ceiling|上限|IDIQ|最高|潜在|potential|up to/i.test(label)) return "ceiling";
    return "award";
  }
  function amounts(t) {
    var out = [], m;
    var re = /(总中标金额|中标(?:（成交）|\(成交\))?金额|成交金额|合同金额|预算金额|采购预算|最高限价|投标报价|报价|中标价)[^0-9¥$\n]{0,14}(¥|\$)?\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*[（(]?\s*(亿元|万元|元|亿|万)?\s*[）)]?/g;
    while ((m = re.exec(t))) { var v = parseFloat(m[3].replace(/,/g, "")) * (MULT[m[4] || "元"] || 1); out.push({ label: m[1], kind: kindOf(m[1]), value: v, cur: m[2] === "$" ? "USD" : "CNY", raw: m[0].trim() }); }
    var re2 = /(人民币)?([零〇壹贰叁肆伍陆柒捌玖拾佰仟万亿]{3,}[元圆](?:[零〇壹贰叁肆伍陆柒捌玖][角分])*整?)/g;
    while ((m = re2.exec(t))) { var v2 = cnToNum(m[2]); if (v2) out.push({ label: "大写金额", kind: "award", value: v2, cur: "CNY", raw: m[0] }); }
    var re3 = /((?:ceiling|maximum|up to|potential(?: value)?|award(?:ed)?|contract value|obligated)[^$\n]{0,30})\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(million|billion|[MB]\b)?/gi;
    while ((m = re3.exec(t))) { var v3 = parseFloat(m[2].replace(/,/g, "")) * (m[3] ? MULT[m[3].toLowerCase()] : 1); out.push({ label: m[1].trim(), kind: kindOf(m[1]) === "award" && /ceiling|maximum|up to|potential/i.test(m[1]) ? "ceiling" : kindOf(m[1]), value: v3, cur: "USD", raw: m[0].trim() }); }
    return out;
  }
  function field(t, re) { var m = t.match(re); return m ? m[1].trim().replace(/[|｜]+$/, "").trim() : ""; }
  var QU = "台|套|个|件|架|辆|项|批|份|间|把|组|人天|许可|license|licenses|seats?";
  function items(t) {
    var out = [];
    // 表格行：同一行里有「数量」格和「单价」格，按「；」拆成多个标的
    t.split("\n").forEach(function (line) {
      if (line.indexOf("|") < 0) return;
      var cells = line.split("|").map(function (c) { return c.trim(); }).filter(Boolean);
      var qi = -1; cells.forEach(function (c, i) { if (new RegExp("^(\\d+(?:\\.\\d+)?(?:" + QU + ")[；;]?)+$").test(c.replace(/\s/g, ""))) qi = i; });
      if (qi < 0) return;
      var qs = cells[qi].split(/[；;]/).filter(Boolean);
      var names = (cells[qi - 3] || cells[1] || "").split(/[；;]/);
      var prices = (cells[qi + 1] || "").split(/[；;]/).map(function (x) { return parseFloat(x.replace(/[,¥\s元]/g, "")); });
      qs.forEach(function (q, i) { var mm = q.match(new RegExp("^(\\d+(?:\\.\\d+)?)(" + QU + ")")); if (!mm) return;
        out.push({ name: (names[i] || names[0] || "").trim(), qty: parseFloat(mm[1]), unit: mm[2], unitPrice: isFinite(prices[i]) && prices[i] > 0 ? prices[i] : null, from: "表格" }); });
    });
    if (out.length) return out;
    // 正文：「名称 + 数字 + 量词」
    var re = new RegExp("([\\u4e00-\\u9fa5A-Za-z（）()·\\-]{2,16}?)\\s*[：:x×]?\\s*(\\d+(?:\\.\\d+)?)\\s*(" + QU + ")", "g"), m;
    while ((m = re.exec(t))) { if (/金额|预算|日历|工作日|个月|年|期/.test(m[1])) continue; out.push({ name: m[1].replace(/^(含|包括|及|和|、|，)/, ""), qty: parseFloat(m[2]), unit: m[3], unitPrice: null, from: "正文" }); }
    return out;
  }
  function analyze(raw) {
    var mk = mask(norm(raw)), t = mk.text;
    var r = {
      project: field(t, /(?:采购项目名称|项目名称|Title)[\s|:：]*([^\n|]{4,80})/i),
      buyer: field(t, /(?:采购单位|采购人(?:名称)?|采购方|Agency|Department)[\s|:：]*([^\n|]{2,60})/i),
      winner: field(t, /(?:供应商名称|中标(?:（成交）)?供应商(?:名称)?|成交供应商|中标人|中标候选人(?:名称)?|第一中标候选人|Awardee|Contractor)[\s|:：]*([^\n|，,；;]{2,60})/i),
      period: field(t, /((?:合同签订后|自合同签订之日起)?\s*\d+\s*(?:个?日历日|日历天|工作日|个月|天)内?)/),
      amounts: amounts(t), items: items(t), masked: mk.masked, flags: [], unit: null, cleaned: t
    };
    var award = r.amounts.filter(function (a) { return a.kind === "award"; })[0];
    var main = award || r.amounts.filter(function (a) { return a.kind === "ceiling"; })[0] || r.amounts.filter(function (a) { return a.kind === "bid"; })[0] || r.amounts[0] || null;
    r.main = main;
    var F = function (lv, s) { r.flags.push({ level: lv, text: s }); };
    if (!main) F("warn", "没找到金额。公告可能只给了附件，金额要看附件。");
    if (main && main.kind === "budget") F("stop", "只有预算或最高限价，不是成交价。");
    if (main && main.kind === "ceiling") F("stop", "这是合同上限（IDIQ / 框架 / 潜在金额），不是实际支付。");
    if (/候选人/.test(t) && !/中标(?:（成交）)?结果|中标公告/.test(t)) F("warn", "候选人公示阶段，最终结果可能变。");
    if (/运营期|服务期|运维期|\d+\s*年/.test(t) && /建设期|运营|运维/.test(t)) F("warn", "金额覆盖多年（建设 + 运营/运维），换算成每年要除以年数。");
    if (/租赁|服务费|技术服务|设计服务/.test(t)) F("info", "服务类采购：金额是服务费，不是设备或产品价。");
    var kinds = r.items.length;
    if (main && kinds === 1 && r.items[0].qty > 0) {
      var it = r.items[0];
      r.unit = { value: it.unitPrice || main.value / it.qty, cur: main.cur, how: it.unitPrice ? "公告直接给出单价" : "整包 ÷ 数量（只有一类标的时才成立）", name: it.name, qty: it.qty, unit: it.unit };
      F("ok", "只有一类标的，单价可以算。");
    } else if (kinds > 1) {
      var priced = r.items.filter(function (i) { return i.unitPrice; });
      if (priced.length === kinds) F("ok", "公告逐项给了单价，按分项读，不要用总价除总数。");
      else F("stop", "有 " + kinds + " 类标的但没有逐项单价：总价 ÷ 总数量得到的不是任何一类产品的单价。");
    } else if (main) F("stop", "没有数量信息：这是整包金额，不能当单价。");
    if (mk.masked) F("info", "已遮盖 " + mk.masked + " 处电话或联系人姓名。");
    return r;
  }
  function fmtMoney(v, cur) {
    if (v == null) return "—";
    if (cur === "USD") return "$" + (v >= 1e6 ? (v / 1e6).toLocaleString("en-US", { maximumFractionDigits: 2 }) + "M" : v.toLocaleString("en-US"));
    if (v >= 1e8) return (v / 1e8).toLocaleString("zh-CN", { maximumFractionDigits: 4 }) + " 亿元";
    if (v >= 1e4) return (v / 1e4).toLocaleString("zh-CN", { maximumFractionDigits: 2 }) + " 万元";
    return v.toLocaleString("zh-CN") + " 元";
  }
  g.Procure = { analyze: analyze, cnToNum: cnToNum, mask: mask, fmtMoney: fmtMoney };
})(typeof window !== "undefined" ? window : globalThis);
