'use strict';
// Scenario comparison reuses the verified saved 180-home solver outputs.
// No optimization occurs in this viewer. A new run is always the root Python solver.
const Compare=(()=>{
 const CASES=['main_5pct','comparison_no_cap','comparison_linear','comparison_homogeneous'];
 const LABELS={'main_5pct':'V2 · Capped / nonlinear / heterogeneous','comparison_no_cap':'Without event power cap','comparison_linear':'Linear compensation','comparison_homogeneous':'Homogeneous households'};
 const R={a:'main_5pct',b:'comparison_no_cap',data:{},pending:{},time:23,home:'H001',view:'power',error:null};
 const $c=id=>document.getElementById(id);
 const f=(v,n=2)=>Number.isFinite(Number(v))?fmt(v,n):'—';
 const cash=v=>money(v,2);
 const short=id=>LABELS[id]||id;
 const note=`Archived V2 research solutions · fixed six-hour event · no live telemetry`;
 const val=(d,key)=>d?.summary?.[key];
 function fetchCase(id){
   if(R.data[id])return Promise.resolve(R.data[id]);
   if(R.pending[id])return R.pending[id];
   R.pending[id]=api('/api/scenarios/'+encodeURIComponent(id)).then(data=>{
     if(!Array.isArray(data.houses)||data.houses.length!==180||data.time?.step_minutes!==15||data.aggregate?.P_base_kW?.length!==24)
       throw Error('Saved scenario is missing required 180-household / 24-interval data.');
     if(data.summary?.validation_pass!==true)throw Error('Scenario '+id+' has no passing archived validation.');
     R.data[id]=data;delete R.pending[id];return data;
   }).catch(e=>{delete R.pending[id];throw e;});
   return R.pending[id];
 }
 const read=()=>Promise.all([fetchCase(R.a),fetchCase(R.b)]);
 const choose=(id,which)=>`<select id="compare${which}" aria-label="${which==='A'?'Reference':'Comparison'} scenario">${CASES.map(k=>`<option value="${k}" ${id===k?'selected':''}>${short(k)}</option>`).join('')}</select>`;
 function page(){
  return heading('SCENARIO ANALYSIS','Scenario comparison','Verified archives · side-by-side physics, controls and grid checks')+`
  <section class="compare-toolbar card"><div><label for="compareA">REFERENCE</label>${choose(R.a,'A')}</div><div class="compare-versus">VS</div><div><label for="compareB">COMPARISON</label>${choose(R.b,'B')}</div><button id="compareExport" class="button secondary" type="button">Export comparison CSV</button></section>
  <section id="compareContent" aria-live="polite"><div class="initial-loading">Loading saved solutions…</div></section>`;
 }
 function summaryCell(name,unit,a,b,desc){
   let delta=b-a,valid=Number.isFinite(delta);
   return `<article class="compare-stat"><div class="compare-label">${name}</div><div class="compare-values"><div><span>Reference</span><strong>${f(a)}${unit}</strong></div><div><span>Comparison</span><strong>${f(b)}${unit}</strong></div></div><div class="compare-diff">${valid?(delta>=0?'+':'')+f(delta,2)+' '+unit:''} <span>${desc}</span></div></article>`;
 }
 function warning(a,b){
   let equalBase=Math.abs(a.summary.baseline_HVAC_kWh-b.summary.baseline_HVAC_kWh)<1e-5;
   let equalContract=Math.abs(a.summary.c0-b.summary.c0)<1e-8 && Math.abs(a.summary.beta-b.summary.beta)<1e-8 && Math.abs(a.summary.gamma-b.summary.gamma)<1e-8;
   let text=[];
   if(!equalBase)text.push('Baseline and 5% task differ; do not interpret raw total-cost differences as a pure optimization effect.');
   if(!equalContract)text.push('Payment and/or comfort-weight contracts differ. Direct dollar-cost differences do not isolate dispatch improvements.');
   if(a.summary.network_in_solver===false||b.summary.network_in_solver===false)text.push('At least one archived scenario used a network relaxation; its result was subsequently checked against the original full network limits.');
   return text.length?`<div class="compare-notice"><strong>Comparison boundaries</strong><p>${text.map(esc).join(' ')}</p></div>`:'';
 }
 function chartSvg(series,index){
   const W=970,H=300,p={l:64,r:18,t:20,b:39},pw=W-p.l-p.r,ph=H-p.t-p.b;
   const all=series.flatMap(s=>s.v);
   let lo=Math.min(...all),hi=Math.max(...all);const pad=Math.max(1,(hi-lo)*.12);lo-=pad;hi+=pad;
   let x=i=>p.l+i*pw/24,y=v=>p.t+(hi-v)/(hi-lo)*ph;
   const lines=[0,1,2,3,4].map(i=>{const v=lo+(hi-lo)*i/4;return `<line x1="${p.l}" x2="${W-p.r}" y1="${y(v)}" y2="${y(v)}" stroke="#e6eee9"/><text x="${p.l-10}" y="${y(v)+4}" text-anchor="end">${f(v,0)}</text>`}).join('');
   const seriesPaths=series.map(s=>{
     let d=s.v.map((v,i)=>`${i?'L':'M'}${x(i+0.5)},${y(v)}`).join(' ');
     return `<path d="${d}" stroke="${s.color}" stroke-width="2.6" fill="none" stroke-linejoin="round"/>`;
   }).join('');
   const active=`<rect x="${x(index)}" y="${p.t}" width="${pw/24}" height="${ph}" fill="#237965" opacity=".09"/><line x1="${x(index+.5)}" x2="${x(index+.5)}" y1="${p.t}" y2="${H-p.b}" stroke="#237965" stroke-dasharray="4 5"/>`;
   const hits=Array.from({length:24},(_,i)=>`<rect data-compare-time="${i}" x="${x(i)}" y="${p.t}" width="${pw/24}" height="${ph}" fill="transparent" aria-label="Select ${hour(i)} interval"><title>${hour(i)} EST</title></rect>`).join('');
   return `<svg class="compare-plot" viewBox="0 0 ${W} ${H}" role="img" aria-label="Saved scenario comparison time-series chart">${lines}${[0,4,8,12,16,20,24].map(i=>`<text x="${x(i)}" y="${H-12}" text-anchor="middle">${hour(i)}</text>`).join('')}${active}${seriesPaths}${hits}</svg><div class="compare-legend">${series.map(s=>`<span><i style="background:${s.color}"></i>${esc(s.label)}</span>`).join('')}</div>`;
 }
 function metric(a,b,t){
   const aP=a.aggregate.P_control_kW[t],bP=b.aggregate.P_control_kW[t],ba=a.aggregate.P_base_kW[t],bb=b.aggregate.P_base_kW[t];
   return `<div class="compare-time-values"><div><span>Interval</span><strong>${hour(t)}–${hour(t+1)} EST</strong></div><div><span>Reference power</span><strong>${f(aP,2)} kW</strong></div><div><span>Comparison power</span><strong>${f(bP,2)} kW</strong></div><div><span>Reference vs baseline</span><strong>${aP>=ba?'+':''}${f(aP-ba,2)} kW</strong></div><div><span>Comparison vs baseline</span><strong>${bP>=bb?'+':''}${f(bP-bb,2)} kW</strong></div></div>`;
 }
 function detail(a,b){
  const indexA=a.houses.findIndex(h=>h.house_id===R.home);
  const indexB=b.houses.findIndex(h=>h.house_id===R.home);
  if(indexA<0||indexB<0)return '';
  const h=a.houses[indexA],hb=b.houses[indexB],v=a.arrays.air_C[indexA],w=b.arrays.air_C[indexB];
  const i=R.time;
  const nearest=a.network.nodes.find(n=>n.id===Number(h.bus_id));
  const busB=b.network.nodes.find(n=>n.id===Number(hb.bus_id));
  return `<div class="compare-drill grid-two"><section class="card"><div class="card-head"><h2>Household detail</h2><select id="compareHouse" aria-label="Select household">${a.houses.map(h=>`<option value="${h.house_id}" ${h.house_id===R.home?'selected':''}>${h.house_id} / type ${h.archetype}</option>`).join('')}</select></div><div class="compare-detail-grid">
   <div><span>Archetype / bus</span><strong>${esc(h.archetype)} / ${f(h.bus_id,0)}</strong></div><div><span>Ref. reduction</span><strong>${f(h.net_reduction_kWh,3)} kWh</strong></div><div><span>Comparison reduction</span><strong>${f(hb.net_reduction_kWh,3)} kWh</strong></div>
   <div><span>Ref. indoor temp. at end of interval</span><strong>${f(temp(v[i+1]),2)}${tunit()}</strong></div><div><span>Comparison indoor temp.</span><strong>${f(temp(w[i+1]),2)}${tunit()}</strong></div>
   <div><span>Ref. thermostat</span><strong>${f(temp(a.arrays.command_C[indexA][i]),2)}${tunit()}</strong></div><div><span>Comparison thermostat</span><strong>${f(temp(b.arrays.command_C[indexB][i]),2)}${tunit()}</strong></div></div><div class="compare-actions"><button data-compare-openhouse="${indexA}" class="button secondary">Inspect in Households</button><button data-compare-openbus="${h.bus_id}" class="button secondary">Inspect bus ${f(h.bus_id,0)}</button></div></section>
   <section class="card"><div class="card-head"><h2>Network at ${hour(i)} EST</h2></div><div class="compare-detail-grid">
   <div><span>Ref. local bus voltage</span><strong>${f(nearest?.V_pu[i],4)} pu</strong></div><div><span>Comparison bus voltage</span><strong>${f(busB?.V_pu[i],4)} pu</strong></div><div><span>Ref. minimum bus voltage (all intervals)</span><strong>${f(a.summary.min_voltage_pu,4)} pu</strong></div><div><span>Comparison minimum voltage</span><strong>${f(b.summary.min_voltage_pu,4)} pu</strong></div><div><span>Ref. peak branch utilization</span><strong>${f(a.summary.max_branch_loading_percent,2)}%</strong></div><div><span>Comparison peak utilization</span><strong>${f(b.summary.max_branch_loading_percent,2)}%</strong></div></div><p class="compare-footnote">All saved scenarios pass full-network feasibility checks. The feeder is a synthetic test network; no congestion-relief claim is implied.</p></section></div>`;
 }
 function drawContent(a,b){
   const s=a.summary,z=b.summary,t=R.time;
   const series=R.view==='power'?
     [{label:'Reference controlled',v:a.aggregate.P_control_kW,color:'#16715f'},{label:'Comparison controlled',v:b.aggregate.P_control_kW,color:'#d99c65'},{label:'Reference baseline',v:a.aggregate.P_base_kW,color:'#93a5b2'}]:
     [{label:'Reference cumulative',v:a.aggregate.cumulative_reduction_kWh,color:'#16715f'},{label:'Comparison cumulative',v:b.aggregate.cumulative_reduction_kWh,color:'#d99c65'}];
   $c('compareContent').innerHTML=`
     <div class="compare-summary">${summaryCell('Net reduction',' kWh',s.reduction_kWh,z.reduction_kWh,'Six-hour energy')}${summaryCell('Modeled compensation',' USD',s.compensation_USD,z.compensation_USD,'Contract-dependent')}${summaryCell('Comfort metric',' °C²h',s.comfort_metric_C2_h,z.comfort_metric_C2_h,'Unweighted deviation')}${summaryCell('Max event excess',' kW',Math.max(0,s.maximum_aggregate_excess_kW),Math.max(0,z.maximum_aggregate_excess_kW),'Above scenario baseline')}</div>
     ${warning(a,b)}
     <section class="card compare-chart-panel"><div class="card-head"><h2>15-minute synchronized trajectory</h2><div class="segment"><button class="${R.view==='power'?'active':''}" data-compare-view="power">Power</button><button class="${R.view==='reduction'?'active':''}" data-compare-view="reduction">Cumulative reduction</button></div></div>
       <div id="compareChart">${chartSvg(series,t)}</div><label class="compare-timeline">Event time <input id="compareSlider" type="range" min="0" max="23" step="1" value="${t}" aria-label="Compare saved trajectories at selected 15-minute interval"></label>${metric(a,b,t)}</section>
     ${detail(a,b)}
     <p class="compare-footnote">${note}. Savings are event-period electrical reductions, not proven full-day savings or real ISO dispatch.</p>`;
   if($c('compareSlider'))$c('compareSlider').oninput=e=>{R.time=Number(e.target.value);drawContent(a,b)};
   if($c('compareHouse'))$c('compareHouse').onchange=e=>{R.home=e.target.value;drawContent(a,b)};
 }
 async function draw(){
   if(S.page!=='comparisons')return;
   try{
     const [a,b]=await read();
     if(S.page==='comparisons')drawContent(a,b);
   }catch(e){
     if($c('compareContent'))$c('compareContent').innerHTML=`<section class="card"><h2>Comparison unavailable</h2><p>${esc(e.message)}</p><button id="compareRetry" class="button secondary">Retry</button></section>`;
     if($c('compareRetry'))$c('compareRetry').onclick=draw;
   }
 }
 function exportCsv(){
   const [a,b]=[R.data[R.a],R.data[R.b]];if(!a||!b)return;
   const rows=[['interval','timestamp_est','reference_scenario','comparison_scenario','reference_baseline_kW','reference_controlled_kW','comparison_baseline_kW','comparison_controlled_kW','reference_interval_reduction_kWh','comparison_interval_reduction_kWh','reference_cumulative_reduction_kWh','comparison_cumulative_reduction_kWh']];
   for(let t=0;t<24;t++)rows.push([t,a.time.intervals[t],R.a,R.b,a.aggregate.P_base_kW[t],a.aggregate.P_control_kW[t],b.aggregate.P_base_kW[t],b.aggregate.P_control_kW[t],a.aggregate.interval_reduction_kWh[t],b.aggregate.interval_reduction_kWh[t],a.aggregate.cumulative_reduction_kWh[t],b.aggregate.cumulative_reduction_kWh[t]]);
   const csv=rows.map(row=>row.map(v=>'"'+String(v).replace(/"/g,'""')+'"').join(',')).join('\r\n');
   const blob=new Blob([csv],{type:'text/csv;charset=utf-8'});
   const link=document.createElement('a');link.href=URL.createObjectURL(blob);link.download='VelaGrid_compare_'+R.a+'_vs_'+R.b+'.csv';
   document.body.appendChild(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
 }
 function changeCase(which,id){
   if(!CASES.includes(id))return;
   R[which]=id;
   draw();
 }
 function click(e){
   if(S.page!=='comparisons')return false;
   let x=e.target.closest('[data-compare-view]');if(x){R.view=x.dataset.compareView;draw();return true;}
   x=e.target.closest('[data-compare-time]');if(x){R.time=Number(x.dataset.compareTime);draw();return true;}
   x=e.target.closest('[data-compare-openhouse]');if(x){S.h=Number(x.dataset.compareOpenhouse);if(S.case!==R.a)loadCase(R.a).then(()=>navigate('households'));else navigate('households');return true;}
   x=e.target.closest('[data-compare-openbus]');if(x){S.bus=Number(x.dataset.compareOpenbus);S.branch=null;S.t=R.time;if(S.case!==R.a)loadCase(R.a).then(()=>navigate('network'));else navigate('network');return true;}
   if(e.target.closest('#compareExport')){exportCsv();return true;}
   return false;
 }
 function bind(){
   if($c('compareA'))$c('compareA').onchange=e=>changeCase('a',e.target.value);
   if($c('compareB'))$c('compareB').onchange=e=>changeCase('b',e.target.value);
 }
 return {page,draw,click,bind,exportCsv};
})();
