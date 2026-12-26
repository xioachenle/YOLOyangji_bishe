// 冒烟脚本：在 Node 中模拟小程序运行时（wx / Page / App / getApp），直连本机后端逐页驱动：
// 登录 → 总览 → 拍照检测（示例/上传路径）→ 检测记录 → 详情 → 告警处置 → 生长档案（含预测与称重录入）
// → 环境监测 → 养殖批次 → 平台提醒 → 我的 → 退出登录。
// 仅用于没有微信开发者工具时的回归验证；请对临时演示库运行（FARM_DATA 指向临时目录），不要对正式库执行。
// 用法：node miniapp/tools/smoke.js [http://127.0.0.1:5000]
const path = require('path')

const ROOT = path.resolve(__dirname, '..')
const BASE = (process.argv[2] || 'http://127.0.0.1:5000').replace(/\/$/, '')

// 让 utils/api.js 使用命令行传入的后端地址（默认仍读取 config.js）
const cfgPath = require.resolve(path.join(ROOT, 'config.js'))
require.cache[cfgPath] = { id: cfgPath, filename: cfgPath, loaded: true, exports: { baseUrl: BASE } }

const storage = {}
const nav = []
const toasts = []
let pageConfig = null

function httpRequest(o) {
  let target = o.url
  const data = o.data || {}
  const method = (o.method || 'GET').toUpperCase()
  const headers = Object.assign({}, o.header || {})
  const type = String(headers['Content-Type'] || headers['content-type'] || '').toLowerCase()
  let body = null
  if (method === 'GET') {
    const qs = Object.keys(data).filter(k => data[k] !== undefined && data[k] !== null)
      .map(k => encodeURIComponent(k) + '=' + encodeURIComponent(data[k])).join('&')
    if (qs) target += (target.indexOf('?') >= 0 ? '&' : '?') + qs
  } else if (type.indexOf('application/json') >= 0) {
    body = JSON.stringify(data)
    headers['Content-Type'] = 'application/json'
  } else {
    body = Object.keys(data).filter(k => data[k] !== undefined && data[k] !== null)
      .map(k => encodeURIComponent(k) + '=' + encodeURIComponent(data[k])).join('&')
    headers['Content-Type'] = 'application/x-www-form-urlencoded'
  }
  fetch(target, { method, headers, body })
    .then(async res => {
      const text = await res.text()
      let parsed = text
      try { parsed = JSON.parse(text) } catch (e) { /* 保留文本 */ }
      o.success && o.success({ statusCode: res.status, data: parsed })
    })
    .catch(err => { o.fail && o.fail(err) })
}

// 冒烟环境没有真实照片文件：改用后端白名单示例图片，走同一条 /api/mp/analyze 入口。
function smokeUpload(o) {
  const params = Object.assign({}, o.formData || {}, { sample: 'sick_' + '00770.jpg' })
  delete params.ext
  const body = Object.keys(params).map(k => encodeURIComponent(k) + '=' + encodeURIComponent(params[k])).join('&')
  fetch(o.url, {
    method: 'POST',
    headers: Object.assign({ 'Content-Type': 'application/x-www-form-urlencoded' }, o.header || {}),
    body
  })
    .then(async res => { o.success && o.success({ statusCode: res.status, data: await res.text() }) })
    .catch(err => { o.fail && o.fail(err) })
}

global.App = cfg => { global.__app = cfg }
global.Page = cfg => { pageConfig = cfg }
global.Component = cfg => { pageConfig = cfg }
global.getApp = () => Object.assign({}, global.__app, { globalData: (global.__app && global.__app.globalData) || {} })
global.wx = {
  getStorageSync: k => (k in storage ? storage[k] : ''),
  setStorageSync: (k, v) => { storage[k] = v === undefined ? null : JSON.parse(JSON.stringify(v)) },
  removeStorageSync: k => { delete storage[k] },
  request: httpRequest,
  uploadFile: smokeUpload,
  showToast(o) { toasts.push(o.title || ''); nav.push('toast:' + (o.title || '')) },
  showModal(o) { nav.push('modal:' + (o.title || '')); o.success && o.success({ confirm: true, cancel: false }) },
  navigateTo(o) { nav.push('navigateTo:' + o.url) },
  switchTab(o) { nav.push('switchTab:' + o.url) },
  reLaunch(o) { nav.push('reLaunch:' + o.url); o.complete && o.complete() },
  stopPullDownRefresh() {},
  vibrateShort() {},
  previewImage() { nav.push('previewImage') },
  chooseMedia(o) { o.success && o.success({ tempFiles: [] }) },
  getWindowInfo: () => ({ pixelRatio: 2 }),
  getSystemInfoSync: () => ({ pixelRatio: 2 })
}

const sleep = ms => new Promise(r => setTimeout(r, ms))
async function until(fn, label, timeout) {
  const end = Date.now() + (timeout || 15000)
  while (Date.now() < end) {
    try { if (fn()) return } catch (e) { /* 继续等待 */ }
    await sleep(40)
  }
  throw new Error('等待超时：' + label)
}
function assert(cond, msg) { if (!cond) throw new Error('断言失败：' + msg) }
function ev(dataset, detail) { return { currentTarget: { dataset: dataset || {} }, detail: detail || {} } }
function lastNav() { return nav[nav.length - 1] || '' }

function open(rel, options) {
  const file = path.join(ROOT, rel + '.js')
  delete require.cache[require.resolve(file)]
  pageConfig = null
  require(file)
  const cfg = pageConfig
  const page = {}
  Object.keys(cfg).forEach(k => { if (k !== 'data') page[k] = cfg[k] })
  page.data = JSON.parse(JSON.stringify(cfg.data || {}))
  page.route = rel
  page.setData = function (patch, cb) {
    Object.keys(patch).forEach(k => { this.data[k] = patch[k] })
    if (cb) cb()
  }
  if (page.onLoad) page.onLoad(options || {})
  if (page.onShow) page.onShow()
  return page
}

const steps = []
const step = name => { steps.push(name); console.log('  ✓ ' + name) }

async function main() {
  // 0. 组件与全局脚本可加载；分段标签、缩略图、骨架屏、自定义 tabBar 的关键逻辑自检
  open('components/trend-chart/trend-chart')
  assert(pageConfig && typeof pageConfig.methods.draw === 'function', '图表组件未注册')
  require(path.join(ROOT, 'app.js'))
  assert(global.__app && global.__app.globalData.version, 'app.js 未注册')

  pageConfig = null
  open('components/seg-tabs/seg-tabs')
  let cfg = pageConfig
  assert(cfg && cfg.observers && cfg.observers['items, value'] && typeof cfg.methods.tap === 'function', '分段标签组件未注册')
  const seg = {
    data: JSON.parse(JSON.stringify(cfg.data)),
    setData(patch) { Object.assign(this.data, patch) },
    triggerEvent(name, detail) { this.emitted = { name, detail } }
  }
  const watch = cfg.observers['items, value']
  watch.call(seg, [{ key: '7', label: '7 天' }, { key: '14', label: '14 天' }, { key: '30', label: '30 天' }], '14')
  assert(seg.data.index === 1, '分段标签应按 value 计算选中下标')
  watch.call(seg, [{ key: 'a' }, { key: 'b' }], '不存在')
  assert(seg.data.index === 0, '未匹配时应回落到第一项')
  seg.data.items = [{ key: 'a' }, { key: 'b' }, { key: 'c' }]
  cfg.methods.tap.call(seg, { currentTarget: { dataset: { index: 2 } } })
  assert(seg.data.index === 2 && seg.emitted && seg.emitted.name === 'change' && seg.emitted.detail.value === 'c', '分段标签点击应滑动并派发 change')

  cfg = null
  open('components/skeleton/skeleton')
  cfg = pageConfig
  assert(cfg && cfg.observers && cfg.observers.rows, '骨架屏组件未注册')
  const sk = { data: { list: [] }, setData(patch) { Object.assign(this.data, patch) } }
  cfg.observers.rows.call(sk, 4)
  assert(sk.data.list.length === 4, '骨架屏行数')
  cfg.observers.rows.call(sk, 99)
  assert(sk.data.list.length === 8, '骨架屏行数应限制上限')

  cfg = null
  open('components/fade-img/fade-img')
  cfg = pageConfig
  assert(cfg && typeof cfg.methods.onLoaded === 'function' && cfg.observers.src, '缩略图组件未注册')
  const fi = { data: { loaded: false, failed: false }, setData(patch) { Object.assign(this.data, patch) } }
  cfg.methods.onFailed.call(fi)
  assert(fi.data.failed === true && fi.data.loaded === true, '缩略图失败态')
  cfg.observers.src.call(fi)
  assert(fi.data.loaded === false && fi.data.failed === false, '缩略图换源后应重置状态')

  cfg = null
  open('custom-tab-bar/index')
  cfg = pageConfig
  assert(cfg && typeof cfg.methods.switchTab === 'function' && cfg.data.list.length === 4, '自定义底部导航未注册')
  const bar = { data: JSON.parse(JSON.stringify(cfg.data)), setData(patch) { Object.assign(this.data, patch) } }
  cfg.methods.switchTab.call(bar, { currentTarget: { dataset: { index: 2, path: '/pages/alerts/alerts' } } })
  assert(bar.data.selected === 2 && lastNav() === 'switchTab:/pages/alerts/alerts', '底部导航切换')
  step('app.js、图表 / 分段标签 / 骨架屏 / 缩略图组件、自定义底部导航')

  // 1. 未登录访问总览 → 自动回登录页
  open('pages/overview/overview')
  assert(lastNav() === 'reLaunch:/pages/login/login', '未登录应跳转登录页：' + lastNav())
  step('未登录自动跳转登录页')

  // 2. 登录页：体验账号一键进入
  let p = open('pages/login/login')
  p.fillDemo()
  await until(() => storage.mp_token, '登录完成')
  assert(storage.mp_user && storage.mp_user.farm && storage.mp_user.login === 'demo', '登录后未保存用户信息')
  assert(lastNav() === 'switchTab:/pages/overview/overview', '登录后未进入总览：' + lastNav())
  step('体验账号登录并保存会话')

  // 3. 总览
  p = open('pages/overview/overview')
  await until(() => p.data.data && !p.data.loading, '总览加载')
  assert(p.data.data.areas.length === 4, '演示库应有 4 个批次')
  assert(p.data.data.stats.total > 0, '演示库应有识别只次')
  assert(p.data.trendSeries[0].data.length === 7, '默认 7 天趋势')
  assert(p.data.data.issues.length > 0 && p.data.data.rows.length > 0, '应有未结告警与最近巡检')
  p.setDays(ev({ days: '30' }))
  await until(() => p.data.data && p.data.data.days === 30, '切换 30 天')
  assert(p.data.trendSeries[0].data.length === 30, '30 天趋势长度')
  p.onRecord(ev({ id: p.data.data.rows[0].id }))
  assert(lastNav().indexOf('navigateTo:/pages/record/record?id=') === 0, '点击巡检应进入详情')
  p.onIssue(ev({ id: p.data.data.issues[0].id }))
  assert(lastNav().indexOf('navigateTo:/pages/alert/alert?id=') === 0, '点击告警应进入详情')
  step('数据总览：统计、趋势、跳转')

  // 4. 拍照检测：示例图片（健康 / 含疑似异常）与上传路径
  p = open('pages/detect/detect')
  await until(() => p.data.areas.length > 0, '检测页批次加载')
  p.onBatchChange(ev({}, { value: 0 }))
  assert(p.data.currentBatch && p.data.currentBatch.id === p.data.areas[0].id, '切换批次')
  await p.runSample(ev({ sample: 'healthy' }))
  assert(p.data.results.length === 1 && p.data.results[0].sick === 0 && !p.data.results[0].alert, '健康示例不应生成告警')
  await p.runSample(ev({ sample: 'sick' }))
  const sick = p.data.results[0]
  assert(sick && sick.sick === 3 && sick.alert && sick.alert.state === 'pending', '含疑似异常示例应生成待复核告警')
  assert(sick.thumbUrl.indexOf('token=') > 0, '缩略图地址应带 token')
  const api = require(path.join(ROOT, 'utils', 'api.js'))
  const originalUpload = api.upload
  api.upload = (url, filePath, formData) => api.postForm(url, { sample: 'sick_' + '00770.jpg', batch: formData.batch })
  p.setData({ files: [{ path: 'wxfile://tmp_smoke.jpg', size: 1024 }] })
  await p.startAnalyze()
  api.upload = originalUpload
  assert(p.data.results.length === 1 && p.data.results[0].alert && p.data.files.length === 0, '上传识别后应归档并清空已选图片')
  assert(!p.data.error, '上传识别不应报错：' + p.data.error)
  const alertId = p.data.results[0].alert.id
  const recordId = p.data.results[0].id
  p.onResult(ev({ id: recordId }))
  assert(lastNav() === 'navigateTo:/pages/record/record?id=' + recordId, '结果卡片跳转详情')
  step('拍照检测：示例识别、上传识别与结果卡片')

  // 5. 检测记录：筛选与分页
  p = open('pages/records/records')
  await until(() => !p.data.loading && p.data.list.length > 0, '记录列表加载')
  assert(p.data.total >= 80 && p.data.hasMore && p.data.list.length === 10, '记录列表分页信息')
  p.onReachBottom()
  await until(() => !p.data.loadingMore && p.data.list.length === 20, '加载下一页')
  p.setKind(ev({ kind: 'video' }))
  await until(() => !p.data.loading && p.data.list.length > 0 && p.data.list.every(x => x.kind === 'video'), '视频筛选')
  p.setKind(ev({ kind: '' }))
  await until(() => !p.data.loading && p.data.list.length === 10, '恢复全部')
  step('检测记录：筛选、加载更多')

  // 6. 检测详情：目标明细、告警入口、图片/原件切换
  p = open('pages/record/record', { id: String(recordId) })
  await until(() => p.data.rec, '详情加载')
  assert(p.data.rec.objects.length >= 3 && p.data.rec.alert && p.data.rec.alert.id === alertId, '详情应包含目标明细与告警')
  assert(p.data.rec.objects[0].tone === 'bad' && p.data.rec.objects[0].confText, '疑似目标应排前并格式化置信度')
  assert(p.data.mediaSrc.indexOf('/result?token=') > 0, '标注图地址')
  p.switchView(ev({ view: 'src' }))
  assert(p.data.mediaSrc.indexOf('/src?token=') > 0, '切换原始文件')
  p.goAlert()
  assert(lastNav() === 'navigateTo:/pages/alert/alert?id=' + alertId, '详情跳转告警')
  step('检测详情：结论、目标明细、告警入口')

  // 7. 告警处置：确认异常 → 复查结案，并校验必填说明
  p = open('pages/alert/alert', { id: String(alertId) })
  await until(() => p.data.alert, '告警加载')
  assert(p.data.canHandle && p.data.alert.actions.map(a => a.action).join(',') === 'confirm,dismiss', '待复核告警的可用操作')
  p.pickAction(ev({ action: 'confirm' }))
  const before = toasts.length
  await p.submit()
  assert(toasts.length === before + 1 && toasts[toasts.length - 1] === '请填写处置说明', '空说明应被拦截')
  assert(p.data.alert.state === 'pending', '空说明不应改变状态')
  p.onNote(ev({}, { value: '冒烟脚本：现场复核确认异常' }))
  p.onDue(ev({}, { value: p.data.today }))
  await p.submit()
  assert(p.data.alert.state === 'watch' && p.data.alert.events.length === 1, '确认异常后进入观察中')
  assert(p.data.alert.actions.map(a => a.action).join(',') === 'note,close', '观察中可用操作')
  p.pickAction(ev({ action: 'close' }))
  p.onNote(ev({}, { value: '冒烟脚本：复查正常，结案' }))
  await p.submit()
  assert(p.data.alert.state === 'done' && p.data.alert.events.length === 2, '复查结案')
  assert(p.data.note === '' && p.data.due === '', '提交后清空表单')
  step('告警处置：确认异常、复查结案、表单校验')

  // 8. 告警列表
  p = open('pages/alerts/alerts')
  await until(() => !p.data.loading && p.data.list.length > 0, '告警列表加载')
  assert(p.data.tabs.length === 5 && p.data.tabs[0].n >= p.data.list.length, '告警页签计数')
  p.setState(ev({ state: 'pending' }))
  await until(() => !p.data.loading && p.data.list.length > 0 && p.data.list.every(x => x.state === 'pending'), '待复核筛选')
  step('告警列表：状态筛选与计数')

  // 9. 生长档案：预测、切换批次、录入称重、重复日期校验
  p = open('pages/growth/growth', { batch: '1' })
  await until(() => p.data.batch && !p.data.loading, '生长档案加载')
  assert(p.data.rows.length >= 3 && p.data.hasFit && p.data.pred, '演示批次应可以预测')
  assert(p.data.pred.week > 0 && p.data.pred.fortnight > 0 && p.data.pred.d7 && p.data.pred.d14, '预测字段完整')
  assert(p.data.chartSeries.length >= 2 && p.data.chartLabels.length === p.data.chartSeries[0].data.length, '曲线数据对齐')
  assert(p.data.chartSeries.some(s => s.dashed), '预测曲线应为虚线')
  p.onBatchChange(ev({}, { value: 3 }))
  await until(() => p.data.batch && p.data.batch.id !== 1 && !p.data.loading, '切换批次')
  assert(p.data.batch.ended === true && p.data.hasFit === false, '已结束批次不提供预测')
  p.onBatchChange(ev({}, { value: 0 }))
  await until(() => p.data.batch && p.data.batch.id === 1 && !p.data.loading, '切回在养批次')
  p.toggleForm()
  p.onDay(ev({}, { value: p.data.today }))
  p.onWeights(ev({}, { value: '320, 335, 328' }))
  p.onNote(ev({}, { value: '冒烟脚本录入' }))
  await p.submitWeight()
  await until(() => p.data.rows.some(r => r.note === '冒烟脚本录入'), '称重保存后刷新')
  assert(p.data.formOpen === false && p.data.formWeights === '', '保存后收起表单')
  const count = p.data.rows.length
  p.toggleForm()
  p.onWeights(ev({}, { value: '100' }))
  await p.submitWeight()
  assert(lastNav() === 'modal:保存失败' && p.data.rows.length === count, '同一天重复称重应被拦截')
  step('生长档案：趋势图、预测、称重录入与重复校验')

  // 10. 环境监测
  p = open('pages/environment/environment')
  await until(() => p.data.devices.length === 3 && !p.data.loading, '环境设备加载')
  assert(p.data.metrics.length === 5 && p.data.metricSeries[0].data.length > 0, '环境指标与曲线')
  assert(p.data.deviceNames[0].indexOf('模拟采集') > 0, '设备名称应带来源')
  p.onMetric(ev({ key: 'humid' }))
  assert(p.data.metric === 'humid' && p.data.metricName.indexOf('湿度') >= 0 && p.data.metricRefs.length === 1, '切换指标')
  p.onMetric(ev({ key: 'temp' }))
  assert(p.data.metricRefs.length === 2, '温度应显示上下限参考线')
  p.onDevice(ev({}, { value: 1 }))
  await until(() => p.data.deviceIndex === 1 && p.data.selectedDevice && p.data.selectedDevice.id === p.data.devices[1].id && !p.data.loading, '切换设备')
  assert(p.data.readingRows.length > 0 && p.data.metricSeries[0].data.length > 0, '切换设备后读数刷新')
  step('环境监测：最新读数、指标曲线、越界参考线、切换设备')

  // 11. 养殖批次
  p = open('pages/batches/batches')
  await until(() => !p.data.loading && p.data.list.length === 4, '批次列表加载')
  assert(p.data.list.every(b => b.scoreText !== undefined && b.rateText !== undefined), '批次统计字段')
  const active = p.data.list.find(b => !b.ended)
  p.goDetect(ev({ id: active.id }))
  assert(storage.mp_detect_batch === active.id && lastNav() === 'switchTab:/pages/detect/detect', '去检测应带上批次')
  p.goGrowth(ev({ id: active.id }))
  assert(lastNav() === 'navigateTo:/pages/growth/growth?batch=' + active.id, '跳转生长档案')
  step('养殖批次：统计展示与跳转')

  // 12. 平台提醒与已读回执
  p = open('pages/notices/notices')
  await until(() => !p.data.loading, '提醒列表加载')
  assert(p.data.list.length >= 1, '演示库应有平台提醒')
  const unread = p.data.list.find(n => !n.read)
  if (unread) {
    await p.mark(ev({ id: unread.id }))
    assert(p.data.list.find(n => n.id === unread.id).read === true, '已读回执应更新')
  }
  step('平台提醒：列表与“我已知晓”')

  // 13. 我的与退出登录
  p = open('pages/mine/mine')
  await until(() => p.data.user && p.data.user.login === 'demo', '我的页面加载')
  assert(p.data.user.farm && p.data.user.role_label === '场主' && p.data.initial, '用户资料展示')
  p.logout()
  await until(() => !storage.mp_token, '退出登录')
  assert(lastNav() === 'reLaunch:/pages/login/login', '退出后回登录页')
  step('我的：资料展示与退出登录')

  console.log('\nOK：冒烟通过，共 ' + steps.length + ' 步。')
}

main().then(() => process.exit(0)).catch(err => {
  console.error('\n✗ 冒烟失败：' + err.message)
  console.error(err.stack.split('\n').slice(1, 4).join('\n'))
  process.exit(1)
})
