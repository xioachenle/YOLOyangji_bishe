const api = require('../../utils/api.js')
const fmt = require('../../utils/format.js')
const { syncTab } = require('../../utils/tab.js')

// 示例图片与后端 routes.analyze 的 sample 白名单一致，由服务端 demo / 数据集目录直接读取。
const SAMPLES = { healthy: 'healthy_' + '00402.jpg', sick: 'sick_' + '00770.jpg' }

function extOf(path) {
  const m = /\.([a-zA-Z0-9]+)$/.exec(path || '')
  return m ? '.' + m[1].toLowerCase() : ''
}

Page({
  data: {
    areas: [],
    areaNames: [],
    batchIndex: 0,
    currentBatch: null,
    files: [],
    busy: false,
    progress: '',
    error: '',
    results: [],
    errors: []
  },
  onShow() {
    syncTab(this, 1)
    if (!api.getToken()) {
      wx.reLaunch({ url: '/pages/login/login' })
      return
    }
    this.loadAreas()
  },
  async loadAreas() {
    try {
      const res = await api.request('/api/mp/batches')
      const areas = (res.batches || []).filter(b => !b.ended)
      let index = 0
      const wanted = wx.getStorageSync('mp_detect_batch')
      if (wanted) {
        wx.removeStorageSync('mp_detect_batch')
        const i = areas.findIndex(b => b.id === Number(wanted))
        if (i >= 0) index = i
      } else if (this.data.currentBatch) {
        const i = areas.findIndex(b => b.id === this.data.currentBatch.id)
        if (i >= 0) index = i
      }
      if (index >= areas.length) index = Math.max(0, areas.length - 1)
      this.setData({
        areas,
        areaNames: areas.map(b => b.name),
        batchIndex: index,
        currentBatch: areas[index] || null
      })
    } catch (err) {
      this.setData({ error: err.message || '加载批次失败' })
    }
  },
  onBatchChange(e) {
    const index = Number(e.detail.value)
    const areas = this.data.areas
    if (!areas[index]) return
    this.setData({ batchIndex: index, currentBatch: areas[index] })
  },
  chooseImages() {
    const left = 9 - this.data.files.length
    if (left <= 0) {
      wx.showToast({ title: '每次最多识别 9 张', icon: 'none' })
      return
    }
    wx.chooseMedia({
      count: left,
      mediaType: ['image'],
      sourceType: ['album', 'camera'],
      sizeType: ['compressed'],
      success: res => {
        const picked = (res.tempFiles || []).map(f => ({ path: f.tempFilePath, size: f.size || 0 }))
        this.setData({ files: this.data.files.concat(picked), error: '' })
      }
    })
  },
  removeFile(e) {
    const index = Number(e.currentTarget.dataset.index)
    const files = this.data.files.slice()
    files.splice(index, 1)
    this.setData({ files })
  },
  finish(body, clearFiles) {
    const results = (body.records || []).map(r => Object.assign({}, r, {
      thumbUrl: api.mediaUrl(r.thumb),
      alert: r.alert || null
    }))
    const errors = body.errors || []
    this.setData({
      results,
      errors,
      files: clearFiles ? [] : this.data.files,
      error: (!results.length && errors.length) ? '本次没有可用图片，请查看下方说明' : ''
    })
    if (results.length) wx.vibrateShort && wx.vibrateShort({ type: 'light' })
  },
  async runSample(e) {
    if (this.data.busy) return
    const sample = SAMPLES[e.currentTarget.dataset.sample] || e.currentTarget.dataset.sample
    const batch = this.data.currentBatch
    this.setData({ busy: true, progress: '正在识别示例图片（首次加载模型需等待几秒）…', results: [], errors: [], error: '' })
    try {
      const body = await api.postForm('/api/mp/analyze', { sample, batch: batch ? batch.id : '' }, { timeout: 180000 })
      this.finish(body, false)
    } catch (err) {
      this.setData({ error: err.message || '识别失败' })
    } finally {
      this.setData({ busy: false, progress: '' })
    }
  },
  async startAnalyze() {
    if (this.data.busy) return
    const files = this.data.files
    if (!files.length) {
      wx.showToast({ title: '请先拍照或选择图片', icon: 'none' })
      return
    }
    const batch = this.data.currentBatch
    const records = []
    const errors = []
    this.setData({ busy: true, results: [], errors: [], error: '' })
    try {
      for (let i = 0; i < files.length; i++) {
        this.setData({ progress: '正在上传并识别 ' + (i + 1) + ' / ' + files.length + '…' })
        try {
          const body = await api.upload('/api/mp/analyze', files[i].path, {
            batch: batch ? String(batch.id) : '',
            ext: extOf(files[i].path)
          })
          ;(body.records || []).forEach(r => records.push(r))
          ;(body.errors || []).forEach(x => errors.push(x))
        } catch (err) {
          errors.push('第 ' + (i + 1) + ' 张：' + (err.message || '处理失败'))
        }
      }
      this.finish({ records, errors }, true)
    } finally {
      this.setData({ busy: false, progress: '' })
    }
  },
  onResult(e) {
    wx.navigateTo({ url: '/pages/record/record?id=' + e.currentTarget.dataset.id })
  }
})
