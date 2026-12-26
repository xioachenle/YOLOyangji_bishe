// 骨架屏：加载时用流光占位块代替空白/文字（借鉴动效库里的加载占位思路）。
// 用法：<skeleton wx:if="{{loading && !list.length}}" rows="{{3}}" variant="list" />
Component({
  properties: {
    rows: { type: Number, value: 3 },
    variant: { type: String, value: 'card' }
  },
  data: { list: [0, 1, 2] },
  observers: {
    rows(n) {
      const count = Math.max(1, Math.min(8, Number(n) || 3))
      const list = []
      for (let i = 0; i < count; i++) list.push(i)
      this.setData({ list })
    }
  }
})
