function playPasture(){
 const wrap=document.getElementById('qh-pasture'), svg=wrap.querySelector('svg'), scene=wrap.parentElement
 const find=q=>svg.querySelector(q)
 const pause=scene.querySelector('#pause'), reset=scene.querySelector('#reset'), wide=scene.querySelector('#wide')
 const rad=Math.PI/180, sin=Math.sin, cos=Math.cos
 const move=(obj,v)=>obj.setAttribute('transform',v)
 const rotate=(angle,x,y)=>'rotate('+angle+' '+x+' '+y+')'
 const rest=matchMedia('(prefers-reduced-motion: reduce)')
 let stopped=rest.matches, visible=true, clock=0, previous=0, shift=0, start=null
 // A single viewBox follows the composition, preserving the real scale of the drawing.
 function frame(){
   const w=wrap.clientWidth,h=wrap.clientHeight
   if(!w||!h)return
   const auth=scene.classList.contains('auth'), full=document.fullscreenElement===scene
   const sign=scene.querySelector('.signin'), compact=matchMedia('(max-width:700px)').matches ||
     (auth&&matchMedia('(max-width:920px) and (orientation:portrait)').matches)
   const room=auth&&!full&&!compact?Math.max(355,sign.getBoundingClientRect().left):w
   const banner=scene.classList.contains('hero')&&!full&&!compact
   const vH=Math.max(banner?790:900,(banner?1520:compact?1020:980)*h/room)
   const vW=w*vH/h
   const focus=banner?w*.665:room*.5
   const y=banner?864-vH:450-vH/2
   const x=489-(focus/w+shift)*vW
   svg.setAttribute('viewBox',[x,y,vW,vH].join(' '))
   svg.style.setProperty('--paper',banner?'url(#qh-paper)':'none')
   const paper=find('#qh-margin')
   paper.setAttribute('x',x);paper.setAttribute('width',vW*.475)
 }
 new ResizeObserver(frame).observe(wrap)
 new IntersectionObserver(([e])=>{visible=e.isIntersecting;previous=0}).observe(wrap)
 frame()
 wrap.onpointerdown=e=>{if(e.button===0){start=[e.clientX,shift];wrap.setPointerCapture(e.pointerId)}}
 wrap.onpointermove=e=>{if(start){shift=Math.max(-.085,Math.min(.085,start[1]+(e.clientX-start[0])/wrap.clientWidth));frame()}}
 wrap.onlostpointercapture=()=>start=null
 reset.onclick=()=>{shift=0;frame()}
 wide.onclick=()=>document.fullscreenElement?document.exitFullscreen():scene.requestFullscreen()
 document.addEventListener('fullscreenchange',frame)
 function status(){
   pause.setAttribute('aria-label',stopped?'继续动画':'暂停动画')
   pause.querySelector('path').setAttribute('d',stopped?'M5 3L18 11L5 19Z':'M4 3H9V19H4ZM13 3H18V19H13Z')
 }
 pause.onclick=()=>{stopped=!stopped;previous=0;status()}
 rest.addEventListener('change',e=>{stopped=e.matches;status()})
 status()
 // Keep one closed path per animal. All control points have permanent identities.
 const numbers=/-?(?:\d*\.)?\d+/g
 function pathRig(el){
   const d=el.getAttribute('d'), a=d.match(numbers).map(Number), parts=d.split(numbers)
   return fn=>{
     let out=parts[0]
     for(let i=0;i<a.length;i+=2){
       const [x,y]=fn(a[i],a[i+1],i/2)
       out+=x.toFixed(2)+parts[i+1]+y.toFixed(2)+parts[i+2]
     }
     el.setAttribute('d',out)
   }
 }
 function around(x,y,cx,cy,angle,dx,dy){
    return [cx+dx+(x-cx)*cos(angle)-(y-cy)*sin(angle),cy+dy+(x-cx)*sin(angle)+(y-cy)*cos(angle)]
 }
 const clamp=x=>Math.min(1,Math.max(0,x)), smooth=x=>clamp(x)**2*(3-2*clamp(x))
 const pulse=(x,begin,end)=>smooth((x-begin)/.66)*smooth((end-x)/.58)
 const rooster=find('[data-rooster]'), hackles=[...rooster.querySelectorAll('path')].filter(el=>!el.closest('[data-tail]')&&!/[a-z]/.test(el.getAttribute('d'))&&/^[MQC]/.test(el.getAttribute('d'))).map(pathRig)
 const crest=find('[data-rooster-head]'),tail=find('[data-tail]')
 function cock(t){
   const nod=sin(t*1.36)*.022+.052*pulse(t%8.1,1.5,3.42)-.042*pulse(t%8.1,5.83,7.1)
   const breath=2.2*sin(t*2.73)
   const bend=(x,y)=>{const w=smooth((500-y)/143);return around(x,y,394,464,nod*w,0,breath*w)}
   for(const update of hackles)update(bend)
   const [x,y]=bend(430,315)
   move(crest,'translate('+(x-430)+' '+(y-315)+') '+rotate(nod*88,430,315))
   move(tail,rotate(1.5*sin(1.7*t)+.35*sin(t*4.1),243,489))
 }
 const hen=pathRig(find('[data-body="hen"]')),cape=pathRig(find('[data-cape]')),skull=find('[data-hen-head]'), wing=find('[data-wing]')
 // Deform the shoulder curve as the neck extends. The skull follows a rigid arc, including the bill.
 function forage(t){
   const u=t%7.9, amount=pulse(u,1.4,4.83)+.34*pulse(u,5.6,7.65)
   const dip=amount*(.935+.065*cos((u-2.32)*7.4))
   const dx=55*dip+37*sin(dip*Math.PI), dy=193*dip+sin(t*2)*2
   const angle=1.20*dip+.038*sin(t*2.4)*(1-dip)
   const skullPoint=(x,y)=>around(x,y,259,71,angle,dx,dy)
   move(skull,'translate('+dx+' '+dy+') '+rotate(angle/rad,259,71))
   move(wing,rotate(dip*9+sin(t*2.4)*.6,139,184))
   const mix=(x,y,a,b)=>[x+(a-x)*dip,y+(b-y)*dip]
   hen((x,y,i)=>{
     if(i>=6&&i<=11)return skullPoint(x,y)
     if(i===3)return mix(x,y,147,96)
     if(i===4)return mix(x,y,199,123)
     if(i===5)return mix(x,y,270,137)
     if(i===12)return mix(x,y,278,294)
     if(i===13)return mix(x,y,261,285)
     if(i===14)return mix(x,y,252,285)
     if(i===15)return mix(x,y,240,263)
     return [x,y]
   })
   cape((x,y)=>{
     const w=smooth((164-y)/90), [a,b]=skullPoint(x,y)
     const [cx,cy]=mix(x,y,255+(x-218)*.13-(y-132)*.87,202+(x-218)*.86)
     return [cx+(a-cx)*w,cy+(b-cy)*w]
   })
 }
 const chicks=[...svg.querySelectorAll('[data-chicken]')].map(el=>({
   body:pathRig(el.querySelector('[data-body]')), head:el.querySelector('[data-chick-head]'),offset:Number(el.dataset.chicken)
 }))
 function nestlings(t){
   for(const {body,head,offset} of chicks){
     const u=(t+offset)%5.7, amount=pulse(u,.62,2.6)
     const lean=amount*(.904+.096*sin(u*9))
     const dx=35*lean+1.6*sin(t*3+offset),dy=49*lean+sin(t*3.5+offset)*1.2
     const angle=.68*lean+sin(t*2.8+offset)*.06
     move(head,'translate('+dx+' '+dy+') '+rotate(angle/rad,20,-84))
     body((x,y,i)=>{
       if(i===3)return [x+lean*16,y+lean*11]
       if(i===9)return [x-lean*11,y+lean*6]
       if(i===8)return around(x,y-lean*11,20,-84,angle,dx,dy)
       if(i>=4&&i<=7)return around(x,y,20,-84,angle,dx,dy)
       return [x,y]
     })
   }
 }
 const wheel=find('#qh-wheel'),clouds=find('#qh-clouds')
 const eyes=[...svg.querySelectorAll('[data-blink]')]
 function paint(t){
   cock(t); forage(t); nestlings(t)
   move(wheel,'translate(0 -111) rotate('+(28+t*8)+')')
   move(clouds,'translate('+sin(t*.084)*32+' 0)')
   eyes.forEach((eye,i)=>move(eye,'scale(1 '+(1-.88*Math.exp(-(((t+i*1.89)%4.7-3.21)**2)/.004))+')'))
 }
 function animate(ms){
   requestAnimationFrame(animate)
   if(stopped||!visible||document.hidden||ms-previous<32)return
   clock+=previous?Math.min(ms-previous,68)/1000:0;previous=ms;paint(clock)
 }
 paint(0);requestAnimationFrame(animate)
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',playPasture,{once:true});else playPasture()

