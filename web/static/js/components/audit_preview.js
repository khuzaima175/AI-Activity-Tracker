import { escapeHtml } from '../state.js';

export async function openAuditPreview() {
  const response=await fetch('/api/v1/audit/preview',{method:'POST'});
  if(!response.ok)throw new Error(`Could not prepare audit (${response.status})`);
  const preview=await response.json();
  const dialog=document.createElement('dialog');dialog.className='editor-dialog audit-preview-dialog';
  dialog.innerHTML=`<h2>What ${escapeHtml(preview.provider)} will see</h2><p>${escapeHtml(preview.date)} · Masked snapshot. Preview expires in three minutes.</p><p>Report destinations: ${preview.destinations.map(escapeHtml).join(', ')}</p><pre id="auditPayload"></pre><div class="editor-actions"><button id="sendPreview">Generate &amp; dispatch report</button><button id="cancelPreview">Cancel</button></div>`;
  dialog.querySelector('#auditPayload').textContent=preview.prompt;
  document.body.appendChild(dialog);dialog.showModal();
  return new Promise(resolve=>{
    let accepted=false;
    dialog.querySelector('#sendPreview').onclick=()=>{accepted=true;dialog.close();};
    dialog.querySelector('#cancelPreview').onclick=()=>dialog.close();
    dialog.onclose=()=>{dialog.remove();resolve(accepted?preview.preview_id:null);};
  });
}
