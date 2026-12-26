/* 检测页（图片识别 / 视频巡检 / 实时监控）页内切换：不整页刷新，保留滚动位置，支持前进后退。 */
(() => {
  const SOFT = ['/images', '/videos', '/live', '/detect'];
  let busy = false;
  const targetPath = path => path === '/detect' ? '/images' : path;

  function setNav(url) {
    const target = targetPath(url.pathname);
    document.querySelectorAll('#userNav .tnav-link').forEach(a => {
      const u = new URL(a.href, location.href);
      if (!SOFT.includes(u.pathname)) return;
      const on = u.pathname === target;
      a.classList.toggle('on', on);
      if (on) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    });
  }

  async function load(url, push, keepY) {
    if (busy) return;
    busy = true;
    const y = typeof keepY === 'number' ? keepY : window.scrollY;
    document.body.classList.add('soft-loading');
    try {
      const res = await fetch(url.href, { headers: { 'X-Requested-With': 'fetch', 'Accept': 'text/html' }, credentials: 'same-origin' });
      const type = res.headers.get('content-type') || '';
      if (!res.ok || res.redirected || !type.includes('text/html')) throw new Error('unexpected response');
      const doc = new DOMParser().parseFromString(await res.text(), 'text/html');
      const next = doc.getElementById('main'), cur = document.getElementById('main');
      if (!next || !cur) throw new Error('missing main');
      if (push) {
        history.replaceState({ ...(history.state || {}), soft: true, scrollY: window.scrollY }, '');
        history.pushState({ soft: true }, '', url.href);
      } else if (url.href !== location.href) {
        history.replaceState({ ...(history.state || {}), soft: true }, '', url.href);
      }
      document.title = doc.title;
      const nextH = doc.querySelector('.usub .topbar-title h1'), curH = document.querySelector('.usub .topbar-title h1');
      if (nextH && curH) curH.textContent = nextH.textContent;
      const nextE = doc.querySelector('.usub .topbar-title .eyebrow'), curE = document.querySelector('.usub .topbar-title .eyebrow');
      if (nextE && curE) curE.textContent = nextE.textContent;
      cur.replaceWith(next);
      setNav(url);
      window.mountDetect?.();
      window.lucide?.createIcons();
      window.scrollTo(0, Math.max(0, y));
    } catch (e) {
      location.href = url.href;
    } finally {
      busy = false;
      document.body.classList.remove('soft-loading');
    }
  }

  document.addEventListener('click', ev => {
    if (ev.defaultPrevented || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    const a = ev.target.closest('a[data-softnav]');
    if (!a || a.target || a.hasAttribute('download')) return;
    const url = new URL(a.href, location.href);
    if (!SOFT.includes(url.pathname)) return;
    if (url.href === location.href) { ev.preventDefault(); return; }
    ev.preventDefault();
    load(url, true);
  });

  window.addEventListener('popstate', ev => {
    const url = new URL(location.href);
    if (!SOFT.includes(url.pathname)) return;
    const y = ev.state && typeof ev.state.scrollY === 'number' ? ev.state.scrollY : undefined;
    load(url, false, y);
  });
})();
