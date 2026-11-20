'use strict';
function rangeText(values,n=2){const lo=Math.min(...values),hi=Math.max(...values);return Math.abs(hi-lo)<1e-9?fmt(lo,n):`${fmt(lo,n)}–${fmt(hi,n)}`}
function comfortRange(h){return `${fmt(temp(h.comfort_min_C),1)}–${fmt(temp(h.comfort_max_C),1)} ${tunit()}`}
function definition(label,value){return `<div class="definition"><label>${label}</label><strong>${value}</strong></div>`}
function modelPage(){
 const d=S.data,s=d.summary,c=d.config;
 const rows=['A','B','C'].map(type=>{
  const hs=d.houses.filter(h=>h.archetype===type),a=d.archetypes.find(a=>a.archetype===type);
  if(!hs.length)return '';
  return `<tr><td><span class="type-chip ${type}">${type}</span></td><td>${hs.length}</td><td>${fmt(a.area_ft2,0)}</td><td>${rangeText(hs.map(h=>h.R_ao_K_per_kW),3)}</td><td>${rangeText(hs.map(h=>h.R_am_K_per_kW),2)}</td><td>${rangeText(hs.map(h=>h.C_a_kWh_per_K),2)}</td><td>${rangeText(hs.map(h=>h.C_m_kWh_per_K),3)}</td><td>${fmt(a.equipment_scale_factor,3)}</td></tr>`;
 }).join('');
 return heading('','VPP model','')+`
 <div class="flow">${['Thermostat','Electrical input','Thermal output','Building dynamics','Distribution feeder'].map(title=>`<div class="flow-item"><strong>${title}</strong></div>`).join('')}</div>
 <section class="equation"><div class="paper-equation" id="objectiveEquation"></div><div class="paper-equation" id="reductionEquation"></div></section>
 <div class="grid-two"><section class="card"><div class="card-head"><h2>Scenario</h2><span class="badge-num">${s.homogeneous?'Homogeneous':'Heterogeneous'}</span></div><div class="definition-list">
 ${definition('Event',new Date(d.time.intervals[0]).toLocaleDateString('en-US',{timeZone:'America/New_York',year:'numeric',month:'short',day:'numeric'}))}
 ${definition('Window',`${hour(0)}–${hour(d.time.intervals.length)} EST`)}${definition('Time step',`${d.time.step_minutes} min`)}
 ${definition('Task',`${fmt(s.rho*100,0)}% · ${fmt(s.required_kWh,2)} kWh`)}${definition('Participation / home',money(s.fixed_reward_USD||0))}
 ${definition('c₀',`${money(s.c0)}/kWh`)}${definition('β',`${fmt(s.beta,6)} USD/kWh²`)}${definition('γ',`${fmt(weight(s.gamma),6)} USD/${cunit()}`)}
 </div></section><section class="card"><div class="card-head"><h2>Constraints</h2></div><div class="definition-list">
 ${definition('Thermostat',`${fmt(temp(c.T_set_min_C),1)}–${fmt(temp(c.T_set_max_C),1)} ${tunit()}`)}
 ${definition('Indoor air',new Set(d.houses.map(h=>comfortRange(h))).size===1?comfortRange(d.houses[0]):'<button class="text-button" data-page="households">Household ranges ↗</button>')}
 ${definition('Terminal air band',`±${fmt(delta(c.epsilon_a_C),2)} ${tunit()}`)}${definition('Heat pump power','0 ≤ P ≤ Pmax')}
 ${definition('Aggregate power',s.aggregate_cap?'ΣP ≤ ΣPbase':'Off')}${definition('Voltage',`${fmt(c.V_min_pu,2)}–${fmt(c.V_max_pu,2)} pu`)}
 ${definition('Branch capacities',[...new Set(d.network.branches.map(b=>b.assigned_Smax_kVA/1000))].map(v=>fmt(v,1)).join(' / ')+' MVA')}${definition('Power factor',fmt(c.PF,2))}
 </div></section></div>
 <section class="card"><div class="card-head"><h2>Household types</h2></div><div class="table-scroll"><table class="data-table archetype-table"><thead><tr><th>TYPE</th><th>HOMES</th><th>AREA · ft²</th><th>Rao · K/kW</th><th>Ram · K/kW</th><th>Ca · kWh/K</th><th>Cm · kWh/K</th><th>HP SCALE</th></tr></thead><tbody>${rows}</tbody></table></div></section>
 <div class="grid-three">${[['Normal temperature','normalDistribution'],['External resistance','rDistribution'],['Internal thermal mass','cDistribution']].map(([title,id])=>`<section class="card"><div class="card-head"><h2>${title}</h2></div><div class="plot" id="${id}"></div></section>`).join('')}</div>
<div class="grid-two"><section class="card"><div class="card-head"><h2>Heat pump COP</h2></div><div id="copCurveLegend"></div><div class="plot" id="copCurve"></div></section><section class="card"><div class="card-head"><h2>Maximum electrical input</h2></div><div id="capacityCurveLegend"></div><div class="plot" id="capacityCurve"></div></section></div>
 <div class="grid-two"> <section class="card"><div class="card-head"><h2>Event inputs</h2>${segments([['weather','Outdoor'],['solar','Solar']],S.weatherMetric,'weather')}</div><div class="plot" id="weatherChart"></div></section><section class="card"><div class="card-head"><h2>Household reward</h2></div><div class="paper-equation" id="rewardEquation"></div><div class="definition-list">${definition('Participation',money(s.fixed_reward_USD||0))}${definition('Variable rewards',money(s.variable_compensation_USD??s.compensation_USD))}${definition('Total DR reward',money(s.total_compensation_USD??s.compensation_USD))}</div></section>
 </div><section class="card"><div class="card-head"><h2>Inputs & results</h2></div><div class="definition-list">${definition('Weather','Boston Logan')}${definition('Solar','NASA POWER')}${definition('Heat pump curve','Mitsubishi FS18 · scaled')}${definition('Feeder','MATPOWER case33bw')}${definition('Dynamics','2R2C · exact ZOH')}${definition('Solver',s.solver_name||'CLARABEL')}</div><div class="doc-links"><a href="/documents/report" target="_blank">${icon('file')}Technical report ↗</a><a href="/documents/sources" target="_blank">${icon('file')}Data sources ↗</a></div></section>`;
}
function equipmentChart(id,key){
 const curve=S.data.heat_pump_curve,temps=curve.outdoor_C.map(temp),types=curve.types;
 let series=types.map((a,j)=>({name:a.archetype,values:a[key],color:[C.teal,C.orange,C.purple][j]}));
 if(series.length===3&&series.every(a=>a.values.every((v,t)=>Math.abs(v-series[0].values[t])<1e-10)))series=[{...series[0],name:'A / B / C'}];
 $(id+'Legend').innerHTML=legend(series);
 const W=680,H=280,p={l:58,r:22,t:24,b:64},lo=Math.min(...temps),hi=Math.max(...temps),yr=niceRange(series.flatMap(a=>a.values));
 const x=v=>p.l+(v-lo)/(hi-lo)*(W-p.l-p.r),y=v=>p.t+(yr.hi-v)/(yr.hi-yr.lo)*(H-p.t-p.b);
 let axes='';for(let i=0;i<=4;i++){const v=yr.lo+(yr.hi-yr.lo)*i/4;axes+=`<line class="gridline" x1="${p.l}" x2="${W-p.r}" y1="${y(v)}" y2="${y(v)}"/><text x="${p.l-12}" y="${y(v)+4}" text-anchor="end">${fmt(v,1)}</text>`}
 axes+=temps.map(v=>`<text x="${x(v)}" y="${H-36}" text-anchor="middle">${fmt(v,S.unit==='F'?0:1)}</text>`).join('');
 $(id).innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${key==='COP'?'COP':'Maximum electrical input'} versus outdoor temperature"><text class="axis-unit" x="${p.l}" y="12">${key==='COP'?'COP':'kW'}</text>${axes}${series.map(a=>`<path d="${a.values.map((v,i)=>`${i?'L':'M'}${x(temps[i])},${y(v)}`).join(' ')}" stroke="${a.color}" stroke-width="2" fill="none"/>${a.values.map((v,i)=>`<circle cx="${x(temps[i])}" cy="${y(v)}" r="4" fill="${a.color}" stroke="white" stroke-width="1.5"><title>${a.name} · ${fmt(temps[i],1)}${tunit()} · ${fmt(v,3)} ${key==='COP'?'COP':'kW'}</title></circle>`).join('')}`).join('')}<text x="${W/2}" y="${H-6}" text-anchor="middle">Outdoor temperature (${tunit()})</text></svg>`;
}
function drawModel(){
 const d=S.data;
 const equations={
  objectiveEquation:String.raw`\min_{\boldsymbol{u},\boldsymbol{P},\boldsymbol{T}^{a},\boldsymbol{T}^{m},\boldsymbol{r}}\; J=\sum_{i=1}^{N}\left(c_0 r_i+\frac{\beta}{2}r_i^2\right)+\gamma\,\Delta t\sum_{i=1}^{N}\sum_{t=1}^{T}\left(T^a_{i,t}-T^{a,\mathrm{base}}_{i,t}\right)^2`,
  reductionEquation:String.raw`r_i=\max\!\left\{0,\;\Delta t\sum_{t=0}^{T-1}\left(P^{\mathrm{base}}_{i,t}-P_{i,t}\right)\right\}`,
  rewardEquation:String.raw`R_i=F+c_0r_i+\frac{\beta}{2}r_i^2`
 };
 for(const [id,latex] of Object.entries(equations))katex.render(latex,$(id),{displayMode:true,throwOnError:true,output:'htmlAndMathml'});
 chart('weatherChart',[{name:S.weatherMetric==='solar'?'Solar radiation':'Outdoor temperature',color:S.weatherMetric==='solar'?C.orange:C.blue,values:extend(S.weatherMetric==='solar'?d.weather.solar_W_m2:d.weather.outdoor_C.map(temp))}],{unit:S.weatherMetric==='solar'?'W/m²':tunit(),step:true,interval:true,height:240});
 equipmentChart('copCurve','COP');equipmentChart('capacityCurve','P_max_kW');
 histogram('normalDistribution',d.houses.map(h=>({value:temp(h.T_normal_C),type:h.archetype})),{unit:tunit()});
 histogram('rDistribution',d.houses.map(h=>({value:h.R_ao_K_per_kW,type:h.archetype})),{unit:'K/kW'});
 histogram('cDistribution',d.houses.map(h=>({value:h.C_m_kWh_per_K,type:h.archetype})),{unit:'kWh/K'});
}
