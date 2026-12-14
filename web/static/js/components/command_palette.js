import { store, CATEGORY_META, escapeHtml } from '../state.js';
import { fetchStatus, fetchTimeline, fetchAuditReport } from '../api.js';

export function initCommandPalette() {
  let dialog;
  const changeDate=async selectedDate=>{
    store.setState({selectedDate,activeCategoryFilter:null,activeAppFilter:null,activeTimeRange:null});
    const [status,timeline,audit]=await Promise.all([fetchStatus(selectedDate),fetchTimeline(selectedDate),fetchAuditReport(selectedDate)]);
    if(store.getState().selectedDate===selectedDate)store.setState({statusData:status,timelineData:timeline,auditReport:audit});
  };
  function open() {
    if(dialog?.open){dialog.querySelector('input').focus();return;}
    const day=store.getState().statusData?.date;
    const yesterday=day?new Date(new Date(`${day}T12:00:00Z`).getTime()-86400000).toISOString().slice(0,10):null;
    const commands=[
      {label:'Jump to today',run:()=>changeDate('today')},
      ...(yesterday?[{label:'Jump to yesterday',run:()=>changeDate(yesterday)}]:[]),
      ...Object.keys(CATEGORY_META).map(category=>({label:`Filter ${category}`,run:()=>store.setState({activeCategoryFilter:category})})),
      {label:'Clear all filters',run:()=>store.setState({activeCategoryFilter:null,activeAppFilter:null,activeTimeRange:null})},
      {label:'Audit now — preview masked payload',run:()=>document.getElementById('auditNowTopBtn')?.click()},
      {label:'Open Settings',run:()=>store.setState({isSettingsOpen:true})},
      {label:'Open Reports',run:()=>store.setState({activeNavRoute:'reports',isDrawerOpen:false})},
      {label:'Open Sessions',run:()=>store.setState({activeNavRoute:'sessions'})},
    ];
    dialog=document.createElement('dialog');dialog.className='editor-dialog command-palette';
    dialog.innerHTML=`<form><label>Command <input type="search" placeholder="Jump, filter, audit…" aria-label="Search commands" autocomplete="off"></label><div id="commands"></div><button type="button" id="closePalette">Close</button></form>`;
    document.body.appendChild(dialog);dialog.showModal();dialog.onclose=()=>dialog.remove();
    const search=dialog.querySelector('input'),list=dialog.querySelector('#commands');
    let filtered=[];
    const render=()=>{
      filtered=commands.filter(command=>command.label.toLowerCase().includes(search.value.toLowerCase()));
      list.innerHTML=filtered.map((command,index)=>`<button type="button" data-command="${index}">${escapeHtml(command.label)}</button>`).join('') || '<p>No matching commands</p>';
    };
    const run=async index=>{const command=filtered[index];if(!command)return;dialog.close();try{await command.run();}catch(error){store.showToast('Command failed to load data','warn');}};
    search.oninput=render;
    list.onclick=event=>{const button=event.target.closest('[data-command]');if(button)run(Number(button.dataset.command));};
    dialog.querySelector('form').onsubmit=event=>{event.preventDefault();run(0);};
    dialog.querySelector('#closePalette').onclick=()=>dialog.close();
    render();search.focus();
  }
  document.addEventListener('keydown',event=>{if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==='k'){event.preventDefault();open();}});
}
