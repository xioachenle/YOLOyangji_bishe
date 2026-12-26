const api = require('../../utils/api.js')
const fmt = require('../../utils/format.js')

const KINDS = [
  { key: '', label: '全部' },
  { key: 'image', label: '图片' },
  { key: 'video', label: '视频' },
  { key: 'camera', label: '摄像头' }
]

Page({
  data: {
    kinds: KINDS,
    kind: '',
    list: [],
    page: 1,
    total: 0,
    hasMore: false,
    loading: true,
    loadingMore: false,
    error: ''
  },
  onLoad(options) {
    if (options && options.kind === 'video') this.setData({ kind: 'video' })
  },
  onShow() {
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
    this.setData({ loading: !this.data.list.length, error: '' })
    await this.fetch(1, true)
    this.setData({ loading: false })
  },
  async fetch(page, replace) {
    try {
      const query = '?page=' + page + (this.data.kind ? '&kind=' + this.data.kind : '')
      const res = await api.request('/api/mp/records' + query)
      const items = (res.records || []).map(x => Object.assign({}, x, {
        thumbUrl: api.mediaUrl(x.thumb),
        alertTone: x.alert ? fmt.stateTone(x.alert.state) : 'muted'
      }))
      this.setData({
        list: replace ? items : this.data.list.concat(items),
        page: res.page,
        total: res.total,
        hasMore: !!res.has_more
      })
    } catch (err) {
      this.setData({ error: err.message || '加载失败' })
    }
  },
  setKind(e) {
    const kind = e.detail && e.detail.value !== undefined ? e.detail.value : (e.currentTarget.dataset.kind || '')
    if (kind === this.data.kind) return
    this.setData({ kind, list: [], loading: true, error: '' })
    this.fetch(1, true).then(() => this.setData({ loading: false }))
  },
  onReachBottom() {
    if (!this.data.hasMore || this.data.loadingMore) return
    this.setData({ loadingMore: true })
    this.fetch(this.data.page + 1, false).then(() => this.setData({ loadingMore: false }))
  },
  onItem(e) {
    wx.navigateTo({ url: '/pages/record/record?id=' + e.currentTarget.dataset.id })
  }
})
