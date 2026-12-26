(()=>{
 const colors=['#2c6c4f','#c75b38','#4d8593','#b59336','#7555ad']
 function plot(el){
    if(el.closest('[hidden]') || echarts.getInstanceByDom(el))return
    const graph=echarts.init(el), obj=JSON.parse(el.dataset.plot||el.dataset.radar)
    const axis={axisLine:{show:false},axisTick:{show:false},axisLabel:{color:'#688075',hideOverlap:true},splitLine:{lineStyle:{color:'#e3dbc8',type:'dashed'}}}
    const opts=el.dataset.radar?{
       radar:{radius:'61%',indicator:obj.map(([name])=>({name,max:100})),axisName:{color:'#42665a'},splitArea:{areaStyle:{color:['#faf5e9','#fff']}}},
       series:[{type:'radar',areaStyle:{color:'#2c6c4f44'},data:[{value:obj.map(x=>x[1])}]}]
    }:{
       tooltip:{trigger:'axis',renderMode:'richText',confine:true},
       grid:{left:6,right:20,top:55,bottom:6,containLabel:true},
       legend:{left:0,top:2,type:'scroll',icon:'circle',itemWidth:9,itemHeight:9},
       xAxis:{...axis,type:obj.numeric?'value':'category',scale:true,data:obj.numeric?null:obj.labels,splitLine:{show:false}},
       yAxis:{...axis,type:'value',scale:!obj.bars,splitNumber:4},
       series:Object.entries(obj.series).map(([name,ys],i)=>({
          type:obj.bars?'bar':'line',barMaxWidth:26,name,connectNulls:!obj.gaps,symbol:'circle',symbolSize:6,
          lineStyle:{width:2.5,type:/预测|目标|区间参考/.test(name)?'dashed':'solid'},
          data:obj.numeric?obj.labels.map((x,k)=>[x,ys[k]]):ys,
          areaStyle:i||obj.numeric||obj.bars?null:{color:new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:'#2c6c4f38'},{offset:1,color:'#2c6c4f02'}])}
       }))
    }
    graph.setOption({...opts,color:colors,animationDuration:matchMedia('(prefers-reduced-motion: reduce)').matches?0:160})
    new ResizeObserver(()=>{
      if(el.clientWidth && (graph.getWidth()!==el.clientWidth || graph.getHeight()!==el.clientHeight))graph.resize()
    }).observe(el)
 }
 document.querySelectorAll('[data-plot],[data-radar]').forEach(plot)
 document.querySelectorAll('[data-panel]').forEach(btn=>btn.onclick=()=>{
    document.querySelectorAll('[data-panel]').forEach(x=>{x.classList.toggle('chosen',x===btn);x.setAttribute('aria-pressed',String(x===btn))})
    document.querySelectorAll('[data-pane]').forEach(x=>x.hidden=x.dataset.pane!==btn.dataset.panel)
    document.querySelectorAll('[data-pane]:not([hidden]) [data-plot]').forEach(plot)
 })
})()

