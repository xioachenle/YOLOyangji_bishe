const api = require('../../utils/api.js')

Page({
  data: {
    mode: 'login',
    modes: [{ key: 'login', label: '登录' }, { key: 'register', label: '注册新养殖场' }],
    features: ['拍照识别', '告警复核', '生长预测', '环境监测'],
    login: '',
    password: '',
    farm: '',
    loading: false,
    error: '',
    version: '',
    baseUrl: ''
  },
  onLoad() {
    const app = getApp()
    this.setData({ version: app.globalData.version, baseUrl: api.baseUrl })
    if (api.getToken()) wx.switchTab({ url: '/pages/overview/overview' })
  },
  onInput(e) {
    this.setData({ [e.currentTarget.dataset.field]: e.detail.value, error: '' })
  },
  switchMode(e) {
    const mode = e.detail && e.detail.value !== undefined ? e.detail.value : e.currentTarget.dataset.mode
    this.setData({ mode, error: '' })
  },
  fillDemo() {
    this.setData({ mode: 'login', login: 'demo', password: 'demo123', error: '' })
    this.submit()
  },
  async submit() {
    if (this.data.loading) return
    const { mode, login, password, farm } = this.data
    if (!login.trim() || !password) {
      this.setData({ error: '请填写账号和密码' })
      return
    }
    if (mode === 'register' && password.length < 8) {
      this.setData({ error: '密码需 8–100 位' })
      return
    }
    this.setData({ loading: true, error: '' })
    try {
      const path = mode === 'login' ? '/api/mp/login' : '/api/mp/register'
      const res = await api.request(path, {
        method: 'POST',
        data: { login: login.trim(), password, farm: farm.trim() },
        redirectOn401: false
      })
      api.setSession(res.token, res.user)
      wx.switchTab({ url: '/pages/overview/overview' })
    } catch (err) {
      this.setData({ error: err.message || '操作失败，请重试' })
    } finally {
      this.setData({ loading: false })
    }
  }
})
