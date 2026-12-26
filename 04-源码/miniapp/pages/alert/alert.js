const api = require('../../utils/api.js')
const fmt = require('../../utils/format.js')

Page({
  data: {
    id: 0,
    loading: true,
    error: '',
    alert: null,
    today: '',
    tone: 'muted',
    imageUrl: '',
    canHandle: false,
    action: '',
    note: '',
    due: '',
    submitting: false,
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
      this.setData({ loading: false, error: '缺少告警编号' })
      return
    }
    this.setData({ error: '' })
    try {
      const res = await api.request('/api/mp/alert/' + this.data.id)
      this.apply(res.alert, res.today, res.can_handle)
    } catch (err) {
      this.setData({ error: err.message || '加载失败' })
    } finally {
      this.setData({ loading: false })
    }
  },
  apply(alert, today, canHandle) {
    const eventsView = (alert.events || []).slice().reverse().map(e => Object.assign({}, e, {
      dueText: e.due ? '计划复查 ' + e.due : ''
    }))
    alert.eventsView = eventsView
    const actions = alert.actions || []
    let action = this.data.action
    if (!actions.some(a => a.action === action)) action = actions.length ? actions[0].action : ''
    const imageUrl = api.mediaUrl(alert.result)
    // 图片地址不变时（例如提交处置后刷新同一条告警）保持已加载状态，避免重复淡入
    const imageChanged = imageUrl !== this.data.imageUrl
    this.setData({
      alert,
      today: today || fmt.today(),
      canHandle: !!canHandle,
      tone: fmt.stateTone(alert.state),
      imageUrl,
      imgLoaded: imageChanged ? false : this.data.imgLoaded,
      action
    })
  },
  onMediaLoad() { this.setData({ imgLoaded: true }) },
  pickAction(e) {
    this.setData({ action: e.currentTarget.dataset.action })
  },
  onNote(e) { this.setData({ note: e.detail.value }) },
  onDue(e) { this.setData({ due: e.detail.value }) },
  clearDue() { this.setData({ due: '' }) },
  previewImage() {
    if (this.data.imageUrl) wx.previewImage({ urls: [this.data.imageUrl] })
  },
  goRecord() {
    if (this.data.alert) wx.navigateTo({ url: '/pages/record/record?id=' + this.data.alert.record_id })
  },
  async submit() {
    const alert = this.data.alert
    if (this.data.submitting || !alert || !this.data.action) return
    const note = (this.data.note || '').trim()
    if (!note) {
      wx.showToast({ title: '请填写处置说明', icon: 'none' })
      return
    }
    this.setData({ submitting: true })
    try {
      const payload = { action: this.data.action, note, revision: alert.revision }
      if ((this.data.action === 'confirm' || this.data.action === 'note') && this.data.due) payload.due = this.data.due
      const res = await api.request('/api/mp/alert/' + alert.id, { method: 'POST', data: payload })
      this.setData({ note: '', due: '' })
      this.apply(res.alert, this.data.today, this.data.canHandle)
      wx.showToast({ title: '已保存处置记录', icon: 'success' })
    } catch (err) {
      wx.showModal({ title: '提交失败', content: err.message || '请稍后重试', showCancel: false })
      if ((err.message || '').indexOf('刷新') >= 0) this.load()
    } finally {
      this.setData({ submitting: false })
    }
  }
})
