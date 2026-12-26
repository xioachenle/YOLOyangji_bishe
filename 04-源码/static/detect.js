/* 检测页交互：图片/视频上传识别与实时摄像头。通过 window.mountDetect 支持页内切换后重新绑定。 */
(() => {
let cleanup=null
window.mountDetect=function(){
 if(cleanup){try{cleanup()}catch(e){}cleanup=null}
 const progress=$('#progress'),outcomes=$('#outcomes'),settings=$('#settings')
 if(!progress||!outcomes||!settings)return
 async function post(form){
  const res=await fetch('/analyze',{method:'POST',headers:{'X-CSRF-Token':token},body:form})
  if(res.redirected)throw new Error('登录已过期，请重新登录')
  const data=await res.json()
  if(!res.ok)throw new Error(data.error||'识别失败')
  for(const row of data.records||[]){
    const a=document.createElement('a');a.href='/record/'+row.id;a.className='link result'
    a.textContent=row.name+' · '+row.total+' 个目标，'+row.sick+' 只疑似异常　查看详情 →';outcomes.prepend(a)
  }
  for(const msg of data.errors||[]){
   const el=document.createElement('p');el.className='error';el.textContent=msg;outcomes.prepend(el)
  }
  return data
 }
 if($('#file')){
  let list=[],sample='',url=''
  function choose(files=[],s=''){
   const ext=$('#file').accept.split(',')
   if(Array.from(files).some(f=>!ext.some(x=>f.name.toLowerCase().endsWith(x)))){
     progress.textContent='文件类型不匹配，请按当前页面提示选择素材';return
   }
   list=Array.from(files);sample=s;outcomes.replaceChildren();progress.textContent=''
   const f=list[0],preview=$('#preview')
   if(url)URL.revokeObjectURL(url)
   const clip=$('#clip'), video=s.endsWith('mp4')||f&&/\.(mp4|avi|mov|mkv|webm)$/i.test(f.name)
   clip.pause();clip.removeAttribute('src');clip.hidden=!video
   preview.hidden=video||(!s&&!f)
   if(f)url=URL.createObjectURL(f)
   if(video)clip.src=s?'/demo-clip':url
   else if(f||s)preview.src=s?'/sample/'+s:url
   $('#chip').textContent=s||f?'等待识别':'选择素材'
   all('.sample-card').forEach(b=>{
     const on=b.dataset.sample?b.dataset.sample===s:!!f
     b.classList.toggle('is-on',on);b.setAttribute('aria-pressed',String(on))
   })
   $('#prompt').textContent=s?'已选示例 · '+s:list.length?'已选择 '+list.length+' 个文件':'拖放图片或视频，或点击选择'
   $('#queue').textContent=list.map(f=>f.name).join('、')
  }
  const drop=$('#drop')
  $('#file').onchange=e=>choose(e.target.files)
  $('#clear').onclick=()=>{$('#file').value='';choose()}
  drop.ondragover=e=>{e.preventDefault();drop.classList.add('drag')}
  drop.ondragleave=()=>drop.classList.remove('drag')
  drop.ondrop=e=>{e.preventDefault();drop.classList.remove('drag');choose(e.dataTransfer.files)}
  all('[data-sample]').forEach(b=>b.onclick=()=>choose([],b.dataset.sample))
  $('#uploadCard').onclick=()=>$('#file').click()
  $('#file').onclick=e=>e.target.value=''
  choose([],$('[data-sample]').dataset.sample)
  const mode=settings.elements.mode
  if(mode){
    mode.onchange=()=>all('[data-scheme]').forEach(b=>{
      const on=b.dataset.scheme===mode.value
      b.classList.toggle('is-on',on);b.setAttribute('aria-pressed',String(on))
    })
    all('[data-scheme]').forEach(b=>b.onclick=()=>{mode.value=b.dataset.scheme;mode.onchange()})
    mode.onchange()
  }
  $('#run').onclick=async()=>{
    if(!sample&&!list.length){progress.textContent='请先选择文件或示例';return}
    if(list.length>40||list.reduce((n,f)=>n+f.size,0)>300*1024*1024){progress.textContent='请减少文件数量或体积';return}
    const form=new FormData(settings)
    if(sample)form.set('sample',sample)
    list.forEach(f=>form.append('file',f))
    const controls=all('#clear,#run,#file,#uploadCard,[data-scheme],[data-sample],#settings select,#settings input')
    $('.scan-beam').hidden=false;$('#chip').textContent='正在识别'
    controls.forEach(b=>b.disabled=true);drop.style.pointerEvents='none'
    outcomes.replaceChildren();progress.textContent='正在识别，请保持本页打开…'
    try{
      const data=await post(form)
      progress.textContent='处理完成 · 成功 '+data.records.length+' 个，失败 '+data.errors.length+' 个'
      if(data.records.length===1&&!data.errors.length)location.href='/record/'+data.records[0].id
    }catch(e){progress.textContent=e.message}
    finally{$('.scan-beam').hidden=true;$('#chip').textContent='重新识别';controls.forEach(b=>b.disabled=false);drop.style.pointerEvents=''}
  }
  cleanup=()=>{if(url)URL.revokeObjectURL(url)}
 }else{
  const video=$('#stream'),output=$('#output'),snap=$('#capture'),start=$('#start'),stop=$('#stop'),canvas=document.createElement('canvas')
  const replay=$('#replay');let session=0,demoMode=false
  function end(){
    session++;video.srcObject?.getTracks().forEach(t=>t.stop());video.pause();video.srcObject=null;video.removeAttribute('src');video.load();replay.disabled=false
    video.hidden=output.hidden=true;$('#idle').hidden=false;start.disabled=false;stop.disabled=snap.disabled=true
  }
  async function frame(id,save=false){
    if(session!==id||!video.videoWidth)return
    canvas.width=Math.min(video.videoWidth,1080);canvas.height=Math.round(canvas.width*video.videoHeight/video.videoWidth)
    canvas.getContext('2d').drawImage(video,0,0,canvas.width,canvas.height)
    const form=new FormData(settings)
    form.set('file',await new Promise(r=>canvas.toBlob(r,'image/jpeg',.9)),'现场巡检-'+Date.now()+'.jpg')
    if(demoMode)form.set('replay','1')
    form.set('live',save?'save':'preview')
    const result=await post(form)
    if(save||session!==id)return
    if(!result.image)throw new Error('帧检测失败')
    output.src='data:image/jpeg;base64,'+result.image;output.hidden=false;video.hidden=true
    progress.textContent=(demoMode?'演示视频':'现场摄像头')+' · 识别 '+result.total+' 只 · 疑似异常 '+result.sick+' 只 · '+result.ms+' ms'
    setTimeout(()=>frame(id).catch(failed),260)
  }
  function failed(e){end();progress.textContent='无法继续检测，请检查摄像头及权限。'+e.message}
  async function begin(demo){
    demoMode=demo;replay.disabled=true
    start.disabled=true;progress.textContent='正在连接摄像头…'
    try{
     video.loop=demo
     if(demo)video.src='/demo-clip'
     else video.srcObject=await navigator.mediaDevices.getUserMedia({video:true,audio:false})
     await video.play()
     video.hidden=false;$('#idle').hidden=true;stop.disabled=snap.disabled=false
     progress.textContent='正在分析首帧…';await frame(++session)
    }catch(e){failed(e)}
  }
  start.onclick=()=>begin(false);replay.onclick=()=>begin(true)
  snap.onclick=async()=>{snap.disabled=true;try{await frame(session,true)}catch(e){failed(e)}finally{snap.disabled=stop.disabled}}
  stop.onclick=()=>{end();progress.textContent='监控已停止'}
  cleanup=end
 }
}
window.addEventListener('pagehide',()=>{if(cleanup){try{cleanup()}catch(e){}}})
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',()=>window.mountDetect())
else window.mountDetect()
})()
