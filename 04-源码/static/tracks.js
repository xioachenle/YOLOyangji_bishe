(()=>{
 const data=JSON.parse(document.querySelector('#motion').textContent), film=document.querySelector('#film'),
 overlay=document.querySelector('#overlay'),ctx=overlay.getContext('2d'),pick=document.querySelector('#track'),
 buttons=[...document.querySelectorAll('[data-mode]')], legend=document.querySelector('#legend')
 const {width:w,height:h,paths}=data,src=film.src
 let mode=2,review=null
 function draw(){
   ctx.clearRect(0,0,w,h)
   pick.disabled=mode<2
   if(mode<2)return
   const entries=Object.entries(paths).filter(([id])=>!pick.value||id===pick.value)
   if(mode===3){
     const cols=24,rows=Math.max(4,Math.round(h*cols/w)),counts=new Array(cols*rows).fill(0)
     entries.forEach(([,points])=>points.forEach(([,x,y])=>{
       counts[Math.min(rows-1,Math.floor(y/h*rows))*cols+Math.min(cols-1,Math.floor(x/w*cols))]++
     }))
     const peak=counts.reduce((a,b)=>Math.max(a,b),1)
     counts.forEach((n,i)=>{
        if(!n)return
        const x=(i%cols+.5)*w/cols,y=(Math.floor(i/cols)+.5)*h/rows,r=w/cols*1.75
        const grad=ctx.createRadialGradient(x,y,0,x,y,r)
        grad.addColorStop(0,'hsla('+Math.round(200*(1-n/peak))+',100%,55%,.92)')
        grad.addColorStop(1,'rgba(100,210,150,0)')
        ctx.fillStyle=grad;ctx.fillRect(x-r,y-r,r*2,r*2)
     })
     legend.textContent='检测中心出现频次 · 蓝色较少，红色最多，单格峰值 '+peak+' 次。'
     return
   }
   legend.textContent='整段视频采样中心轨迹 · 圆点为起点，编号为终点。'
   for(const [id,points] of entries){
     ctx.strokeStyle=ctx.fillStyle='hsl('+(id*137%360)+',98%,64%)'
     ctx.lineWidth=Math.max(3,w/320);ctx.lineCap='round'
     ctx.beginPath()
     points.forEach(([frame,x,y],k)=>{if(!k||frame-points[k-1][0]>(data.step||2))ctx.moveTo(x,y);else ctx.lineTo(x,y)})
     ctx.stroke()
     const [,x,y]=points.at(-1)
     ctx.beginPath();ctx.arc(points[0][1],points[0][2],ctx.lineWidth*1.7,0,Math.PI*2);ctx.fill()
     ctx.font='bold '+Math.max(18,w/38)+'px Arial';ctx.fillStyle='#132f28';ctx.fillText('#'+id,x+3,y-6)
     ctx.fillStyle='#fff';ctx.fillText('#'+id,x+2,y-8)
   }
   if(review){
     const frame=1+Math.floor(film.currentTime*data.fps)
     const point=paths[review.id].find(p=>p[0]<=frame&&frame-p[0]<(data.step||2))
     if(point){
       ctx.beginPath();ctx.arc(point[1],point[2],w*.015,0,Math.PI*2)
       ctx.strokeStyle='#ffcf4d';ctx.lineWidth=Math.max(2,w/500);ctx.stroke()
     }
     legend.textContent='回看 #'+review.id+' · 黄圈标出当前采样中心及低位移半径。'
   }
 }
 buttons.forEach((b,i)=>b.onclick=()=>{
   review=null
   buttons.forEach(el=>el.classList.toggle('primary',el===b))
   if((mode===1)!==(i===1)){const t=film.currentTime;film.src=i===1?src.replace(/src$/,'result'):src;film.currentTime=t}
   mode=i;legend.textContent=i===1?'模型标注视频':'原始视频';draw()
 })
 pick.onchange=()=>{review=null;draw()}
 function updateReview(){
   if(!review)return
   if(film.currentTime>=review.stop){
     const end=review.stop
     review=null
     film.pause()
     film.currentTime=end
   }
   draw()
 }
 film.addEventListener('timeupdate',updateReview)
 function followInterval(active){
   if(review!==active||!film.requestVideoFrameCallback)return
   film.requestVideoFrameCallback(()=>{
     if(review!==active)return
     updateReview()
     followInterval(active)
   })
 }
 document.querySelectorAll('[data-jump]').forEach(button=>button.onclick=()=>{
   const id=button.dataset.jump,interval=data.review[id]
   buttons[2].click()
   pick.value=id
   review={id,stop:(interval.end-1)/data.fps}
   film.currentTime=(interval.start-1)/data.fps
   followInterval(review)
   film.scrollIntoView({block:'center'})
   draw()
   film.play().catch(()=>{legend.textContent='已定位到轨迹 #'+id+'，请点击播放。'})
 })
 draw()
})()
