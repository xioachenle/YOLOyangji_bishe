/* 养殖手册：分类与文章切换改为页内局部更新，保留当前滚动位置，不再整页刷新跳回顶部。 */
(() => {
  const path = location.pathname;
  if (path !== '/handbook') return;
  let busy = false;

  function replaceLayout(html, url, push, keepY) {
    const doc = new DOMParser().parseFromString(html, 'text/html');
    const next = doc.querySelector('.guide-layout');
    const cur = document.querySelector('.guide-layout');
    if (!next || !cur) throw new Error('handbook layout missing');
    const y = typeof keepY === 'number' ? keepY : window.scrollY;
    if (push) {
      history.replaceState({ ...(history.state || {}), handbook: true, scrollY: window.scrollY }, '');
      history.pushState({ handbook: true }, '', url.href);
    } else if (url.href !== location.href) {
      history.replaceState({ ...(history.state || {}), handbook: true }, '', url.href);
    }
    cur.replaceWith(next);
    window.lucide?.createIcons();
    window.scrollTo(0, Math.max(0, y));
  }

  async function load(url, push, keepY) {
    if (busy) return;
    busy = true;
    const cur = document.querySelector('.guide-layout');
    cur?.classList.add('is-loading');
    cur?.setAttribute('aria-busy', 'true');
    try {
      const res = await fetch(url.href, {
        headers: { 'X-Requested-With': 'fetch', 'Accept': 'text/html' },
        credentials: 'same-origin'
      });
      const type = res.headers.get('content-type') || '';
      if (!res.ok || res.redirected || !type.includes('text/html')) throw new Error('unexpected response');
      replaceLayout(await res.text(), url, push, keepY);
    } catch (e) {
      // 页面已被替换或出现异常时退回普通跳转，保证内容可达。
      if (document.querySelector('.guide-layout.is-loading')) location.href = url.href;
    } finally {
      busy = false;
      const now = document.querySelector('.guide-layout');
      now?.classList.remove('is-loading');
      now?.removeAttribute('aria-busy');
    }
  }

  /* 确认平台提醒：原位更新为“已读”，不整页跳转到 #notices，保留当前滚动位置。 */
  async function acknowledge(form) {
    if (form.dataset.busy) return;
    const button = form.querySelector('button');
    const card = form.closest('.guide-notice');
    const foot = form.closest('.gn-foot');
    const id = card?.dataset.notice;
    const x = window.scrollX, y = window.scrollY;
    form.dataset.busy = '1';
    if (button) { button.disabled = true; button.textContent = '正在标记…'; }
    try {
      const data = new FormData(form);
      if (!data.get('csrf')) data.set('csrf', document.querySelector('meta[name=csrf]')?.content || '');
      const res = await fetch(form.action, {
        method: 'POST', body: data, credentials: 'same-origin',
        headers: { 'X-Requested-With': 'fetch', 'Accept': 'text/html' }
      });
      const type = res.headers.get('content-type') || '';
      if (!res.ok || !type.includes('text/html')) throw new Error('unexpected response');
      const doc = new DOMParser().parseFromString(await res.text(), 'text/html');
      const nextFoot = id && doc.querySelector(`.guide-notice[data-notice="${id}"] .gn-foot`);
      if (!foot || !nextFoot) throw new Error('notice state missing');
      foot.innerHTML = nextFoot.innerHTML;
      window.lucide?.createIcons();
      try { window.scrollTo({ top: y, left: x, behavior: 'instant' }); } catch (e) { window.scrollTo(x, y); }
      foot.tabIndex = -1;
      foot.focus({ preventScroll: true });
    } catch (e) {
      delete form.dataset.busy;
      if (button) button.disabled = false;
      form.submit(); // 异常时退回普通提交，保证仍能标记已读
    }
  }

  document.addEventListener('submit', ev => {
    const form = ev.target.closest('.guide-notice form[action]');
    if (!form) return;
    ev.preventDefault();
    acknowledge(form);
  });

  document.addEventListener('click', ev => {
    if (ev.defaultPrevented || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    const a = ev.target.closest('a[href]');
    if (!a || a.target || a.hasAttribute('download')) return;
    const work = document.querySelector('.work');
    if (!work || !work.contains(a)) return;
    const url = new URL(a.href, location.href);
    if (url.pathname !== '/handbook' || !url.search) return; // 仅处理分类 / 文章切换链接
    if (url.href === location.href) { ev.preventDefault(); return; }
    ev.preventDefault();
    load(url, true);
  });

  window.addEventListener('popstate', ev => {
    if (location.pathname !== '/handbook') return;
    const y = ev.state && typeof ev.state.scrollY === 'number' ? ev.state.scrollY : undefined;
    load(new URL(location.href), false, y);
  });
})();
