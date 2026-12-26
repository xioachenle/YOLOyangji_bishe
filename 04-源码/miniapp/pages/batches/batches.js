const api = require('../../utils/api.js')
const fmt = require('../../utils/format.js')

Page({
  data: { loading: true, error: '', list: [] },
  onShow() {
    if (!api.getToken()) {
      wx.reLaunch({ url: '/pages/login/login' })
      return
    }
    this.load()
  },
  onPullDownRefresh() {
    this.load().then(() => wx.stopPullDownRefresh())
  },
  refresh() { this.load() },
  async load() {
    this.setData({ error: '' })
    try {
      const res = await api.request('/api/mp/batches')
      const list = (res.batches || []).map(b => {
        const score = b.score
        return Object.assign({}, b, {
          scoreText: score === null || score === undefined ? '—' : fmt.num(score, 1),
          scoreTone: score === null || score === undefined ? 'muted' : score >= 80 ? 'ok' : score >= 60 ? 'warn' : 'bad',
          rateText: b.rate === null || b.rate === undefined ? '—' : b.rate + '%',
          avgText: b.avg === null || b.avg === undefined ? '—' : fmt.num(b.avg, 1),
          tip: (b.tips && b.tips.length) ? b.tips[0] : ''
        })
      })
      this.setData({ list })
    } catch (err) {
      this.setData({ error: err.message || '加载失败' })
    } finally {
      this.setData({ loading: false })
    }
  },
  goGrowth(e) {
    wx.navigateTo({ url: '/pages/growth/growth?batch=' + e.currentTarget.dataset.id })
  },
  goDetect(e) {
    wx.setStorageSync('mp_detect_batch', Number(e.currentTarget.dataset.id))
    wx.switchTab({ url: '/pages/detect/detect' })
  }
})
