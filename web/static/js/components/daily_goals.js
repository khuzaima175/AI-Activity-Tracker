import { store, escapeHtml, renderIcon } from '../state.js';
import { apiWrite, refreshData } from './correction_editor.js';
import { formatSessionDuration as duration } from './computer_sessions.js';

const names={work:'Work time',deep_work:'Long work blocks',gaming:'Gaming budget'};

export function initGoalsViewer(container) {
  let last='',editing=null,saving=false;
  function render(state,force=false) {
    const goals=state.statusData?.goals || [],key=JSON.stringify([goals,state.selectedDate,editing]);
    if(!force&&container.contains(document.activeElement)&&['INPUT','SELECT'].includes(document.activeElement.tagName))return;
    if(!force&&key===last)return;last=key;
    const expanded=container.querySelector('details')?.open || Boolean(editing);
    const edited=goals.find(goal=>goal.id===editing);
    const unused=Object.keys(names).filter(metric=>!goals.some(goal=>goal.metric===metric));
    const rows=goals.map(goal=>{
      const reached=goal.actual_seconds>=goal.target_seconds;
      const status=goal.metric==='gaming'?(goal.actual_seconds>goal.target_seconds?`${duration(goal.actual_seconds-goal.target_seconds)} over budget`:reached?'Budget reached':`${duration(goal.remaining_seconds)} left`):(reached?'Target reached':`${duration(goal.remaining_seconds)} to go`);
      return `<div class="daily-goal-item"><span class="goal-item-symbol ${goal.metric==='gaming'?'is-gaming':''}">${renderIcon(goal.metric==='gaming'?'gamepad':'activity')}</span><div class="goal-item-label"><strong>${names[goal.metric]}</strong><small>${escapeHtml(status)}</small></div><div class="goal-item-progress"><div><span>${duration(goal.actual_seconds)}</span><span>of ${duration(goal.target_seconds)}</span></div><progress max="100" value="${Math.min(100,goal.progress)}" aria-label="${names[goal.metric]} progress"></progress></div><div class="goal-item-actions"><button type="button" data-edit-goal="${goal.id}" aria-label="Edit ${names[goal.metric]}" title="Edit goal">${renderIcon('settings')}</button><button type="button" data-delete-goal="${goal.id}" aria-label="Remove ${names[goal.metric]}" title="Remove goal">${renderIcon('x')}</button></div></div>`;
    }).join('');
    container.innerHTML=`<details class="panel-card goals-card daily-goals" ${expanded?'open':''}><summary><span class="goals-heading"><span class="goals-heading-icon">${renderIcon('activity')}</span><strong>Goals &amp; budgets</strong><span class="goals-count">${goals.length}</span></span><span class="goals-heading-hint">Daily progress ${renderIcon('chevron-down')}</span></summary>
      <div class="goals-body">${rows||'<div class="goals-empty"><strong>A little direction for your day</strong><span>Set a work target or a gaming limit. See your progress here.</span></div>'}
      <div class="goal-editor" ${!edited&&!unused.length?'hidden':''}><div class="goal-editor-heading"><strong>${edited?'Edit goal':'Add a daily goal'}</strong><span>${edited?'Update the target below.':'Choose what to track and how much.'}</span></div>
      <form id="goalForm" class="goal-form"><label class="goal-field">Goal type<select name="metric" ${edited?'disabled':''}>${Object.entries(names).map(([metric,name])=>`<option value="${metric}" ${!edited&&!unused.includes(metric)?'disabled':''}>${metric==='deep_work'?'Work blocks of 25m+':name}</option>`).join('')}</select></label><label class="goal-field">Target<div class="goal-amount-field"><input name="minutes" type="number" min="1" max="1440" value="${edited?Math.floor(edited.target_seconds/60):180}" required aria-label="Target in minutes"><span>min / day</span></div></label><div class="goal-form-actions"><button type="submit" class="goal-save-button">${edited?'Save changes':'+ Add goal'}</button>${edited?'<button type="button" id="cancelGoalEdit" class="goal-cancel-button">Cancel</button>':''}</div></form>
      ${!edited?`<div class="goal-presets"><span>Quick start</span>${[['work',180,'3h work'],['deep_work',90,'90m focus'],['gaming',90,'90m gaming']].filter(([metric])=>unused.includes(metric)).map(([metric,minutes,label])=>`<button type="button" data-goal-preset="${metric}:${minutes}">${label}</button>`).join('')}</div>`:''}
      <p class="goal-editor-note">Targets use the whole day, even when the timeline is filtered.</p><p id="goalError" role="alert"></p></div></div></details>`;
    container.querySelector('[name=metric]').value=edited?.metric||unused[0]||'work';
    container.querySelector('#goalForm').onsubmit=async event=>{
      event.preventDefault();if(saving)return;
      const form=new FormData(event.target),button=event.target.querySelector('[type=submit]');
      saving=true;button.disabled=true;button.textContent='Saving…';
      try{await apiWrite(editing?`goals/${editing}`:'goals',editing?'PUT':'POST',{metric:form.get('metric')||edited?.metric,target_seconds:Number(form.get('minutes'))*60});editing=null;await refreshData();render(store.getState(),true);}
      catch(error){container.querySelector('#goalError').textContent=error.message;}
      finally{saving=false;if(button.isConnected){button.disabled=false;button.textContent=editing?'Save changes':'+ Add goal';}}
    };
    container.querySelectorAll('[data-delete-goal]').forEach(button=>button.onclick=async()=>{
      button.disabled=true;
      try{await apiWrite(`goals/${button.dataset.deleteGoal}`,'DELETE');if(editing===Number(button.dataset.deleteGoal))editing=null;await refreshData();}
      catch(error){container.querySelector('#goalError').textContent=error.message;button.disabled=false;}
    });
    container.querySelectorAll('[data-edit-goal]').forEach(button=>button.onclick=()=>{editing=Number(button.dataset.editGoal);render(store.getState(),true);container.querySelector('[name=minutes]').focus();});
    container.querySelectorAll('[data-goal-preset]').forEach(button=>button.onclick=()=>{const [metric,minutes]=button.dataset.goalPreset.split(':');container.querySelector('[name=metric]').value=metric;container.querySelector('[name=minutes]').value=minutes;});
    if(container.querySelector('#cancelGoalEdit'))container.querySelector('#cancelGoalEdit').onclick=()=>{editing=null;render(store.getState(),true);};
  }
  store.subscribe(render);
}
