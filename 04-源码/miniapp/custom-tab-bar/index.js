// 自定义底部导航（app.json tabBar.custom = true）。
// 选中态由各 tab 页面在 onShow 中通过 utils/tab.js 的 syncTab(page, index) 同步。
const TABS = [
  { path: '/pages/overview/overview', text: '总览', icon: 'home' },
  { path: '/pages/detect/detect', text: '检测', icon: 'scan' },
  { path: '/pages/alerts/alerts', text: '告警', icon: 'bell' },
  { path: '/pages/mine/mine', text: '我的', icon: 'user' }
]

Component({
  data: {
    selected: 0,
    list: TABS
  },
  methods: {
    switchTab(e) {
      const index = Number(e.currentTarget.dataset.index)
      const path = e.currentTarget.dataset.path
      if (index === this.data.selected) return
      this.setData({ selected: index })
      wx.switchTab({ url: path })
    }
  }
})
