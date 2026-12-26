/* ==========================================================================
   青禾牧场 · 轻量 SVG 图表
   不依赖任何第三方图表库：折线、迷你走势、环形、雷达
   ========================================================================== */
(function () {
  'use strict';

  let uidCounter = 0;
  function uid() { uidCounter++; return 'ch' + uidCounter; }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  }
  function lerp(a, b, t) { return a + (b - a) * t; }

  function smoothD(pts) {
    if (!pts.length) return '';
    if (pts.length === 1) return 'M' + pts[0].x + ' ' + pts[0].y;
    if (pts.length === 2) return 'M' + pts[0].x + ' ' + pts[0].y + 'L' + pts[1].x + ' ' + pts[1].y;
    let d = 'M' + pts[0].x.toFixed(2) + ' ' + pts[0].y.toFixed(2);
    for (let i = 0; i < pts.length - 1; i++) {
      const p0 = pts[i - 1] || pts[i], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2] || p2;
      const c1x = p1.x + (p2.x - p0.x) / 6, c1y = p1.y + (p2.y - p0.y) / 6;
      const c2x = p2.x - (p3.x - p1.x) / 6, c2y = p2.y - (p3.y - p1.y) / 6;
      d += 'C' + c1x.toFixed(2) + ' ' + c1y.toFixed(2) + ',' + c2x.toFixed(2) + ' ' + c2y.toFixed(2) + ',' + p2.x.toFixed(2) + ' ' + p2.y.toFixed(2);
    }
    return d;
  }

  function niceNum(range, round) {
    const exp = Math.floor(Math.log10(range || 1));
    const frac = (range || 1) / Math.pow(10, exp);
    let nice;
    if (round) nice = frac < 1.5 ? 1 : frac < 3 ? 2 : frac < 7 ? 5 : 10;
    else nice = frac <= 1 ? 1 : frac <= 2 ? 2 : frac <= 5 ? 5 : 10;
    return nice * Math.pow(10, exp);
  }

  function niceDomain(min, max, ticks) {
    if (min === max) { min -= 1; max += 1; }
    const range = niceNum(max - min, false);
    const step = niceNum(range / Math.max(1, ticks), true);
    return { min: Math.floor(min / step) * step, max: Math.ceil(max / step) * step, step: step };
  }

  function fmtTick(v, step, digits) {
    if (digits !== undefined && digits !== null) return Number(v).toFixed(digits);
    if (step >= 1) return String(Math.round(v));
    const d = step >= 0.1 ? 1 : step >= 0.01 ? 2 : 3;
    return Number(v).toFixed(d);
  }

  function dispose(container) {
    if (container && container.__ro) { try { container.__ro.disconnect(); } catch (e) { /* noop */ } container.__ro = null; }
  }

  /* ------------------------------------------------------------------------
     折线 / 面积图
     cfg: { labels, series:[{name,color,values,area,dash,dots,marks}], height, yMin, yMax, yTicks,
            unit, digitsY, formatY, formatTooltip, xTickEvery, band:{min,max}, refLine:{value,label}, ariaLabel }
     ------------------------------------------------------------------------ */
  function line(container, cfg) {
    if (!container) return;
    dispose(container);
    let lastWidth = 0;

    function draw() {
      const W = Math.max(260, Math.round(container.clientWidth || 600));
      lastWidth = W;
      const H = cfg.height || 260;
      const labels = cfg.labels || [];
      const series = (cfg.series || []).filter(function (s) { return s.values && s.values.length; });
      const n = labels.length || Math.max.apply(null, series.map(function (s) { return s.values.length; }).concat([1]));
      const m = { l: 46, r: 16, t: 16, b: 30 };
      if (cfg.margin) { Object.keys(cfg.margin).forEach(function (k) { m[k] = cfg.margin[k]; }); }
      const pw = W - m.l - m.r, ph = H - m.t - m.b;
      const xAt = function (i) { return n <= 1 ? m.l + pw / 2 : m.l + (i / (n - 1)) * pw; };

      // y 值域
      let vals = [];
      series.forEach(function (s) { s.values.forEach(function (v) { if (v !== null && v !== undefined && isFinite(v)) vals.push(Number(v)); }); });
      if (cfg.band) { vals.push(cfg.band.min, cfg.band.max); }
      if (cfg.refLine) vals.push(cfg.refLine.value);
      if (!vals.length) vals = [0, 1];
      let mn = cfg.yMin !== undefined ? cfg.yMin : Math.min.apply(null, vals);
      let mx = cfg.yMax !== undefined ? cfg.yMax : Math.max.apply(null, vals);
      let dom;
      if (cfg.yMin !== undefined && cfg.yMax !== undefined) {
        dom = { min: cfg.yMin, max: cfg.yMax, step: (cfg.yMax - cfg.yMin) / (cfg.yTicks || 4) };
      } else {
        if (cfg.yMin !== undefined) mn = cfg.yMin;
        if (cfg.yMax !== undefined) mx = cfg.yMax;
        const pad = (mx - mn) * .08 || (mx === 0 ? 1 : Math.abs(mx) * .1);
        if (cfg.yMin === undefined) mn -= pad;
        if (cfg.yMax === undefined) mx += pad;
        dom = niceDomain(mn, mx, cfg.yTicks || 4);
        if (cfg.yMin !== undefined) dom.min = cfg.yMin;
        if (cfg.yMax !== undefined) dom.max = cfg.yMax;
      }
      const yMin = dom.min, yMax = dom.max, span = (yMax - yMin) || 1;
      const yAt = function (v) { return m.t + ph - ((v - yMin) / span) * ph; };
      const ticks = Math.max(2, cfg.yTicks || 4);
      const tickVals = [];
      for (let i = 0; i <= ticks; i++) tickVals.push(yMin + (span * i / ticks));

      let svg = '<svg viewBox="0 0 ' + W + ' ' + H + '" width="' + W + '" height="' + H + '" role="img" aria-label="' + esc(cfg.ariaLabel || '趋势图') + '" style="display:block;overflow:visible">';
      svg += '<defs>';
      series.forEach(function (s, si) {
        if (s.area) {
          const gid = uid();
          svg += '<linearGradient id="' + gid + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="' + s.color + '" stop-opacity=".24"/><stop offset="1" stop-color="' + s.color + '" stop-opacity="0"/></linearGradient>';
          s.__gid = gid;
        }
      });
      svg += '</defs>';

      // 阈值区间
      if (cfg.band) {
        const y1 = yAt(cfg.band.max), y2 = yAt(cfg.band.min);
        svg += '<rect x="' + m.l + '" y="' + y1 + '" width="' + pw + '" height="' + Math.max(0, y2 - y1) + '" fill="#6F9A5B" opacity=".09"/>';
        svg += '<line x1="' + m.l + '" x2="' + (m.l + pw) + '" y1="' + y1 + '" y2="' + y1 + '" stroke="#8FA77E" stroke-width="1" stroke-dasharray="4 4"/>';
        svg += '<line x1="' + m.l + '" x2="' + (m.l + pw) + '" y1="' + y2 + '" y2="' + y2 + '" stroke="#8FA77E" stroke-width="1" stroke-dasharray="4 4"/>';
        if (cfg.band.label) {
          svg += '<text x="' + (m.l + pw - 4) + '" y="' + (y1 - 5) + '" text-anchor="end" class="ch-tag">适宜区间 ' + esc(cfg.band.label) + '</text>';
        }
      }

      // 横向网格与 y 轴
      tickVals.forEach(function (v, i) {
        const y = yAt(v);
        svg += '<line x1="' + m.l + '" x2="' + (m.l + pw) + '" y1="' + y + '" y2="' + y + '" stroke="#E6DECE" stroke-width="1"' + (i === 0 ? '' : ' stroke-dasharray="2 5"') + '/>';
        const label = cfg.formatY ? cfg.formatY(v) : fmtTick(v, dom.step, cfg.digitsY);
        svg += '<text x="' + (m.l - 9) + '" y="' + (y + 3.5) + '" text-anchor="end" class="ch-axis">' + esc(label) + '</text>';
      });

      // x 轴与标签
      svg += '<line x1="' + m.l + '" x2="' + (m.l + pw) + '" y1="' + (m.t + ph) + '" y2="' + (m.t + ph) + '" stroke="#CFC5B1" stroke-width="1"/>';
      const every = cfg.xTickEvery || Math.max(1, Math.ceil(n / (W < 420 ? 4 : 8)));
      labels.forEach(function (lb, i) {
        if (i % every !== 0 && i !== n - 1) return;
        if (i === n - 1 && (n - 1) % every !== 0 && (n - 1) % every < every * .55) return;
        const x = xAt(i);
        const anchor = i === 0 ? 'start' : i === n - 1 ? 'end' : 'middle';
        const xx = i === 0 ? x - 2 : i === n - 1 ? x + 2 : x;
        svg += '<text x="' + xx + '" y="' + (H - 8) + '" text-anchor="' + anchor + '" class="ch-axis">' + esc(lb) + '</text>';
      });

      // 参考线
      if (cfg.refLine) {
        const ry = yAt(cfg.refLine.value);
        svg += '<line x1="' + m.l + '" x2="' + (m.l + pw) + '" y1="' + ry + '" y2="' + ry + '" stroke="#C58B2C" stroke-width="1.3" stroke-dasharray="6 4"/>';
        svg += '<text x="' + (m.l + 4) + '" y="' + (ry - 5) + '" class="ch-tag" fill="#9A6D24">' + esc(cfg.refLine.label || '') + '</text>';
      }

      // 数据系列
      series.forEach(function (s, si) {
        // 分段
        const segs = [];
        let cur = [];
        s.values.forEach(function (v, i) {
          if (v === null || v === undefined || !isFinite(v)) { if (cur.length) { segs.push(cur); cur = []; } return; }
          cur.push({ x: xAt(i), y: yAt(Number(v)), i: i, v: Number(v) });
        });
        if (cur.length) segs.push(cur);

        if (s.area) {
          segs.forEach(function (seg) {
            if (seg.length < 2) return;
            const d = smoothD(seg) + 'L' + seg[seg.length - 1].x.toFixed(2) + ' ' + (m.t + ph) + 'L' + seg[0].x.toFixed(2) + ' ' + (m.t + ph) + 'Z';
            svg += '<path d="' + d + '" fill="url(#' + s.__gid + ')" stroke="none"/>';
          });
        }
        segs.forEach(function (seg) {
          if (seg.length === 1) return;
          svg += '<path d="' + smoothD(seg) + '" fill="none" stroke="' + s.color + '" stroke-width="' + (s.width || 2.4) + '" stroke-linecap="round" stroke-linejoin="round"' + (s.dash ? ' stroke-dasharray="' + s.dash + '"' : '') + '/>';
        });
        // 点
        const showDots = s.dots !== undefined ? s.dots : n <= 16;
        segs.forEach(function (seg) {
          seg.forEach(function (p) {
            const marked = s.marks && s.marks[p.i];
            if (showDots || marked) {
              const col = marked || s.color;
              if (marked) {
                svg += '<circle cx="' + p.x + '" cy="' + p.y + '" r="6.5" fill="' + col + '" opacity=".16"/>';
              }
              svg += '<circle cx="' + p.x + '" cy="' + p.y + '" r="' + (marked ? 4.2 : (s.dotR || 3.1)) + '" fill="' + (marked ? col : '#FFFCF4') + '" stroke="' + col + '" stroke-width="2"/>';
            }
          });
        });
      });

      // hover 层
      svg += '<g class="ch-hover" style="display:none"><line class="ch-hover-line" y1="' + m.t + '" y2="' + (m.t + ph) + '" stroke="#8E836E" stroke-width="1" stroke-dasharray="3 3"/></g>';
      svg += '<rect class="ch-hit" x="' + m.l + '" y="' + m.t + '" width="' + pw + '" height="' + ph + '" fill="transparent" style="cursor:crosshair"/>';
      svg += '</svg><div class="chart-tip" hidden></div>';

      container.innerHTML = svg;
      const svgEl = container.querySelector('svg');
      const hit = svgEl.querySelector('.ch-hit');
      const hov = svgEl.querySelector('.ch-hover');
      const hovLine = svgEl.querySelector('.ch-hover-line');
      const tip = container.querySelector('.chart-tip');

      function onMove(ev) {
        const rect = svgEl.getBoundingClientRect();
        const scaleX = W / rect.width;
        const px = (ev.clientX - rect.left) * scaleX;
        let idx = n <= 1 ? 0 : Math.round(((px - m.l) / pw) * (n - 1));
        idx = Math.max(0, Math.min(n - 1, idx));
        const hx = xAt(idx);
        hov.style.display = '';
        hovLine.setAttribute('x1', hx);
        hovLine.setAttribute('x2', hx);
        let html = '<div class="tip-title">' + esc(labels[idx] !== undefined ? labels[idx] : ('第 ' + (idx + 1) + ' 项')) + '</div>';
        series.forEach(function (s) {
          const v = s.values[idx];
          if (v === null || v === undefined) return;
          const text = cfg.formatTooltip ? cfg.formatTooltip(v, s, idx) : (window.FarmData ? FarmData.fmtNum(v, cfg.tooltipDigits === undefined ? 0 : cfg.tooltipDigits) : v) + (cfg.unit || '');
          html += '<div class="tip-row"><i style="background:' + s.color + '"></i><span>' + esc(s.name) + '</span><b>' + esc(text) + '</b></div>';
        });
        tip.innerHTML = html;
        tip.hidden = false;
        const ratio = rect.width / W;
        const tipW = tip.offsetWidth || 150;
        let left = hx * ratio + 14;
        if (left + tipW > rect.width) left = hx * ratio - tipW - 14;
        tip.style.left = Math.max(4, left) + 'px';
        tip.style.top = Math.max(4, (ev.clientY - rect.top) - 18) + 'px';
      }
      function onLeave() { hov.style.display = 'none'; tip.hidden = true; }
      hit.addEventListener('pointermove', onMove);
      hit.addEventListener('pointerdown', onMove);
      hit.addEventListener('pointerleave', onLeave);
    }

    draw();
    if (window.ResizeObserver) {
      const ro = new ResizeObserver(function () {
        if (!container.isConnected) { try { ro.disconnect(); } catch (e) { /* noop */ } return; }
        const w = Math.round(container.clientWidth);
        if (Math.abs(w - lastWidth) > 4) draw();
      });
      ro.observe(container);
      container.__ro = ro;
    }
  }

  /* ------------------------------------------------------------------------
     迷你走势
     ------------------------------------------------------------------------ */
  function sparkline(values, color, opts) {
    opts = opts || {};
    const clean = (values || []).filter(function (v) { return v !== null && v !== undefined && isFinite(v); });
    const W = 132, H = 38;
    if (clean.length < 2) return '<svg class="spark" viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="none" aria-hidden="true"></svg>';
    const mn = Math.min.apply(null, clean), mx = Math.max.apply(null, clean);
    const span = (mx - mn) || 1;
    const pts = values.map(function (v, i) {
      if (v === null || v === undefined) return null;
      return { x: 2 + (i / (values.length - 1)) * (W - 6), y: H - 5 - ((v - mn) / span) * (H - 12) };
    }).filter(Boolean);
    const d = smoothD(pts);
    const area = d + 'L' + pts[pts.length - 1].x.toFixed(1) + ' ' + H + 'L' + pts[0].x.toFixed(1) + ' ' + H + 'Z';
    return '<svg class="spark" viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="none" aria-hidden="true">' +
      '<path d="' + area + '" fill="' + color + '" opacity=".11"/>' +
      '<path d="' + d + '" fill="none" stroke="' + color + '" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>' +
      '</svg>';
  }

  /* ------------------------------------------------------------------------
     环形图
     ------------------------------------------------------------------------ */
  function donut(container, cfg) {
    if (!container) return;
    dispose(container);
    function draw() {
      const segs = (cfg.segments || []).filter(function (s) { return s.value > 0; });
      const total = segs.reduce(function (a, s) { return a + s.value; }, 0);
      const R = 62, SW = 16, C = 2 * Math.PI * R;
      let offset = 0;
      let rings = '';
      if (!total) {
        rings += '<circle cx="90" cy="90" r="' + R + '" fill="none" stroke="#EAE2D2" stroke-width="' + SW + '"/>';
      } else {
        rings += '<circle cx="90" cy="90" r="' + R + '" fill="none" stroke="#EEE7D8" stroke-width="' + SW + '"/>';
        segs.forEach(function (s) {
          const len = (s.value / total) * C;
          const gap = segs.length > 1 ? Math.min(3, len * .15) : 0;
          rings += '<circle cx="90" cy="90" r="' + R + '" fill="none" stroke="' + s.color + '" stroke-width="' + SW + '" stroke-dasharray="' + Math.max(0, len - gap).toFixed(2) + ' ' + (C - Math.max(0, len - gap)).toFixed(2) + '" stroke-dashoffset="' + (-offset).toFixed(2) + '" stroke-linecap="butt"/>';
          offset += len;
        });
      }
      const size = Math.min(200, Math.max(164, Math.round(container.clientWidth || 184)));
      container.innerHTML = '<div class="donut-inner" style="width:' + size + 'px;height:' + size + 'px">' +
        '<svg viewBox="0 0 180 180" width="' + size + '" height="' + size + '" role="img" aria-label="' + esc(cfg.ariaLabel || '占比图') + '">' +
        '<g transform="rotate(-90 90 90)">' + rings + '</g></svg>' +
        '<div class="donut-center"><strong class="num">' + esc(cfg.centerValue) + '</strong><span>' + esc(cfg.centerLabel || '') + '</span></div>' +
        '</div>';
    }
    draw();
    if (window.ResizeObserver) {
      let lw = container.clientWidth;
      const ro = new ResizeObserver(function () {
        if (!container.isConnected) { try { ro.disconnect(); } catch (e) { /* noop */ } return; }
        const w = container.clientWidth;
        if (Math.abs(w - lw) > 20) { lw = w; draw(); }
      });
      ro.observe(container);
      container.__ro = ro;
    }
  }

  /* ------------------------------------------------------------------------
     雷达图
     ------------------------------------------------------------------------ */
  function radar(container, cfg) {
    if (!container) return;
    dispose(container);
    let lastW = 0;
    function draw() {
      const W = Math.max(240, Math.round(container.clientWidth || 360));
      lastW = W;
      const H = cfg.height || 270;
      const cx = W / 2, cy = H / 2 + 4;
      const R = Math.max(62, Math.min(W, H) * .30);
      const axes = cfg.axes || [];
      const max = cfg.max || 100;
      const color = cfg.color || '#2C6C4F';
      const n = axes.length || 4;
      const angle = function (i) { return -Math.PI / 2 + i * 2 * Math.PI / n; };
      const pt = function (i, r) { return [cx + Math.cos(angle(i)) * r, cy + Math.sin(angle(i)) * r]; };
      let svg = '<svg viewBox="0 0 ' + W + ' ' + H + '" width="' + W + '" height="' + H + '" role="img" aria-label="' + esc(cfg.ariaLabel || '维度雷达图') + '" style="display:block;overflow:visible">';
      // 网格
      [0.25, 0.5, 0.75, 1].forEach(function (t, idx) {
        const ps = [];
        for (let i = 0; i < n; i++) ps.push(pt(i, R * t).map(function (v) { return v.toFixed(1); }).join(','));
        svg += '<polygon points="' + ps.join(' ') + '" fill="' + (idx === 3 ? '#F3EDDF' : 'none') + '" stroke="#D6CCB8" stroke-width="1"' + (idx === 3 ? '' : ' stroke-dasharray="2 4"') + '/>';
      });
      // 轴线
      for (let i = 0; i < n; i++) {
        const p = pt(i, R);
        svg += '<line x1="' + cx + '" y1="' + cy + '" x2="' + p[0].toFixed(1) + '" y2="' + p[1].toFixed(1) + '" stroke="#D6CCB8" stroke-width="1"/>';
      }
      // 数值
      const vps = axes.map(function (a, i) {
        const v = Math.max(0, Math.min(max, a.value === null || a.value === undefined ? 0 : a.value));
        return pt(i, R * v / max);
      });
      svg += '<polygon points="' + vps.map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join(' ') + '" fill="' + color + '" fill-opacity=".2" stroke="' + color + '" stroke-width="2.2" stroke-linejoin="round"/>';
      vps.forEach(function (p, i) {
        const missing = axes[i].value === null || axes[i].value === undefined;
        svg += '<circle cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="4" fill="' + (missing ? '#FFFCF4' : color) + '" stroke="' + color + '" stroke-width="2"/>';
      });
      // 标签
      axes.forEach(function (a, i) {
        const ang = angle(i);
        const p = pt(i, R + 18);
        const cos = Math.cos(ang), sin = Math.sin(ang);
        const anchor = Math.abs(cos) < .25 ? 'middle' : cos > 0 ? 'start' : 'end';
        let y = p[1] + 4;
        if (sin < -.6) y = p[1] + 2;
        if (sin > .6) y = p[1] + 8;
        svg += '<text x="' + p[0].toFixed(1) + '" y="' + y.toFixed(1) + '" text-anchor="' + anchor + '" class="radar-label">' + esc(a.label) + '</text>';
        const sub = (a.value === null || a.value === undefined) ? '缺数据' : (window.FarmData ? FarmData.fmtNum(a.value, 1) : a.value) + (cfg.unit || '%');
        svg += '<text x="' + p[0].toFixed(1) + '" y="' + (y + 16).toFixed(1) + '" text-anchor="' + anchor + '" class="radar-sub">' + esc(sub) + (a.sub ? ' · 权重 ' + a.sub : '') + '</text>';
      });
      svg += '</svg>';
      container.innerHTML = svg;
    }
    draw();
    if (window.ResizeObserver) {
      const ro = new ResizeObserver(function () {
        if (!container.isConnected) { try { ro.disconnect(); } catch (e) { /* noop */ } return; }
        const w = Math.round(container.clientWidth);
        if (Math.abs(w - lastW) > 4) draw();
      });
      ro.observe(container);
      container.__ro = ro;
    }
  }

  window.Charts = { line: line, sparkline: sparkline, donut: donut, radar: radar, dispose: dispose };
})();
