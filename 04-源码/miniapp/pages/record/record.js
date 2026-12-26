const api = require('../../utils/api.js')

function pct(v) {
  return v === null || v === undefined ? '' : Math.round(v * 100) + '%'
}

Page({
  data: {
    id: 0,
    loading: true,
    error: '',
    rec: null,
    view: 'result',
    mediaSrc: '',
    isVideo: false,
    canHandle: true,
    alertTone: 'muted',
    thresholdText: '',
    imgLoaded: false
  },
  onLoad(options) {
    this.setData({ id: Number((options && options.id) || 0) })
  },
  onShow() {
    if (!api.getToken()) {
      wx.reLaunch({ url: '/pages/login/login' })
      return
    }
    this.load()
  },
  refresh() { this.load() },
  async load() {
    if (!this.data.id) {
      this.setData({ loading: false, error: '缺少检测记录编号' })
      return
    }
    this.setData({ error: '' })
    try {
      const res = await api.request('/api/mp/record/' + this.data.id)
      const rec = res.record
      rec.objects = (rec.objects || []).map((o, i) => Object.assign({}, o, {
        idx: i + 1,
        confText: pct(o.confidence),
        detText: pct(o.det_conf),
        boxText: (o.box && o.box[0] !== null && o.box[0] !== undefined) ? o.box.map(v => Math.round(v)).join(', ') : '',
        tone: o.sick ? 'bad' : 'ok'
      }))
      const me = api.getUser() || {}
      const view = this.data.view
      const media = view === 'result' ? rec.result : rec.src
      const mediaSrc = api.mediaUrl(media)
      // 媒体地址不变时（例如从告警页返回后重新加载）保持已加载状态，避免图片停在透明状态
      const mediaChanged = mediaSrc !== this.data.mediaSrc
      this.setData({
        rec,
        isVideo: rec.kind === 'video',
        canHandle: me.can_handle !== false,
        alertTone: rec.alert ? ({ pending: 'warn', watch: 'sky', done: 'ok', false: 'muted' }[rec.alert.state] || 'muted') : 'muted',
        thresholdText: rec.threshold === null || rec.threshold === undefined ? '' : ' / ' + rec.threshold,
        mediaSrc,
        imgLoaded: mediaChanged ? false : this.data.imgLoaded
      })
    } catch (err) {
      this.setData({ error: err.message || '加载失败' })
    } finally {
      this.setData({ loading: false })
    }
  },
  switchView(e) {
    const rec = this.data.rec
    const view = e.currentTarget.dataset.view
    if (!rec || view === this.data.view) return
    this.setData({ view, imgLoaded: false, mediaSrc: api.mediaUrl(view === 'result' ? rec.result : rec.src) })
  },
  onMediaLoad() { this.setData({ imgLoaded: true }) },
  previewImage() {
    if (this.data.mediaSrc && !this.data.isVideo) wx.previewImage({ urls: [this.data.mediaSrc] })
  },
  goAlert() {
    if (this.data.rec && this.data.rec.alert) wx.navigateTo({ url: '/pages/alert/alert?id=' + this.data.rec.alert.id })
  }
})
