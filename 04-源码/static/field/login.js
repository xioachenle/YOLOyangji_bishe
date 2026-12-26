/* ==========================================================================
   青禾牧场 · 登录场景
   原创 SVG 牧场 + 点击撒谷子互动 + 木门开启过场
   ========================================================================== */
(function () {
  'use strict';

  const SVG_NS = 'http://www.w3.org/2000/svg';
  const $ = function (sel, root) { return (root || document).querySelector(sel); };
  const $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  const CHICKEN_META = {
    rooster: { h: 208, speed: 92, pitch: 8, off: [-118, 8] },
    hen1: { h: 140, speed: 118, pitch: 10, off: [28, 14] },
    hen2: { h: 140, speed: 108, pitch: 10, off: [116, -6] },
    chick1: { h: 58, speed: 178, pitch: 12, off: [-4, 28] },
    chick2: { h: 58, speed: 190, pitch: 12, off: [40, 34] },
    chick3: { h: 58, speed: 166, pitch: 12, off: [-44, 34] }
  };
  const BOUNDS = {
    rooster: [150, 645, 698, 806],
    hen1: [500, 900, 710, 818],
    hen2: [720, 882, 688, 770],
    chick1: [596, 900, 756, 840],
    chick2: [640, 932, 766, 844],
    chick3: [556, 892, 766, 844]
  };

  let rafId = 0;
  let timers = [];
  let sceneState = null;

  function clearTimers() { timers.forEach(function (t) { clearTimeout(t); }); timers = []; }
  function later(fn, ms) { const t = setTimeout(fn, ms); timers.push(t); return t; }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function rand(a, b) { return a + Math.random() * (b - a); }
  function reducedMotion() { return window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches; }

  function template() {
    return '' +
      '<div class="login-scene" id="loginScene">' +
        ART.loginScene() +
      '</div>' +

      '<header class="login-brand">' +
        '<span class="brand-mark">' + ART.brandMark(48) + '</span>' +
        '<div><strong>青禾牧场</strong><small>散养鸡生长状态健康监测系统</small></div>' +
      '</header>' +
      '<div class="login-edition">FIELD LOG · 散养鸡健康监测系统</div>' +

      '<div class="scene-tools">' +
        '<button class="feed-btn" id="feedBtn" type="button" aria-label="撒一把谷子，鸡群会跑过来啄食">' +
          '<span class="feed-ico">' + ART.icon('grain', 15) + '</span><span>撒一把谷子</span>' +
        '</button>' +
        '<span class="feed-count" id="feedCount" aria-live="polite">' + ART.icon('feather', 13) + '<span>已撒 <b>0</b> 把</span></span>' +
      '</div>' +
      '<div class="scene-hint">试试点击草地 <b>撒谷子</b>，看看谁先跑过来。</div>' +

      '<section class="login-card" id="loginCard" aria-labelledby="loginTitle">' +
        '<span class="card-tape" aria-hidden="true"></span>' +
        '<span class="card-pin" aria-hidden="true"></span>' +
        '<div class="login-card-head">' +
          '<span class="stamp">访客登记</span>' +
          '<span class="log-no">FIELD LOG · NO. 012</span>' +
        '</div>' +
        '<h1 id="loginTitle">入栏之前，<br>先<span class="scribble">登个记</span>。</h1>' +
        '<p class="login-lede">这里是青禾散养场的巡场登记簿。<br>写上名字和口令，院门就开。</p>' +
        '<form class="login-form" id="loginForm" method="post" novalidate>' +
          '<div class="login-field">' +
            '<label class="login-field-label" for="loginUser"><span>巡场人</span><em>账号</em></label>' +
            '<div class="login-input-wrap">' +
              '<span class="ico" data-icon="user" data-size="16" aria-hidden="true"></span>' +
              '<input class="login-input" id="loginUser" name="login" type="text" autocomplete="username" placeholder="输入账号，比如 demo" maxlength="32" spellcheck="false" aria-describedby="loginError">' +
            '</div>' +
          '</div>' +
          '<div class="login-field">' +
            '<label class="login-field-label" for="loginPass"><span>通行口令</span><em>密码</em></label>' +
            '<div class="login-input-wrap">' +
              '<span class="ico" data-icon="lock" data-size="16" aria-hidden="true"></span>' +
              '<input class="login-input" id="loginPass" name="password" type="password" autocomplete="current-password" placeholder="输入通行口令" maxlength="100" aria-describedby="loginError">' +
              '<button class="login-eye" id="togglePass" type="button" aria-label="显示口令" aria-pressed="false">' + ART.icon('eye', 17) + '</button>' +
            '</div>' +
          '</div>' +
          '<p class="login-error" id="loginError" role="alert"></p>' +
          '<button class="btn-entry" id="loginSubmit" type="submit">' +
            '<span id="loginSubmitText">推门进牧场</span>' +
            '<span class="arrow-disc">' + ART.icon('arrowRight', 17) + '</span>' +
          '</button>' +
          '<button class="btn-demo" id="demoLogin" type="button">' +
            '<span id="demo">没带账号？<b>先逛逛用户端</b></span>' + ART.icon('arrowRight', 14) +
          '</button>' +
        '</form>' +
        '<div class="login-card-foot">' +
          '<span>体验用户 <code>demo</code></span><i>·</i><span>口令 <code>demo123</code></span>' +
          '<button class="fill-demo" id="fillDemo" type="button">帮我填好</button>' +
        '</div>' +
        '<button class="admin-entry" id="adminLogin" type="button">平台管理员入口 →</button>' +
        '<div class="approved-stamp" id="approvedStamp" aria-hidden="true">核验通过<b>准许入栏</b></div>' +
      '</section>';
  }

  function initScene() {
    const svg = $('#loginScene svg');
    const grainLayer = svg.querySelector('.grain-layer');
    const chickens = $$('.chicken', svg).map(function (el) {
      const id = el.dataset.id;
      const meta = CHICKEN_META[id];
      const bounds = BOUNDS[id];
      const b = svg.querySelector('[data-cluck-for="' + id + '"]');
      return {
        id: id, el: el, meta: meta, bounds: bounds, bubble: b,
        x: Number(el.dataset.x), y: Number(el.dataset.y),
        scale: Number(el.dataset.scale), dir: Number(el.dataset.dir) || 1,
        homeX: Number(el.dataset.homeX), homeY: Number(el.dataset.homeY),
        range: Number(el.dataset.range) || 40,
        mode: 'idle', targetX: 0, targetY: 0, speed: meta.speed,
        nextWander: performance.now() + 1200 + Math.random() * 3000,
        peckUntil: 0, phase: Math.random() * 6.28, crowing: false,
        bubbleTimer: 0, bubbleText: ''
      };
    });
    const state = {
      svg: svg, grainLayer: grainLayer, chickens: chickens,
      feedCount: 0, feedUntil: 0, reduce: reducedMotion(), last: 0, running: true
    };

    function pickTarget(c, gx, gy, isFeed) {
      const b = c.bounds;
      const jx = rand(-16, 16), jy = rand(-6, 8);
      let tx = gx + c.meta.off[0] + jx;
      let ty = gy + c.meta.off[1] + jy;
      if (!isFeed) {
        tx = c.homeX + rand(-c.range, c.range);
        ty = c.homeY + rand(-c.range * .35, c.range * .35);
      }
      c.targetX = clamp(tx, b[0], b[1]);
      c.targetY = clamp(ty, b[2], b[3]);
      c.speed = c.meta.speed * (isFeed ? 1 : .5);
      c.mode = 'walk';
    }

    function cluck(c, text, duration) {
      if (!c.bubble) return;
      if (text) {
        const t = c.bubble.querySelector('text');
        if (t) t.textContent = text;
      }
      c.bubble.classList.add('is-on');
      clearTimeout(c.bubbleTimer);
      c.bubbleTimer = setTimeout(function () { c.bubble.classList.remove('is-on'); }, duration || 1400);
    }

    function spawnGrains(gx, gy, count, spreadX, spreadY) {
      const colors = ['#D9A441', '#C58B2C', '#E7C266', '#B47A25', '#EBD088'];
      for (let i = 0; i < count; i++) {
        const el = document.createElementNS(SVG_NS, 'ellipse');
        const rx = rand(2.8, 4.2), ry = rx * rand(.55, .72);
        const px = clamp(gx + rand(-spreadX, spreadX), 60, 1000);
        const py = clamp(gy + rand(-spreadY, spreadY), 665, 862);
        el.setAttribute('cx', 0); el.setAttribute('cy', 0);
        el.setAttribute('rx', rx.toFixed(1)); el.setAttribute('ry', ry.toFixed(1));
        el.setAttribute('fill', colors[Math.floor(Math.random() * colors.length)]);
        el.setAttribute('class', 'grain-pop');
        el.setAttribute('transform', 'translate(' + px.toFixed(1) + ' ' + py.toFixed(1) + ') rotate(' + rand(-50, 50).toFixed(0) + ')');
        el.style.animationDelay = (Math.random() * .14).toFixed(2) + 's';
        grainLayer.appendChild(el);
        setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 9500);
      }
    }

    function feedAt(gx, gy, grainCount) {
      const now = performance.now();
      state.feedUntil = now + 6200;
      spawnGrains(gx, gy, grainCount || 12, 26, 15);
      chickens.forEach(function (c) { pickTarget(c, gx, gy, true); });
      const rooster = chickens.find(function (c) { return c.id === 'rooster'; });
      if (rooster) cluck(rooster, '喔喔喔——', 1300);
    }

    function svgPoint(ev) {
      // 场景使用 preserveAspectRatio="xMidYMax slice"
      const rect = svg.getBoundingClientRect();
      const scale = Math.max(rect.width / 1440, rect.height / 900);
      const offX = (rect.width - 1440 * scale) / 2;
      const offY = rect.height - 900 * scale;
      return {
        x: (ev.clientX - rect.left - offX) / scale,
        y: (ev.clientY - rect.top - offY) / scale
      };
    }

    // 点击场景任意处撒谷子
    svg.addEventListener('pointerdown', function (ev) {
      if (ev.button !== undefined && ev.button !== 0) return;
      const pt = svgPoint(ev);
      if (pt.y < 590) {
        // 天空、屋顶位置不撒谷子，给一声公鸡打鸣作为回应
        const rooster = chickens.find(function (c) { return c.id === 'rooster'; });
        if (rooster) cluck(rooster, '喔喔喔——', 1000);
        return;
      }
      state.feedCount++;
      updateFeedCount();
      feedAt(pt.x, clamp(pt.y, 690, 842), 12);
    });

    function updateFeedCount() {
      const el = $('#feedCount');
      if (el) {
        const b = el.querySelector('b');
        if (b) b.textContent = state.feedCount;
      }
    }

    const feedBtn = $('#feedBtn');
    if (feedBtn) {
      feedBtn.addEventListener('click', function () {
        state.feedCount++;
        updateFeedCount();
        const cx = rand(480, 700), cy = rand(770, 815);
        feedAt(cx, cy, 24);
        chickens.forEach(function (c) {
          if (c.id.indexOf('hen') === 0 || c.id.indexOf('chick') === 0) {
            setTimeout(function () { cluck(c, c.id.indexOf('chick') === 0 ? '叽叽' : '咕咕咕', 1100); }, 500 + Math.random() * 600);
          }
        });
        feedBtn.blur();
      });
    }

    // 主循环
    let lastWanderFeedEnd = 0;
    function frame(now) {
      if (!state.running) return;
      const dt = Math.min(.05, (now - (state.last || now)) / 1000);
      state.last = now;
      const feeding = now < state.feedUntil;
      const returnHome = !feeding && lastWanderFeedEnd && now > lastWanderFeedEnd;
      chickens.forEach(function (c) {
        const dx = c.targetX - c.x, dy = c.targetY - c.y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        let bob = Math.sin(now * .0022 + c.phase) * .9;
        let angle = 0;
        if (c.mode === 'walk') {
          c.el.classList.remove('is-pecking');
          if (dist < 2.5) {
            c.mode = 'idle';
            c.peckUntil = now + 850 + Math.random() * 900;
            c.nextWander = now + 2200 + Math.random() * 3600;
            if (c.id !== 'rooster' && Math.random() < .28) cluck(c, c.id.indexOf('chick') === 0 ? '叽叽' : '咕咕咕', 900);
          } else {
            const step = Math.min(dist, c.speed * dt);
            c.x += dx / dist * step;
            c.y += dy / dist * step;
            if (Math.abs(dx) > 1.5) c.dir = dx > 0 ? 1 : -1;
            bob = -Math.abs(Math.sin(now * .011 + c.phase)) * (c.id === 'rooster' ? 3.4 : 4.6);
            // 走路时轻微前倾
            angle = Math.sin(now * .011 + c.phase) * 1.2;
          }
        } else {
          // 待机：啄食或发呆
          if (now < c.peckUntil) {
            c.el.classList.add('is-pecking');
            angle = c.meta.pitch + Math.sin(now * .019 + c.phase) * 4.5;
          } else {
            c.el.classList.remove('is-pecking');
            if (!state.reduce && now > c.nextWander) {
              if (feeding || now < state.feedUntil) {
                // 谷子还没吃完，就近再啄几口
                pickTarget(c, c.x + rand(-40, 40), c.homeY + rand(-8, 8), true);
                c.speed = c.meta.speed * .35;
                c.nextWander = now + 2200 + Math.random() * 2600;
              } else {
                pickTarget(c, c.homeX, c.homeY, Math.random() < .62);
                c.nextWander = now + 4200 + Math.random() * 5200;
              }
            }
          }
        }
        c.el.setAttribute('transform', 'translate(' + c.x.toFixed(2) + ' ' + (c.y + bob).toFixed(2) + ') scale(' + (c.scale * c.dir).toFixed(3) + ' ' + c.scale.toFixed(3) + ') rotate(' + angle.toFixed(2) + ')');
        if (c.bubble) {
          const h = c.meta.h * c.scale + 8;
          const extraX = c.id === 'rooster' ? -18 * c.dir : (c.id.indexOf('hen') === 0 ? 14 * c.dir : 6 * c.dir);
          c.bubble.setAttribute('transform', 'translate(' + (c.x + extraX).toFixed(1) + ' ' + (c.y - h).toFixed(1) + ')');
        }
      });
      if (feeding) lastWanderFeedEnd = 0;
      else if (state.feedUntil && now > state.feedUntil) lastWanderFeedEnd = now + 1500;
      rafId = requestAnimationFrame(frame);
    }

    // 始终驱动动画循环：即使系统开启“减少动态效果”，用户主动撒谷子时鸡群仍会走过来
    rafId = requestAnimationFrame(frame);

    return { state: state, cluck: cluck, feedAt: feedAt, chickens: chickens };
  }

  function showError(msg, wrong) {
    const err = $('#loginError');
    const input = $('#loginUser');
    if (err) err.textContent = msg || '';
    if (wrong) {
      const card = $('#loginCard');
      card.classList.remove('is-wrong');
      void card.offsetWidth;
      card.classList.add('is-wrong');
      clearTimeout(showError._t);
      showError._t = setTimeout(function () { card.classList.remove('is-wrong'); }, 520);
      if (sceneState) {
        const rooster = sceneState.chickens.find(function (c) { return c.id === 'rooster'; });
        if (rooster) sceneState.cluck(rooster, '口令不对呀', 1500);
      }
      const pass = $('#loginPass');
      if (pass) { pass.focus(); pass.select(); }
    } else if (input) input.focus();
  }

  async function doLogin() {
    const userEl = $('#loginUser'), passEl = $('#loginPass');
    if (!userEl || !passEl) return;
    const user = userEl.value.trim(), pass = passEl.value;
    if (!user) { showError('还没写巡场人的名字呢。', false); return; }
    if (!pass) { showError('通行口令还是空的，登记簿可不认。', true); return; }
    const button = $('#loginSubmit')
    if (button.disabled) return
    const form = $('#loginForm')
    if (signup && !form.reportValidity()) return
    const data = new FormData(form)
    data.set('csrf', $('meta[name=csrf]').content)
    button.disabled = true
    let response
    try {
      response = await fetch(location.pathname, {method:'POST',body:data,headers:{Accept:'application/json'}})
      if (response.ok && response.headers.get('content-type')?.includes('application/json')) {
        const body = await response.json()
        if (body.ok) { enterFarm(body.go); return }
      }
      const doc = new DOMParser().parseFromString(await response.text(), 'text/html')
      showError(doc.querySelector('.notice')?.textContent || '页面已过期，请刷新重试。',true)
    } catch {
      showError('无法连接本地服务，请检查启动窗口。',false)
    }
    button.disabled = false

  }

  function enterFarm(go) {
    const target = go || '/';
    const toConsole = target.indexOf('/admin') === 0;
    const card = $('#loginCard');
    const err = $('#loginError');
    if (err) err.innerHTML = '';
    if (card) card.classList.add('is-approved');
    const btnText = $('#loginSubmitText');
    if (btnText) btnText.textContent = toConsole ? '后台已开启——' : '院门开了——';
    $$('.login-input, .login-eye, #loginSubmit, #demoLogin, #fillDemo, #adminLogin, #feedBtn').forEach(function (el) { el.disabled = true; });

    if (sceneState) {
      const scene = sceneState;
      const rooster = scene.chickens.find(function (c) { return c.id === 'rooster'; });
      if (rooster) {
        rooster.el.classList.add('is-crowing');
        scene.cluck(rooster, '喔喔喔——', 1800);
        setTimeout(function () { rooster.el.classList.remove('is-crowing'); }, 1900);
      }
      scene.chickens.forEach(function (c) {
        if (c.id !== 'rooster') setTimeout(function () {
          if (sceneState === scene) scene.cluck(c, c.id.indexOf('chick') === 0 ? '叽叽' : '咕咕咕', 1100);
        }, 260 + Math.random() * 400);
      });
    }

    const finish = function () {
      // 停止登录场景的动画循环，避免退出登录页后仍在后台空转
      if (rafId) { cancelAnimationFrame(rafId); rafId = 0; }
      if (sceneState) { sceneState.state.running = false; sceneState = null; }
      clearTimers();
      const root = $('#loginRoot');
      if (root) { root.hidden = true; root.innerHTML = ''; document.body.classList.remove('no-scroll'); }
      location.replace(target);
    };

    if (reducedMotion()) { finish(); return; }

    // 两扇木门合上，再向两边打开，露出工作台
    const gate = document.createElement('div');
    gate.className = 'gate-fx';
    gate.id = 'gateFx';
    gate.setAttribute('aria-hidden', 'true');
    gate.innerHTML = '<div class="gate-door left"></div><div class="gate-door right"></div>' +
      '<div class="gate-seal"><small>' + (toConsole ? 'QINGHE PLATFORM · OPERATIONS' : 'QINGHE PASTURE · MORNING PATROL') + '</small><strong>' + (toConsole ? '进入管理后台' : '开栏，巡场去') + '</strong><small>' + (toConsole ? '用户行为 · 平台数据 · 活跃度' : '推门即入 · 今天也要好好照看鸡群') + '</small></div>';
    document.body.appendChild(gate);
    gate.getBoundingClientRect();
    gate.classList.add('is-on', 'is-closing');
    later(function () {
      gate.classList.add('is-opening');
      later(finish, 720);
    }, 430);
  }

  function bind() {
    const form = $('#loginForm');
    const userEl = $('#loginUser'), passEl = $('#loginPass');
    form.addEventListener('submit', function (ev) { ev.preventDefault(); doLogin(); });
    [userEl, passEl].forEach(function (el) {
      el.addEventListener('input', function () {
        const err = $('#loginError');
        if (err && err.textContent) err.innerHTML = '';
      });
    });
    const toggle = $('#togglePass');
    toggle.addEventListener('click', function () {
      const show = passEl.type === 'password';
      passEl.type = show ? 'text' : 'password';
      toggle.innerHTML = ART.icon(show ? 'eyeOff' : 'eye', 17);
      toggle.setAttribute('aria-label', show ? '隐藏口令' : '显示口令');
      toggle.setAttribute('aria-pressed', show ? 'true' : 'false');
      passEl.focus();
    });
    $('#fillDemo')?.addEventListener('click', function () {
      userEl.value = 'demo'; passEl.value = 'demo123';
      const err = $('#loginError'); if (err) err.innerHTML = '';
      const btn = $('#loginSubmit');
      btn.focus();
      btn.animate([{ transform: 'scale(1)' }, { transform: 'scale(.975)' }, { transform: 'scale(1)' }], { duration: 260, easing: 'ease-out' });
    });
    $('#demoLogin')?.addEventListener('click', function () {
      userEl.value='demo'; passEl.value='demo123'; doLogin()
    })
    $('#adminLogin')?.addEventListener('click', function () {
      userEl.value='admin'; passEl.value='admin123'; doLogin()
    })
  }

  const signup = location.pathname === '/register'
  function show() {
    clearTimers();
    if (rafId) { cancelAnimationFrame(rafId); rafId = 0; }
    const root = $('#loginRoot');
    if (!root) return;
    root.hidden = false;
    root.classList.remove('is-leaving');
    root.innerHTML = template();
    if (signup) {
      $('#loginTitle').textContent='登记新牧场'
      $('.login-lede').textContent='创建独立用户账号，使用检测功能并查看养殖手册；记录单独保存。'
      $('#loginSubmitText').textContent='注册并进入'
      $('#demoLogin').remove()
      $('.login-card-foot').remove()
      $('#adminLogin')?.remove()
      $('#loginPass').autocomplete='new-password'
      $('#loginPass').placeholder='请设置 8 至 100 位密码'
      $('#loginUser').placeholder='3 至 32 位账号'
      $('#loginForm').insertAdjacentHTML('afterbegin','<label class="login-field"><span class="login-field-label">养殖场名称</span><input name="farm" class="login-input" required maxlength="40" placeholder="输入养殖场名称"></label>')
    }
    const link=document.createElement('a')
    link.href=signup?'/login':'/register'
    link.className='account-switch'
    link.textContent=signup?'已有账号，返回登录':'首次使用？注册独立账号'
    $('#loginCard').append(link)
    document.body.classList.add('no-scroll');
    ART.hydrateIcons(root);
    sceneState = initScene();
    bind();
    const user = $('#loginUser');
    if (user) setTimeout(function () { try { user.focus({ preventScroll: true }); } catch (e) { /* noop */ } }, 350);
  }

  show();
  window.Login = { show: show, hide: function () { const r = $('#loginRoot'); if (r) r.hidden = true; } };
})();
