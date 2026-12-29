'use strict';
// Keep the editor, reference chooser and voice samples limited to active works.
let shelf='all', trashed=[], filtered=[], managing=false, writing=false, libraryRequest=0;
const selected=new Set(), expanded=new Set();
const workName=r=>r.title||r.name;
const workDate=t=>new Date(t*1000).toLocaleString('zh-CN',{year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit'});
const shelfLabel={all:'全部作品',stars:'收藏',trash:'回收站'};
for(const [key,v] of Object.entries(voices))$('byVoice').add(new Option(v[0],key));

function setLibrary(rows){
 items=rows.filter(r=>!r.deleted);
 trashed=rows.filter(r=>r.deleted).sort((a,b)=>b.deleted-a.deleted);
 const playing=rows.find(r=>r.id===player.dataset.id);
 if(playing)describeTrack(playing);
 else if(player.dataset.id)stopAudition();
 forecast();renderShelf()
}
async function historyList(){
 const seq=++libraryRequest;
 const rows=await request('history?include_trash=true');
 if(seq!==libraryRequest)return;
 managing=false;selected.clear();setLibrary(rows)
}
function resetFilters(){
 $('findWork').value='';$('byKind').value='';$('byVoice').value='';
 filterChanged()
}
function filterChanged(){
 selected.clear();renderShelf()
}
$('findWork').oninput=filterChanged;
$('byKind').onchange=$('byVoice').onchange=$('byOrder').onchange=filterChanged;
$('clearFilters').onclick=resetFilters;
$('backToWorks').onclick=()=>go('history');
all('[data-shelf]').forEach(b=>b.onclick=()=>{
 if(shelf===b.dataset.shelf)return;
 shelf=b.dataset.shelf;managing=false;resetFilters()
});
$('multi').onclick=()=>{managing=!managing;selected.clear();renderShelf()};
$('pickUnstarred').onclick=()=>{
 selected.clear();
 filtered.filter(r=>!r.favorite).forEach(r=>selected.add(r.id));
 syncChecks()
};
$('checkAll').onchange=()=>{
 selected.clear();
 if($('checkAll').checked)filtered.forEach(r=>selected.add(r.id));
 syncChecks()
};
function syncChecks(){
 const count=selected.size;
 $('checkAll').checked=count>0&&count===filtered.length;
 $('checkAll').indeterminate=count>0&&count<filtered.length;
 $('checkAll').disabled=!filtered.length;
 $('pickUnstarred').hidden=!filtered.some(r=>r.favorite)||!filtered.some(r=>!r.favorite);
 $('selectedCount').textContent='已选 '+count+' 项';
 for(const b of all('#selection button:not(#pickUnstarred)'))b.disabled=!count||writing;
 all('[data-pick]').forEach(c=>{
  c.checked=selected.has(c.dataset.pick);
  c.closest('.work').classList.toggle('chosen',c.checked)
 })
}
function toolButton(action,label,svg,pressed){
 return '<button class="workIcon '+action+'" data-op="'+action+'" title="'+label+'" aria-label="'+label+'"'+
  (pressed==null?'':' aria-pressed="'+pressed+'"')+'>'+icon(svg)+'</button>'
}
function workRow(r,grouped){
 const voiceName=voices[r.voice][0],trash=shelf==='trash';
 const label=r.title||(grouped?voiceName+' · '+labels[r.action]:r.name);
 const dt=trash?'删除于 '+workDate(r.deleted):workDate(r.created);
 const details=[r.title||!grouped?voiceName:'',r.title||!grouped?labels[r.action]:'',modeNames[r.mode],
  r.kind==='preview'?clock(r.start)+' – '+clock(r.start+r.seconds):clock(r.seconds),dt].filter(Boolean);
 if(!grouped&&r.title)details.unshift(r.name);
 const star=toolButton('favorite',r.favorite?'取消收藏':'收藏','star',r.favorite);
 const buttons=trash?'<button data-op="restore">恢复</button><button class="danger" data-op="purge">彻底删除</button>':
  star+'<button data-op="open">试听与精修</button>'+toolButton('rename','重命名','rename')+toolButton('trash','移入回收站','trash');
 return `<article class="work row" data-id="${r.id}">
  ${managing?'<input type="checkbox" aria-label="选择作品" data-pick="'+r.id+'">':''}
  <button class="quickPlay" data-op="play" aria-label="播放作品">${face(r.voice)}<i>${icon('play')}</i></button>
  <div class="workText"><b>${r.favorite&&(managing||trash)?'<small class="starMark">★ 已收藏</small> ':''}${esc(label)}</b><p>${esc(details.join(' · '))}</p></div>
  ${managing?'':'<div class="workTools">'+buttons+'</div>'}
 </article>`
}
function renderShelf(){
 const lists={all:items,stars:items.filter(r=>r.favorite),trash:trashed};
 all('[data-shelf]').forEach(b=>{
  const key=b.dataset.shelf;
  b.classList.toggle('on',shelf===key);b.setAttribute('aria-pressed',String(shelf===key));
  b.innerHTML=shelfLabel[key]+' <small>'+lists[key].length+'</small>'
 });
 const query=$('findWork').value.trim().toLowerCase(),kind=$('byKind').value,v=$('byVoice').value;
 const order=$('byOrder').value,grouped=order==='group',trash=shelf==='trash';
 filtered=lists[shelf].filter(r=>
  (!kind||(kind==='edit'?!['preview','full'].includes(r.action):kind===r.action))&&
  (!v||r.voice===v)&&(!query||[r.title,r.name,voices[r.voice][0],labels[r.action],modeNames[r.mode]].join(' ').toLowerCase().includes(query)));
 if(order==='old')filtered.reverse();
 const groups=new Map();
 for(const r of filtered){
  const key=r.name.toLowerCase();
  if(!groups.has(key))groups.set(key,[]);
  groups.get(key).push(r)
 }
 const hasFilter=!!(query||kind||v);
 $('clearFilters').hidden=!hasFilter;
 $('matches').textContent=groups.size+' 组歌曲 · '+filtered.length+' 个作品'+(trash?'　移入回收站仍占用空间，彻底删除后无法恢复。':'');
 $('multi').textContent=managing?'完成管理':'批量管理';
 $('multi').classList.toggle('on',managing);$('multi').disabled=!managing&&!filtered.length;
 $('selection').hidden=!managing;
 $('bulkStar').hidden=trash;$('bulkStar').textContent=shelf==='stars'?'取消收藏':'收藏';
 $('bulkRestore').hidden=!trash;$('bulkRemove').textContent=trash?'彻底删除':'移入回收站';
 let html='';
 if(!filtered.length){
  const empty={all:'还没有作品。回到翻唱工作室，选择一首歌开始试听吧。',stars:'点击作品旁的星标，把满意的版本留在这里。',trash:'回收站是空的。'};
  html='<div class="panel shelfEmpty">'+(hasFilter?'没有找到符合条件的作品。':empty[shelf])+'</div>'
 }else if(grouped){
  for(const [key,rows] of groups){
   const open=managing||expanded.has(key);
   const more=rows.length>1&&!managing?`<button class="link" data-group="${rows[0].id}" aria-expanded="${open}">${open?'收起版本':'展开其他 '+(rows.length-1)+' 版'}${icon('down')}</button>`:'';
   html+=`<div class="songGroup"><div class="groupHead row"><h2>${esc(rows[0].name)}</h2><small>${rows.length} 版</small>${more}</div>${(open?rows:rows.slice(0,1)).map(r=>workRow(r,true)).join('')}</div>`
  }
 }else html='<div class="songGroup">'+filtered.map(r=>workRow(r,false)).join('')+'</div>';
 $('works').innerHTML=html;
 syncChecks();syncAudition()
}
// All work views share one persistent media element. Navigation never reloads it.
const bar=$('auditionBar');
new ResizeObserver(()=>{
 document.body.style.setProperty('--player-height',bar.offsetHeight+'px')
}).observe(bar);
function describeTrack(row){
 $('auditionName').textContent=workName(row);
 $('auditionInfo').textContent=[voices[row.voice][0],modeNames[row.mode],labels[row.action],row.deleted?'回收站':''].filter(Boolean).join(' · ');
 $('auditionFace').innerHTML=face(row.voice);
 $('nowPlaying').title=workName(row)+(row.deleted?' · 查看回收站':' · 试听与精修')
}
function syncAudition(){
 const playing=!player.paused&&!!player.dataset.id;
 bar.classList.toggle('playing',playing);
 for(const btn of all('.quickPlay')){
  const active=playing&&btn.closest('.work').dataset.id===player.dataset.id;
  btn.classList.toggle('playing',active);
  btn.setAttribute('aria-label',active?'暂停播放':'播放作品');
  btn.querySelector('i').innerHTML=icon(active?'pause':'play')
 }
 syncSampleButtons();syncEdit()
}
function stopAudition(){
 stopAt=0;player.pause();player.removeAttribute('src');delete player.dataset.id;
 player.load();bar.hidden=true;syncAudition()
}
$('endAudition').onclick=stopAudition;
$('nowPlaying').onclick=()=>{
 const id=player.dataset.id;
 if(trashed.some(r=>r.id===id)){
  shelf='trash';resetFilters();go('history')
 }else if(activePage!=='editor'||!editIsCurrent())openWork(id)
};
for(const event of ['play','pause','ended'])player.addEventListener(event,syncAudition);
function selectTrack(row,position){
 stopAt=0;
 if(player.dataset.id!==row.id){
  player.dataset.id=row.id;player.src='/api/audio/'+row.id
 }
 if(position!==undefined)player.currentTime=position;
 describeTrack(row);bar.hidden=false;
 syncAudition()
}
let segmentFrame;
function checkSegment(){
 if(!stopAt||player.paused)return;
 if(player.currentTime>=stopAt){stopAt=0;player.pause();return}
 segmentFrame=requestAnimationFrame(checkSegment)
}
player.addEventListener('pause',()=>{if(player.paused)stopAt=0});
player.addEventListener('timeupdate',()=>{
 if(stopAt&&player.currentTime>=stopAt){stopAt=0;player.pause()}
});
async function playWork(row,position,end=0){
 if(position===undefined&&player.dataset.id===row.id&&!player.paused){player.pause();return}
 selectTrack(row,position);
 stopAt=end;
 cancelAnimationFrame(segmentFrame);
 try{
  await player.play();
  if(end&&stopAt===end&&player.dataset.id===row.id)checkSegment()
 }catch(e){
  if(e.name!=='AbortError')toast('无法播放，请检查本地文件')
 }
}

let pendingChange;
const dialog=$('workDialog');
$('cancelWork').onclick=()=>dialog.close();
dialog.oncancel=e=>{if(writing)e.preventDefault()};
function confirmChange(action,ids){
 const row=filtered.find(r=>r.id===ids[0]);
 if(!row||writing)return;
 const name=ids.length===1?'「'+workName(row)+' · '+voices[row.voice][0]+' · '+workDate(row.created)+'」':ids.length+' 个作品';
 const chosen=new Set(ids);
 const stars=filtered.filter(r=>r.favorite&&chosen.has(r.id)).length;
 const content={
  rename:['重命名作品','只修改这个版本的名称。留空会恢复默认名称。','保存'],
  trash:['移入回收站？',name+'将从作品列表中隐藏，之后可以恢复。原曲和其他版本会保留。','移入回收站'],
  purge:['彻底删除？',name+'的成品和该版本的工作文件将从本机永久删除，无法恢复。上传的原曲会保留。','彻底删除']
 }[action];
 pendingChange={action,ids};
 $('workHeading').textContent=content[0];$('workNote').textContent=content[1]+(stars&&action!=='rename'?' 其中有 '+stars+' 个已收藏的作品。':'');
 $('confirmWork').textContent=content[2];$('workError').textContent='';
 $('workTitle').hidden=action!=='rename';$('workTitle').value=row.title||'';
 dialog.showModal();
 if(action==='rename'){$('workTitle').focus();$('workTitle').select()}else $('cancelWork').focus()
}
$('workForm').onsubmit=async e=>{
 e.preventDefault();
 const cmd={...pendingChange};
 if(cmd.action==='rename')cmd.title=$('workTitle').value.trim();
 if(cmd.action==='purge')cmd.permanent=true;
 await changeWorks(cmd)
};
async function changeWorks(cmd){
 if(writing||!cmd.ids.length)return;
 if(cmd.ids.length>500){
  const note='每次最多处理 500 项，请缩小筛选范围。';
  if(dialog.open)$('workError').textContent=note;else toast(note);
  return
 }
 writing=true;$('confirmWork').disabled=$('cancelWork').disabled=true;
 try{
  if(cmd.action==='purge'&&cmd.ids.includes(player.dataset.id))stopAudition();
  ++libraryRequest;
  const rows=await request('works',cmd);
  if(dialog.open)dialog.close();
  selected.clear();managing=false;
  if(cmd.action==='trash'&&cmd.ids.includes(player.dataset.id))stopAudition();
  setLibrary(rows);
  const msg={rename:'作品名称已更新',favorite:'已收藏',unfavorite:'已取消收藏',trash:'已移入回收站，可在回收站恢复',restore:'已恢复到全部作品',purge:'已彻底删除'};
  toast(msg[cmd.action]+(cmd.ids.length>1?' · '+cmd.ids.length+' 项':''))
 }catch(e){
  if(dialog.open)$('workError').textContent=e.message;else toast(e.message)
 }finally{
  writing=false;$('confirmWork').disabled=$('cancelWork').disabled=false;syncChecks()
 }
}
$('works').onchange=e=>{
 const id=e.target.dataset.pick;
 if(!id)return;
 if(e.target.checked)selected.add(id);else selected.delete(id);
 syncChecks()
};
$('works').onclick=e=>{
 const btn=e.target.closest('button');
 if(!btn||writing)return;
 const id=btn.dataset.group||btn.closest('.work').dataset.id;
 const row=filtered.find(r=>r.id===id);
 if(!row)return;
 if(btn.dataset.group){
  const key=row.name.toLowerCase();
  if(expanded.has(key))expanded.delete(key);else expanded.add(key);
  renderShelf();return
 }
 const action=btn.dataset.op;
 if(action==='play')return playWork(row);
 if(action==='open')return openWork(id);
 if(action==='favorite')return changeWorks({action:row.favorite?'unfavorite':'favorite',ids:[id]});
 if(action==='restore')return changeWorks({action,ids:[id]});
 confirmChange(action,[id])
};
$('bulkStar').onclick=()=>changeWorks({action:shelf==='stars'?'unfavorite':'favorite',ids:[...selected]});
$('bulkRestore').onclick=()=>changeWorks({action:'restore',ids:[...selected]});
$('bulkRemove').onclick=()=>confirmChange(shelf==='trash'?'purge':'trash',[...selected]);
