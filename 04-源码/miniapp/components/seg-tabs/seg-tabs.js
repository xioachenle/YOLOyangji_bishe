// 分段标签：选中滑块在各项之间弹性滑动（借鉴动效库里的「墨滴/滑块」切换思路）。
// 用法：<seg-tabs items="{{[{key:'7',label:'7 天'}]}}" value="{{days}}" bind:change="setDays" />
Component({
  properties: {
    items: { type: Array, value: [] },
    value: { type: String, value: '' },
    size: { type: String, value: 'normal' }
  },
  data: { index: 0 },
  observers: {
    'items, value': function (items, value) {
      const list = Array.isArray(items) ? items : []
      let index = list.findIndex(x => String(x.key) === String(value))
      if (index < 0) index = 0
      this.setData({ index })
    }
  },
  methods: {
    tap(e) {
      const i = Number(e.currentTarget.dataset.index)
      const item = (this.data.items || [])[i]
      if (!item) return
      if (i !== this.data.index) this.setData({ index: i })
      this.triggerEvent('change', { value: item.key, index: i })
    }
  }
})
