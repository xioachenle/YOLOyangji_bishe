const api = require('../../utils/api.js')
const { syncTab } = require('../../utils/tab.js')

Page({
  data: { user: null, initial: '禾', version: '', baseUrl: '' },
  onShow() {
    syncTab(this, 3)
    if (!api.getToken()) {
      wx.reLaunch({ url: '/pages/login/login' })
      return
    }
    this.setData({ version: getApp().globalData.version, baseUrl: api.baseUrl })
    const cached = api.getUser()
    if (cached) this.showUser(cached)
    this.load()
  },
  showUser(user) {
    const name = user.name || user.login || '禾'
    this.setData({ user, initial: name.slice(0, 1) })
  },
  async load() {
    try {
      const res = await api.request('/api/mp/me')
      api.setSession(api.getToken(), res.user)
      this.showUser(res.user)
    } catch (err) {
      // 401/停用由 api.js 统一跳转登录页；其他错误保留缓存信息展示
    }
  },
  go(e) {
    wx.navigateTo({ url: e.currentTarget.dataset.url })
  },
  logout() {
    wx.showModal({
      title: '退出登录',
      content: '确定退出当前账号吗？',
      success: res => {
        if (!res.confirm) return
        api.request('/api/mp/logout', { method: 'POST', data: {}, redirectOn401: false })
          .catch(() => {})
          .then(() => {
            api.clearSession()
            wx.reLaunch({ url: '/pages/login/login' })
          })
      }
    })
  }
})
