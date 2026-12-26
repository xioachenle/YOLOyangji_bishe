const api = require('../../utils/api.js')

Page({
  data: { loading: true, error: '', list: [], marking: 0 },
  onShow() {
    if (!api.getToken()) {
      wx.reLaunch({ url: '/pages/login/login' })
      return
    }
    this.load()
  },
  refresh() { this.load() },
  async load() {
    this.setData({ error: '' })
    try {
      const res = await api.request('/api/mp/notices')
      const list = (res.notices || []).map(n => Object.assign({}, n, {
        levelTone: n.level === 'warn' ? 'bad' : n.level === 'tip' ? 'ochre' : 'sky',
        created: (n.created || '').slice(0, 10)
      }))
      this.setData({ list })
    } catch (err) {
      this.setData({ error: err.message || '加载失败' })
    } finally {
      this.setData({ loading: false })
    }
  },
  async mark(e) {
    const id = Number(e.currentTarget.dataset.id)
    if (this.data.marking) return
    this.setData({ marking: id })
    try {
      await api.request('/api/mp/notices/' + id + '/read', { method: 'POST', data: {} })
      const list = this.data.list.map(n => n.id === id ? Object.assign({}, n, { read: true }) : n)
      this.setData({ list })
      wx.showToast({ title: '已标记为已知晓', icon: 'success' })
    } catch (err) {
      wx.showToast({ title: err.message || '操作失败', icon: 'none' })
    } finally {
      this.setData({ marking: 0 })
    }
  }
})
