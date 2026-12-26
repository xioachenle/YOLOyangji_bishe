(() => {
 const mark=$('#brandMark')
 if(mark) mark.innerHTML=ART.brandMark(44)
 const menuBtn=$('#menuBtn'), userBtn=$('#userBtn'), pop=$('#userPop')
 const topnav=$('#userNav')
 const desktop=()=>window.matchMedia('(min-width:1160px)').matches
 function profile(open){
   if(!pop)return
   pop.hidden=!open
   userBtn?.setAttribute('aria-expanded',String(open))
 }
 // 用户端顶部导航：桌面端分组下拉；窄屏折叠为抽屉式菜单
 const groups=topnav?[...topnav.querySelectorAll('.tnav-group')]:[]
 function closeGroups(except){
   for(const g of groups){
     if(g===except)continue
     g.classList.remove('open')
     delete g.dataset.hover
     g.querySelector('.tnav-trigger')?.setAttribute('aria-expanded','false')
   }
 }
 function drawer(open){
   document.body.classList.toggle('unav-open',open)
   menuBtn?.setAttribute('aria-expanded',String(open))
 }
 if(topnav){
   for(const g of groups){
     const btn=g.querySelector('.tnav-trigger')
     btn?.addEventListener('click',ev=>{
       ev.stopPropagation()
       if(!desktop())return
       // 鼠标悬停已经展开时，点击保持展开；键盘或触屏点击则切换展开状态
       if(g.dataset.hover==='1'&&g.classList.contains('open')){delete g.dataset.hover;return}
       const open=!g.classList.contains('open')
       closeGroups()
       g.classList.toggle('open',open)
       btn.setAttribute('aria-expanded',String(open))
     })
     g.addEventListener('mouseenter',()=>{
       if(!desktop()||!window.matchMedia('(hover:hover)').matches)return
       closeGroups(g)
       g.classList.add('open')
       g.dataset.hover='1'
       btn?.setAttribute('aria-expanded','true')
     })
     g.addEventListener('mouseleave',()=>{
       if(!desktop()||!window.matchMedia('(hover:hover)').matches)return
       delete g.dataset.hover
       g.classList.remove('open')
       btn?.setAttribute('aria-expanded','false')
     })
     g.addEventListener('focusout',ev=>{
       if(!g.contains(ev.relatedTarget)){g.classList.remove('open');btn?.setAttribute('aria-expanded','false')}
     })
   }
   menuBtn?.addEventListener('click',()=>drawer(!document.body.classList.contains('unav-open')))
   $('#sidebarScrim')?.addEventListener('click',()=>drawer(false))
   window.addEventListener('resize',()=>{if(desktop()&&document.body.classList.contains('unav-open'))drawer(false)})
 }else{
   function sidebar(open){
     document.body.classList.toggle('nav-open',open)
     menuBtn?.setAttribute('aria-expanded',String(open))
   }
   menuBtn?.addEventListener('click',()=>sidebar(!document.body.classList.contains('nav-open')))
   $('#sidebarScrim')?.addEventListener('click',()=>sidebar(false))
 }
 userBtn?.addEventListener('click',()=>profile(pop.hidden))
 document.addEventListener('click',ev=>{
   if(!ev.target.closest('.pop-wrap'))profile(false)
   if(topnav&&!ev.target.closest('.tnav-group'))closeGroups()
 })
 document.addEventListener('keydown',ev=>{
   if(ev.key!=='Escape')return
   profile(false)
   closeGroups()
   if(topnav){drawer(false)}else{document.body.classList.remove('nav-open');menuBtn?.setAttribute('aria-expanded','false')}
 })
 $('#panorama')?.insertAdjacentHTML('afterbegin',ART.panorama())
 all('[data-spark]').forEach(el=>{
   const values=JSON.parse(el.dataset.spark)
   if(values.some(v=>v!==null))el.innerHTML=Charts.sparkline(values,el.dataset.color||'#2C6C4F')
 })
 all('[data-days]').forEach(el=>el.onclick=()=>{
   const url=new URL(location.href)
   url.searchParams.set('days',el.dataset.days)
   window.rememberScroll?.(url)
   location.assign(url)
 })
 if($('#overviewData')){
   const d=JSON.parse($('#overviewData').textContent)
   Charts.line($('#trendChart'),{labels:d.dates,height:272,yMin:0,unit:' 只次',digitsY:0,ariaLabel:'健康巡检趋势',
     series:[{name:'健康只次',color:'#2C6C4F',values:d.good,area:true},{name:'疑似异常',color:'#C75B38',values:d.bad}]})
   Charts.donut($('#donutChart'),{centerValue:d.rate==null?'—':d.rate.toFixed(1)+'%',centerLabel:'外观健康率',segments:[
     {label:'健康',value:d.healthy,color:'#2C6C4F'},{label:'疑似异常',value:d.sick,color:'#C75B38'}]})
 }
})()
