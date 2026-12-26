// 小程序端请求封装：token 存储、统一报错、401 自动回登录页、媒体地址拼接。
const { baseUrl } = require('../config.js')

const TOKEN_KEY = 'mp_token'
const USER_KEY = 'mp_user'

function getToken() {
  return wx.getStorageSync(TOKEN_KEY) || ''
}

function getUser() {
  return wx.getStorageSync(USER_KEY) || null
}

function setSession(token, user) {
  wx.setStorageSync(TOKEN_KEY, token || '')
  wx.setStorageSync(USER_KEY, user || null)
}

function clearSession() {
  wx.removeStorageSync(TOKEN_KEY)
  wx.removeStorageSync(USER_KEY)
}

let redirecting = false
function toLogin() {
  clearSession()
  if (redirecting) return
  redirecting = true
  wx.reLaunch({
    url: '/pages/login/login',
    complete() {
      setTimeout(() => { redirecting = false }, 500)
    }
  })
}

function handle(res, opts, resolve, reject) {
  const status = res.statusCode
  let body = res.data
  if (typeof body === 'string') {
    try { body = JSON.parse(body) } catch (e) { body = {} }
  }
  body = body || {}
  const unauthorized = status === 401 || (status === 403 && body.code === 'disabled')
  if (unauthorized && opts.redirectOn401 !== false) {
    toLogin()
    reject(new Error(body.error || '登录已失效，请重新登录'))
    return
  }
  if (status >= 200 && status < 300 && body.ok !== false) {
    resolve(body)
    return
  }
  reject(new Error(body.error || ('请求失败（' + status + '）')))
}

function request(path, options) {
  const opts = options || {}
  const token = getToken()
  const header = Object.assign({ 'Content-Type': 'application/json' }, opts.header || {})
  if (token) header.Authorization = 'Bearer ' + token
  return new Promise((resolve, reject) => {
    wx.request({
      url: baseUrl + path,
      method: opts.method || 'GET',
      data: opts.data || {},
      header,
      timeout: opts.timeout || 60000,
      success(res) { handle(res, opts, resolve, reject) },
      fail() { reject(new Error('无法连接后端服务，请确认已启动系统并检查 config.js 的地址与端口')) }
    })
  })
}

// 表单方式提交（示例图片检测、告警处置等不需要上传文件的 POST 使用 JSON；示例检测走 urlencoded）。
function postForm(path, data, options) {
  return request(path, Object.assign({ method: 'POST', data: data || {},
    header: { 'Content-Type': 'application/x-www-form-urlencoded' } }, options || {}))
}

function upload(path, filePath, formData, options) {
  const opts = options || {}
  const token = getToken()
  return new Promise((resolve, reject) => {
    wx.uploadFile({
      url: baseUrl + path,
      filePath,
      name: 'file',
      formData: formData || {},
      timeout: opts.timeout || 180000,
      header: token ? { Authorization: 'Bearer ' + token } : {},
      success(res) { handle(res, opts, resolve, reject) },
      fail() { reject(new Error('上传失败，请检查网络或后端服务')) }
    })
  })
}

// 小程序的 <image>/<video> 不能带请求头，媒体地址改用 ?token= 鉴权。
function mediaUrl(path) {
  if (!path) return ''
  const token = getToken()
  return baseUrl + path + (path.indexOf('?') >= 0 ? '&' : '?') + 'token=' + encodeURIComponent(token)
}

module.exports = { request, postForm, upload, mediaUrl, getToken, getUser, setSession, clearSession, toLogin, baseUrl }
