const api = require('../../utils/api.js')

function metricRefs(key, limits) {
  if (!limits) return []
  if (key === 'temp') {
    return [{ value: limits.low, label: '下限 ' + limits.low + '℃' }, { value: limits.high, label: '上限 ' + limits.high + '℃' }]
  }
  if (key === 'humid') return [{ value: limits.wet, label: '上限 ' + limits.wet + '%' }]
  if (key === 'nh3') return [{ value: limits.gas, label: '上限 ' + limits.gas + ' ppm' }]
  if (key === 'co2') return [{ value: limits.carbon, label: '上限 ' + limits.carbon + ' ppm' }]
  return []
}

Page({
  data: {
    loading: true,
    error: '',
    devices: [],
    deviceNames: [],
    deviceIndex: 0,
    deviceId: 0,
    selectedDevice: null,
    latest: null,
    metrics: [],
    metric: 'temp',
    metricName: '温度（℃）',
    chartLabels: [],
    metricSeries: [],
    metricRefs: [],
    readingRows: []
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
      const query = this.data.deviceId ? '?device=' + this.data.deviceId : ''
      const res = await api.request('/api/mp/environment' + query)
      this.apply(res)
    } catch (err) {
      this.setData({ error: err.message || '加载失败' })
    } finally {
      this.setData({ loading: false })
    }
  },
  apply(res) {
    this._chart = res.chart || { labels: [], series: {} }
    this._metrics = res.metrics || []
    this._limits = res.limits || null
    const devices = res.devices || []
    const idx = res.selected ? Math.max(0, devices.findIndex(d => d.id === res.selected)) : 0
    const sel = devices.length && idx >= 0 ? devices[idx] : null
    const issues = sel && sel.latest ? (sel.latest.issues || []) : []
    const metrics = this._metrics.map(m => {
      const v = sel && sel.latest ? sel.latest.values[m.key] : null
      return Object.assign({}, m, {
        valueText: v === null || v === undefined ? '—' : v,
        bad: issues.indexOf(m.name) >= 0
      })
    })
    const readingRows = (res.readings || []).slice().reverse().slice(0, 12).map(r => ({
      id: r.id,
      at: r.at,
      issues: (r.issues || []).join('、'),
      text: r.values.temp + '℃ · ' + r.values.humid + '% · ' + r.values.lux + 'lx · NH₃ ' + r.values.nh3 + 'ppm · CO₂ ' + r.values.co2 + 'ppm'
    }))
    this.setData({
      devices,
      deviceNames: devices.map(d => d.name + '（' + d.source_label + '）'),
      deviceIndex: idx,
      deviceId: sel ? sel.id : 0,
      selectedDevice: sel,
      latest: sel && sel.latest ? Object.assign({}, sel.latest, { issuesText: issues.join('、') }) : null,
      metrics,
      readingRows
    })
    this.pickMetric(this.data.metric)
  },
  pickMetric(key) {
    const list = this._metrics || []
    const m = list.find(x => x.key === key) || list[0]
    if (!m) return
    const labels = (this._chart && this._chart.labels) || []
    const series = (this._chart && this._chart.series) || {}
    this.setData({
      metric: m.key,
      metricName: m.name + '（' + m.unit + '）',
      chartLabels: labels,
      metricSeries: [{ name: m.name + '（' + m.unit + '）', data: series[m.key] || [] }],
      metricRefs: metricRefs(m.key, this._limits)
    })
  },
  onMetric(e) {
    this.pickMetric(e.currentTarget.dataset.key)
  },
  onDevice(e) {
    const d = this.data.devices[Number(e.detail.value)]
    if (!d) return
    this.setData({ deviceIndex: Number(e.detail.value), deviceId: d.id, loading: true })
    this.load()
  }
})
