const api = require('../../utils/api.js')
const fmt = require('../../utils/format.js')
const { syncTab } = require('../../utils/tab.js')

Page({
  data: {
    loading: true,
    error: '',
    days: 7,
    daysStr: '7',
    dayItems: [{ key: '7', label: '7 天' }, { key: '14', label: '14 天' }, { key: '30', label: '30 天' }],
    data: null,
    view: { inspections: 0, total: 0, healthy: 0, sick: 0, alerts: 0, rate: '—', pending: 0, watching: 0 },
    trendSeries: [],
    deltaText: '',
    previousDelta: '',
    greeting: '',
    todayText: ''
  },
  onShow() {
    syncTab(this, 0)
    if (!api.getToken()) {
      wx.reLaunch({ url: '/pages/login/login' })
      return
    }
    this.setData({ greeting: fmt.greeting() })
    this.load()
  },
  onHide() { this.stopTween() },
  onUnload() { this.stopTween() },
  stopTween() {
    if (this._timer) clearInterval(this._timer)
    this._timer = null
  },
  onPullDownRefresh() {
    this.load().then(() => wx.stopPullDownRefresh())
  },
  refresh() { this.load() },
  setDays(e) {
    const raw = e.detail && e.detail.value !== undefined ? e.detail.value : e.currentTarget.dataset.days
    const days = Number(raw)
    if (days === this.data.days) return
    this.setData({ days, daysStr: String(days) })
    this.load()
  },
  async load() {
    this.setData({ error: '' })
    try {
      const data = await api.request('/api/mp/home?days=' + this.data.days)
      const cached = api.getUser() || {}
      api.setSession(api.getToken(), Object.assign({}, cached, data.user))
      this.apply(data)
    } catch (err) {
      this.setData({ error: err.message || '加载失败' })
    } finally {
      this.setData({ loading: false })
    }
  },
  apply(data) {
    const s = data.stats
    const diff = s.inspections - s.previous
    data.rateText = s.rate === null || s.rate === undefined ? '—' : s.rate + '%'
    data.deltaText = diff > 0 ? '较上期 +' + diff + ' 次' : diff < 0 ? '较上期 ' + diff + ' 次' : '与上期持平'
    data.issues = (data.issues || []).map(x => Object.assign({}, x, {
      stateTone: fmt.stateTone(x.state),
      thumbUrl: api.mediaUrl(x.thumb),
      levelTone: x.level === '严重' ? 'bad' : 'warn'
    }))
    data.rows = (data.rows || []).map(x => Object.assign({}, x, { thumbUrl: api.mediaUrl(x.thumb) }))
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(data.today || '')
    const todayText = m ? Number(m[2]) + '月' + Number(m[3]) + '日' : ''
    this.setData({
      data,
      todayText,
      rateText: data.rateText,
      deltaText: data.deltaText,
      previousDelta: diff === 0 ? '' : '（较上期 ' + (diff > 0 ? '+' + diff : diff) + ' 次）',
      trendSeries: [{ name: '巡检次数（次）', data: data.trend.counts }]
    })
    this.tween(s)
  },
  // 数字滚动：四项指标从 0 缓动到目标值（ease-out cubic）
  tween(s) {
    this.stopTween()
    const start = Date.now()
    const dur = 680
    const rate = s.rate === null || s.rate === undefined ? null : s.rate
    const run = () => {
      const t = Math.min(1, (Date.now() - start) / dur)
      const e = 1 - Math.pow(1 - t, 3)
      this.setData({
        view: {
          inspections: Math.round(s.inspections * e),
          total: Math.round(s.total * e),
          healthy: Math.round(s.healthy * e),
          sick: Math.round(s.sick * e),
          alerts: Math.round(s.alerts_open * e),
          rate: rate === null ? '—' : (rate * e).toFixed(1),
          pending: s.pending,
          watching: s.watching
        }
      })
      if (t >= 1) this.stopTween()
    }
    this._timer = setInterval(run, 30)
    run()
  },
  goDetect() { wx.switchTab({ url: '/pages/detect/detect' }) },
  goAlerts() { wx.switchTab({ url: '/pages/alerts/alerts' }) },
  goRecords() { wx.navigateTo({ url: '/pages/records/records' }) },
  goGrowth() { wx.navigateTo({ url: '/pages/growth/growth' }) },
  goEnv() { wx.navigateTo({ url: '/pages/environment/environment' }) },
  goBatches() { wx.navigateTo({ url: '/pages/batches/batches' }) },
  goNotices() { wx.navigateTo({ url: '/pages/notices/notices' }) },
  onIssue(e) {
    wx.navigateTo({ url: '/pages/alert/alert?id=' + e.currentTarget.dataset.id })
  },
  onRecord(e) {
    wx.navigateTo({ url: '/pages/record/record?id=' + e.currentTarget.dataset.id })
  }
})
