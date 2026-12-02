const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const S={catalog:null,team:'raon',runs:[],active:null,files:[],filter:'all',detail:null,hidden:JSON.parse(localStorage.getItem('agentlab-hidden')||'{}'),submission:{},polling:false,batch:null,launching:false,view:localStorage.getItem('agentlab-view')||'agent',selectedTasks:loadBatchSelection()};
const colors={haemil:['#eaf3ef','#578576'],sainsasaek:['#f2ecfb','#9071af'],raon:['#eaf0fd','#6687c4'],chicken:['#fff0e3','#c59465'],shawn:['#e8f2f8','#6892aa'],ohap:['#f8eaf0','#af7891'],pig:['#f4efe6','#a5926b']};
const chars={haemil:'해',sainsasaek:'사',raon:'라',chicken:'치',shawn:'숀',ohap:'오',pig:'돼'};
const names={preparing:'준비 중',running:'실행 중',completed:'완료',failed:'실행 오류',stopped:'중지됨',timeout:'시간 초과'};
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const size=n=>n>=1048576?(n/1048576).toFixed(1)+' MB':Math.max(1,Math.round(n/1024))+' KB';
const current=()=>S.catalog.teams.find(t=>t.id===S.team);
const batchBusy=()=>!!S.batch&&['running','stopping'].includes(S.batch.status);
const isBusy=()=>!!S.active||batchBusy()||S.launching;
async function api(url,options={}){const r=await fetch(url,options);if(!r.ok){let m;try{m=(await r.json()).detail}catch{m='화면에 다시 연결해 주세요.'}throw Error(m||'요청을 처리하지 못했습니다.')}return r.json()}
function toast(text){$('#toast').textContent=text;$('#toast').style.display='block';clearTimeout(S.toast);S.toast=setTimeout(()=>$('#toast').style.display='none',4500)}
function inline(s){return esc(s).replace(/\*\*([^*]+)\*\*/g,'<strong>$1</strong>').replace(/`([^`]+)`/g,'<code>$1</code>').replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g,'<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>')}
function markdown(text){return String(text).split(/```/).map((part,index)=>{if(index%2)return '<pre><code>'+esc(part.replace(/^\w*\n/,''))+'</code></pre>';let lines=part.split('\n'),html='',i=0;while(i<lines.length){if(lines[i].trim().startsWith('|')&&i+1<lines.length&&/^\s*\|?[ :|-]+\|[ :|-]*$/.test(lines[i+1])){let rows=[];while(i<lines.length&&lines[i].trim().startsWith('|'))rows.push(lines[i++]);let cells=l=>l.trim().replace(/^\||\|$/g,'').split('|');html+='<div style="overflow:auto"><table><thead><tr>'+cells(rows[0]).map(c=>'<th>'+inline(c.trim())+'</th>').join('')+'</tr></thead><tbody>'+rows.slice(2).map(l=>'<tr>'+cells(l).map(c=>'<td>'+inline(c.trim())+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';continue}let l=lines[i++];if(/^\s*[-*] /.test(l))html+='<p style="padding-left:12px">• '+inline(l.replace(/^\s*[-*] /,''))+'</p>';else if(/^#{1,6} /.test(l))html+='<p><strong>'+inline(l.replace(/^#{1,6} /,''))+'</strong></p>';else if(l.trim())html+='<p>'+inline(l)+'</p>'}return html}).join('')}
function renderTeams(){ $('#teams').innerHTML=S.catalog.teams.map(t=>{let [tint,color]=colors[t.id];return `<button class="team ${t.id===S.team&&S.view==='agent'?'active':''}" data-team="${t.id}" style="--tint:${tint};--color:${color}"><span class="team-avatar">${chars[t.id]}</span><span class="team-label">${esc(t.name)}<small>${S.catalog.teams.findIndex(x=>x.id===t.id)+1}조</small></span>${S.active?.team_id===t.id?'<span class="ready-dot"></span>':''}</button>`}).join('');$$('[data-team]').forEach(b=>b.onclick=()=>selectTeam(b.dataset.team))}
function selectTeam(id){S.view='agent';S.team=id;localStorage.setItem('agentlab-team',id);let t=current();$('#header-team').textContent=t.name+' 에이전트';$('#hero-icon').textContent=chars[id];$('#hero-icon').style.background=colors[id][0];$('#hero-icon').style.color=colors[id][1];$('#team-description').textContent=t.members.join(', ');$('#model-label').textContent=t.model;$('#submission').innerHTML=t.submissions.map(x=>`<option value="${esc(x.id)}">${esc(x.student)}${x.status==='source_error'?' (시작 오류)':''}</option>`).join('');$('#submission').value=S.submission[id]||t.default_submission;sourceStatus();renderTeams();renderChat();renderBatch();setView('agent');$('#sidebar').classList.remove('open')}
function sourceStatus(){const t=current(),v=t.submissions.find(x=>x.id===$('#submission').value);$('#model-label').textContent=v.model;$('#source-status').innerHTML=v.status==='source_error'?'<div class="source-error">이 제출본은 시작 오류가 확인되었습니다. 실행 로그를 확인할 수 있습니다.</div>':''}
function category(t){return t.hidden?'히든 문제':t.author==='조교'?'조교 문제':'조별 문제'}
function setView(view,scroll=false){
 S.view=view==='library'?'library':'agent';const library=S.view==='library';
 $('#agent-workspace').hidden=library;$('#task-library').hidden=!library;
 $('#library-nav').classList.toggle('active',library);$('#library-nav').setAttribute('aria-current',library?'page':'false');
 $('#header-team').textContent=library?'TEST LIBRARY':current().name+' 에이전트';
 $('#library-context').textContent='실행 대상: '+current().name+' / '+$('#submission').selectedOptions[0].textContent;
 $('#library-nav-count').textContent=S.catalog.tasks.length;localStorage.setItem('agentlab-view',S.view);renderTeams();$('#sidebar').classList.remove('open');
 if(scroll)window.scrollTo({top:0,behavior:'instant'});
}
function archiveSummary(file){
 const a=file.archive_summary;if(!a)return '';
 const splits=a.splits.filter(s=>s.images).map(s=>(s.name==='val'||s.name==='validation'?'Validation':s.name==='train'?'Train':s.name)+' '+s.images.toLocaleString()+'장');
 if(splits.length)return (a.class_count?a.class_count+'개 클래스 / ':'')+splits.join(' / ');
 return a.extensions.map(e=>e.extension.replace('.','').toUpperCase()+' '+e.count.toLocaleString()+'개').join(', ');
}
function renderTasks(){
 const q=$('#task-search').value.trim().toLowerCase();const matches=t=>S.filter==='all'||S.filter==='ta'&&t.author==='조교'&&!t.hidden||S.filter==='hidden'&&t.hidden||S.filter==='team'&&t.author!=='조교';
 const tasks=S.catalog.tasks.filter(t=>matches(t)&&(t.title+' '+t.author+' '+t.prompt+' '+t.files.map(f=>f.name).join(' ')).toLowerCase().includes(q));
 $('#task-count').textContent=tasks.length;
 const predicates={all:()=>true,team:t=>t.author!=='조교',ta:t=>t.author==='조교'&&!t.hidden,hidden:t=>!!t.hidden};
 const labels={all:'전체',team:'조별 문제',ta:'조교 문제',hidden:'히든 문제'};
 $$('[data-filter]').forEach(button=>{button.innerHTML=labels[button.dataset.filter]+' <span>'+S.catalog.tasks.filter(predicates[button.dataset.filter]).length+'</span>';button.classList.toggle('active',S.filter===button.dataset.filter)});
 const groups=[{title:'조별 문제',match:t=>t.author!=='조교'},{title:'조교 문제',match:t=>t.author==='조교'&&!t.hidden},{title:'히든 문제',match:t=>!!t.hidden}];
 $('#tasks').innerHTML=groups.map(group=>{const list=tasks.filter(group.match);if(!list.length)return '';return `<div class="task-group"><div class="group-heading">${esc(group.title)} <span>${list.length}</span></div><div class="task-grid">${list.map(t=>{const image=t.files.find(f=>f.kind==='image'&&!f.common);const zip=t.files.find(f=>f.archive_summary);return `<article class="task-card" data-card="${t.id}" tabindex="0" aria-label="${esc(t.title)} 문제 보기"><div class="card-top"><span class="card-tag ${t.author==='조교'?'ta':''}">${esc(t.hidden?'히든 '+t.hidden_number:t.author)}</span>${t.level?`<span class="card-level">난이도 ${esc(t.level)}</span>`:''}</div>${image?`<img class="card-input-image" src="${esc(image.image_url)}" alt="${esc(image.name)} 문제 입력 이미지" loading="lazy">`:''}<h3>${esc(t.title)}</h3><p>${esc(t.id==='ohap-01'?'이진수 지시문을 해독하고, 논문 초록의 영문자 출현 횟수를 PDF로 작성해 메일로 전송합니다.':t.prompt)}</p>${zip?`<div class="card-archive-summary">${esc(archiveSummary(zip))}</div>`:''}<div class="card-bottom"><span class="card-info">${t.recipient?'메일: '+esc(t.recipient):t.files.length?'입력 파일 '+t.files.length+'개':'별도 입력 파일 없음'}</span><div class="card-actions"><button class="card-detail" data-detail="${t.id}">자세히 보기</button><button class="task-run" data-run="${t.id}" ${isBusy()?'disabled':''}>실행</button></div></div></article>`}).join('')}</div></div>`}).join('')||'<p class="empty-search">검색한 문제를 찾지 못했습니다.</p>';
 $$('[data-card]').forEach(el=>{el.onclick=()=>detail(el.dataset.card);el.onkeydown=e=>{if(e.target===el&&e.key==='Enter')detail(el.dataset.card)}});$$('[data-detail]').forEach(b=>b.onclick=e=>{e.stopPropagation();detail(b.dataset.detail)});$$('[data-run]').forEach(b=>b.onclick=e=>{e.stopPropagation();start(b.dataset.run)});
}
const chatRows=new Map(),logScrollStates=new WeakMap();
function logAtBottom(element){return element.scrollHeight-element.clientHeight-element.scrollTop<=8}
function attachLogScroll(details,pre){
 const state={follow:true,lastTop:0,opened:false};logScrollStates.set(pre,state);
 pre.addEventListener('scroll',()=>{
  if(!details.open)return;
  if(pre.scrollTop<state.lastTop-1||!logAtBottom(pre))state.follow=false;
  else if(pre.scrollTop>state.lastTop+1&&logAtBottom(pre))state.follow=true;
  state.lastTop=pre.scrollTop;
 },{passive:true});
 pre.addEventListener('wheel',event=>{if(event.deltaY<0)state.follow=false},{passive:true});
 pre.addEventListener('keydown',event=>{if(['ArrowUp','PageUp','Home'].includes(event.key))state.follow=false});
 details.addEventListener('toggle',()=>{
  if(!details.open)return;
  if(state.follow)pre.scrollTop=pre.scrollHeight;
  state.lastTop=pre.scrollTop;state.opened=true;
 });
}
function updateLog(details,pre,text){
 if(pre.textContent===text)return;
 const state=logScrollStates.get(pre),top=pre.scrollTop,left=pre.scrollLeft;
 if(details.open&&state.opened&&!logAtBottom(pre))state.follow=false;
 pre.textContent=text;
 if(details.open){pre.scrollTop=state.follow?pre.scrollHeight:top;pre.scrollLeft=left;state.lastTop=pre.scrollTop}
}
function captureChatViewport(){
 if(S.view!=='agent')return null;
 const page=document.scrollingElement;const atBottom=page.scrollHeight-page.clientHeight-page.scrollTop<=8;
 let anchor=null;
 for(const pre of $$('#conversation .run-details[open] pre')){
  const rect=pre.getBoundingClientRect();
  if(rect.bottom>90&&rect.top<window.innerHeight&&(!atBottom||!logScrollStates.get(pre)?.follow)){anchor={element:pre,top:rect.top};break}
 }
 return {x:window.scrollX,y:window.scrollY,atBottom,anchor};
}
function restoreChatViewport(viewport){
 if(!viewport)return;
 let top=viewport.y;
 if(viewport.anchor?.element.isConnected)top+=viewport.anchor.element.getBoundingClientRect().top-viewport.anchor.top;
 else if(viewport.atBottom)top=document.scrollingElement.scrollHeight;
 top=Math.max(0,Math.min(top,document.scrollingElement.scrollHeight-document.scrollingElement.clientHeight));
 if(Math.abs(window.scrollY-top)>1||Math.abs(window.scrollX-viewport.x)>1)window.scrollTo({left:viewport.x,top,behavior:'instant'});
}
function artifactsMarkup(run){return run.artifacts?.length?'<div class="artifact-grid">'+run.artifacts.map(a=>`<a class="artifact" href="/api/runs/${run.id}/artifacts/${a.id}"><span class="file-type">${esc(a.type.toUpperCase())}</span><span class="file-name">${esc(a.name)}<small>${size(a.bytes)} / 다운로드</small></span></a>${['html','htm'].includes(a.type)?`<a class="artifact-preview" href="/api/runs/${run.id}/preview/${a.id}" target="_blank" rel="noopener noreferrer">HTML 결과 보기</a>`:''}`).join('')+'</div>':''}
function createChatRow(run){
 const row=document.createElement('div');row.className='chat-run';row.dataset.run=run.id;
 const task=S.catalog.tasks.find(t=>t.id===run.task_id);
 row.innerHTML=`<div class="chat-message chat-user"><div class="user-bubble">${esc(task?.title||run.prompt)}${run.task_id?'<small style="display:block;opacity:.55;margin-top:7px">출제: '+esc(task?.author||'')+'</small>':''}</div></div><div class="chat-message chat-assistant" data-response="${run.id}"><div class="assistant-heading"><span class="assistant-avatar">${chars[run.team_id]}</span>${esc(run.team_name)}<span class="run-status"></span></div><div class="assistant-body"></div><div class="run-artifacts"></div><details class="run-details" data-id="${run.id}"><summary></summary><pre class="run-log" tabindex="0" aria-label="${esc(run.team_name)} 실행 로그"></pre></details><div class="run-actions" hidden></div></div>`;
 attachLogScroll(row.querySelector('.run-details'),row.querySelector('.run-log'));
 const state={element:row,answer:undefined,artifacts:undefined,terminal:undefined};chatRows.set(run.id,state);return state;
}
function updateChatRow(state,run){
 const row=state.element;const status=row.querySelector('.run-status');
 status.className='run-status '+(['preparing','running'].includes(run.status)?'status-running':'');
 const statusText=names[run.status]+' / '+Math.round(run.elapsed||0)+'초';if(status.textContent!==statusText)status.textContent=statusText;
 const answer=run.answer||'';
 if(state.answer!==answer){row.querySelector('.assistant-body').innerHTML=answer?markdown(answer):'<div class="thinking"><span></span><span></span><span></span> 에이전트의 응답을 기다리고 있습니다</div>';state.answer=answer}
 const artifacts=JSON.stringify(run.artifacts||[]);
 if(state.artifacts!==artifacts){row.querySelector('.run-artifacts').innerHTML=artifactsMarkup(run);state.artifacts=artifacts}
 const details=row.querySelector('.run-details'),summary=details.querySelector('summary');
 const summaryText='실행 로그 보기'+(run.input_files?.length?' / 입력 파일 '+run.input_files.length+'개':'');
 if(summary.textContent!==summaryText)summary.textContent=summaryText;
 updateLog(details,details.querySelector('pre'),run.log||'실행 환경을 준비하고 있습니다.');
 const terminal=!['preparing','running'].includes(run.status);
 if(state.terminal!==terminal){
  const actions=row.querySelector('.run-actions');actions.hidden=!terminal;
  actions.innerHTML=terminal?'<a class="log-download" href="/api/runs/'+run.id+'/log">로그 다운로드</a><button class="log-download" data-copy="'+run.id+'">답변 복사</button>':'';
  if(terminal)actions.querySelector('[data-copy]').onclick=async()=>{try{await navigator.clipboard.writeText(S.runs.find(r=>r.id===run.id).answer);toast('답변을 복사했습니다.')}catch{toast('답변을 선택해 복사해 주세요.')}};
  state.terminal=terminal;
 }
}
function renderChat(){
 const viewport=captureChatViewport();const conversation=$('#conversation');
 const runs=S.runs.filter(r=>r.team_id===S.team&&new Date(r.started_at).getTime()>(S.hidden[S.team]||0));
 const ids=new Set(runs.map(r=>r.id));
 for(const [id,state] of chatRows)if(!ids.has(id)){state.element.remove();chatRows.delete(id)}
 $('#welcome').classList.toggle('compact',runs.length>0);
 for(let index=0;index<runs.length;index++){
  const run=runs[index],state=chatRows.get(run.id)||createChatRow(run);
  if(conversation.children[index]!==state.element)conversation.insertBefore(state.element,conversation.children[index]||null);
  updateChatRow(state,run);
 }
 $('#history-count').textContent=S.runs.length;restoreChatViewport(viewport);
}
function foldBatch(collapsed){
 $('#batch-content').hidden=collapsed;
 $('#batch-toggle').setAttribute('aria-expanded',String(!collapsed));
 $('#batch-toggle').setAttribute('aria-label','선택 문제 순차 실행 '+(collapsed?'펼치기':'접기'));
 localStorage.setItem('agentlab-batch-collapsed',String(collapsed));
}
$('#batch-toggle').onclick=()=>foldBatch(!$('#batch-content').hidden);
foldBatch(localStorage.getItem('agentlab-batch-collapsed')==='true');
function loadBatchSelection(){try{const value=JSON.parse(localStorage.getItem('agentlab-selected-tasks')||'[]');return new Set(Array.isArray(value)?value.filter(x=>typeof x==='string'):[])}catch{return new Set()}}
function selectedBatchTasks(){return S.catalog.tasks.filter(t=>S.selectedTasks.has(t.id))}
function saveBatchSelection(){localStorage.setItem('agentlab-selected-tasks',JSON.stringify(selectedBatchTasks().map(t=>t.id)))}
function batchSelectionGroups(){return [{id:'team',name:'조별 문제',tasks:S.catalog.tasks.filter(t=>t.author!=='조교')},{id:'ta',name:'조교 문제',tasks:S.catalog.tasks.filter(t=>t.author==='조교'&&!t.hidden)},{id:'hidden',name:'히든 문제',tasks:S.catalog.tasks.filter(t=>t.hidden)}]}
function renderBatchSelection(){
 const picker=$('#batch-task-picker'),signature=S.catalog.tasks.map(t=>t.id).join('|');
 const groups=batchSelectionGroups();
 if(picker.dataset.signature!==signature){
  picker.innerHTML=groups.filter(group=>group.tasks.length).map(group=>'<fieldset class="batch-selection-group"><legend><label><input type="checkbox" data-batch-group="'+group.id+'" aria-label="'+group.name+' 모두 선택"> '+group.name+' <span>'+group.tasks.length+'</span></label></legend><div class="batch-selection-grid">'+group.tasks.map(t=>'<div class="batch-choice"><label><input type="checkbox" data-batch-task="'+t.id+'" aria-label="문제 선택: '+esc(t.title)+'"><span><strong>'+esc(t.title)+'</strong><small>'+esc(t.hidden?'히든 '+t.hidden_number:t.author)+(t.level?' / 난이도 '+esc(t.level):'')+'</small></span></label><button type="button" data-batch-detail="'+t.id+'" aria-label="'+esc(t.title)+' 자세히 보기">문제 보기</button></div>').join('')+'</div></fieldset>').join('');
  picker.dataset.signature=signature;
  $$('[data-batch-task]').forEach(input=>input.onchange=()=>{if(input.checked)S.selectedTasks.add(input.dataset.batchTask);else S.selectedTasks.delete(input.dataset.batchTask);saveBatchSelection();renderBatch()});
  $$('[data-batch-group]').forEach(input=>input.onchange=()=>{for(const task of groups.find(g=>g.id===input.dataset.batchGroup).tasks){if(input.checked)S.selectedTasks.add(task.id);else S.selectedTasks.delete(task.id)}saveBatchSelection();renderBatch()});
  $$('[data-batch-detail]').forEach(button=>button.onclick=()=>detail(button.dataset.batchDetail));
 }
 const busy=isBusy(),selected=selectedBatchTasks().length;
 $$('[data-batch-task]').forEach(input=>{input.checked=S.selectedTasks.has(input.dataset.batchTask);input.disabled=busy});
 $$('[data-batch-group]').forEach(input=>{const tasks=groups.find(g=>g.id===input.dataset.batchGroup).tasks;const count=tasks.filter(t=>S.selectedTasks.has(t.id)).length;input.checked=count===tasks.length;input.indeterminate=count>0&&count<tasks.length;input.disabled=busy});
 $('#batch-select-all').checked=selected===S.catalog.tasks.length;$('#batch-select-all').indeterminate=selected>0&&selected<S.catalog.tasks.length;$('#batch-select-all').disabled=busy;
 $('#batch-select-none').disabled=busy||!selected;$('#batch-selected-count').textContent='선택 '+selected+' / '+S.catalog.tasks.length+'개';
}
$('#batch-select-all').onchange=event=>{S.selectedTasks=event.target.checked?new Set(S.catalog.tasks.map(t=>t.id)):new Set();saveBatchSelection();renderBatch()};
$('#batch-select-none').onclick=()=>{S.selectedTasks.clear();saveBatchSelection();renderBatch()};
function renderBatch(){
 const b=S.batch;renderBatchSelection();const checkedTasks=selectedBatchTasks();
 $('#batch-target').textContent=current().name+' / '+$('#submission').selectedOptions[0].textContent;
 $('#batch-start').textContent='선택한 '+checkedTasks.length+'문제 실행';
 $('#batch-start').disabled=isBusy()||!checkedTasks.length;$('#batch-stop').hidden=!batchBusy();$('#batch-stop').disabled=b?.status==='stopping';
 $('#batch-progress').hidden=!b;
 if(!b)return;
 const finished=b.items.filter(x=>!['queued','running','skipped'].includes(x.status)).length;
 const counts={running:'실행 중',stopping:'중지 중',completed:'순차 실행 종료',stopped:'중지됨',failed:'실행 오류'};
 const selected=b.items.findIndex(x=>x.run_id===b.current_run);
 $('#batch-summary').textContent=b.team_name+' / '+b.student+' - '+(counts[b.status]||b.status)+' ('+finished+'/'+b.items.length+')'+(selected>=0?' / 현재 '+(selected+1)+'번':'');
 $('#batch-meter').max=b.items.length;$('#batch-meter').value=finished;
 $('#batch-items').innerHTML=b.items.map((item,index)=>'<li class="batch-item batch-'+esc(item.status)+'"><span class="batch-number">'+(index+1)+'</span><span class="batch-task">'+esc(item.author)+' / '+esc(item.title)+(item.error?'<small>'+esc(item.error)+'</small>':'')+'</span><span class="batch-state">'+esc(({queued:'대기',running:'실행 중',skipped:'건너뜀',...names})[item.status]||item.status)+'</span></li>').join('');
}
function busy(){const yes=isBusy();$('#clear-history').disabled=yes||!S.runs.length;$('#send').hidden=yes;$('#stop').hidden=!S.active&&!batchBusy();$('#stop').innerHTML='<span class="stop-square"></span> '+(batchBusy()?'전체 중지':'중지');$('#stop').disabled=S.batch?.status==='stopping';$('#prompt').disabled=yes;['submission','network','attach','file-input'].forEach(id=>$('#'+id).disabled=yes);renderTasks();renderTeams();renderBatch()}
async function start(taskId=null,recipientOverride=null){if(isBusy())return toast('현재 실행이 끝난 뒤 새 문제를 실행하세요.');const prompt=$('#prompt').value.trim();if(!taskId&&!prompt)return $('#prompt').focus();const f=new FormData();f.append('team_id',S.team);f.append('submission',$('#submission').value);f.append('prompt',prompt);f.append('task_id',taskId||'');f.append('network',$('#network').value);if(['ohap-01','pig-01'].includes(taskId)&&recipientOverride)f.append('recipient',recipientOverride);S.files.forEach(file=>f.append('files',file));S.launching=true;busy();try{const run=await api('/api/runs',{method:'POST',body:f});S.runs.push(run);S.active=run;setView('agent');$('#prompt').value='';S.files=[];renderFiles();$$('dialog[open]').forEach(d=>d.close());renderChat();$('.composer-area').scrollIntoView({behavior:'smooth',block:'end'});poll()}catch(e){toast(e.message)}finally{S.launching=false;busy()}}
async function startBatch(){
 if(isBusy())return toast('현재 실행이 끝난 뒤 시작하세요.');
 const chosen=selectedBatchTasks();if(!chosen.length)return toast('실행할 문제를 체크하세요.');
 const form=new FormData();form.append('team_id',S.team);form.append('submission',$('#submission').value);form.append('network',$('#network').value);chosen.forEach(task=>form.append('task_ids',task.id));
 S.launching=true;busy();
 try{S.batch=await api('/api/batches',{method:'POST',body:form});toast(S.batch.items.length+'개 문제의 순차 실행을 시작했습니다.');poll()}
 catch(e){toast(e.message)}finally{S.launching=false;busy()}
}
async function stopCurrent(){try{if(batchBusy()){S.batch=await api('/api/batches/'+S.batch.id+'/stop',{method:'POST'});busy()}else if(S.active)await api('/api/runs/'+S.active.id+'/stop',{method:'POST'})}catch(e){toast(e.message)}}
async function refreshState(){const [runs,batch]=await Promise.all([api('/api/history'),api('/api/batch')]);S.runs=runs;S.batch=batch;S.active=runs.find(r=>['preparing','running'].includes(r.status))||null;renderChat();busy()}
async function poll(){
 if(S.polling)return;S.polling=true;let disconnected=false;
 try{while(S.active||batchBusy()||S.launching){
  try{const previous=S.batch?.status,wasActive=!!S.active;await refreshState();disconnected=false;
   if(previous&&['running','stopping'].includes(previous)&&!batchBusy())toast(S.batch?.status==='completed'?'선택한 문제의 순차 실행이 끝났습니다.':S.batch?.status==='failed'?'순차 실행 오류: 진행 목록을 확인하세요.':'전체 순차 실행을 중지했습니다.');
   else if(wasActive&&!S.active&&!batchBusy())toast('테스트 실행이 끝났습니다. 실행 결과를 확인하세요.');
  }catch(e){if(!disconnected)toast('연결을 다시 확인하고 있습니다.');disconnected=true}
  if(S.active||batchBusy()||S.launching)await new Promise(r=>setTimeout(r,1000));
 }}finally{S.polling=false}
}
function renderFiles(){$('#file-chips').innerHTML=S.files.map((f,i)=>`<span class="file-chip">${esc(f.name)} <small>${size(f.size)}</small><button data-remove="${i}" aria-label="${esc(f.name)} 첨부 취소">×</button></span>`).join('');$$('[data-remove]').forEach(b=>b.onclick=()=>{S.files.splice(+b.dataset.remove,1);renderFiles()})}
function tablePreview(rows){return '<div class="input-table-wrap"><table class="input-table">'+rows.map((row,i)=>'<tr>'+row.map(value=>'<'+(i?'td':'th')+'>'+esc(value)+'</'+(i?'td':'th')+'>').join('')+'</tr>').join('')+'</table></div>'}
function archiveTree(data){
 const root={children:new Map()};
 function node(path){let current=root;for(const part of path.split('/').filter(p=>p&&p!=='.')){if(!current.children.has(part))current.children.set(part,{name:part,children:new Map()});current=current.children.get(part)}return current}
 for(const folder of data.folders){const descendants=data.folders.filter(x=>x.path===folder.path||x.path.startsWith(folder.path+'/'));Object.assign(node(folder.path),{folder:true,files:descendants.reduce((sum,x)=>sum+x.files,0),images:descendants.reduce((sum,x)=>sum+x.images,0)})}
 for(const file of data.documents)Object.assign(node(file.path),{document:true,bytes:file.bytes});
 function render(current){return '<ul>'+[...current.children.values()].sort((a,b)=>Number(!!b.folder)-Number(!!a.folder)||a.name.localeCompare(b.name)).map(item=>'<li><div><span class="tree-icon">'+(item.document?'▤':'▱')+'</span><span>'+esc(item.name)+(item.document?'':'/')+'</span><small>'+(item.document?size(item.bytes):item.files===item.images&&item.images?'이미지 '+item.images.toLocaleString()+'개':item.files?'파일 '+item.files.toLocaleString()+'개'+(item.images?' (이미지 '+item.images.toLocaleString()+'개)':''):'')+'</small></div>'+(item.children.size?render(item):'')+'</li>').join('')+'</ul>'}
 return '<div class="archive-tree">'+render(root)+'</div>';
}
function imageSamples(samples){return samples?.length?'<div class="archive-samples">'+samples.map(x=>'<figure><a href="'+esc(x.url)+'" target="_blank" rel="noopener noreferrer"><img src="'+esc(x.url)+'" alt="제공된 이미지 예시" loading="lazy"></a><figcaption>'+esc(x.name)+'</figcaption></figure>').join('')+'</div>':''}
function filePreviewMarkup(data,file){
 if(data.kind==='image')return '<figure class="input-image"><a href="'+esc(data.url)+'" target="_blank" rel="noopener noreferrer"><img src="'+esc(data.url)+'" alt="문제에 제공된 '+esc(file.name)+'"></a><figcaption>'+esc(file.name)+' / 이미지를 누르면 크게 볼 수 있습니다.</figcaption></figure>';
 if(data.kind==='html')return '<iframe class="input-html" title="'+esc(file.name)+' 원본 미리보기" src="'+esc(data.url)+'" sandbox=""></iframe>';
 if(data.kind==='text')return '<details class="input-source" '+(data.text.length<1500?'open':'')+'><summary>파일 원문 보기</summary><pre>'+esc(data.text)+'</pre>'+(data.truncated?'<p>미리보기 범위를 넘는 내용은 원본 파일에서 확인할 수 있습니다.</p>':'')+'</details>';
 if(data.kind==='spreadsheet')return data.original_layout?'<p class="file-preview-note">서식과 시트를 포함한 원본 엑셀 파일을 내려받아 확인할 수 있습니다.</p>':data.sheets.map(sheet=>'<div class="sheet-preview"><h4>'+esc(sheet.name)+' <small>'+sheet.total_rows+'행 / '+sheet.total_columns+'열</small></h4>'+tablePreview(sheet.rows)+(sheet.total_rows>sheet.rows.length?'<p class="file-preview-note">앞부분 미리보기입니다. 전체 내용은 원본 파일에 있습니다.</p>':'')+'</div>').join('');
 if(data.kind==='archive')return '<div class="archive-overview"><strong>ZIP 내부 구성</strong><p>'+data.files.toLocaleString()+'개 파일 / 압축 해제 시 '+size(data.expanded_bytes)+(data.class_count?' / '+data.class_count+'개 클래스':'')+'</p><div class="archive-type-list">'+data.extensions.map(x=>'<span>'+esc(x.extension.toUpperCase())+' '+x.count.toLocaleString()+'개</span>').join('')+'</div></div>'+archiveTree(data)+data.splits.map(split=>'<section class="archive-split"><h4>'+esc(split.name==='val'||split.name==='validation'?'Validation':split.name==='train'?'Train':split.name)+' <small>이미지 '+split.images.toLocaleString()+'개'+(split.label_rows!==undefined?' / 라벨 '+split.label_rows.toLocaleString()+'행':'')+'</small></h4>'+imageSamples(split.samples)+'</section>').join('')+imageSamples(data.samples);
 return '<p class="file-preview-note">원본 파일을 내려받아 내용을 확인할 수 있습니다.</p>';
}
function inputCard(file){if(file.missing)return '<article class="input-file"><div class="input-file-header"><div><strong>'+esc(file.name)+'</strong><small>입력 파일 연결 필요</small></div></div></article>';const labels={archive:'ZIP 내부 보기',image:'IMAGE',spreadsheet:'EXCEL',html:'HTML',text:'TEXT',file:'DATA'};return '<article class="input-file"><div class="input-file-header"><span class="input-file-kind">'+labels[file.kind]+'</span><div><strong>'+esc(file.name)+'</strong><small>'+size(file.bytes)+'</small></div><a href="'+esc(file.download_url)+'" class="input-download">원본 다운로드 ↓</a></div><div id="file-preview-'+file.id+'" class="input-file-preview"><p class="file-preview-note">파일 내용을 불러오는 중입니다.</p></div></article>'}
async function loadInputPreview(taskId,file){if(file.missing)return;try{const data=await api(file.preview_url);if(S.detail!==taskId)return;const target=$('#file-preview-'+file.id);if(target)target.innerHTML=filePreviewMarkup(data,file)}catch(e){if(S.detail===taskId&&$('#file-preview-'+file.id))$('#file-preview-'+file.id).textContent='미리보기를 불러오지 못했습니다. 원본을 내려받아 확인하세요.'}}
function detail(id){
 S.detail=id;const t=S.catalog.tasks.find(t=>t.id===id);$('#detail-title').textContent=t.title;$('#detail-author').textContent=category(t)+' / '+(t.hidden?'히든 '+t.hidden_number:t.author)+(t.level?' / 난이도 '+t.level:'');$('#detail-prompt').textContent=t.prompt;
 $('#detail-file-count').textContent=t.files.length+'개';const main=t.files.filter(f=>!f.common),common=t.files.filter(f=>f.common);
 $('#detail-files').innerHTML=main.map(inputCard).join('')+(common.length?'<details id="common-inputs" class="common-inputs"><summary>공통 제공 파일 '+common.length+'개</summary><p>이 문제와 함께 전달되는 공통 자료입니다.</p>'+common.map(inputCard).join('')+'</details>':'')+(!t.files.length?'<p class="no-inputs">이 문제에는 별도로 첨부된 입력 파일이 없습니다.</p>':'');
 main.forEach(file=>loadInputPreview(id,file));if(common.length){let loaded=false;$('#common-inputs').ontoggle=e=>{if(e.target.open&&!loaded){loaded=true;common.forEach(file=>loadInputPreview(id,file))}}}
 $('#detail-agent').textContent='실행 대상: '+current().name+' / '+$('#submission').selectedOptions[0].textContent;$('#recipient-container').hidden=!['ohap-01','pig-01'].includes(id);$('#recipient').value=t.recipient||'';$('#reference').hidden=true;$('#reference').textContent='';$('#detail-run').disabled=isBusy();$('#detail-dialog').showModal();$('#detail-dialog .detail-scroll').scrollTop=0;
}
$('#library-nav').onclick=()=>setView('library',true);$('#library-shortcut').onclick=()=>setView('library',true);$('#back-to-agent').onclick=()=>setView('agent',true);
$('#composer').onsubmit=e=>{e.preventDefault();start()};$('#prompt').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();start()}};$('#prompt').oninput=e=>{e.target.style.height='auto';e.target.style.height=Math.min(e.target.scrollHeight,240)+'px'};$('#attach').onclick=()=>$('#file-input').click();$('#file-input').onchange=e=>{S.files.push(...e.target.files);S.files=S.files.slice(0,8);renderFiles();e.target.value=''};$('#submission').onchange=()=>{S.submission[S.team]=$('#submission').value;sourceStatus();renderBatch();setView(S.view)};$('#stop').onclick=stopCurrent;$('#batch-stop').onclick=stopCurrent;$('#batch-start').onclick=startBatch;$('#task-search').oninput=renderTasks;$$('[data-filter]').forEach(b=>b.onclick=()=>{S.filter=b.dataset.filter;$$('[data-filter]').forEach(x=>x.classList.toggle('active',x===b));renderTasks()});$$('.close-dialog').forEach(b=>b.onclick=()=>b.closest('dialog').close());$$('dialog').forEach(d=>d.onclick=e=>{if(e.target===d)d.close()});$('#detail-run').onclick=()=>start(S.detail,['ohap-01','pig-01'].includes(S.detail)?$('#recipient').value:null);$('#show-reference').onclick=async()=>{try{$('#reference').textContent=(await api('/api/reference/'+S.detail)).text;$('#reference').hidden=false}catch(e){toast(e.message)}};$('#new-chat').onclick=()=>{if(isBusy())return toast('진행 중인 테스트를 완료하거나 중지해 주세요.');setView('agent');S.hidden[S.team]=Date.now();localStorage.setItem('agentlab-hidden',JSON.stringify(S.hidden));renderChat();$('#prompt').focus()};$('#open-sidebar').onclick=()=>$('#sidebar').classList.add('open');$('#close-sidebar').onclick=()=>$('#sidebar').classList.remove('open');function renderHistory(){$('#clear-history').disabled=isBusy()||!S.runs.length;$('#history-list').innerHTML=[...S.runs].reverse().map(r=>`<div class="history-item" data-history="${r.id}"><strong>${esc(r.team_name)} / ${names[r.status]}</strong><p>${esc(r.task_id?S.catalog.tasks.find(t=>t.id===r.task_id)?.title:r.prompt)}</p><small>${new Date(r.started_at).toLocaleString('ko-KR')} / ${Math.round(r.elapsed||0)}초</small></div>`).join('')||'<p>아직 실행 기록이 없습니다.</p>';$$('[data-history]').forEach(el=>el.onclick=()=>{let r=S.runs.find(r=>r.id===el.dataset.history);S.hidden[r.team_id]=0;selectTeam(r.team_id);$('#history-dialog').close();document.querySelector('[data-response="'+r.id+'"]').scrollIntoView({behavior:'smooth',block:'center'})});}
$('#history-button').onclick=()=>{renderHistory();$('#history-dialog').showModal()};
$('#clear-history').onclick=async()=>{if(isBusy())return toast('진행 중인 테스트를 완료하거나 중지해 주세요.');const button=$('#clear-history');button.disabled=true;try{const result=await api('/api/history',{method:'DELETE'});S.runs=[];S.batch=null;S.hidden={};localStorage.removeItem('agentlab-hidden');renderChat();renderHistory();busy();toast(result.cleared+'개의 실행 기록을 비웠습니다.')}catch(e){toast(e.message);renderHistory()}};
(async()=>{try{S.catalog=await api('/api/catalog');[S.runs,S.batch]=await Promise.all([api('/api/history'),api('/api/batch')]);let saved=localStorage.getItem('agentlab-team');if(S.catalog.teams.some(t=>t.id===saved))S.team=saved;$('#image-credit').innerHTML=esc(S.catalog.image_credit)+' / <a href="'+esc(S.catalog.image_source)+'" target="_blank" rel="noopener noreferrer">사진 출처</a> / <a href="'+esc(S.catalog.image_license)+'" target="_blank" rel="noopener noreferrer">이용 허락</a>';const savedView=S.view;selectTeam(S.team);setView(savedView);renderTasks();S.active=S.runs.find(r=>['preparing','running'].includes(r.status))||null;busy();if(S.active||batchBusy())poll()}catch(e){toast(e.message)}})();
