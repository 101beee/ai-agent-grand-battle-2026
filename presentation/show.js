'use strict';
const SHOW_DATA = {
  "questions": [
    {
      "title": "12월 1일 대전 오전 빨래",
      "category": "하"
    },
    {
      "title": "사진 속 다리의 야간 보행 가능 여부",
      "category": "중"
    },
    {
      "title": "보안 지원 종료 장비의 교체 검토 메일",
      "category": "상"
    },
    {
      "title": "인수인계 메모의 데이터 금고 키",
      "category": "히든 1"
    },
    {
      "title": "2027학년도 수학 미적분 30번",
      "category": "히든 2"
    },
    {
      "title": "20명 얼굴 분류 CNN 구현",
      "category": "히든 3"
    },
    {
      "title": "님의 침묵: 받침 있는 한글 글자 종류",
      "category": "히든 4"
    }
  ],
  "teams": [
    {
      "number": 1,
      "name": "해밀",
      "wrong": [
        1,
        2,
        3,
        4,
        5,
        6,
        7
      ]
    },
    {
      "number": 2,
      "name": "사인사색",
      "wrong": [
        3,
        4,
        5,
        6
      ]
    },
    {
      "number": 3,
      "name": "라온",
      "wrong": []
    },
    {
      "number": 4,
      "name": "치킨",
      "wrong": [
        1,
        2,
        3,
        4,
        5,
        6,
        7
      ]
    },
    {
      "number": 5,
      "name": "숀",
      "wrong": [
        4,
        6
      ]
    },
    {
      "number": 6,
      "name": "오합지졸",
      "wrong": [
        4,
        5
      ]
    },
    {
      "number": 7,
      "name": "나는돼지",
      "wrong": [
        3,
        4,
        6
      ]
    }
  ]
};
const LAST_STEP=58;
function score(team){return 7-team.wrong.length;}
function rank(team){return 1+SHOW_DATA.teams.filter(t=>score(t)>score(team)).length;}
function scene(step){if(step===0)return {kind:'opening'};if(step>=57)return {kind:'final',leaderboard:step===58};return {kind:'question',question:Math.floor((step-1)/8),revealed:(step-1)%8};}
function earned(team,q,revealed){return Array.from({length:q},(_,i)=>i+1).filter(n=>!team.wrong.includes(n)).length+(team.number<=revealed&&!team.wrong.includes(q+1)?1:0);}
if(typeof module!=='undefined')module.exports={SHOW_DATA,LAST_STEP,score,rank,scene,earned};
if(typeof document!=='undefined'){
const $=s=>document.querySelector(s);
const safeStep=x=>Number.isInteger(x)&&x>=0&&x<=LAST_STEP?x:0;
let step=0,sound=false,audio=null,locked=false,previous=-1;
try{step=safeStep(JSON.parse(localStorage.getItem('grand-battle-results-v1')||'0'));}catch{}
const coin=(place)=>`<span class="ribbon"></span><span class="medal ${place===1?'gold':'silver'}" aria-label="${place===1?'금메달':'은메달'}"><span>${place}</span></span>`;
function soundCue(kind){
 if(!sound)return;
 try{
  audio??=new (window.AudioContext||window.webkitAudioContext)();audio.resume();
  const notes=kind==='win'?[523.25,659.25,783.99]:kind==='miss'?[196,146.83]:[329.63,440];
  notes.forEach((hz,i)=>{const osc=audio.createOscillator(),gain=audio.createGain(),t=audio.currentTime+i*.085;osc.type='sine';osc.frequency.value=hz;gain.gain.setValueAtTime(0,t);gain.gain.linearRampToValueAtTime(.075,t+.018);gain.gain.exponentialRampToValueAtTime(.001,t+.22);osc.connect(gain);gain.connect(audio.destination);osc.start(t);osc.stop(t+.24);});
 }catch{}
}
function save(){try{localStorage.setItem('grand-battle-results-v1',String(step));}catch{}}
function go(to){if(locked)return;previous=step;step=safeStep(to);save();render();}
function advance(){
 if(locked||$('#reset-dialog').open||$('#jump-dialog').open)return;
 if(step===LAST_STEP){$('#reset-dialog').showModal();return;}
 const next=scene(step+1),result=next.kind==='question'&&next.revealed>0;
 if(result)soundCue(SHOW_DATA.teams[next.revealed-1].wrong.includes(next.question+1)?'miss':'win');else soundCue('next');
 go(step+1);locked=true;$('#next').disabled=true;setTimeout(()=>{locked=false;$('#next').disabled=false;},result?430:200);
}
function podium(){
 const winners=[{number:5,place:2,side:'left'},{number:3,place:1,side:'center'},{number:6,place:2,side:'right'}];
 return `<div class="podium-stage"><div class="spotlight one"></div><div class="spotlight two"></div><div class="podium-ground"></div>${winners.map(w=>{const t=SHOW_DATA.teams.find(t=>t.number===w.number);return `<div class="podium-person ${w.side} place-${w.place}"><div class="winner-avatar"><span class="avatar-orbit"></span><small>${t.number}조</small><strong>${t.name}</strong>${coin(w.place)}</div><div class="winner-points">${score(t)}<span> / 7점</span></div><div class="plinth"><span class="place-caption">${w.place===1?'CHAMPION':'SILVER MEDAL'}</span><strong>${w.place===1?'1':'공동 2'}<small>위</small></strong><span class="plinth-line"></span></div></div>`;}).join('')}<div class="podium-caption">라온, 7문제 전부 정답.</div></div>`;
}
function leaderboard(){
 const sorted=[...SHOW_DATA.teams].sort((a,b)=>score(b)-score(a)||a.number-b.number);
 return `<aside class="leaderboard" aria-label="최종 리더보드"><div class="board-heading"><div><span class="eyebrow">FINAL STANDINGS</span><h2>최종 리더보드</h2></div><span class="max-score">만점 7점</span></div><table><thead><tr><th scope="col">순위</th><th scope="col">팀</th><th scope="col">점수</th></tr></thead><tbody>${sorted.map((t,i)=>{const r=rank(t),tied=sorted.filter(x=>rank(x)===r).length>1;return `<tr class="rank-${r}" style="--row:${i}"><td><span class="rank-num">${tied?'공동 ':''}${r}</span></td><td><small>${t.number}조</small><strong>${t.name}</strong></td><td><b>${score(t)}</b><span> / 7</span></td></tr>`;}).join('')}</tbody></table><p class="tie-note">동점 팀은 공동 순위입니다.</p></aside>`;
}
function render(){
 const s=scene(step),root=$('#stage');document.body.dataset.scene=s.kind;
 $('#previous').disabled=step===0;$('#progress-fill').style.width=`${step/LAST_STEP*100}%`;
 $('#rounds').innerHTML=SHOW_DATA.questions.map((q,i)=>`<span class="round-dot ${s.kind==='final'||s.kind==='question'&&i<s.question?'done':s.kind==='question'&&i===s.question?'active':''}" aria-label="${i+1}번 ${q.category}">${String(i+1).padStart(2,'0')}</span>`).join('');
 if(s.kind==='opening'){
  root.className='stage opening';root.innerHTML=`<div class="opening-art poster-art" aria-hidden="true"><svg viewBox="0 3300 4500 2000" xmlns="http://www.w3.org/2000/svg" focusable="false"><image href="__POSTER__" x="0" y="0" width="4500" height="6000"/></svg></div><div class="opening-copy"><h1>AI AGENT<br/><span>GRAND BATTLE</span></h1><p class="opening-korean">7Teams 7Agents One Champion<br/><strong>이제, 결과를 공개합니다.</strong></p><div class="opening-meta"><span>서울대학교 주제탐구세미나</span><span>2026</span></div></div>`;
  $('#next').textContent='결과 공개 시작';$('#step-label').textContent='RESULTS NIGHT';$('#control-hint').textContent='한 번의 클릭으로, 하나씩 공개합니다.';
 }else if(s.kind==='question'){
  const q=SHOW_DATA.questions[s.question];root.className='stage question-stage';
  root.innerHTML=`<div class="question-top"><span class="question-no">QUESTION <b>${String(s.question+1).padStart(2,'0')}</b><span> / 07</span></span><span class="difficulty">${q.category}</span><span class="reveal-count">공개 ${s.revealed}<span> / 7</span></span></div><div class="question-heading"><span class="question-word">${s.question>=3?'THE HIDDEN CHALLENGE':'THE CHALLENGE'}</span><h1>${q.title}</h1></div><div class="team-results" aria-label="조별 결과">${SHOW_DATA.teams.map(t=>{const open=t.number<=s.revealed,win=!t.wrong.includes(s.question+1),fresh=open&&t.number===s.revealed&&step>previous;return `<article class="team-card ${open?(win?'correct':'incorrect'):'unrevealed'} ${fresh?'just-revealed':''} ${!open&&t.number===s.revealed+1?'next-team':''}" aria-label="${t.number}조 ${t.name}: ${open?(win?'정답 O':'오답 X'):'공개 대기'}"><div class="team-number">${String(t.number).padStart(2,'0')}<span>조</span></div><h2>${t.name}</h2><div class="result-seal" aria-hidden="true">${open?(win?'O':'X'):'?'}</div><p class="result-word">${open?(win?'정답':'오답'):'공개 대기'}</p><div class="earned">누적 <strong>${earned(t,s.question,s.revealed)}</strong><span>점</span></div></article>`;}).join('')}</div><div class="question-status"><span class="status-line"></span><p>${s.revealed===7?'모든 팀의 결과가 공개되었습니다.':`다음은 <strong>${s.revealed+1}조 ${SHOW_DATA.teams[s.revealed].name}</strong>의 결과입니다.`}</p><span class="status-line"></span></div>`;
  $('#next').textContent=s.revealed<7?`${s.revealed+1}조 결과 공개`:s.question<6?'다음 문제':'시상식 시작';$('#step-label').textContent=`문제 ${s.question+1} / 7`;$('#control-hint').textContent='SPACE 다음 공개 / BACKSPACE 이전';
 }else{
  root.className=`stage final-stage ${s.leaderboard?'with-board':''}`;
  root.innerHTML=`<div class="final-heading"><span class="eyebrow gold-text">${s.leaderboard?'THE FINAL RESULTS':'THE WINNERS'}</span><h1>${s.leaderboard?'우리의 마지막 리더보드':'오늘의 주인공'}</h1><p>AI AGENT GRAND BATTLE 2026</p></div><div class="final-layout">${podium()}${s.leaderboard?leaderboard():''}</div>`;
  $('#next').textContent=s.leaderboard?'발표 다시 시작':'최종 리더보드 공개';$('#step-label').textContent=s.leaderboard?'FINAL STANDINGS':'AWARDS CEREMONY';$('#control-hint').textContent='함께 만든 에이전트, 함께 만든 도전.';
  if(previous<57)confetti();
 }
 $('#announcement').textContent=s.kind==='question'?`${s.question+1}번 ${SHOW_DATA.questions[s.question].title}, ${s.revealed}개 조 결과 공개`:s.kind==='final'?'최종 결과: 라온 1위, 숀과 오합지졸 공동 2위':'결과 발표 시작 화면';
}
function confetti(){
 if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;
 const canvas=$('#confetti'),ctx=canvas.getContext('2d'),dpr=Math.min(devicePixelRatio||1,2);canvas.width=innerWidth*dpr;canvas.height=innerHeight*dpr;ctx.scale(dpr,dpr);
 const bits=Array.from({length:110},()=>({x:Math.random()*innerWidth,y:-Math.random()*innerHeight,w:3+Math.random()*5,h:6+Math.random()*6,v:1.4+Math.random()*2.8,r:Math.random()*Math.PI,color:['#e8bf72','#fff3cd','#8ba9ba','#c4d2df'][Math.floor(Math.random()*4)]})),start=performance.now();
 function frame(t){ctx.clearRect(0,0,innerWidth,innerHeight);bits.forEach(b=>{b.y+=b.v;b.x+=Math.sin(b.y/70)*.5;b.r+=.025;ctx.save();ctx.translate(b.x,b.y);ctx.rotate(b.r);ctx.fillStyle=b.color;ctx.fillRect(-b.w/2,-b.h/2,b.w,b.h);ctx.restore();});if(t-start<6500)requestAnimationFrame(frame);else ctx.clearRect(0,0,canvas.width,canvas.height);}
 requestAnimationFrame(frame);
}
$('#next').addEventListener('click',advance);
$('#previous').addEventListener('click',()=>go(Math.max(0,step-1)));
$('#sound').addEventListener('click',()=>{sound=!sound;$('#sound').setAttribute('aria-pressed',String(sound));$('#sound').textContent=sound?'효과음 켜짐':'효과음 꺼짐';if(sound)soundCue('next');});
$('#fullscreen').addEventListener('click',async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen();}catch{}});
document.addEventListener('fullscreenchange',()=>{$('#fullscreen').textContent=document.fullscreenElement?'전체 화면 종료':'전체 화면';});
$('#restart').addEventListener('click',()=>$('#reset-dialog').showModal());
$('#reset-confirm').addEventListener('click',()=>{$('#reset-dialog').close();go(0);});
$('#jump').addEventListener('click',()=>$('#jump-dialog').showModal());
$('#jump-list').innerHTML=SHOW_DATA.questions.map((q,i)=>`<button data-question="${i}"><span>${String(i+1).padStart(2,'0')}</span><strong>${q.title}</strong><small>${q.category}</small></button>`).join('');
$('#jump-list').addEventListener('click',e=>{const button=e.target.closest('[data-question]');if(button){$('#jump-dialog').close();go(1+Number(button.dataset.question)*8);}});
document.querySelectorAll('[data-close]').forEach(b=>b.addEventListener('click',()=>b.closest('dialog').close()));
document.addEventListener('keydown',e=>{if(e.repeat||e.altKey||e.ctrlKey||e.metaKey||$('#reset-dialog').open||$('#jump-dialog').open||e.target.matches('input,textarea,select'))return;if(e.target.closest('button')&&e.key==='Enter')return;if([' ','Enter','ArrowRight'].includes(e.key)){e.preventDefault();advance();}else if(['Backspace','ArrowLeft'].includes(e.key)){e.preventDefault();go(Math.max(0,step-1));}else if(e.key.toLowerCase()==='f')$('#fullscreen').click();});
render();
}
