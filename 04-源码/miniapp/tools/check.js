// 离线自检（不依赖微信开发者工具）：校验页面文件完整性、JSON 合法性、JS 语法、
// WXML 标签配对、事件处理函数是否存在、require 路径是否可解析。
// 用法：在 miniapp 目录执行  node tools/check.js
const fs = require('fs')
const path = require('path')
const vm = require('vm')

const ROOT = path.resolve(__dirname, '..')
const problems = []
const notes = []
const fail = msg => problems.push(msg)

function read(p) { return fs.readFileSync(p, 'utf8') }
function exists(p) { return fs.existsSync(p) }

function checkJson(file) {
  try { return JSON.parse(read(file)) } catch (e) { fail('JSON 解析失败: ' + path.relative(ROOT, file) + ' → ' + e.message); return null }
}

function checkJs(file) {
  const code = read(file)
  try { new vm.Script(code, { filename: file }) } catch (e) { fail('JS 语法错误: ' + path.relative(ROOT, file) + ' → ' + e.message) }
  // require 路径可解析
  const re = /require\(\s*['"](\.[^'"]+)['"]\s*\)/g
  let m
  while ((m = re.exec(code))) {
    let target = path.resolve(path.dirname(file), m[1])
    if (!exists(target) && !exists(target + '.js')) fail('require 路径不存在: ' + path.relative(ROOT, file) + ' → ' + m[1])
  }
  return code
}

const VOID = new Set(['input', 'image', 'import', 'include', 'progress', 'icon', 'switch', 'slider', 'checkbox', 'radio', 'textarea', 'camera', 'canvas', 'video', 'block', 'template', 'wxs'])
// 说明：WXML 中未写自闭合的 <input>/<image>/... 也按“需闭合”处理，只有显式 /> 才算自闭合。
function checkWxml(file) {
  let src = read(file)
  src = src.replace(/<!--[\s\S]*?-->/g, '')
  const stack = []
  const tagRe = /<(\/?)([a-zA-Z][\w-]*)((?:"[^"]*"|'[^']*'|[^>"'])*)>/g
  let m
  let count = 0
  while ((m = tagRe.exec(src))) {
    const closing = m[1] === '/'
    const name = m[2]
    const rest = m[3]
    const selfClosed = /\/\s*$/.test(rest)
    if (!closing) {
      count++
      if (!selfClosed) stack.push({ name, index: m.index })
    } else {
      const top = stack.pop()
      if (!top) fail('WXML 多余的闭合标签 </' + name + '>: ' + path.relative(ROOT, file) + ' @' + m.index)
      else if (top.name !== name) fail('WXML 标签不配对: <' + top.name + '> 与 </' + name + '> (' + path.relative(ROOT, file) + ' @' + m.index + ')')
    }
  }
  if (stack.length) fail('WXML 未闭合标签: ' + stack.map(x => '<' + x.name + '>').join(' ') + ' (' + path.relative(ROOT, file) + ')')
  // 事件处理函数
  const handlers = new Set()
  const hre = /\b(?:bind|catch|capture-bind|capture-catch):?([a-z]+)="([^"{}]+)"/g
  while ((m = hre.exec(src))) handlers.add(m[2].trim())
  return { handlers, tags: count }
}

function methodsOf(code) {
  const names = new Set()
  // 方法简写 name(args) { ... }：参数列表里不允许再出现圆括号，避免把 Page({...}) / Component({...}) 整体误匹配
  const re = /(^|[\s,{])['"]?([A-Za-z_$][\w$]*)['"]?\s*\([^()]*\)\s*\{/g
  let m
  while ((m = re.exec(code))) names.add(m[2])
  return names
}

// 工程配置
const app = checkJson(path.join(ROOT, 'app.json')) || {}
checkJson(path.join(ROOT, 'project.config.json'))
checkJson(path.join(ROOT, 'sitemap.json'))
if (!exists(path.join(ROOT, 'app.js'))) fail('缺少 app.js')
if (!exists(path.join(ROOT, 'app.wxss'))) fail('缺少 app.wxss')
checkJs(path.join(ROOT, 'app.js'))
checkJs(path.join(ROOT, 'config.js'))

const pages = app.pages || []
if (!pages.length) fail('app.json 没有页面')
for (const p of pages) {
  for (const ext of ['.js', '.json', '.wxml', '.wxss']) {
    if (!exists(path.join(ROOT, p + ext))) fail('页面缺少文件: ' + p + ext)
  }
}
for (const item of (app.tabBar && app.tabBar.list) || []) {
  if (!pages.includes(item.pagePath)) fail('tabBar 页面不在 pages 中: ' + item.pagePath)
}
if ((app.tabBar && app.tabBar.list || []).length > 5) fail('tabBar 超过 5 项')

const jsCache = {}
const targets = []
pages.forEach(p => targets.push({ name: p, base: path.join(ROOT, p), type: 'page' }))

function checkComponent(dir) {
  for (const ext of ['.js', '.json', '.wxml', '.wxss']) {
    if (!exists(dir + ext)) fail('组件缺少文件: ' + path.relative(ROOT, dir + ext))
  }
  const json = checkJson(dir + '.json')
  if (json && json.component !== true) fail('组件 json 缺少 "component": true: ' + path.relative(ROOT, dir + '.json'))
  targets.push({ name: path.relative(ROOT, dir).replace(/\\/g, '/'), base: dir, type: 'component' })
}

for (const p of pages) {
  const json = checkJson(path.join(ROOT, p + '.json')) || {}
  for (const [tag, rel] of Object.entries(json.usingComponents || {})) {
    const dir = rel.startsWith('/') ? path.join(ROOT, rel.slice(1)) : path.resolve(ROOT, path.dirname(p), rel)
    if (!exists(dir + '.js')) { fail('页面 ' + p + ' 引用的组件不存在: ' + rel); continue }
    if (!targets.some(t => t.base === dir)) checkComponent(dir)
  }
}

// 自定义底部导航（app.json tabBar.custom = true 时必须位于项目根目录 custom-tab-bar/index）
if (app.tabBar && app.tabBar.custom) {
  const bar = path.join(ROOT, 'custom-tab-bar', 'index')
  if (!exists(bar + '.js')) fail('app.json 开启了自定义 tabBar，但缺少 custom-tab-bar/index')
  else checkComponent(bar)
}

for (const t of targets) {
  const code = checkJs(t.base + '.js')
  jsCache[t.name] = methodsOf(code)
  checkJson(t.base + '.json')
  const { handlers } = checkWxml(t.base + '.wxml')
  for (const h of handlers) {
    if (!jsCache[t.name].has(h)) fail(t.name + '.wxml 的事件处理函数未定义: ' + h)
  }
  notes.push(t.type + ' ' + t.name + '  (' + handlers.size + ' 个事件处理函数)')
}

// 示例图片存在性（示例检测依赖后端 demo / 数据集目录）
const samples = ['healthy_' + '00402.jpg', 'sick_' + '00770.jpg']
const backendDemo = path.join(ROOT, '..', 'demo')
if (exists(backendDemo)) {
  for (const s of samples) {
    if (!exists(path.join(backendDemo, s))) notes.push('提示: 未在 04-源码/demo 找到示例文件 ' + s)
  }
}

console.log('静态检查项:')
notes.forEach(x => console.log('  ✓ ' + x))
if (problems.length) {
  console.error('\n发现 ' + problems.length + ' 个问题:')
  problems.forEach(x => console.error('  ✗ ' + x))
  process.exit(1)
}
console.log('\nOK：' + pages.length + ' 个页面，配置、脚本与模板检查通过。')
