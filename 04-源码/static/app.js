const $=q=>document.querySelector(q), all=q=>[...document.querySelectorAll(q)]
const token=$('meta[name=csrf]').content
for(const f of all('form[method=post]')){
 const field=document.createElement('input');field.name='csrf';field.type='hidden';field.value=token;f.append(field)
 f.addEventListener('submit',ev=>{if(f.dataset.confirm&&!confirm(f.dataset.confirm))ev.preventDefault()})
}
all('[data-open]').forEach(b=>b.onclick=()=>document.getElementById(b.dataset.open).showModal())
all('[data-close]').forEach(b=>b.onclick=()=>b.closest('dialog').close())
setTimeout(()=>all('.notice').forEach(n=>n.remove()),4200)
// 页签/筛选切换后保留滚动位置：跳转前记录，目标页加载后恢复（8 秒内有效）
const posKey=u=>'farm.pos.'+u.pathname+u.search
function rememberScroll(url){try{sessionStorage.setItem(posKey(url),JSON.stringify({y:window.scrollY,t:Date.now()}))}catch{}}
window.rememberScroll=rememberScroll
try{
 const saved=JSON.parse(sessionStorage.getItem('farm.pos.'+location.pathname+location.search)||'null')
 if(saved&&typeof saved.y==='number'&&Date.now()-saved.t<8000){
   sessionStorage.removeItem('farm.pos.'+location.pathname+location.search)
   requestAnimationFrame(()=>window.scrollTo(0,saved.y))
 }
}catch{}
window.addEventListener('click',ev=>{
 if(ev.defaultPrevented||ev.button!==0||ev.metaKey||ev.ctrlKey||ev.shiftKey||ev.altKey)return
 const a=ev.target.closest('a[href]');if(!a||a.target)return
 if(!a.closest('.tabs,.eval-tabs'))return
 const url=new URL(a.href,location.href)
 if(url.origin===location.origin)rememberScroll(url)
})
$('#area')?.addEventListener('change',e=>{let url=new URL(location.href);url.searchParams.set('batch',e.target.value);rememberScroll(url);location.href=url})
window.lucide?.createIcons()
if($('#data')){
 const d=JSON.parse($('#data').textContent), green='#2c6c4f',coral='#c75b38',blue='#4d8593'
 const line=(name,data,color,area=true)=>({name,data,type:'line',smooth:.34,symbol:'circle',symbolSize:data.length>15?5:7,
  itemStyle:{color,borderColor:'#fff',borderWidth:1.6},lineStyle:{color,width:2.6},areaStyle:area?{color:new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:color+'4d'},{offset:1,color:color+'02'}])}:null})
 function plot(el){
  let k=el.dataset.chart,c=echarts.init(el),opt={}
  const axis={axisLabel:{color:'#72847d',fontSize:11,margin:13},axisLine:{show:false},axisTick:{show:false}}
  const curve=(labels,series)=>({grid:{top:46,left:7,right:24,bottom:3,containLabel:true},tooltip:{trigger:'axis'},
    xAxis:{...axis,type:'category',data:labels,boundaryGap:false},yAxis:{...axis,type:'value',splitNumber:4,splitLine:{lineStyle:{color:'#e3dbc8',type:'dashed'}}},
    legend:{left:0,top:0,icon:'circle',itemHeight:9,itemWidth:9,itemGap:23,textStyle:{color:'#53695f'}},series})
  if(k==='trend')opt=curve(d.dates,[line('健康',d.good,green),line('疑似异常',d.bad,coral)])
  else if(k==='ring')opt={tooltip:{trigger:'item'},title:{text:d.total?d.rate+'%':'—',subtext:'健康率',left:'center',top:'38%',textStyle:{fontSize:24,color:'#213d35'},subtextStyle:{color:'#64786e',fontSize:13}},
    series:[{type:'pie',radius:['67%','87%'],label:{show:false},itemStyle:{borderWidth:3,borderRadius:6,borderColor:'white'},color:[green,coral],data:d.total?[{name:'健康',value:d.healthy},{name:'疑似异常',value:d.sick}]:[]}]}
  else if(k==='sweep')opt=curve(d.thr_sweep.map(x=>x.thr),[line('病鸡召回率 (%)',d.thr_sweep.map(x=>+(100*x.sick_recall).toFixed(2)),green),line('误报率 (%)',d.thr_sweep.map(x=>+(100*x.fp_rate).toFixed(2)),coral)])
  else if(k==='train')opt=curve(d.curve.epoch,[line('mAP@50',d.curve['metrics/mAP50(B)'],green),line('召回率',d.curve['metrics/recall(B)'],blue,false)])
  else{
    const color=getComputedStyle(el).getPropertyValue('--tone').trim()
    opt={grid:{top:4,left:2,right:2,bottom:0},xAxis:{show:false,type:'category',boundaryGap:false,data:d.dates},yAxis:{show:false,scale:true},series:[{...line('',d[k],color),symbol:'none',lineStyle:{width:2,color}}]}
  }
  c.setOption({...opt,animationDuration:matchMedia('(prefers-reduced-motion: reduce)').matches?0:160})
  new ResizeObserver(()=>{
    if(el.clientWidth && (el.clientWidth!==c.getWidth() || el.clientHeight!==c.getHeight()))c.resize()
  }).observe(el)
 }
 all('[data-chart]').forEach(plot)
}



if($('#bulk-form')){
 const action=$('#bulk-action'), master=$('#bulk-all'), rows=all('.bulk-item')
 const dialog=$('#bulk-dialog'), open=$('#bulk-open'), form=$('#bulk-form')
 const selected=()=>rows.filter(r=>r.checked&&!r.disabled)
 function update(){
   const count=selected().length, available=rows.filter(r=>!r.disabled).length
   master.disabled=!available
   master.checked=available>0 && count===available
   master.indeterminate=count>0 && count<available
   $('#bulk-count').textContent=action.value&&!available?'本页没有适用的告警':'已选 '+count+' 条'
   open.disabled=!count
 }
 function resetBatch(){
   const valid=(action.selectedOptions[0]?.dataset.states||'').split(' ')
   for(const r of rows){r.checked=false;r.disabled=!valid.includes(r.dataset.state)}
   form.elements.note.value=''
   form.elements.due.value=''
   form.elements.due.disabled=$('#bulk-due').hidden=action.value!=='confirm'
   update()
 }
 action.onchange=resetBatch
 master.onchange=()=>{for(const r of rows)r.checked=master.checked&&!r.disabled;update()}
 for(const r of rows)r.onchange=update
 open.onclick=()=>{
   const list=selected().map(r=>'#'+r.value.split(':')[0])
   $('#bulk-list').textContent=action.selectedOptions[0].textContent+' · '+list.length+' 条告警（'+list.join('、')+'）'
   dialog.showModal()
 }
 form.onsubmit=e=>{if(!dialog.open||!selected().length)e.preventDefault()}
 window.addEventListener('pageshow',resetBatch)
 resetBatch()
}
