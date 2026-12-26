const api = require('../../utils/api.js')
const fmt = require('../../utils/format.js')

const COLORS = { '抽样均重 (g)': '#285B45', '短期预测 (g)': '#D49A3A', '目标均重 (g)': '#C75B38' }

Page({
  data: {
    loading: true,
    error: '',
    areas: [],
    areaNames: [],
    batchIndex: 0,
    batchId: 0,
    batch: null,
    rows: [],
    chartLabels: [],
    chartSeries: [],
    goal: 0,
    minGain: 0,
    review: null,
    hasFit: false,
    pred: null,
    stats: { avgText: '—', gainText: '—' },
    formOpen: false,
    formDay: '',
    formWeights: '',
    formNote: '',
    submitting: false,
    minDay: '',
    today: ''
  },
  onLoad(options) {
    if (options && options.batch) this.setData({ batchId: Number(options.batch) || 0 })
    this.setData({ formDay: fmt.today(), today: fmt.today() })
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
    this.setData({ error: '' })
    try {
      const query = this.data.batchId ? '?batch=' + this.data.batchId : ''
      const res = await api.request('/api/mp/growth' + query)
      this.apply(res)
    } catch (err) {
      this.setData({ error: err.message || '加载失败' })
    } finally {
      this.setData({ loading: false })
    }
  },
  apply(res) {
    const areas = res.areas || []
    const names = areas.map(b => b.name + (b.ended ? '（已结束）' : ''))
    const idx = res.batch ? Math.max(0, areas.findIndex(b => b.id === res.batch.id)) : 0
    const rows = (res.rows || []).map(w => Object.assign({}, w, {
      gainText: w.gain === null || w.gain === undefined ? '首次抽样' : fmt.signed(w.gain, 2) + ' g/天',
      tone: w.state === '达标' ? 'ok' : w.state === '均重下降' ? 'bad' : w.state === '低于目标' ? 'warn' : 'muted'
    }))
    const chartSeries = []
    const rawSeries = (res.chart && res.chart.series) || {}
    Object.keys(rawSeries).forEach(name => {
      chartSeries.push({
        name,
        data: rawSeries[name],
        color: COLORS[name] || undefined,
        dashed: name.indexOf('预测') >= 0
      })
    })
    const p = res.prediction || {}
    const hasFit = p.count >= 3 && p.week !== null && p.week !== undefined
    const last = rows.length ? rows[rows.length - 1] : null
    const pred = hasFit ? {
      week: p.week,
      fortnight: p.fortnight,
      gain: p.gain,
      d7: (p.dates || [])[0] || '',
      d14: (p.dates || [])[1] || '',
      eta: p.eta || '',
      mae: p.mae,
      rmse: p.rmse,
      bias: p.bias,
      details: (p.details || []).slice().reverse().map(d => Object.assign({}, d, { errText: fmt.signed(d.error, 1) }))
    } : null
    this.setData({
      areas,
      areaNames: names,
      batchIndex: idx,
      batchId: res.batch ? res.batch.id : 0,
      batch: res.batch || null,
      rows,
      chartLabels: res.chart ? res.chart.labels : [],
      chartSeries,
      goal: res.goal,
      minGain: res.min_gain,
      review: res.review || null,
      hasFit,
      pred,
      stats: {
        avgText: last ? fmt.num(last.avg, 1) : '—',
        gainText: last && last.gain !== null && last.gain !== undefined ? fmt.signed(last.gain, 2) : '—',
        state: last ? last.state : '',
        tone: last ? last.tone : 'muted'
      },
      minDay: res.batch ? res.batch.entered : '',
      today: res.today || fmt.today()
    })
    if (!this.data.formDay) this.setData({ formDay: res.today || fmt.today() })
  },
  onBatchChange(e) {
    const index = Number(e.detail.value)
    const b = this.data.areas[index]
    if (!b) return
    this.setData({ batchIndex: index, batchId: b.id, loading: true })
    this.load()
  },
  toggleForm() {
    this.setData({ formOpen: !this.data.formOpen })
  },
  onDay(e) { this.setData({ formDay: e.detail.value }) },
  onWeights(e) { this.setData({ formWeights: e.detail.value }) },
  onNote(e) { this.setData({ formNote: e.detail.value }) },
  async submitWeight() {
    if (this.data.submitting) return
    const { batch, formDay, formWeights, formNote } = this.data
    if (!batch) return
    if (!formWeights.trim()) {
      wx.showToast({ title: '请填写抽样克数', icon: 'none' })
      return
    }
    this.setData({ submitting: true })
    try {
      await api.request('/api/mp/growth', {
        method: 'POST',
        data: { batch: batch.id, day: formDay, weights: formWeights.trim(), note: formNote.trim() }
      })
      wx.showToast({ title: '称重记录已保存', icon: 'success' })
      this.setData({ formOpen: false, formWeights: '', formNote: '' })
      this.load()
    } catch (err) {
      wx.showModal({ title: '保存失败', content: err.message || '请检查输入后重试', showCancel: false })
    } finally {
      this.setData({ submitting: false })
    }
  }
})
