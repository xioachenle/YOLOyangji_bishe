const api = require('../../utils/api.js')
const fmt = require('../../utils/format.js')
const { syncTab } = require('../../utils/tab.js')

Page({
  data: {
    state: '',
    tabs: [{ key: '', label: '全部', n: 0 }],
    list: [],
    page: 1,
    hasMore: false,
    loading: true,
    loadingMore: false,
    error: ''
  },
  onShow() {
    syncTab(this, 2)
    if (!api.getToken()) {
      wx.reLaunch({ url: '/pages/login/login' })
      return
    }
    this.reload()
  },
  onPullDownRefresh() {
    this.reload().then(() => wx.stopPullDownRefresh())
  },
  refresh() { this.reload() },
  async reload() {
    if (!this.data.list.length) this.setData({ loading: true })
    this.setData({ error: '' })
    await this.fetch(1, true)
    this.setData({ loading: false })
  },
  async fetch(page, replace) {
    try {
      const res = await api.request('/api/mp/alerts?page=' + page + (this.data.state ? '&state=' + this.data.state : ''))
      const items = (res.alerts || []).map(x => Object.assign({}, x, {
        thumbUrl: api.mediaUrl(x.thumb),
        tone: fmt.stateTone(x.state),
        levelTone: x.level === '严重' ? 'bad' : 'warn'
      }))
      const counts = res.counts || {}
      const tabs = [{ key: '', label: '全部', n: counts.all || 0 }].concat((res.states || []).map(s => ({
        key: s.key, label: s.label, n: counts[s.key] || 0
      })))
      this.setData({
        list: replace ? items : this.data.list.concat(items),
        tabs,
        page: res.page,
        hasMore: !!res.has_more
      })
    } catch (err) {
      this.setData({ error: err.message || '加载失败' })
    }
  },
  setState(e) {
    const state = e.detail && e.detail.value !== undefined ? e.detail.value : (e.currentTarget.dataset.state || '')
    if (state === this.data.state) return
    this.setData({ state, list: [], loading: true, error: '' })
    this.fetch(1, true).then(() => this.setData({ loading: false }))
  },
  onReachBottom() {
    if (!this.data.hasMore || this.data.loadingMore) return
    this.setData({ loadingMore: true })
    this.fetch(this.data.page + 1, false).then(() => this.setData({ loadingMore: false }))
  },
  onItem(e) {
    wx.navigateTo({ url: '/pages/alert/alert?id=' + e.currentTarget.dataset.id })
  }
})
