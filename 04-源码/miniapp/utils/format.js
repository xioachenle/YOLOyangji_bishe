// 展示用的小工具：状态色调、数值格式化。
const STATE_TONES = { pending: 'warn', watch: 'sky', done: 'ok', false: 'muted' }

function stateTone(state) {
  return STATE_TONES[state] || 'muted'
}

function dash(value, suffix) {
  if (value === null || value === undefined || value === '') return '—'
  return value + (suffix || '')
}

function num(value, digits) {
  if (value === null || value === undefined || value === '' || isNaN(Number(value))) return '—'
  return Number(value).toFixed(digits === undefined ? 1 : digits)
}

function signed(value, digits) {
  if (value === null || value === undefined || value === '' || isNaN(Number(value))) return '—'
  const n = Number(value)
  return (n > 0 ? '+' : '') + n.toFixed(digits === undefined ? 1 : digits)
}

function greeting() {
  const h = new Date().getHours()
  if (h < 5) return '夜深了'
  if (h < 11) return '早上好'
  if (h < 13) return '中午好'
  if (h < 18) return '下午好'
  return '晚上好'
}

function today() {
  const d = new Date()
  const pad = n => (n < 10 ? '0' + n : '' + n)
  return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate())
}

module.exports = { stateTone, dash, num, signed, greeting, today }
