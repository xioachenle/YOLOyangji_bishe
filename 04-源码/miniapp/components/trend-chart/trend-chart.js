// 轻量 Canvas 2D 图表组件（折线 / 柱状），不依赖第三方图表库，保证小程序包体精简、离线可用。
// 用法：<trend-chart type="line" labels="{{labels}}" series="{{series}}" refs="{{refs}}" height="{{220}}" />
// series: [{ name, data: [Number|null, ...], color?, dashed? }]；refs: [{ value, label }] 画参考虚线。
const PALETTE = ['#285B45', '#D49A3A', '#C75B38', '#4D8593', '#6F9A5B']
const GRID = '#EEE7D8'
const AXIS = '#C5B9A1'
const TEXT = '#8C958A'
const REF = '#C75B38'
const REF_TEXT = '#9F4027'

function niceScale(lo, hi, zeroBase) {
  if (lo === hi) hi = lo + (Math.abs(lo) > 1 ? Math.abs(lo) * 0.1 : 1)
  const span = hi - lo
  const pad = zeroBase ? 0 : span * 0.08
  let a = zeroBase ? Math.min(0, lo) : lo - pad
  let b = hi + pad
  const rough = (b - a) / 3
  const mag = Math.pow(10, Math.floor(Math.log10(rough || 1)))
  const norm = rough / mag
  const step = (norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 5 ? 5 : 10) * mag
  a = Math.floor(a / step + 1e-9) * step
  b = Math.ceil(b / step - 1e-9) * step
  if (b <= a) b = a + step
  return { min: a, max: b, step }
}

function tickText(v) {
  return String(Math.round(v * 100) / 100)
}

function roundRect(ctx, x, y, w, h, r) {
  const rr = Math.max(0, Math.min(r, w / 2, h / 2))
  ctx.beginPath()
  ctx.moveTo(x + rr, y)
  ctx.lineTo(x + w - rr, y)
  ctx.arcTo(x + w, y, x + w, y + rr, rr)
  ctx.lineTo(x + w, y + h - rr)
  ctx.arcTo(x + w, y + h, x + w - rr, y + h, rr)
  ctx.lineTo(x + rr, y + h)
  ctx.arcTo(x, y + h, x, y + h - rr, rr)
  ctx.lineTo(x, y + rr)
  ctx.arcTo(x, y, x + rr, y, rr)
  ctx.closePath()
}

Component({
  properties: {
    type: { type: String, value: 'line' },
    labels: { type: Array, value: [] },
    series: { type: Array, value: [] },
    height: { type: Number, value: 220 },
    refs: { type: Array, value: [] }
  },
  data: { legend: [], empty: false },
  observers: {
    'labels, series, refs': function () { this.sync() }
  },
  lifetimes: {
    ready() { this.init() },
    detached() { this._ctx = null; this._canvas = null }
  },
  methods: {
    init() {
      this.createSelectorQuery().select('#chart').fields({ node: true, size: true }).exec(res => {
        const item = res && res[0]
        if (!item || !item.node) return
        const canvas = item.node
        const ctx = canvas.getContext('2d')
        const info = wx.getWindowInfo ? wx.getWindowInfo() : wx.getSystemInfoSync()
        const dpr = info.pixelRatio || 2
        canvas.width = Math.round(item.width * dpr)
        canvas.height = Math.round(item.height * dpr)
        ctx.scale(dpr, dpr)
        this._canvas = canvas
        this._ctx = ctx
        this._w = item.width
        this._h = item.height
        this.draw()
      })
    },
    sync() {
      const list = Array.isArray(this.data.series) ? this.data.series : []
      const legend = list.map((s, i) => ({
        name: s.name || ('系列' + (i + 1)),
        color: s.color || PALETTE[i % PALETTE.length],
        dashed: !!s.dashed
      }))
      this.setData({ legend })
      this.draw()
    },
    draw() {
      const ctx = this._ctx
      if (!ctx) return
      const w = this._w
      const h = this._h
      ctx.clearRect(0, 0, w, h)
      const labels = (this.data.labels || []).map(String)
      const raw = Array.isArray(this.data.series) ? this.data.series : []
      const series = raw.map((s, i) => ({
        name: s.name || '',
        color: s.color || PALETTE[i % PALETTE.length],
        dashed: !!s.dashed,
        data: Array.isArray(s.data) ? s.data : []
      }))
      const isBar = this.data.type === 'bar'
      const visible = isBar ? series.slice(0, 1) : series
      const refs = (this.data.refs || []).filter(r => typeof r.value === 'number' && isFinite(r.value))
      const values = []
      visible.forEach(s => s.data.forEach(v => { if (typeof v === 'number' && isFinite(v)) values.push(v) }))
      refs.forEach(r => values.push(r.value))
      const empty = !values.length || !labels.length
      if (empty !== this.data.empty) this.setData({ empty })
      if (empty) return

      let lo = Math.min.apply(null, values)
      let hi = Math.max.apply(null, values)
      if (isBar) lo = Math.min(0, lo)
      const scale = niceScale(lo, hi, isBar)
      const pad = { l: 46, r: 12, t: 14, b: 26 }
      const plotW = Math.max(10, w - pad.l - pad.r)
      const plotH = Math.max(10, h - pad.t - pad.b)
      const yAt = v => pad.t + plotH - (v - scale.min) / (scale.max - scale.min) * plotH
      const n = labels.length
      const band = plotW / n
      const xAt = i => isBar ? pad.l + (i + 0.5) * band : pad.l + (n === 1 ? plotW / 2 : i * plotW / (n - 1))

      // 横向网格与 Y 轴刻度
      ctx.font = '10px sans-serif'
      ctx.lineWidth = 1
      ctx.textBaseline = 'middle'
      ctx.textAlign = 'right'
      const count = Math.round((scale.max - scale.min) / scale.step)
      for (let i = 0; i <= count; i++) {
        const v = scale.min + i * scale.step
        const yy = Math.round(yAt(v)) + 0.5
        ctx.strokeStyle = i === 0 ? AXIS : GRID
        ctx.beginPath()
        ctx.moveTo(pad.l, yy)
        ctx.lineTo(pad.l + plotW, yy)
        ctx.stroke()
        ctx.fillStyle = TEXT
        ctx.fillText(tickText(v), pad.l - 6, yAt(v))
      }

      // X 轴标签（过密时抽样显示，首尾必显）
      const maxTicks = Math.max(2, Math.floor(plotW / 46))
      let idx = []
      if (n <= maxTicks) {
        for (let i = 0; i < n; i++) idx.push(i)
      } else {
        const step = Math.ceil((n - 1) / (maxTicks - 1))
        for (let i = 0; i < n; i += step) idx.push(i)
        const last = idx[idx.length - 1]
        if (last !== n - 1) {
          if (n - 1 - last < step / 2 && idx.length > 1) idx.pop()
          idx.push(n - 1)
        }
      }
      ctx.fillStyle = TEXT
      ctx.textBaseline = 'top'
      idx.forEach(i => {
        const xx = xAt(i)
        let align = 'center'
        if (xx - pad.l < 18) align = 'left'
        else if (pad.l + plotW - xx < 18) align = 'right'
        ctx.textAlign = align
        ctx.fillText(labels[i], xx, pad.t + plotH + 8)
      })

      // 参考线（预警阈值等）
      if (refs.length) {
        ctx.save()
        ctx.setLineDash([4, 3])
        ctx.lineWidth = 1
        ctx.font = '10px sans-serif'
        refs.forEach(r => {
          const yy = Math.round(yAt(r.value)) + 0.5
          ctx.strokeStyle = REF
          ctx.beginPath()
          ctx.moveTo(pad.l, yy)
          ctx.lineTo(pad.l + plotW, yy)
          ctx.stroke()
          if (r.label) {
            ctx.fillStyle = REF_TEXT
            ctx.textAlign = 'right'
            ctx.textBaseline = 'bottom'
            ctx.fillText(r.label, pad.l + plotW, yy - 2)
          }
        })
        ctx.restore()
      }

      if (isBar) {
        const s = visible[0]
        const bw = Math.max(3, Math.min(26, band * 0.56))
        const base = yAt(Math.max(scale.min, 0))
        s.data.forEach((v, i) => {
          if (typeof v !== 'number' || !isFinite(v)) return
          const top = yAt(v)
          ctx.fillStyle = s.color
          roundRect(ctx, xAt(i) - bw / 2, Math.min(top, base), bw, Math.max(Math.abs(base - top), 1), Math.min(4, bw / 2))
          ctx.fill()
        })
        return
      }

      visible.forEach(s => {
        ctx.save()
        ctx.strokeStyle = s.color
        ctx.fillStyle = s.color
        ctx.lineWidth = 2
        ctx.lineJoin = 'round'
        ctx.lineCap = 'round'
        if (s.dashed) ctx.setLineDash([5, 4])
        let started = false
        s.data.forEach((v, i) => {
          if (typeof v !== 'number' || !isFinite(v)) { started = false; return }
          if (!started) { ctx.beginPath(); ctx.moveTo(xAt(i), yAt(v)); started = true }
          else ctx.lineTo(xAt(i), yAt(v))
        })
        ctx.stroke()
        ctx.setLineDash([])
        // 数据点：点少时画圆点；预测曲线只画端点，避免与实测点重叠
        s.data.forEach((v, i) => {
          if (typeof v !== 'number' || !isFinite(v)) return
          if (n > 16 && !s.dashed) return
          if (s.dashed && i < s.data.length - 1 && typeof s.data[i + 1] === 'number') {
            // 预测起点与实测重合，跳过
            return
          }
          ctx.beginPath()
          ctx.arc(xAt(i), yAt(v), 2.6, 0, Math.PI * 2)
          ctx.fill()
        })
        ctx.restore()
      })
    }
  }
})
