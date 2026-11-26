'use strict';
let U={profile:null,prefs:null,result:null,dirty:false,error:'',busy:false,advanced:false};
function homeArtwork(){return `<svg class="home-art" viewBox="0 0 420 300" fill="none" aria-hidden="true"><circle cx="255" cy="148" r="123" stroke="currentColor" opacity=".16"/><circle cx="255" cy="148" r="98" stroke="currentColor" opacity=".12"/><path d="M84 159 220 47l136 112M111 137v122h217V137" stroke="currentColor" stroke-width="3"/><path d="M199 259v-84h49v84M139 161h34v37h-34zM273 161h28v37h-28z" stroke="currentColor" stroke-width="2"/><path d="M71 259h289M220 17v-9M84 56l-8-8M356 56l8-8" stroke="currentColor" opacity=".4"/><path d="m340 221 13-22-4 18h14l-19 27 4-23z" fill="currentColor"/></svg>`}
function priorityControl(q,busy){
 const choices=[['comfort','Comfort First','m4 12 8-8 8 8 M6 10v10h12V10 M10 16h4 M10 13h4'],['balanced','Balanced','M12 3v18 M5 7h14 M6 7l-3 7h6L6 7 M18 7l-3 7h6l-3-7 M8 21h8'],['rewards','Rewards First','M12 3v18 M17 6h-7a3 3 0 0 0 0 6h4a3 3 0 0 1 0 6H6']];
 const value=q.priority||'balanced',index=choices.findIndex(x=>x[0]===value);
 return `<fieldset class="priority-field"><legend>Your Priority</legend><div class="priority-control" role="radiogroup" aria-label="Your Priority" style="--priority-index:${index}"><span class="priority-active" aria-hidden="true"></span>${choices.map(([key,label,path])=>`<button type="button" role="radio" aria-checked="${value===key}" tabindex="${value===key?'0':'-1'}" data-priority="${key}" ${busy?'disabled':''}><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${path}"/></svg><span>${label}</span></button>`).join('')}</div></fieldset>`;
}
function setPriority(value){
 if(U.busy||S.job||U.prefs.priority===value)return;
 U.prefs.priority=value;U.dirty=true;U.error='';$('comfortError').textContent='';$('personalResults')?.remove();
 const choices=['comfort','balanced','rewards'],index=choices.indexOf(value),control=document.querySelector('.priority-control');control.style.setProperty('--priority-index',index);
 control.querySelectorAll('[data-priority]').forEach(button=>{const selected=button.dataset.priority===value;button.setAttribute('aria-checked',String(selected));button.tabIndex=selected?0:-1});
 $('optimizeSavings').innerHTML=icon('energy')+'Update My Savings';
}
function customerPage(){
 const p=U.profile,r=U.result?.id===S.case&&!U.dirty?U.result:null,busy=U.busy||!!S.job;
 if(!p)return `<section class="customer-hero"><div><h1>Stay warm.<br>Get rewarded.</h1><button class="button primary" id="detectHome">${icon('homes')}Auto-Detect My Home</button></div>${homeArtwork()}</section><section class="event-strip">${icon('temp')}<strong>Winter event</strong><span>Jan 25 · 12–6 PM EST</span></section>`;
 const q=U.prefs;
 return `<div class="page-heading"><h1>Your comfort. Your savings.</h1><span class="pill">Winter event</span></div>
 <div class="customer-setup"><section class="card home-profile"><div class="home-profile-icon">${icon('homes')}</div><h2>My home</h2><div class="home-detail"><span>${fmt(p.area_ft2,0)} ft²</span><strong>${esc(p.heating)}</strong></div><div class="home-found">${icon('check')}Home found</div><div class="event-date">Jan 25 · 12–6 PM EST</div></section>
 <section class="card comfort-card"><h2>Set your comfort</h2><form id="comfortForm" novalidate><div class="comfort-inputs">${[['preferred_C','Preferred Temperature'],['minimum_C','Minimum Acceptable Temperature'],['maximum_C','Maximum Acceptable Temperature']].map(([key,label])=>`<label for="${key}">${label}<div class="temperature-field"><input id="${key}" name="${key}" type="number" step="0.1" value="${fmt(temp(q[key]),1).replace(/,/g,'')}" required inputmode="decimal"><span>${tunit()}</span></div></label>`).join('')}</div>${priorityControl(q,busy)}<div class="form-error" id="comfortError" role="alert">${esc(U.error)}</div><button class="button primary" id="optimizeSavings" ${busy?'disabled':''}>${busy?'<span class="spinner"></span>Optimizing':icon('energy')+(U.dirty?'Update My Savings':'Optimize My Savings')}</button></form></section></div>
 ${r?customerResults(r):''}`
}
function customerResults(d){
 const i=d.houses.findIndex(h=>h.house_id===U.profile.house_id),h=d.houses[i];
 return `<section id="personalResults"><div class="reward-layout"><div class="reward-hero"><h2>Your Total Savings</h2><div class="reward-amount">${money(h.total_benefit_USD)}</div><div class="reward-parts"><span>DR reward <strong>${money(h.total_compensation_USD)}</strong></span><span>Bill savings <strong>${money(h.bill_savings_USD)}</strong></span></div></div><section class="card reward-breakdown"><h2>Your reward</h2><div class="stat-line"><span>Participation</span><strong>${money(h.fixed_participation_USD)}</strong></div><div class="stat-line"><span>Energy reduction</span><strong>${money(h.variable_compensation_USD)}</strong></div><div class="cost-total"><span>Total DR reward</span><strong>${money(h.total_compensation_USD)}</strong></div></section></div>
 <div class="metrics customer-metrics">${metric('Energy saved',fmt(h.net_reduction_kWh,2),'kWh','','energy')}${metric('Lowest indoor temperature',fmt(temp(Math.min(...d.arrays.air_C[i])),1),tunit(),'','temp')}${metric('Highest indoor temperature',fmt(temp(Math.max(...d.arrays.air_C[i])),1),tunit(),'','temp')}</div>
 <div class="grid-two"><section class="card"><div class="card-head"><h2>Your heating</h2></div><div id="customerPowerLegend"></div><div class="plot" id="customerPower"></div></section><section class="card"><div class="card-head"><h2>Your temperature</h2></div><div id="customerTempLegend"></div><div class="plot" id="customerTemp"></div></section></div>
 <div class="results-actions"><button class="button secondary" id="downloadCustomer">${icon('download')}Export My Results</button><button class="text-button" data-page="overview">Advanced Analytics ${icon('arrow')}</button></div></section>`
}
function drawCustomer(){
 $('detectHome')?.addEventListener('click',async()=>{try{U.profile=await api('/api/home');syncSelectedHome();render()}catch(e){notify(e.message)}});
 if(!U.profile)return;
 document.querySelectorAll('[data-priority]').forEach(button=>{button.onclick=()=>setPriority(button.dataset.priority);button.onkeydown=e=>{const keys=['ArrowLeft','ArrowRight','Home','End'];if(!keys.includes(e.key))return;e.preventDefault();const buttons=[...document.querySelectorAll('[data-priority]')],i=buttons.indexOf(button),next=e.key==='Home'?0:e.key==='End'?2:(i+(e.key==='ArrowRight'?1:2))%3;setPriority(buttons[next].dataset.priority);buttons[next].focus()}});
 ['preferred_C','minimum_C','maximum_C'].forEach(key=>{ $(key).disabled=U.busy||!!S.job; $(key).addEventListener('input',e=>{
  const x=e.target.valueAsNumber;U.prefs[key]=S.unit==='F'?(x-32)/1.8:x;U.dirty=true;U.error='';$('comfortError').textContent='';$('personalResults')?.remove();if(!U.busy)$('optimizeSavings').innerHTML=icon('energy')+'Update My Savings';
 })});
 $('comfortForm').onsubmit=async e=>{e.preventDefault();if(U.busy||S.job)return;
  const q=U.prefs;U.error='';
  if(![q.minimum_C,q.preferred_C,q.maximum_C].every(Number.isFinite))U.error='Enter all three temperatures.';
  else if(!(q.minimum_C<=q.preferred_C&&q.preferred_C<=q.maximum_C))U.error='Keep your preferred temperature between your minimum and maximum.';
  if(U.error){$('comfortError').textContent=U.error;return}
  try{const j=await api('/api/customer/run',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({customer:{house_id:U.profile.house_id,preferred_C:q.preferred_C,minimum_C:q.minimum_C,maximum_C:q.maximum_C,priority:q.priority||'balanced'}})});U.busy=true;U.dirty=true;render();await followJob(j.id);U.busy=false;render()}catch(err){U.error=err.message;U.busy=false;render()}
 };
 if(U.result&&!U.dirty){const d=U.result,i=d.houses.findIndex(h=>h.house_id===U.profile.house_id),a=d.arrays;
 const ps=[{name:'Normal',values:extend(a.baseline_power[i]),color:C.gray,dash:true},{name:'Optimized',values:extend(a.power[i]),color:C.teal}];$('customerPowerLegend').innerHTML=legend(ps);chart('customerPower',ps,{unit:'kW',step:true,interval:true,height:280,title:'Your heating power'});
 const ts=[{name:'Normal indoor',values:a.baseline_air_C[i].map(temp),color:C.gray,dash:true},{name:'Indoor',values:a.air_C[i].map(temp),color:C.teal},{name:'Thermostat',values:extend(a.command_C[i].map(temp)),color:C.orange,step:true},{name:'Minimum',values:Array(25).fill(temp(d.houses[i].comfort_min_C)),color:C.purple,dash:true},{name:'Maximum',values:Array(25).fill(temp(d.houses[i].comfort_max_C)),color:C.blue,dash:true}];$('customerTempLegend').innerHTML=legend(ts);chart('customerTemp',ts,{unit:tunit(),height:280,title:'Your indoor temperature and thermostat'});
 $('downloadCustomer').onclick=()=>location.href='/api/export?case='+encodeURIComponent(d.id);
 }
}
