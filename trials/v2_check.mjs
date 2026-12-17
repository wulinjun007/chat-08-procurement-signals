// v2 页面与工具检查。用法：
//   node trials/v2_check.mjs <baseUrl> <out.json> [shotDir]
// 依赖：playwright-core、axe-core；可用 PLAYWRIGHT_CORE_DIR / AXE_PATH 指向已安装目录。
// 示例：PLAYWRIGHT_CORE_DIR=/tmp/procure-v2-test AXE_PATH=/tmp/procure-v2-test/node_modules/axe-core/axe.min.js node trials/v2_check.mjs http://127.0.0.1:4873/ trials/v2_result.json /tmp/procure-v2-test/shots3
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const base = process.argv[2] || "http://127.0.0.1:4873/";
const outFile = process.argv[3] || "v2_result.json";
const shotDir = process.argv[4];
const requireHere = createRequire(import.meta.url);

function loadModule(name) {
  const dir = process.env.PLAYWRIGHT_CORE_DIR;
  if (dir) {
    try { return createRequire(path.join(dir, "package.json"))(name); } catch (e) {}
  }
  return requireHere(name);
}

const { chromium } = loadModule("playwright-core");
const axePath = process.env.AXE_PATH || path.join(process.env.PLAYWRIGHT_CORE_DIR || "", "node_modules/axe-core/axe.min.js");
const chromeCandidates = [
  process.env.CHROME_PATH,
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  process.env.HOME + "/.cache/ms-playwright/chromium-1259/chrome-linux64/chrome",
].filter(Boolean);
const executablePath = chromeCandidates.find(p => fs.existsSync(p));
if (!executablePath) throw new Error("Chrome executable not found; set CHROME_PATH");

const browser = await chromium.launch({ executablePath, headless: true });
const checks = [];
const ok = (name, cond, detail = "") => checks.push({ name, ok: !!cond, detail: String(detail || "").slice(0, 400) });
const host = new URL(base).host;

async function open(w, h) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, acceptDownloads: true });
  const page = await ctx.newPage();
  const errs = [], ext = [], bad = [];
  page.on("pageerror", e => errs.push(e.message));
  page.on("console", m => { if (m.type() === "error") errs.push("console: " + m.text()); });
  page.on("request", q => {
    const u = new URL(q.url());
    if (!["data:", "blob:"].includes(u.protocol) && u.host !== host) ext.push(q.url());
  });
  page.on("response", r => {
    const u = new URL(r.url());
    if (r.status() >= 400 && u.host === host && !r.url().endsWith("favicon.ico")) bad.push(r.status() + " " + r.url());
  });
  await page.goto(base, { waitUntil: "load" });
  await page.waitForFunction(() => document.querySelectorAll("#l-body tr").length > 0);
  return { ctx, page, errs, ext, bad };
}

if (shotDir) fs.mkdirSync(shotDir, { recursive: true });

// ---------- 桌面端 1440 ----------
const A = await open(1440, 900);
const p = A.page;
const text = async sel => (await p.locator(sel).first().textContent()) || "";
const rowCount = () => p.locator("#l-body tr").count();

ok("首屏主标题与首屏拆账示例渲染", (await p.title()).includes("采购公告拆账台") && (await text("h1")).includes("先拆账") && (await p.locator(".audit-ticket").count()) === 1);
ok("SVG 行业分布图与证据条渲染", (await p.locator(".chart-svg .chart-dot").count()) >= 20 && (await p.locator(".verify-bar .v-bar").count()) === 29, (await p.locator(".chart-svg .chart-dot").count()) + " 个数据点");

const n0 = await rowCount();
ok("台账显示 29 条", n0 === 29, n0 + " 条");

// 示例 1：西工大
await p.locator(".smp").nth(0).click();
await p.locator(".voucher").waitFor();
let t = await text("#p-out");
ok("示例 1（西工大）：626.6 万元 + 两项分项单价 + 可拆", /626\.6 万元/.test(t) && /315 万元/.test(t) && /311\.6 万元/.test(t) && /按分项读/.test(t) && (await text(".seal")).includes("可拆"), t.slice(0, 120));

// 示例 2：职校预算
await p.locator(".smp").nth(1).click();
t = await text("#p-out");
ok("示例 2：判为预算并禁止总价除总数", /预算/.test(t) && /3 类标的/.test(t) && (await text(".seal")).includes("整包"));
ok("示例 2：不出现电话/联系人，供应商写「尚未定标」", !/88888888|王老师/.test(t) && /尚未定标/.test(t));

// 示例 3：IDIQ
await p.locator(".smp").nth(2).click();
t = await text("#p-out");
ok("示例 3（IDIQ）：识别为合同上限 $120.5M", /合同上限/.test(t) && /\$120\.5M/.test(t) && (await text(".seal")).includes("整包"));

// 示例 4：许可证
await p.locator(".smp").nth(3).click();
t = await text("#p-out");
ok("示例 4：大写金额 → 58.44 万元，单价 487 元", /58\.44 万元/.test(t) && /487 元/.test(t) && /单价/.test(t));

// 记入与持久化
await p.locator("#p-add").click();
await p.waitForTimeout(200);
ok("记入台账后多 1 条", (await rowCount()) === 30, (await rowCount()) + " 条");
await p.reload({ waitUntil: "load" });
await p.waitForFunction(() => document.querySelectorAll("#l-body tr").length > 0);
ok("刷新后本机记录保留", (await rowCount()) === 30, (await rowCount()) + " 条");

// 筛选
await p.selectOption("#l-ver", "原文核对");
ok("筛选「原文核对」只剩 1 条", (await rowCount()) === 1, (await rowCount()) + " 条");
await p.selectOption("#l-ver", "");
const pills = await p.$$eval("#l-body .p-no", els => els.map(e => e.textContent));
ok("预算和合同上限不标成「整包」", pills.includes("仅预算") && pills.includes("仅上限"), [...new Set(pills)].join(","));
await p.check("#l-unit");
const nu = await rowCount();
ok("「只看能算单价」筛出 4 条", nu === 4, nu + " 条");
await p.uncheck("#l-unit");
await p.selectOption("#l-ind", "汽车HMI");
const filtered = await rowCount();
const [dl] = await Promise.all([p.waitForEvent("download"), p.locator("#l-csv").click()]);
const csv = fs.readFileSync(await dl.path(), "utf8");
const csvRows = csv.trim().split("\n").length - 1;
ok("导出 CSV 行数与筛选一致", csvRows === filtered && filtered === 7, csvRows + " 行 / 页面 " + filtered + " 行");
await p.selectOption("#l-ind", "");
await p.locator("#l-clear").click();
ok("清空本机条目后回到 29 条", (await rowCount()) === 29, (await rowCount()) + " 条");

// 仓库筛选与展开
const visRepos = () => p.$$eval(".repo-item", els => els.filter(e => !e.hidden).length);
await p.locator('.filter-btn[data-filter="pass"]').click();
ok("仓库筛选「实测通过」= 3", (await visRepos()) === 3, await visRepos());
await p.locator('.filter-btn[data-filter="limited"]').click();
ok("仓库筛选「实测受限」= 1", (await visRepos()) === 1, await visRepos());
await p.locator('.filter-btn[data-filter="docs"]').click();
ok("仓库筛选「源码可见」= 16", (await visRepos()) === 16, await visRepos());
await p.locator('.filter-btn[data-filter="all"]').click();
ok("仓库筛选「全部」= 20", (await visRepos()) === 20, await visRepos());
await p.locator(".repo-item summary").first().click();
const opened = await p.locator(".repo-item").first().evaluate(el => el.open);
const riText = await p.locator(".repo-item .ri-body").first().textContent();
const ghHref = await p.locator(".repo-item .ri-meta a").first().getAttribute("href");
ok("仓库行可展开并链接到 GitHub", opened && /多次发布/.test(riText) && /^https:\/\/github\.com\//.test(ghHref || ""));

// 折叠明细
await p.locator("details.fold summary", { hasText: "五个行业汇总表" }).click();
const summaryRows = await p.locator(".sumt tbody tr").count();
ok("五个行业汇总表可展开（5 行）", summaryRows === 5, summaryRows + " 行");

// 图片与资源
const imgBad = await p.$$eval("img", els => els.filter(e => !e.complete || e.naturalWidth === 0).map(e => e.getAttribute("src")));
ok("图片全部加载成功（无损坏图片）", imgBad.length === 0, "坏图 " + imgBad.length + "；内联 SVG " + (await p.locator("svg").count()) + " 个");

// 展开所有 details，强制显示 reveal，跑 axe
await p.evaluate(() => {
  document.querySelectorAll("details").forEach(d => { d.open = true; });
  document.querySelectorAll(".reveal").forEach(e => e.classList.add("in-view"));
});
await p.waitForTimeout(1000);
const axeSrc = fs.readFileSync(axePath, "utf8");
await p.addScriptTag({ content: axeSrc });
const ax = await p.evaluate(async () => {
  const r = await axe.run(document, { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21aa"] } });
  return {
    violations: r.violations.map(v => ({ id: v.id, impact: v.impact, count: v.nodes.length, targets: v.nodes.slice(0, 4).map(n => n.target.join(" ") + " :: " + (n.failureSummary || "").slice(0, 180)) })),
    passes: r.passes.length,
  };
});
ok("axe（WCAG 2.1 AA）无违规", ax.violations.length === 0, ax.violations.length ? JSON.stringify(ax.violations).slice(0, 380) : "0 项违规，" + ax.passes + " 条规则通过");

const deskSize = await p.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth, document.documentElement.scrollHeight]);
ok("1440px 页面无横向溢出", deskSize[0] <= deskSize[1], "scrollWidth " + deskSize[0] + " / 视口 " + deskSize[1] + "，高度 " + deskSize[2]);
ok("1440px 页面脚本错误为 0", A.errs.length === 0, A.errs.join(" | ").slice(0, 200));
ok("对外请求为 0", A.ext.length === 0, A.ext.slice(0, 3).join(" "));
ok("没有 4xx/5xx 资源", A.bad.length === 0, A.bad.slice(0, 3).join(" "));

if (shotDir) {
  const fresh = await A.ctx.newPage();
  await fresh.setViewportSize({ width: 1440, height: 900 });
  await fresh.goto(base, { waitUntil: "load" });
  await fresh.waitForTimeout(1600);
  await fresh.screenshot({ path: path.join(shotDir, "desktop-hero.png") });
  await fresh.evaluate(() => document.querySelectorAll(".reveal").forEach(e => e.classList.add("in-view")));
  await fresh.waitForTimeout(1000);
  await fresh.screenshot({ path: path.join(shotDir, "desktop-full.png"), fullPage: true });
  for (const [name, sel] of [["desktop-overview", "#overview"], ["desktop-split", "#split"], ["desktop-tool", "#tool"], ["desktop-signals", "#signals"], ["desktop-ledger", "#ledger"], ["desktop-global", "#global"], ["desktop-method", "#method"], ["desktop-audit", "#audit"]]) {
    await fresh.locator(sel).first().scrollIntoViewIfNeeded();
    await fresh.waitForTimeout(200);
    await fresh.evaluate(() => window.scrollBy(0, -90));
    await fresh.waitForTimeout(150);
    await fresh.screenshot({ path: path.join(shotDir, name + ".png") });
  }
  await fresh.close();
}

// ---------- 移动端 390 ----------
A.ctx.close();
const B = await open(390, 844);
const m = B.page;
const m0 = await m.locator("#l-body tr").count();
ok("390px 台账显示 29 条", m0 === 29, m0 + " 条");
const msw = await m.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
ok("390px 页面无横向溢出", msw[0] <= msw[1], "scrollWidth " + msw[0] + " / 视口 " + msw[1]);
const menuVisible = await m.locator(".menu-toggle").isVisible();
await m.locator(".menu-toggle").click();
await m.waitForTimeout(150);
const menuOpen = await m.evaluate(() => {
  const h = document.querySelector("#site-header");
  const nav = document.querySelector("#primary-nav");
  return h.classList.contains("nav-open") && getComputedStyle(nav).display !== "none";
});
ok("390px 章节菜单可打开", menuVisible && menuOpen);
await m.locator('#primary-nav a[href="#ledger"]').click();
await m.waitForTimeout(450);
const menuClosed = await m.evaluate(() => !document.querySelector("#site-header").classList.contains("nav-open"));
ok("390px 点击章节后菜单收起", menuClosed);
await m.locator(".smp").nth(1).click();
const mt = await m.locator("#p-out").textContent();
ok("390px 拆账台示例 2 正常", /尚未定标/.test(mt || "") && (await m.locator(".seal").textContent()).includes("整包"));
const mbuyer = await m.locator("#l-bt .bar").count();
ok("390px 采购方类型分布渲染", mbuyer === 8, mbuyer + " 条");
ok("390px 页面脚本错误为 0", B.errs.length === 0, B.errs.join(" | ").slice(0, 200));
if (shotDir) {
  await m.goto(base, { waitUntil: "load" });
  await m.waitForTimeout(1500);
  await m.screenshot({ path: path.join(shotDir, "mobile-hero.png") });
  await m.evaluate(() => {
    document.querySelectorAll(".reveal").forEach(e => e.classList.add("in-view"));
    document.querySelectorAll("details").forEach(d => { if (d.classList.contains("fold")) d.open = false; });
  });
  await m.waitForTimeout(900);
  await m.screenshot({ path: path.join(shotDir, "mobile-full.png"), fullPage: true });
  for (const [name, sel] of [["mobile-tool", "#tool"], ["mobile-signals", "#signals"], ["mobile-ledger", "#ledger"], ["mobile-global", "#global"], ["mobile-audit", "#audit"]]) {
    await m.locator(sel).first().scrollIntoViewIfNeeded();
    await m.waitForTimeout(200);
    await m.screenshot({ path: path.join(shotDir, name + ".png") });
  }
}
B.ctx.close();
await browser.close();

const res = {
  at: new Date().toISOString(),
  base,
  passed: checks.filter(c => c.ok).length,
  total: checks.length,
  axe_violations: ax.violations.length,
  checks,
};
fs.writeFileSync(outFile, JSON.stringify(res, null, 1));
console.log(res.passed + "/" + res.total + " (axe " + ax.violations.length + ")");
for (const c of checks) console.log((c.ok ? "PASS" : "FAIL") + " " + c.name + (c.detail && !c.ok ? " :: " + c.detail : ""));
if (ax.violations.length) console.log("AXE:", JSON.stringify(ax.violations, null, 1).slice(0, 6000));
process.exit(res.passed === res.total ? 0 : 1);
