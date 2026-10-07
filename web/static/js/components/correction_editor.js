import { store, CATEGORY_META, escapeHtml } from '../state.js';
import { fetchStatus, fetchTimeline } from '../api.js';

export async function refreshData() {
  const selected = store.getState().selectedDate;
  const [status,timeline] = await Promise.all([fetchStatus(selected),fetchTimeline(selected)]);
  if (store.getState().selectedDate === selected) store.setState({statusData:status,timelineData:timeline,scopedStatusData:null,scopedTimelineData:null,dataRevision:Date.now()});
}

export async function apiWrite(path, method, body) {
  const response = await fetch(`/api/v1/${path}`,{method,headers:{'Content-Type':'application/json'},body:body === undefined ? undefined : JSON.stringify(body)});
  if (!response.ok) {
    const error=await response.json().catch(()=>({}));
    throw new Error(typeof error.detail==='string'?error.detail:`Could not save (${response.status})`);
  }
  return response.json();
}

export function openCorrection(item, date) {
  if (!item.id || ['System','AFK','Excluded'].includes(item.process)) {store.showToast('This interval cannot be corrected','warn');return;}
  const dialog = document.createElement('dialog');
  dialog.className = 'editor-dialog';
  const categories = Object.keys(CATEGORY_META).filter(c=>!['Offline / Rest','Communication'].includes(c));
  dialog.innerHTML = `<form id="correctionForm"><h2>Correct this session</h2><p>${escapeHtml(item.process)} · ${escapeHtml(item.title)}</p>
    <label>Category <select name="category">${categories.map(c=>`<option ${c===item.category?'selected':''}>${escapeHtml(c)}</option>`).join('')}</select></label>
    <label><input name="work" type="checkbox" ${item.is_work?'checked':''}> Count as work</label>
    <label><input name="rule" type="checkbox"> Also apply a rule to matching sessions</label>
    <label>Title contains <input name="match" value="${escapeHtml(item.title)}" maxlength="500"></label>
    <small>New rules apply to future intervals after you switch apps/titles. Existing history changes only through session corrections. Session overrides take priority.</small>
    <div class="editor-actions"><button type="submit">Save correction</button><button id="undoCorrection" type="button">Undo session override</button><button id="cancelCorrection" type="button">Cancel</button></div><p id="correctionError" role="alert"></p></form>`;
  document.body.appendChild(dialog);dialog.showModal();
  dialog.addEventListener('close',()=>dialog.remove());
  dialog.querySelector('#cancelCorrection').onclick=()=>dialog.close();
  dialog.querySelector('#undoCorrection').onclick=async()=>{
    try {await apiWrite(`corrections/${date}/${item.id}`,'DELETE');await refreshData();dialog.close();store.showToast('Session override removed; matching rules still apply','ok');}
    catch(error){dialog.querySelector('#correctionError').textContent=error.message;}
  };
  dialog.querySelector('form').onsubmit=async event=>{
    event.preventDefault();const form=new FormData(event.target);
    const correction={category:form.get('category'),is_work:form.has('work')};
    try {
      if(form.has('rule')) {
        const match=String(form.get('match')).trim();if(!match)throw new Error('Enter a title pattern for the rule');
        await apiWrite('rules','POST',{...correction,process:item.process,title_match:match});
      }
      await apiWrite(`corrections/${date}/${item.id}`,'PUT',correction);
      await refreshData();dialog.close();store.showToast('Classification updated. Existing AI reports may need regeneration.','ok');
    }catch(error){dialog.querySelector('#correctionError').textContent=error.message;}
  };
}
