// 缩略图：加载中显示流光占位，图片就绪后淡入并轻微回弹（借鉴动效库里的「加载 → 内容」过渡）。
// 用法：<fade-img src="{{url}}" w="{{148}}" h="{{148}}" radius="{{16}}" />
Component({
  properties: {
    src: { type: String, value: '' },
    mode: { type: String, value: 'aspectFill' },
    w: { type: Number, value: 128 },
    h: { type: Number, value: 128 },
    radius: { type: Number, value: 16 },
    lazy: { type: Boolean, value: true }
  },
  data: { loaded: false, failed: false },
  observers: {
    src() { this.setData({ loaded: false, failed: false }) }
  },
  methods: {
    onLoaded() { this.setData({ loaded: true }) },
    onFailed() { this.setData({ failed: true, loaded: true }) }
  }
})
