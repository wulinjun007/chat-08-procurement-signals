/* 采购公告拆账台 v2
   负责：导航与滚动进度 / 进入视口动效 / 首屏视差 / 拆账台 / 台账 / 仓库筛选 / 复制命令 */
(function () {
  'use strict';

  var P = window.Procure, L = window.LEDGER;
  var $ = function (s, el) { return (el || document).querySelector(s); };
  var $$ = function (s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); };
  var reduceMotion = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }

  var KIND = { award: '中标/成交', budget: '预算/限价', bid: '报价', ceiling: '合同上限' };
  var LV = { ok: '可用', warn: '注意', stop: '不能当单价', info: '说明' };
  var IND_CLASS = { '机器人': 'ind-robot', '汽车HMI': 'ind-hmi', '游戏': 'ind-game', '设计服务': 'ind-design', 'AI应用': 'ind-ai' };

  /* ---------- 导航 / 滚动进度 ---------- */
  var header = $('#site-header');
  var scrollBar = $('#scroll-bar');
  var scrollTicking = false;

  function updateScroll() {
    var doc = document.documentElement;
    var max = doc.scrollHeight - window.innerHeight;
    var ratio = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
    if (scrollBar) scrollBar.style.transform = 'scaleX(' + ratio.toFixed(4) + ')';
    if (header) header.classList.toggle('is-scrolled', window.scrollY > 24);
    scrollTicking = false;
  }
  window.addEventListener('scroll', function () {
    if (!scrollTicking) { scrollTicking = true; window.requestAnimationFrame(updateScroll); }
  }, { passive: true });
  updateScroll();

  var menuBtn = $('.menu-toggle');
  function closeMenu() {
    if (!header || !header.classList.contains('nav-open')) return;
    header.classList.remove('nav-open');
    if (menuBtn) {
      menuBtn.setAttribute('aria-expanded', 'false');
      menuBtn.setAttribute('aria-label', '打开章节导航');
    }
  }
  if (menuBtn && header) {
    menuBtn.addEventListener('click', function () {
      var open = !header.classList.contains('nav-open');
      header.classList.toggle('nav-open', open);
      menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
      menuBtn.setAttribute('aria-label', open ? '关闭章节导航' : '打开章节导航');
    });
    $$('.nav-links a').forEach(function (a) { a.addEventListener('click', closeMenu); });
    document.addEventListener('click', function (e) {
      if (header.classList.contains('nav-open') && !header.contains(e.target)) closeMenu();
    });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeMenu(); });
  }

  /* 当前章节高亮 */
  var navLinks = $$('.nav-links a[href^="#"]');
  var navMap = { overview: 'overview', split: 'tool', tool: 'tool', signals: 'signals', ledger: 'ledger', global: 'global', method: 'method', audit: 'audit' };
  var observedIds = ['overview', 'split', 'tool', 'signals', 'ledger', 'global', 'method', 'audit'];
  if ('IntersectionObserver' in window && navLinks.length) {
    var visibleSections = {};
    var navObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) { visibleSections[entry.target.id] = entry.isIntersecting; });
      var current = null;
      for (var i = 0; i < observedIds.length; i++) {
        if (visibleSections[observedIds[i]]) { current = observedIds[i]; break; }
      }
      if (!current) return;
      var target = '#' + navMap[current];
      navLinks.forEach(function (a) { a.classList.toggle('is-active', a.getAttribute('href') === target); });
    }, { rootMargin: '-36% 0px -54% 0px', threshold: 0 });
    observedIds.forEach(function (id) {
      var el = document.getElementById(id);
      if (el) navObserver.observe(el);
    });
  }

  /* ---------- 进入视口动效 ---------- */
  function initReveal() {
    var els = $$('.reveal');
    if (!els.length) return;
    if (!('IntersectionObserver' in window) || reduceMotion.matches) {
      els.forEach(function (el) { el.classList.add('in-view'); });
      return;
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('in-view');
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' });
    els.forEach(function (el) { io.observe(el); });
  }
  initReveal();

  /* ---------- 首屏轻微视差 ---------- */
  (function heroTilt() {
    var hero = $('#top'), inner = $('.hv-inner');
    if (!hero || !inner) return;
    var fine = window.matchMedia ? window.matchMedia('(hover: hover) and (pointer: fine)') : { matches: false };
    var raf = null, px = 0, py = 0;
    hero.addEventListener('pointermove', function (e) {
      if (!fine.matches || reduceMotion.matches) return;
      var r = hero.getBoundingClientRect();
      px = ((e.clientX - r.left) / r.width - 0.5) * 2;
      py = ((e.clientY - r.top) / r.height - 0.5) * 2;
      if (raf) return;
      raf = window.requestAnimationFrame(function () {
        inner.style.setProperty('--px', px.toFixed(3));
        inner.style.setProperty('--py', py.toFixed(3));
        raf = null;
      });
    });
    hero.addEventListener('pointerleave', function () {
      inner.style.setProperty('--px', '0');
      inner.style.setProperty('--py', '0');
    });
  })();

  /* ---------- 拆账台 ---------- */
  var STORE_KEY = 'procure-mine-v1';
  var mine = [];
  try {
    var stored = JSON.parse(localStorage.getItem(STORE_KEY) || '[]');
    mine = Array.isArray(stored) ? stored : [];
  } catch (e) { mine = []; }

  var box = $('#p-text'), out = $('#p-out'), sampleWrap = $('#p-samples');
  var cur = null;

  function setActiveSample(btn) {
    if (!sampleWrap) return;
    $$('.smp', sampleWrap).forEach(function (b) { b.classList.toggle('is-active', b === btn); });
  }

  function renderSamples() {
    if (!sampleWrap) return;
    (window.SAMPLES || []).forEach(function (s) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'smp';
      b.textContent = s.name;
      b.title = s.name;
      b.addEventListener('click', function () {
        box.value = s.text;
        setActiveSample(b);
        runTool();
      });
      sampleWrap.appendChild(b);
    });
  }

  function runTool() {
    if (!box || !out) return;
    var t = box.value.trim();
    if (!t) {
      cur = null;
      out.innerHTML = '<div class="empty-state">把公告正文或「主要标的信息」表格贴进左边，或点一个示例。</div>';
      return;
    }
    var a = P.analyze(t);
    cur = a;
    var m = a.main;
    var isStop = a.flags.some(function (f) { return f.level === 'stop'; });
    var winner = a.winner || (m && m.kind === 'budget' ? '尚未定标（预算阶段）' : '');

    var h = '<div class="voucher">';
    h += '<div class="vh"><div class="vh-title"><span>拆账结果</span><strong>性质 / 单价判断</strong></div><span class="seal ' + (isStop ? 's-stop' : 's-ok') + '">' + (isStop ? '整包' : '可拆') + '</span></div>';
    h += '<table class="kv"><tbody>';
    [['项目', a.project], ['采购方', a.buyer], ['供应商', winner], ['期限', a.period]].forEach(function (row) {
      h += '<tr><th>' + row[0] + '</th><td>' + (row[1] ? esc(row[1]) : '<span class="dim">未识别</span>') + '</td></tr>';
    });
    h += '<tr><th>主金额</th><td>' + (m
      ? '<b class="amt">' + esc(P.fmtMoney(m.value, m.cur)) + '</b> <span class="k k-' + m.kind + '">' + KIND[m.kind] + '</span>'
      : '<span class="dim">未识别</span>') + '</td></tr>';
    h += '</tbody></table>';

    if (a.amounts.length > 1) {
      h += '<p class="small" style="margin:8px 0 0">公告里一共识别到 ' + a.amounts.length + ' 处金额：</p><div class="amount-chips">';
      h += a.amounts.map(function (x) {
        return '<span class="amount-chip">' + esc(x.label) + ' ' + esc(P.fmtMoney(x.value, x.cur)) + '</span>';
      }).join('');
      h += '</div>';
    }

    if (a.items.length) {
      h += '<table class="items"><thead><tr><th>标的</th><th class="n">数量</th><th class="n">单价</th></tr></thead><tbody>';
      h += a.items.map(function (i) {
        return '<tr><td>' + esc(i.name || '（未识别名称）') + '</td><td class="n">' + i.qty + ' ' + esc(i.unit) + '</td><td class="n">'
          + (i.unitPrice ? esc(P.fmtMoney(i.unitPrice, m ? m.cur : 'CNY')) : '<span class="dim">公告没给</span>') + '</td></tr>';
      }).join('');
      h += '</tbody></table>';
    }

    if (a.unit) {
      h += '<p class="unit">单价：<b>' + esc(P.fmtMoney(a.unit.value, a.unit.cur)) + '</b> / ' + esc(a.unit.unit)
        + '<br><span class="small">' + esc(a.unit.how) + '</span></p>';
    }

    h += '<ul class="flags">' + a.flags.map(function (f) {
      return '<li class="f-' + f.level + '"><b>' + LV[f.level] + '</b><span>' + esc(f.text) + '</span></li>';
    }).join('') + '</ul>';
    h += '<div class="btns"><button type="button" id="p-add">记入我的台账</button></div>';
    h += '</div>';

    out.innerHTML = h;
    var addBtn = $('#p-add');
    if (addBtn) addBtn.addEventListener('click', addCurrent);
  }

  function addCurrent() {
    if (!cur || !cur.main) return;
    var m = cur.main;
    mine.push({
      id: 'M' + String(mine.length + 1).padStart(2, '0'),
      ind: $('#p-ind') ? $('#p-ind').value : '汽车HMI',
      region: m.cur === 'USD' ? 'US' : 'CN',
      btype: '（我粘贴的）',
      buyer: cur.buyer,
      project: cur.project || '（未识别）',
      winner: cur.winner,
      amount: m.value,
      cur: m.cur,
      stage: KIND[m.kind],
      items: cur.items.map(function (i) { return [i.name, i.qty, i.unit, i.unitPrice]; }),
      delivery: cur.period,
      verify: '我粘贴的公告',
      note: cur.flags.map(function (f) { return f.text; }).join(' '),
      unitOK: !!cur.unit || (cur.items.length > 1 && cur.items.every(function (i) { return i.unitPrice; }))
    });
    try { localStorage.setItem(STORE_KEY, JSON.stringify(mine)); } catch (e) {}
    drawLedger();
    var btn = $('#p-add');
    if (btn) { btn.textContent = '已记入 ✓'; btn.disabled = true; }
  }

  if (box && out && P) {
    renderSamples();
    if (window.SAMPLES && window.SAMPLES.length && !box.value.trim()) {
      box.value = window.SAMPLES[0].text;
      var firstSmp = $('.smp', sampleWrap);
      if (firstSmp) firstSmp.classList.add('is-active');
    }
    box.addEventListener('input', function () { setActiveSample(null); runTool(); });
    runTool();
  }

  /* ---------- 台账 ---------- */
  function calcUnitOK(items) {
    items = items || [];
    return (items.length === 1 && items[0][1] > 0) || (items.length > 1 && items.every(function (i) { return i[3]; }));
  }
  function rowsAll() {
    if (!L) return [];
    var base = L.rows.map(function (r) {
      var o = {};
      L.fields.forEach(function (f, i) { o[f] = r[i]; });
      o.unitOK = calcUnitOK(o.items);
      return o;
    });
    return base.concat(mine.map(function (r) {
      var o = {};
      for (var k in r) if (Object.prototype.hasOwnProperty.call(r, k)) o[k] = r[k];
      o.unitOK = typeof r.unitOK === 'boolean' ? r.unitOK : calcUnitOK(r.items);
      return o;
    }));
  }
  function vshort(v) {
    return /原文核对/.test(v) ? '原文核对' : /检索到/.test(v) ? '检索到标题' : /我粘贴/.test(v) ? '我粘贴的' : '未核验';
  }
  function vcls(v) {
    return /原文核对/.test(v) ? 'v-ok' : /检索到/.test(v) ? 'v-mid' : /我粘贴/.test(v) ? 'v-mine' : 'v-no';
  }
  function unitLabel(r) {
    if (r.unitOK) return '<span class="pill p-ok">可算</span>';
    var text = /预算|招标/.test(r.stage) ? '仅预算' : /上限/.test(r.stage) ? '仅上限' : '整包';
    return '<span class="pill p-no">' + text + '</span>';
  }
  function median(arr) {
    if (!arr.length) return null;
    arr = arr.slice().sort(function (a, b) { return a - b; });
    var k = arr.length >> 1;
    return arr.length % 2 ? arr[k] : (arr[k - 1] + arr[k]) / 2;
  }

  function drawLedger() {
    var body = $('#l-body');
    if (!body || !L) return;
    var ind = $('#l-ind') ? $('#l-ind').value : '';
    var reg = $('#l-reg') ? $('#l-reg').value : '';
    var ver = $('#l-ver') ? $('#l-ver').value : '';
    var only = $('#l-unit') ? $('#l-unit').checked : false;

    var rs = rowsAll().filter(function (r) {
      return (!ind || r.ind === ind) && (!reg || r.region === reg) && (!ver || vshort(r.verify) === ver) && (!only || r.unitOK);
    });

    body.innerHTML = rs.map(function (r) {
      var its = (r.items || []).map(function (i) {
        return esc(i[0]) + ' ×' + i[1] + esc(i[2]) + (i[3] ? '（' + esc(P.fmtMoney(i[3], r.cur)) + '）' : '');
      }).join('<br>');
      var indClass = IND_CLASS[r.ind] || '';
      return '<tr>'
        + '<td class="n">' + esc(r.id) + '</td>'
        + '<td><span class="ind-tag ' + indClass + '">' + esc(r.ind) + '</span></td>'
        + '<td class="cell-project"><b>' + esc(r.buyer) + '</b><span class="small">' + esc(r.project) + '</span></td>'
        + '<td>' + esc(r.winner) + '</td>'
        + '<td class="n cell-amount"><b>' + (r.amount == null ? '—' : esc(P.fmtMoney(r.amount, r.cur))) + '</b><span class="small">' + esc(r.stage) + '</span></td>'
        + '<td>' + (its || '<span class="dim">无分项</span>') + '</td>'
        + '<td>' + unitLabel(r) + '</td>'
        + '<td><span class="vs ' + vcls(r.verify) + '" title="' + esc(r.verify) + '">' + vshort(r.verify) + '</span></td>'
        + '<td class="cell-note small">' + esc(r.note) + '</td>'
        + '</tr>';
    }).join('') || '<tr><td colspan="9" class="dim">没有符合条件的记录</td></tr>';

    var cny = rs.filter(function (r) {
      return r.cur === 'CNY' && r.amount != null && !/预算|招标/.test(r.stage);
    }).map(function (r) { return r.amount; });
    var unitCount = rs.filter(function (r) { return r.unitOK; }).length;
    var verifiedCount = rs.filter(function (r) { return vshort(r.verify) === '原文核对'; }).length;
    var med = cny.length ? P.fmtMoney(median(cny), 'CNY') : '—';

    var sum = $('#l-sum');
    if (sum) {
      sum.textContent = '共 ' + rs.length + ' 条 · 能算单价 ' + unitCount + ' 条 · 人民币成交/候选整包中位数 ' + med + ' · 原文核对 ' + verifiedCount + ' 条';
    }
    var setText = function (id, text) { var el = $(id); if (el) el.textContent = text; };
    setText('#stat-count', String(rs.length));
    setText('#stat-unit', String(unitCount));
    setText('#stat-median', med);
    setText('#stat-verified', String(verifiedCount));

    var bt = {};
    rs.forEach(function (r) { bt[r.btype] = (bt[r.btype] || 0) + 1; });
    var keys = Object.keys(bt).sort(function (a, b) { return bt[b] - bt[a]; });
    var mx = Math.max.apply(null, keys.map(function (k) { return bt[k]; }).concat([1]));
    var btEl = $('#l-bt');
    if (btEl) {
      btEl.innerHTML = keys.map(function (k) {
        return '<div class="bar"><span>' + esc(k) + '</span><i style="width:' + (bt[k] / mx * 100).toFixed(1) + '%"></i><b>' + bt[k] + '</b></div>';
      }).join('');
    }
    window.__rows = rs;
  }

  if ($('#l-body')) {
    ['#l-ind', '#l-reg', '#l-ver', '#l-unit'].forEach(function (s) {
      var el = $(s);
      if (el) el.addEventListener('change', drawLedger);
    });
    var csvBtn = $('#l-csv');
    if (csvBtn) {
      csvBtn.addEventListener('click', function () {
        var cols = ['id', 'ind', 'region', 'btype', 'buyer', 'project', 'winner', 'amount', 'cur', 'stage', 'unitOK', 'verify', 'note'];
        var q = function (v) {
          v = v == null ? '' : String(v);
          return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v;
        };
        var csv = '\ufeff' + cols.join(',') + '\n' + (window.__rows || []).map(function (r) {
          return cols.map(function (c) { return q(r[c]); }).join(',');
        }).join('\n');
        var blobUrl = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
        var a = document.createElement('a');
        a.href = blobUrl;
        a.download = 'procurement-ledger.csv';
        document.body.appendChild(a);
        a.click();
        setTimeout(function () { a.remove(); URL.revokeObjectURL(blobUrl); }, 400);
      });
    }
    var clearBtn = $('#l-clear');
    if (clearBtn) {
      clearBtn.addEventListener('click', function () {
        mine = [];
        try { localStorage.removeItem(STORE_KEY); } catch (e) {}
        drawLedger();
      });
    }
    drawLedger();
  }

  /* ---------- 仓库筛选 ---------- */
  var filterBtns = $$('.filter-btn');
  if (filterBtns.length) {
    filterBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        var filter = btn.getAttribute('data-filter');
        filterBtns.forEach(function (b) {
          var on = b === btn;
          b.classList.toggle('is-active', on);
          b.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        $$('.repo-item').forEach(function (item) {
          item.hidden = !(filter === 'all' || item.getAttribute('data-status') === filter);
        });
      });
    });
  }

  /* ---------- 复制命令 ---------- */
  function fallbackCopy(text) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.top = '-1000px';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      var ok = document.execCommand('copy');
      ta.remove();
      return ok;
    } catch (e) { return false; }
  }
  $$('.copy-btn').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var target = document.getElementById(btn.getAttribute('data-copy'));
      var text = target ? (target.innerText || target.textContent || '') : '';
      var finish = function (ok) {
        btn.textContent = ok ? '已复制' : '复制失败';
        setTimeout(function () { btn.textContent = '复制'; }, 1600);
      };
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(function () { finish(true); }, function () { finish(fallbackCopy(text)); });
      } else {
        finish(fallbackCopy(text));
      }
    });
  });
})();
