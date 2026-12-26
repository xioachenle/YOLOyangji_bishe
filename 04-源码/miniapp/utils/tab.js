// 同步自定义底部导航的选中项（仅 tab 页面调用；非 tab 页面或自动化环境里安全跳过）。
function syncTab(page, index) {
  if (typeof page.getTabBar !== 'function') return
  const bar = page.getTabBar()
  if (bar && typeof bar.setData === 'function') bar.setData({ selected: index })
}

module.exports = { syncTab }
