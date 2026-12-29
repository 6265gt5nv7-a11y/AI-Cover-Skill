'use strict';
const $=id=>document.getElementById(id), all=sel=>[...document.querySelectorAll(sel)];
const paths={
 search:'M17.5 10a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0M15.5 15.5 22 22',
 star:'m12 2 3.1 6.4 7 1-5.1 5 1.2 7-6.2-3.3-6.2 3.3 1.2-7-5.1-5 7-1Z',
 rename:'M15 5l4 4M4 16 17 3q1-1 2 0l2 2q1 1 0 2L8 20l-5 1ZM13 21h8',
 trash:'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',
 pause:'M8 5v14m8-14v14',
 logo:'M2 10v4m5-9v14M12 2v20M17 7v10m5-8v6',wave:'M2 10v4m5-9v14M12 3v18m5-14v10m5-8v6',
 mic:'M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0ZM5 10v1a7 7 0 0 0 14 0v-1M12 18v4m-4 0h8',
 folder:'M2 6q0-2 2-2h5l2 3h9q2 0 2 2v9q0 2-2 2H4q-2 0-2-2ZM3 10h18',
 settings:'M10 2h4l1 3 3 1 2 0 2 4-2 2 2 3-2 3-3 0-2 2-1 2h-4l-1-3-3-1H4l-2-4 2-2-2-3 2-3h3l2-2Z M15.5 12a3.5 3.5 0 1 0-7 0 3.5 3.5 0 1 0 7 0',
 help:'M22 12a10 10 0 1 0-20 0 10 10 0 1 0 20 0M9 9a3 3 0 1 1 5 2c-1 1-2 1-2 3m0 3v.2',
 upload:'M12 16V3m-5 5 5-5 5 5M4 15v4q0 2 2 2h12q2 0 2-2v-4',play:'M6 4v16l14-8Z',right:'m9 6 6 6-6 6',down:'m6 9 6 6 6-6',check:'m5 12 4 4 10-10',
 lock:'M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3m-4 4v3'
};
const icon=k=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${k==='logo'||k==='check'?2.6:1.8}" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[k]}"/></svg>`;
all('[data-i]').forEach(e=>e.innerHTML=icon(e.dataset.i));
const voices={
 feiyu_v2:['大肥鱼','可爱 · 憨厚','#ffdbbd','#ff7638','仅限个人非商业使用','M68 43Q99 16 92 54Q100 91 68 65M28 34Q51 5 55 38M10 54C10 18 79 14 79 54C79 91 10 92 10 54'],
 quill:['Quill','温柔 · 自然','#e1dcff','#9c85ea','遵循 Hitsune Kumi 使用条款','M24 74Q8 62 20 43C4 10 40 7 49 31C64 4 96 17 80 44Q95 80 52 84Z'],
 narrator:['Narrator','清亮 · 通透','#cdeaff','#61b8ef','CC BY-NC-SA 4.0 · 非商业使用','M26 78C1 77 3 44 25 42C23 14 61 7 68 35C96 27 101 76 76 78Z'],
 boyish:['Boyish','轻快 · 少年','#d7efcf','#85bf65','遵循 Hitsune Kumi 使用条款','M19 52Q7 2 37 30L54 28Q89 0 80 47Q99 82 53 84Q8 85 19 52'],
 juan:['Juan','低沉 · 磁性','#ffe5a6','#efa631','仅限个人评估，未核实再分发许可','M21 42C-2 23 36 1 39 27L62 27C68 1 100 25 79 42C96 95 5 95 21 42']};
function face(key){
 const [,,bg,c,,d]=voices[key], x=key==='feiyu_v2'?38:50;
 return `<svg class="face" viewBox="0 0 100 100"><circle cx="50" cy="50" r="50" fill="${bg}"/><path d="${d}" fill="${c}"/><ellipse cx="${x}" cy="66" rx="21" ry="13" fill="white" opacity=".22"/>
 <g transform="translate(${x},53)" fill="#332621"><ellipse cx="-11" rx="2.7" ry="4.3"/><ellipse cx="11" rx="2.7" ry="4.3"/><path d="M-4 5q4 6 8 0" stroke="#332621" fill="none" stroke-width="2.4" stroke-linecap="round"/><g fill="#ff7563" opacity=".7"><ellipse cx="-19" cy="6" rx="5" ry="3"/><ellipse cx="19" cy="6" rx="5" ry="3"/></g></g>
 <path d="M81 13l2 7 7 2-7 2-2 7-2-7-7-2 7-2Z" fill="white"/></svg>`
}
function coverArt(){
 const el=$('art'), w=el.clientWidth,h=el.clientHeight;if(!w)return;
 el.width=w*2;el.height=h*2;
 const c=el.getContext('2d');c.scale(2,2);
 const circle=(r,color,stroke=false)=>{c.beginPath();c.arc(0,0,r,0,7);if(stroke){c.strokeStyle=color;c.stroke()}else{c.fillStyle=color;c.fill()}};
 const x=w*(w<520?.84:.787),y=h*.62,r=Math.min(w*.175,h*.72);
 c.save();c.translate(x,y);circle(r*1.34,'#fff6d850');c.restore();
 for(let i=0;i<43;i++){
 c.beginPath();c.moveTo(w*.26,h*1.06);
 c.bezierCurveTo(w*.48,h*(1.32-i*.019),w*.48,h*(-.13+i*.019),w*.66,h*.56);
 c.bezierCurveTo(w*.79,h*(1.05-i*.016),w*.88,h*(.65-i*.02),w*1.04,h*(.04+i*.021));
 c.strokeStyle='rgba(255,95,31,.42)';c.lineWidth=.85;c.stroke()}
 c.save();c.translate(x,y);c.rotate(-.33);c.scale(1,.96);
 c.shadowColor='#91240842';c.shadowBlur=50;c.shadowOffsetY=22;circle(r,'#a23a19');c.shadowColor='transparent';c.translate(0,-4);
 const g=c.createConicGradient(.35,0,0);['#f53812','#ff7734','#ffad66','#f34a18','#d83314','#ff7236','#ff9959','#fa511e','#f53812'].forEach((v,i)=>g.addColorStop(i/8,v));circle(r,g);
 for(let i=r-3;i>r*.41;i-=2.4){c.lineWidth=.9;circle(i,'#94291366',true);c.lineWidth=.6;circle(i-1,'#ffdab67a',true)}
 circle(r*.408,'#ce4016');circle(r*.386,'#fff5dc');c.lineWidth=1;circle(r*.345,'#edb68c',true);
 c.fillStyle='#552c21';c.textAlign='center';c.font='bold '+r*.076+'px Arial';c.fillText('S H E N G  Y U',0,-r*.18);c.font=r*.064+'px Arial';c.fillText('STEREO   •   33⅓',0,r*.22);circle(r*.06,'#e0a887');circle(r*.042,'#582d19');c.restore();
 for(let [a,b,s] of [[.55,.22,13],[.59,.34,5],[.95,.67,10],[.9,.16,7]]){
 c.save();c.translate(w*a,h*b);c.fillStyle='#fff8e8';c.beginPath();c.moveTo(0,-s*1.3);for(let i=0;i<4;i++){c.quadraticCurveTo(0,0,s*1.3,0);c.rotate(Math.PI/2)}c.fill();c.restore()}
}
new ResizeObserver(coverArt).observe($('art'));
let config,voice='feiyu_v2',mode='lite',song='',nameOfSong='',items=[],item,tool='legato',busy=false,notice,monitor,activePage='home';
const labels={preview:'试听',full:'完整翻唱',legato:'自然连音',soften:'柔化发音',sustain:'延长尾音',restore:'异常回退',lyrics:'歌词纠音'};
const pages={home:['翻唱工作室','选一首歌，换一种声音。'],voices:['音色库','挑选声音，先用自己的歌试一段。'],history:['我的作品','点击头像试听，展开同名歌曲查看其他版本。'],setup:['环境设置','首次安装需要联网，以后双击即可使用。'],editor:['试听与精修','选中一段声音，试试不同的处理方式。']};
function toast(s){$('toast').textContent=s;$('toast').hidden=false;clearTimeout(notice);notice=setTimeout(()=>$('toast').hidden=true,4800)}
function esc(s){let d=document.createElement('span');d.textContent=s;return d.innerHTML}
async function request(path,data){
 const res=await fetch('/api/'+path,data===undefined?{}:{method:'POST',headers:{'X-Studio':'1','Content-Type':data instanceof File?'application/octet-stream':'application/json'},body:data instanceof File?data:JSON.stringify(data)});
 const obj=await res.json();if(!res.ok)throw Error(typeof obj.detail==='string'?obj.detail:'请检查输入的时间和音高');return obj
}
window.addEventListener('unhandledrejection',e=>toast(e.reason.message||'无法连接本地工作室，请重新启动'));
function go(page){
 const fromEditor=activePage==='editor'&&item;
 if(page!=='home')$('original').pause();
 activePage=page;
 for(const id in pages)$(id).hidden=id!==page;
 [$('title').textContent,$('subtitle').textContent]=pages[page];
 all('aside button').forEach(b=>b.classList.toggle('on',b.dataset.nav===(page==='editor'?'history':page)));
 if(page==='history')historyList();if(page==='voices'){updateVoiceActions();samples()}
 if(page==='setup'){
  $('imode').value=fromEditor?item.mode:mode;
  $('ivoice').value=fromEditor?item.voice:voice;updateEstimate()
 }
 if(page==='home')updateMode();else updateStatus();
 scrollTo(0,0);
}
all('[data-nav]').forEach(b=>b.onclick=()=>go(b.dataset.nav));
$('help').onclick=()=>$('guide').showModal();$('got').onclick=()=>$('guide').close();
$('viewSetup').onclick=()=>go('setup');
$('advanced').onclick=()=>{$('extra').hidden=!$('extra').hidden};
const modeNames={lite:'轻量',standard:'标准',pro:'专业'};
const mb=b=>Math.ceil(b/1e6)+' MB';
function modeReady(m){
 const entry=config?.modes[m];
 return !!entry&&!entry.deps.length&&!entry.bytes
}
function ready(m=mode,k=voice){return modeReady(m)&&config.voices[k]?.bytes===0}
function availableChoice(){
 if(!config)return null;
 const order=mode==='pro'?['pro','standard','lite']:[mode,'lite','standard','pro'];
 const m=order.find(modeReady);
 const k=[voice,...Object.keys(voices)].find(key=>config.voices[key]?.bytes===0);
 return m&&k?{mode:m,voice:k}:null
}
function updateActions(){
 $('preview').disabled=busy||!ready();
 $('full').disabled=busy||!ready();
 $('install').disabled=busy||!config;
 $('lyricsModel').disabled=busy||!config?.lyrics;
 $('forecast').hidden=!ready()
}
function showNeeds(){
 const panel=$('warn');
 panel.hidden=!config||ready();
 if(panel.hidden)return;
 const m=config.modes[mode],v=config.voices[voice],needs=[];
 if(m.deps.length)needs.push(m.deps.length+' 项依赖');
 if(m.bytes)needs.push('分离模型约 '+mb(m.bytes));
 if(v.bytes)needs.push(voices[voice][0]+' 音色约 '+mb(v.bytes));
 $('needsTitle').textContent=modeReady(mode)?voices[voice][0]+' 音色尚未安装':modeNames[mode]+'模式尚未就绪';
 $('needsText').textContent='还需安装 '+needs.join('、')+'。'+(song?'已保留歌曲和试听位置。':'');
 const alternative=availableChoice(),btn=$('useReady');
 btn.hidden=!alternative;
 if(!btn.hidden){
  const changes=[];
  if(alternative.mode!==mode)changes.push(modeNames[alternative.mode]+'模式');
  if(alternative.voice!==voice)changes.push(voices[alternative.voice][0]);
  btn.textContent='切换到'+changes.join(' · ');
  btn.onclick=()=>{
   mode=alternative.mode;
   if(voice!==alternative.voice)selectVoice(alternative.voice);else updateMode();
   toast('已切换，可以直接试听')
  }
 }
}
function updateVoiceActions(){
 if(!config)return;
 for(const button of all('[data-use]')){
  const key=button.dataset.use,bytes=config.voices[key].bytes;
  const current=!bytes&&key===voice;
  const row=button.closest('.panel');
  row.querySelector('.currentVoice').hidden=!current;
  button.textContent=bytes?'下载音色 · '+mb(bytes):current?'返回工作室':'使用此音色';
  button.setAttribute('aria-label',button.textContent+' · '+voices[key][0]);
  button.onclick=()=>{
   if(bytes){
    go('setup');
    $('ivoice').value=key;
    updateEstimate();
    return
   }
   if(voice!==key)selectVoice(key);
   go('home')
  }
 }
}
function selectVoice(k){
 voice=k;$('ivoice').value=k;$('pitch').value=config?.voices[k].pitch??(k==='feiyu_v2'?3:0);
 all('[data-voice]').forEach(b=>{b.classList.toggle('on',b.dataset.voice===k);b.setAttribute('aria-pressed',String(b.dataset.voice===k))});updateMode()
}
function updateStatus(){
 if(!config)return;
 const editing=activePage==='editor'&&item;
 const m=editing?item.mode:mode,k=editing?item.voice:voice;
 const detail=activePage==='home'?' · '+modeNames[m]:'';
 $('status').innerHTML=ready(m,k)?'<em></em>环境就绪'+detail:'查看所需组件 ›'
}
function updateMode(){
 forecast();
 $('imode').value=mode;
 all('[data-mode]').forEach(b=>{
  const k=b.dataset.mode,ok=modeReady(k);
  b.classList.toggle('on',k===mode);
  b.setAttribute('aria-pressed',String(k===mode));
  b.innerHTML=modeNames[k]+'<small class="'+(ok?'installed':'pending')+'">'+(!config?'检测中':ok?'已安装':'待安装')+'</small>';
 });
 $('modehint').textContent={lite:'普通电脑也能跑，适合先试一段',standard:'分离主唱与和声，适合制作整曲',pro:'试听和整曲都会分离主唱与和声，并对主唱轻度降噪'}[mode];
 updateActions();showNeeds();
 if(!config)return;
 updateStatus();
 if(modeReady(mode)){
  try{sessionStorage.setItem('studioMode',mode)}catch{}
 }
 all('[data-voice]').forEach(b=>{
  const missing=config.voices[b.dataset.voice].bytes;
  b.querySelector('.voiceState').hidden=!missing
 });
 updateVoiceActions();
 updateEstimate()
}
for(const key of ['cards','library']){
 $(key).innerHTML=Object.entries(voices).map(([k,v])=>`<button class="voice" data-voice="${k}">${face(k)}<i class="tick">${icon('check')}</i>${v[0]}<small>${v[1]}</small><small class="voiceState" hidden>待安装</small></button>`).join('')
}
$('ivoice').innerHTML=Object.keys(voices).map(k=>'<option value="'+k+'">'+voices[k][0]+'</option>').join('');
all('[data-voice]').forEach(b=>b.onclick=()=>{
 const key=b.dataset.voice;
 if(activePage==='voices'&&config?.voices[key].bytes){
  toast(voices[key][0]+' 尚未安装，请在下方点击「下载音色」查看详情');return
 }
 if(key!==voice)selectVoice(key);
 if(activePage==='voices')toast('已选择 '+voices[voice][0]+'，返回工作室即可使用')
});
all('[data-mode]').forEach(b=>b.onclick=()=>{mode=b.dataset.mode;updateMode()});
selectVoice(voice);
async function detect(first=false){
 config=await request('status');
 if(first){
  let remembered;
  try{remembered=sessionStorage.getItem('studioMode')}catch{}
  mode=Object.hasOwn(modeNames,remembered)&&modeReady(remembered)?remembered:
   config.gpu&&modeReady('standard')?'standard':availableChoice()?.mode||'lite';
  selectVoice(Object.keys(voices).find(k=>!config.voices[k].bytes)||voice)
 }
 $('checks').innerHTML='<div class="panel"><h2>本机检测</h2><p>网页 Python '+config.python+'　·　可用空间 '+config.disk+' GB　·　'+(config.gpu?'检测到 NVIDIA 显卡，整曲推荐标准模式':'普通电脑推荐轻量模式')+'</p><p>'+(config.rubber?'✓ FFmpeg 和变调连音组件可用':'部分变调功能需要带 rubberband 的 FFmpeg。Windows 可在终端运行 winget install Gyan.FFmpeg，安装后重启工作室。')+'</p></div>';
 $('voiceinfo').innerHTML=Object.keys(voices).map(k=>`<div class="panel">${face(k)}<span><b>${voices[k][0]}</b><small class="currentVoice" hidden>当前使用</small><p>${voices[k][4]}</p></span><div class="voiceButtons"><button data-use="${k}"></button></div></div>`).join('');
 if(activePage==='voices')samples();
 $('lyricStatus').textContent=config.lyrics?'可选模型约 '+mb(config.lyrics):'中文识别模型已安装';

 updateMode()
}
function updateEstimate(){
 if(!config)return;
 const m=config.modes[$('imode').value],k=$('ivoice').value,n=m.bytes+config.voices[k].bytes;
 const msg=(m.deps.length?'需要安装 '+m.deps.length+' 项依赖，建议预留 '+($('imode').value==='lite'?'6':'12')+' GB。':'依赖已就绪。')+(n?'另需下载模型约 '+mb(n)+'。':'模型已就绪。');
 $('estimate').textContent=msg+' 新依赖单独安装在 .venv-studio-*，模型默认保存在 models/assets。'+voices[k][4]+'。';
 $('install').textContent=n||m.deps.length?'安装所选项目':'使用此配置';
}
$('imode').onchange=$('ivoice').onchange=updateEstimate;
$('refresh').onclick=async()=>{await detect();toast('检测完成')};
function applyChoice(m,k){
 mode=m;
 if(voice===k)updateMode();else selectVoice(k);
 go('home')
}
$('install').onclick=()=>{
 const chosenMode=$('imode').value,chosenVoice=$('ivoice').value;
 const installed=ready(chosenMode,chosenVoice);
 if(installed)return applyChoice(chosenMode,chosenVoice);
 if(!confirm($('estimate').textContent+'\n安装并检查通过后再切换。若默认下载源不可用，会尝试官方源。继续吗？'))return;
 submit({action:'install',mode:chosenMode,voice:chosenVoice})
};
$('lyricsModel').onclick=()=>{if(confirm('下载约 '+mb(config.lyrics)+' 的中文识别模型到本地模型目录？'))submit({action:'lyrics_model'})};
const clock=t=>Math.floor(t/60).toString().padStart(2,'0')+':'+Math.floor(t%60).toString().padStart(2,'0');
const original=$('original'),player=$('audition'),wave=$('waveform'),offset=$('offset');
function setSong(id,name,time){
 song=id;nameOfSong=name;$('filename').textContent=name;$('empty').hidden=true;$('song').hidden=false;
 original.onloadedmetadata=()=>{
  if(!Number.isFinite(original.duration)||original.duration>1800){toast('请使用 30 分钟以内的歌曲');song='';return}
  offset.value=0;adjust();offset.value=time??Math.min(+offset.max,Math.floor(original.duration*.35));offset.oninput()
 };
 original.onerror=()=>{toast('浏览器无法播放该文件，请换一首歌');song=''};
 original.src='/api/audio/'+id;
}
function adjust(){
 forecast();
 const len=Math.min(+$('duration').value,Math.floor(original.duration||30));
 offset.max=Math.max(0,(original.duration||0)-len);
 $('clock').value=clock(+offset.value)
}
$('duration').onchange=adjust;
offset.oninput=()=>{original.currentTime=+offset.value;$('clock').value=clock(+offset.value)};
$('choose').onclick=$('replace').onclick=()=>$('file').click();
async function upload(f){
 if(!f||!/[.](mp3|flac|wav)$/i.test(f.name)||f.size>150*1024*1024)throw Error('请选择 150 MB 以内的 MP3、WAV 或 FLAC');
 return (await request('upload?name='+encodeURIComponent(f.name),f)).id
}
async function loadFile(f){if(!f)return;const id=await upload(f);setSong(id,f.name)}
$('file').onchange=e=>{loadFile(e.target.files[0]);e.target.value=''};
$('drop').ondragover=e=>{e.preventDefault();$('drop').classList.add('over')};
$('drop').ondragleave=()=>$('drop').classList.remove('over');
$('drop').ondrop=e=>{e.preventDefault();$('drop').classList.remove('over');loadFile(e.dataTransfer.files[0])};
function setBusy(value){
 busy=value;
 $('apply').disabled=busy;updateActions()
}
async function submit(data){
 if(busy)return toast('已有任务正在运行');
 original.pause();setBusy(true);
 try{const j=await request('task',data);watch(j)}catch(e){setBusy(false);throw e}
}
// Typical duration ranges, calibrated with recent runs on this computer.
function estimate(action,seconds,selected){
 const length=Number(seconds);
 if(!length||!['preview','full'].includes(action))return null;
 const samples=items.filter(r=>r.action===action&&r.mode===selected&&r.runtime_s>0&&
  r.seconds>=length*.65&&r.seconds<=length*1.55).slice(0,5)
  .map(r=>r.runtime_s*length/r.seconds).sort((a,b)=>a-b);
 if(samples.length){
  const mid=samples[Math.floor(samples.length/2)];
  return {low:mid*.75,high:mid*1.5,local:true}
 }
 const scale=selected==='lite'?1:selected==='standard'?1.35:1.5;
 return {low:(14+length*1.5)*scale,high:(55+length*5)*scale,local:false}
}
function rangeText(low,high){
 if(high<90)return Math.max(5,Math.floor(low/5)*5)+'–'+Math.ceil(high/5)*5+' 秒';
 const a=Math.max(.5,Math.floor(low/30)/2),b=Math.ceil(high/30)/2;
 return (a===b?a:a+'–'+b)+' 分钟'
}
function forecast(){
 const chosen=+$('duration').value;
 const len=Math.min(chosen,Math.floor($('original').duration||chosen));
 $('preview').querySelector('span').textContent=modeNames[mode]+'试听 '+len+' 秒';
 const preview=estimate('preview',len,mode);
 const full=estimate('full',$('original').duration,mode);
 const parts=[];
 if(len>=15&&preview&&ready())parts.push('试听 '+len+' 秒预计 '+rangeText(preview.low,preview.high)+(preview.local?'（本机估算）':''));
 if(full&&ready())parts.push('整曲预计 '+rangeText(full.low,full.high)+(full.local?'（本机估算）':''));
 $('forecast').textContent=parts.length===0?'':parts.join('　·　')+(preview?.local||full?.local?'':'　首次运行可能更久')
}
function showJob(j){
 const elapsed=j.elapsed||0,pct=j.percent;
 $('step').textContent=(['preview','full'].includes(j.action)?modeNames[j.mode]+' · ':'')+j.stage;
 $('elapsed').textContent='已用 '+clock(elapsed);
 $('stageTime').textContent='本步骤 '+clock(j.stageSeconds||0);
 const meter=$('meter'),known=Number.isFinite(pct);
 meter.classList.toggle('moving',!known&&j.state==='running');
 if(known)meter.setAttribute('aria-valuenow',pct);else meter.removeAttribute('aria-valuenow');
 $('fill').style.width=known?pct+'%':'0';
 const est=estimate(j.action,j.seconds,j.mode);
 const overdue=est&&elapsed>=est.high;
 let hint='任务正在本机运行，可以切换页面。请保持启动窗口开启。';
 let eta='按实际步骤更新';
 if(est&&known){
  const left=1-pct/100;
  const high=Math.max(est.high*left*.65,Math.min(est.high-elapsed,est.high*left*1.4));
  const low=Math.max(est.low*left*.5,Math.min(est.low-elapsed,est.low*left));
  eta='约 '+pct+'%　'+(overdue?'已超过预估时间':high<15?'预计剩余不到 15 秒':'预计剩余 '+rangeText(low,high));
  if(overdue)hint='尚未收到完成或失败通知，已超出预计时长。可以展开运行记录查看详情。'
 }else if(['install','lyrics_model'].includes(j.action))eta='安装用时取决于网络速度';
 if(j.quiet>=60)hint='已 '+clock(j.quiet)+' 没有新日志，后台任务尚未退出。可展开运行记录检查当前步骤。';
 if(j.state==='error'){eta='未完成';hint='请展开运行记录查看原因。'}
 $('eta').textContent=eta;$('activity').textContent=hint
}
function watch(j){
 clearTimeout(monitor);
 const id=j.id;setBusy(true);$('progress').hidden=false;$('progress').className='';$('logs').textContent='';
 $('progress').querySelector('details').open=false;showJob(j);
 async function tick(){
  try{
   j=await request('job');
  }catch(e){
   $('activity').textContent='暂时无法连接本地服务，正在重试。请检查启动窗口，无需重复提交。';
   monitor=setTimeout(tick,3000);return
  }
  if(j.id!==id){
   setBusy(false);$('progress').hidden=true;
   if(j.state==='running')watch(j);else toast('任务状态已变更，请在我的作品中查看结果');
   return
  }
  showJob(j);
  if($('progress').querySelector('details').open||j.state==='error'){
   fetch('/api/log/'+id).then(r=>r.text()).then(text=>{
    if(j.id===id){$('logs').textContent=text;$('logs').scrollTop=$('logs').scrollHeight}
   }).catch(()=>{})
  }
  if(j.state==='running'){monitor=setTimeout(tick,1000);return}
  setBusy(false);
  if(j.state==='error'){
   $('progress').className='error';
   if(j.action==='install'){
    await detect();
    const alt=availableChoice();
    if(alt){
     mode=alt.mode;
     if(alt.voice!==voice)selectVoice(alt.voice);else updateMode();
     $('activity').textContent=modeNames[mode]+'仍可用，返回工作室即可使用。也可以在这里重试安装。'
    }
    $('imode').value=j.mode;$('ivoice').value=j.voice||voice;updateEstimate()
   }
   return
  }
  $('progress').hidden=true;
  if(j.action==='install'){
   await detect();
   if(ready(j.mode,j.voice)){applyChoice(j.mode,j.voice);toast(modeNames[mode]+'已就绪')}
   else toast('还有组件未就绪，请重新检测')
  }else if(j.action==='lyrics_model'){await detect();toast('中文识别模型已就绪')}
  else{items=await request('history');forecast();openWork(j.id)}
 }
 tick()
}
function generate(preview){
 if(!config)return toast('正在检测环境，请稍候');
 if(!ready()){showNeeds();return}
 if(!song){toast('请先选择一首歌');return $('file').click()}
 if(!original.duration)return toast('请等待原曲加载完成');
 if(preview&&original.duration<15)return toast('试听需要至少 15 秒，可以选择完整翻唱');
 const pitch=+$('pitch').value;
 if(!Number.isInteger(pitch)||Math.abs(pitch)>12)return toast('音高请填写 −12 至 12 的整数');
 submit({seconds:original.duration,action:preview?'preview':'full',song,voice,mode,pitch,start:preview?+offset.value:0,duration:preview?Math.min(+$('duration').value,Math.floor(original.duration)):20,soft:$('soft').checked})
}
$('preview').onclick=()=>generate(true);$('full').onclick=()=>generate(false);
let peaks=[],drag=null,stopAt=0,editRow=null,editTime=0,waveRequest=0;
original.addEventListener('play',()=>{if(!original.paused)player.pause()});
player.addEventListener('play',()=>{if(!player.paused)original.pause()});
function syncSampleButtons(){
 const audio=player;
 for(const btn of all('[data-sample]')){
  const playing=btn.dataset.sample===audio.dataset.id&&!audio.paused;
  btn.textContent=playing?'暂停播放':'试听作品';
  const key=btn.parentElement.querySelector('[data-use]').dataset.use;
  btn.setAttribute('aria-label',btn.textContent+' · '+voices[key][0])
 }
}
async function samples(){
 const list=await request('history');
 items=list;
 all('[data-sample]').forEach(b=>b.remove());
 for(const b of all('[data-use]')){
  const r=list.find(x=>x.voice===b.dataset.use);
  if(!r)continue;
  const btn=document.createElement('button');
  btn.dataset.sample=r.id;
  btn.textContent='试听作品';
  btn.setAttribute('aria-label','试听作品 · '+voices[r.voice][0]);
  btn.onclick=()=>playWork(r);
  b.before(btn)
 }
 syncSampleButtons()
}
$('refList').onchange=()=>{$('reference').hidden=!!$('refList').value};
function openWork(id){
 item=items.find(x=>x.id===id);if(!item)return go('history');
 go('editor');$('track').textContent=(item.title||item.name)+' · '+voices[item.voice][0]+' · '+labels[item.action];
 $('metrics').textContent=modeNames[item.mode]+'模式'+(item.denoise?' · 主唱降噪 '+item.denoise:'')+'　'+item.seconds+' 秒　'+item.lufs+' LUFS　真峰值 '+item.peak+' dBTP';
 $('download').href='/api/audio/'+id;$('download').download=(item.title||item.name.replace(/\.[^.]*$/,'')).replace(/[\\/:*?"<>|]/g,'_')+'-'+voices[item.voice][0]+'-'+labels[item.action]+'.wav';
 const compatible=items.filter(r=>r.id!==item.id&&['song','voice','pitch','start','seconds'].every(k=>r[k]===item[k]));
 $('refList').innerHTML='<option value="">上传备用干声</option>'+compatible.map(r=>'<option value="'+r.id+'">'+esc(r.title||labels[r.action])+' · '+new Date(r.created*1000).toLocaleTimeString()+'</option>').join('');
 $('reference').hidden=false;
 if(item.changes!=null)$('metrics').textContent+='　替换 '+item.changes+' 处';
 $('ab').hidden=!item.parent;$('reference').value='';$('words').value='';
 $('risks').innerHTML=item.events.length?'建议复听（可能是正常换气） '+item.events.map((e,i)=>`<button data-risk="${i}">${e.start.toFixed(2)}–${e.end.toFixed(2)} 秒</button>`).join(''):'未检测到明显断音，请再试听确认。';
 all('[data-risk]').forEach(b=>b.onclick=()=>{const e=item.events[b.dataset.risk];range(Math.max(0,e.start-.4),Math.min(item.seconds,e.end+.4));listen()});
 range(0,Math.min(4,item.seconds));pick('legato');switchVersion(false,true)
}
$('useSong').onclick=()=>{mode=item.mode;selectVoice(item.voice);$('pitch').value=item.pitch;$('soft').checked=item.soft;go('home');setSong(item.song,item.name,item.start)};
$('undo').onclick=()=>openWork(item.parent);
$('before').onclick=()=>switchVersion(true);$('after').onclick=()=>switchVersion(false);
function editIsCurrent(){
 return !!editRow&&player.dataset.id===editRow.id
}
function syncEdit(){
 if(!editRow||activePage!=='editor')return;
 if(editIsCurrent())editTime=player.currentTime;
 const playing=editIsCurrent()&&!player.paused;
 const label=playing?'暂停当前版本':'播放当前版本';
 if($('editPlay').getAttribute('aria-label')!==label){
  $('editPlay').setAttribute('aria-label',label);
  $('editPlay').querySelector('i').innerHTML=icon(playing?'pause':'play')
 }
 $('editSeek').value=editTime;
 $('editClock').value=clock(editTime)+' / '+clock(item.seconds);
 draw()
}
$('editPlay').onclick=()=>{
 if(editIsCurrent()&&!player.paused){player.pause();return}
 playWork(editRow,(editIsCurrent()&&player.ended)||editTime>=item.seconds?0:editTime)
};
$('editSeek').oninput=()=>{
 editTime=+$('editSeek').value;
 if(editIsCurrent()){stopAt=0;player.currentTime=editTime}
 syncEdit()
};
async function switchVersion(before,reset=false){
 const current=editIsCurrent(),playing=!reset&&current&&!player.paused;
 const pos=reset?0:current?player.currentTime:editTime;
 editRow=before?items.find(r=>r.id===item.parent):item;
 if(!editRow)return toast('找不到上一版，请重新打开作品');
 editTime=pos;
 const src='/api/audio/'+editRow.id,seq=++waveRequest;
 $('before').classList.toggle('on',before);$('after').classList.toggle('on',!before);
 $('apply').disabled=busy||before;
 $('editSeek').max=item.seconds;
 if(!reset&&current){
  if(playing)playWork(editRow,pos);
  else selectTrack(editRow,pos)
 }
 peaks=[];syncEdit();
 const raw=await (await fetch(src)).arrayBuffer();
 const context=new OfflineAudioContext(1,1,11025);
 const data=(await context.decodeAudioData(raw)).getChannelData(0);
 if(seq!==waveRequest)return;
 const count=850;let max=.001;
 for(let i=0;i<count;i++){
  let peak=0;for(let n=Math.floor(i*data.length/count);n<(i+1)*data.length/count;n++)peak=Math.max(peak,Math.abs(data[n]));
  peaks.push(peak);max=Math.max(max,peak)
 }
 peaks=peaks.map(a=>a/max);draw()
}
function draw(){
 if(!item||!wave.clientWidth)return;
 const w=wave.width=wave.clientWidth*2,h=wave.height=240,c=wave.getContext('2d'),a=+$('from').value/item.seconds*w,b=+$('to').value/item.seconds*w;
 c.fillStyle='#ffdcca';c.fillRect(a,0,b-a,h);
 for(let x=0;x<w;x+=6){
  const amp=(peaks[Math.floor(x/w*peaks.length)]||.016)*105;
  c.fillStyle=x>=a&&x<=b?'#ed5425':'#99928c';c.fillRect(x,h/2-amp,4,amp*2)
 }
 c.fillStyle='#272321';c.fillRect(editTime/item.seconds*w,0,3,h)
}
function range(a,b){$('from').value=a.toFixed(2);$('to').value=b.toFixed(2);$('stable').value=(a+Math.min(.35,(b-a)*.5)).toFixed(2);draw()}
function at(e){return Math.min(1,Math.max(0,(e.clientX-wave.getBoundingClientRect().left)/wave.clientWidth))*item.seconds}
wave.onpointerdown=e=>{drag=at(e);wave.setPointerCapture(e.pointerId)};
wave.onpointermove=e=>{if(drag!==null)range(Math.min(drag,at(e)),Math.max(drag,at(e)))};
wave.onpointerup=e=>{if(drag!==null&&Math.abs(drag-at(e))<.03)range(drag,Math.min(drag+2,item.seconds));drag=null};
wave.onpointercancel=()=>drag=null;
$('from').oninput=$('to').oninput=draw;new ResizeObserver(draw).observe(wave);
function listen(){
 playWork(editRow,+$('from').value,+$('to').value)
}
$('loop').onclick=listen;
player.addEventListener('timeupdate',syncEdit);
player.addEventListener('seeked',syncEdit);
const tips={
 legato:'拖选 0.5–30 秒的完整乐句，可保留原唱的气声、转音和部分音色。变调需 FFmpeg 支持 rubberband。',
 soften:'选中突出的字，至少 0.08 秒。轻微降低音量与高频。',
 sustain:'选中稳定元音到希望收尾的位置，总长最多 6 秒。稳定段至少 0.15 秒，避开下个字。',
 restore:'检查整条人声，异常处回退到备用干声。请提供与当前作品同长度、同音色、同调并对齐的 44100 Hz 干声。',
 lyrics:'选择不超过 30 秒的一句，填写中文歌词，上传与当前作品对齐的另一版同音色干声，逐字择优。需先在环境设置下载中文模型。'};
$('tools').innerHTML=Object.keys(tips).map(k=>'<button data-tool="'+k+'">'+labels[k]+'</button>').join('');
function pick(k){
 tool=k;$('editTip').textContent=tips[k];$('vowel').hidden=k!=='sustain';$('words').hidden=k!=='lyrics';$('ref').hidden=!['restore','lyrics'].includes(k);
 all('[data-tool]').forEach(b=>b.classList.toggle('on',b.dataset.tool===k))
}
all('[data-tool]').forEach(b=>b.onclick=()=>pick(b.dataset.tool));
$('apply').onclick=async()=>{
 const start=+$('from').value,end=+$('to').value,stable=+$('stable').value,text=$('words').value;
 if(tool!=='restore'&&(start<0||end>item.seconds||end-start<.07999))return toast('请重新选取有效片段');
 if(tool==='legato'&&(end-start<.5||end-start>30))return toast('自然连音需要 0.5–30 秒');
 if(tool==='legato'&&item.pitch&&!config.rubber)return toast('请先安装支持 rubberband 的 FFmpeg');
 if(tool==='sustain'&&(stable-start<.15||end-stable<.08||end-start>6))return toast('请调整稳定段结束点，选区不超过 6 秒');
 if(tool==='lyrics'&&(config.lyrics||!config.onnx||!/[一-鿿]/.test(text)||end-start>30))return toast('请检查中文模型、歌词及选区时长');
 const reference=$('ref').hidden?'':$('refList').value||await upload($('reference').files[0]);
 submit({action:tool,parent:item.id,start,end,stable,reference,text})
};
(async()=>{items=await request('history');await detect(true);const j=await request('job');if(j.state==='running')watch(j);if(!availableChoice()&&!busy&&activePage==='home'&&!song)go('setup')})();
