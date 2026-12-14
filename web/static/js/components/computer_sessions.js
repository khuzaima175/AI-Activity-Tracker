import { store, escapeHtml, renderIcon } from '../state.js';
import { fetchStatus, fetchTimeline } from '../api.js';

export function formatSessionDuration(seconds) {
  const minutes=Math.floor(Math.max(0,seconds)/60), hours=Math.floor(minutes/60);
  return hours ? `${hours}h ${String(minutes%60).padStart(2,'0')}m` : `${minutes}m`;
}
const clockTime=value=>new Date(value).toLocaleTimeString([], {hour:'numeric',minute:'2-digit'});
const dayLabel=value=>new Date(value).toLocaleDateString([], {weekday:'short',month:'short',day:'numeric'});
const reasonLabel={suspend:'Sleep',shutdown:'Shutdown / restart',logoff:'Signed out',offline:'Offline gap'};

export function initSessionsViewer(currentContainer, historyContainer) {
  let current=null,receivedAt=0,lastCurrentKey='',lastHistoryKey='',request=0,history=null,historyError='',loading=false;
  let visibleCount=30;
  let displayedSeconds=0;
  let liveSignature='';
  let clockEl=null, secondsEl=null, stateBadgeEl=null;
  let lastDisplayedMin='', lastDisplayedSec='', lastLiveState=null;

  function updateClock() {
    if (document.hidden) return;
    const elapsed=Math.floor((performance.now()-receivedAt)/1000);
    const advancing=current && store.getState().connectionState==='connected';
    const extra=advancing?Math.min(elapsed,current.freshness_seconds || 0):0;
    const seconds=current?Math.max(displayedSeconds,(current.elapsed_seconds ?? current.span_seconds)+extra):0;
    if(current)displayedSeconds=seconds;
    if(clockEl&&current){
      const nextMin=formatSessionDuration(seconds);
      if(nextMin!==lastDisplayedMin){lastDisplayedMin=nextMin;clockEl.textContent=nextMin;}
      const nextSec=`${String(seconds%60).padStart(2,'0')}s`;
      if(nextSec!==lastDisplayedSec){lastDisplayedSec=nextSec;secondsEl.textContent=nextSec;}
    }
    if(current && store.getState().activeNavRoute==='sessions'){
      historyContainer.querySelectorAll('[data-history-live-clock]').forEach(element=>{if(element.dataset.historyLiveClock===current.id)element.textContent=formatSessionDuration(seconds);});
      const longest=historyContainer.querySelector('[data-history-longest]');
      if(longest)longest.textContent=formatSessionDuration(Math.max(Number(longest.dataset.historyLongest),seconds));
    }
    if(stateBadgeEl&&current){
      const live=advancing&&elapsed<current.freshness_seconds;
      if(live!==lastLiveState){
        lastLiveState=live;
        stateBadgeEl.textContent=live?'Live':'Updates paused';
        stateBadgeEl.classList.toggle('is-live',live);
      }
    }
  }

  function renderCurrent(state) {
    const status=state.liveStatusData || (state.selectedDate==='today'?state.statusData:null);
    const live=status?.current_session || null;
    const latest=status?.sessions?.at(-1);
    const signature=JSON.stringify(live);
    const key=JSON.stringify([live,latest?.id,latest?.span_seconds,state.connectionState,state.activeNavRoute]);
    if(key===lastCurrentKey)return;
    lastCurrentKey=key;if(current?.id!==live?.id)displayedSeconds=0;current=live;
    if(signature!==liveSignature){liveSignature=signature;receivedAt=performance.now();}
    const shown=live||latest;
    const startLabel=live?`${new Date(live.start_utc).toDateString()===new Date().toDateString()?'':`${dayLabel(live.start_utc)} · `}${clockTime(live.start_utc)}`:'';
    currentContainer.innerHTML=`<article class="current-session-card" aria-label="Current computer session">
      <div class="session-hero-top"><span class="section-eyebrow">${live?'Current session':'Computer session'}</span><span class="session-state ${live?'is-live':''}" data-session-state>${live?'Live':latest?.end_reason?'Ended':'Waiting for activity'}</span></div>
      <div class="session-clock-line"><strong data-session-clock>${shown?formatSessionDuration(live?.elapsed_seconds ?? shown.span_seconds):'—'}</strong><span data-session-seconds>${live?`${String((live.elapsed_seconds ?? live.span_seconds)%60).padStart(2,'0')}s`:''}</span></div>
      <p class="session-hero-context">${live?`Using your computer since ${live.approximate?'about ':''}${startLabel}`:latest?`${latest.end_reason?'Last session':'Last recorded session'} · ${dayLabel(latest.start_utc)}`:'Your timer starts when the tracker records activity.'}</p>
      <div class="session-hero-bottom"><span>${shown?`${shown.active_percentage}% active · breaks included`:'Live time, separate from daily totals'}</span><button type="button" class="session-history-link">${state.activeNavRoute==='sessions'?'Overview':'Sessions'} ${renderIcon('chevron-right')}</button></div>
    </article>`;
    currentContainer.querySelector('.session-history-link').onclick=()=>store.setState({activeNavRoute:state.activeNavRoute==='sessions'?'today':'sessions'});
    clockEl=currentContainer.querySelector('[data-session-clock]');
    secondsEl=currentContainer.querySelector('[data-session-seconds]');
    stateBadgeEl=currentContainer.querySelector('[data-session-state]');
    lastDisplayedMin=clockEl?clockEl.textContent:'';
    lastDisplayedSec=secondsEl?secondsEl.textContent:'';
    lastLiveState=stateBadgeEl?stateBadgeEl.classList.contains('is-live'):null;
    updateClock();
  }

  async function viewTimeline(session) {
    const day=session.logical_date||session.start_utc.slice(0,10);
    const selected=day===store.getState().liveStatusData?.date?'today':day;
    store.setState({selectedDate:selected,activeNavRoute:'timeline',activeCategoryFilter:null,activeAppFilter:null});
    try {
      const [status,timeline]=await Promise.all([fetchStatus(selected),fetchTimeline(selected)]);
      if(store.getState().selectedDate!==selected)return;
      const start=Math.max(new Date(session.start_utc).getTime(),new Date(timeline.day_start_utc).getTime());
      const end=Math.min(new Date(session.end_utc).getTime(),new Date(timeline.day_end_utc).getTime());
      store.setState({statusData:status,timelineData:timeline,activeTimeRange:end>start?{start:new Date(start).toISOString(),end:new Date(end).toISOString()}:null});
      requestAnimationFrame(()=>document.getElementById('timelineRoot')?.scrollIntoView({behavior:'smooth',block:'start'}));
    }catch(error){store.showToast('Could not load this session’s timeline','warn');}
  }

  function renderHistory() {
    const state=store.getState(),all=state.sessionHistoryScope!=='day';
    const sessions=[...(history?.sessions||[])].sort((a,b)=>new Date(b.start_utc)-new Date(a.start_utc));
    const longest=Math.max(0,...sessions.map(s=>s.span_seconds));
    const longestClosed=Math.max(0,...sessions.filter(s=>!s.is_open).map(s=>s.span_seconds));
    const active=sessions.reduce((sum,s)=>sum+s.active_seconds,0);
    const openIds=new Set([...historyContainer.querySelectorAll('details[open]')].map(element=>element.dataset.sessionId));
    let previousDay='',rows='';
    sessions.slice(0,visibleCount).forEach((session,index)=>{
      const group=dayLabel(session.start_utc);
      if(group!==previousDay){rows+=`<h3 class="session-day-heading">${escapeHtml(group)}</h3>`;previousDay=group;}
      const share=n=>session.span_seconds?Math.max(0,n/session.span_seconds*100):0;
      const isLive=session.is_open;
      rows+=`<details class="session-history-item" data-session-id="${escapeHtml(session.id)}" ${openIds.has(session.id)?'open':''}>
        <summary><span class="session-history-symbol">${renderIcon('activity')}</span><span class="session-history-identity"><strong>${clockTime(session.start_utc)} <span>→</span> ${isLive?'Now':clockTime(session.end_utc)}</strong><small>${escapeHtml(session.top_app?.replace(/\.exe$/i,'')||'Away / private activity')}${session.approximate?' · estimated start':''}</small></span><span class="session-history-duration"><span ${isLive?`data-history-live-clock="${escapeHtml(session.id)}"`:''}>${formatSessionDuration(session.elapsed_seconds??session.span_seconds)}</span><small>${session.active_percentage}% active</small></span><span class="session-status-tag ${isLive?'is-live':''}">${isLive?'Current':session.end_reason?reasonLabel[session.end_reason]:'Last seen'}</span><span class="session-expand-chevron">${renderIcon('chevron-down')}</span></summary>
        <div class="session-detail-body"><div class="session-detail-metrics"><div><span>Active</span><strong>${formatSessionDuration(session.active_seconds)}</strong></div><div><span>Away</span><strong>${formatSessionDuration(session.afk_seconds)}</strong></div><div><span>Gaming <small>within active</small></span><strong>${formatSessionDuration(session.gaming_seconds)}</strong></div></div>
        <div class="session-composition" role="img" aria-label="${session.active_percentage}% active; gaming is included in active time"><span style="width:${share(session.active_seconds-session.gaming_seconds)}%;background:var(--cat-code)"></span><span style="width:${share(session.gaming_seconds)}%;background:var(--cat-game)"></span><span style="width:${share(session.afk_seconds)}%;background:var(--cat-rest)"></span><span style="width:${share(session.offline_seconds+session.unknown_seconds+session.excluded_seconds)}%;background:var(--bg-3)"></span></div>
        <div class="session-detail-footer"><span>${session.approximate?'Start time estimated from older records.':`Started ${dayLabel(session.start_utc)} at ${clockTime(session.start_utc)}`}${session.end_reason?` · ${reasonLabel[session.end_reason]}`:''}</span><button type="button" data-session-timeline="${index}">View timeline ${renderIcon('chevron-right')}</button></div></div></details>`;
    });
    historyContainer.innerHTML=`<section class="sessions-page"><div class="sessions-page-header"><div><span class="section-eyebrow">Your computer time</span><h1>Sessions</h1><p>${all?'One visit to your computer, from start to finish. Breaks stay inside the session.':'Sessions that touch the selected day. Overnight sessions keep their full length.'}</p></div><div class="session-scope-switch" role="group" aria-label="Session history scope"><button type="button" data-history-scope="all" aria-pressed="${all}">All days</button><button type="button" data-history-scope="day" aria-pressed="${!all}">Selected day</button></div></div>
      <div class="session-history-stats"><div><span>Sessions</span><strong>${sessions.length}</strong></div><div><span>Longest session</span><strong ${sessions.some(s=>s.is_open)?`data-history-longest="${longestClosed}"`:''}>${formatSessionDuration(longest)}</strong></div><div><span>Active time</span><strong>${formatSessionDuration(active)}</strong></div></div>
      ${loading&&!history?'<div class="session-history-empty">Loading your sessions…</div>':historyError?`<div class="session-history-empty" role="alert">${escapeHtml(historyError)} <button type="button" id="retrySessions">Retry</button></div>`:rows||'<div class="session-history-empty">No sessions here yet. Your activity will appear as the tracker runs.</div>'}
      ${sessions.length>visibleCount?'<button type="button" class="load-sessions-button" id="moreSessions">Show more sessions</button>':''}</section>`;
    historyContainer.querySelectorAll('[data-history-scope]').forEach(button=>button.onclick=()=>{visibleCount=30;store.setState({sessionHistoryScope:button.dataset.historyScope});});
    historyContainer.querySelectorAll('[data-session-timeline]').forEach(button=>button.onclick=()=>viewTimeline(sessions[Number(button.dataset.sessionTimeline)]));
    if(historyContainer.querySelector('#moreSessions'))historyContainer.querySelector('#moreSessions').onclick=()=>{visibleCount+=30;renderHistory();};
    if(historyContainer.querySelector('#retrySessions'))historyContainer.querySelector('#retrySessions').onclick=()=>loadHistory();
    updateClock();
  }

  async function loadHistory() {
    const state=store.getState();if(state.activeNavRoute!=='sessions')return;
    const token=++request;loading=true;historyError='';renderHistory();
    const params=new URLSearchParams({date:state.selectedDate,all_dates:String(state.sessionHistoryScope!=='day')});
    try {
      const response=await fetch(`/api/v1/sessions?${params}`);
      if(!response.ok)throw new Error('Could not load sessions. Check the tracker connection.');
      const data=await response.json();if(token!==request)return;
      history=data;
    }catch(error){if(token===request)historyError=error.message;}
    finally{if(token===request){loading=false;renderHistory();}}
  }

  store.subscribe(state=>{
    renderCurrent(state);
    const key=JSON.stringify([state.activeNavRoute,state.selectedDate,state.sessionHistoryScope,state.dataRevision,state.liveStatusData?.current_session?.id]);
    if(key!==lastHistoryKey){lastHistoryKey=key;++request;if(state.activeNavRoute==='sessions')loadHistory();}
  });

  let clockTimer=null, historyTimer=null;
  function stopTimers() {
    if(clockTimer){clearInterval(clockTimer);clockTimer=null;}
    if(historyTimer){clearInterval(historyTimer);historyTimer=null;}
  }
  function startTimers() {
    if(document.hidden)return;
    if(!clockTimer)clockTimer=setInterval(updateClock,1000);
    if(!historyTimer)historyTimer=setInterval(()=>{if(!document.hidden&&store.getState().activeNavRoute==='sessions')loadHistory();},30000);
  }
  document.addEventListener('visibilitychange',()=>{
    if(document.hidden){stopTimers();}
    else{updateClock();startTimers();}
  });
  startTimers();
}
