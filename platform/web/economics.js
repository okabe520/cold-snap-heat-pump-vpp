'use strict';
function comparableCases(){
 const all=[...S.catalog.scenarios],d=S.data;
 if(!all.some(c=>c.id===d.id))all.push({...d.summary,id:d.id,label:'My home',comparison_group:d.comparison_group});
 const same=all.filter(c=>c.comparison_group===d.comparison_group),unique=new Map();
 for(const c of same){const key=JSON.stringify([c.beta,c.gamma]);if(!unique.has(key)||c.id===d.id)unique.set(key,c)}
 return [...unique.values()];
}
function tradeoffs(){
 const s=S.data.summary,cs=comparableCases();
 return heading('','Economics & comfort','')+`<section class="metrics">${metric('Participation',money(s.fixed_participation_USD||0),'','','money')}${metric('Variable rewards',money(s.variable_compensation_USD??s.compensation_USD),'','','money')}${metric('Total DR reward',money(s.total_compensation_USD??s.compensation_USD),'','','money',true)}${metric('Total objective',money(s.objective_USD_equivalent),'','','trade')}</section>
 <div class="grid-two"><section class="card"><div class="card-head"><h2>Reward breakdown</h2></div><div class="definition-list">${definition('Linear reward',money(s.linear_compensation_USD))}${definition('Quadratic reward',money(s.quadratic_compensation_USD))}${definition('Comfort penalty',money(s.weighted_comfort_USD_equivalent))}${definition('β',`${fmt(s.beta,4)} USD/kWh²`)}${definition('γ',`${fmt(weight(s.gamma),4)} USD/${cunit()}`)}</div></section><section class="card"><div class="card-head"><h2>Reward & comfort</h2></div><div class="scatter-wrap" id="tradeChart"></div></section></div>
 <div class="grid-two"><section class="card"><div class="card-head"><h2>Marginal reward</h2></div><div class="plot" id="marginalChart"></div></section><section class="card"><div class="card-head"><h2>Household DR reward</h2></div><div class="plot" id="paymentChart"></div></section></div>
 <section class="card"><div class="card-head"><h2>Scenario comparisons</h2></div><div class="table-scroll"><table class="data-table"><thead><tr><th>SCENARIO</th><th>β · USD/kWh²</th><th>γ · USD/${cunit()}</th><th>REDUCTION · kWh</th><th>TOTAL DR REWARD</th><th>COMFORT · ${cunit()}</th><th>OBJECTIVE · USD</th></tr></thead><tbody>${cs.map(c=>`<tr data-case="${c.id}" tabindex="0" class="${c.id===S.case?'selected':''}"><td><strong>${esc(c.label)}</strong></td><td>${fmt(c.beta,4)}</td><td>${fmt(weight(c.gamma),4)}</td><td>${fmt(c.reduction_kWh,2)}</td><td>${money(c.total_compensation_USD??c.compensation_USD)}</td><td>${fmt(comfort(c.comfort_metric_C2_h),2)}</td><td>${money(c.objective_USD_equivalent)}</td></tr>`).join('')}</tbody></table></div></section>`;
}
function drawTradeoffs(){
 const cs=comparableCases(),W=790,H=320,p={l:75,r:35,t:35,b:55},xr=niceRange(cs.map(c=>comfort(c.comfort_metric_C2_h))),yr=niceRange(cs.map(c=>c.total_compensation_USD??c.compensation_USD));
 const x=v=>p.l+(v-xr.lo)/(xr.hi-xr.lo)*(W-p.l-p.r),y=v=>p.t+(yr.hi-v)/(yr.hi-yr.lo)*(H-p.t-p.b);
 let axes='';for(let q=0;q<=4;q++){const xv=xr.lo+(xr.hi-xr.lo)*q/4,yv=yr.lo+(yr.hi-yr.lo)*q/4;axes+=`<line x1="${p.l}" x2="${W-p.r}" y1="${y(yv)}" y2="${y(yv)}" stroke="#edf2ec"/><text x="${p.l-12}" y="${y(yv)+4}" text-anchor="end">${money(yv,0)}</text><text x="${x(xv)}" y="${H-26}" text-anchor="middle">${fmt(xv,1)}</text>`}
 $('tradeChart').innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Total DR reward versus comfort">${axes}${cs.map(c=>`<g class="scatter-point" data-case="${c.id}" role="button" tabindex="0" aria-label="${esc(c.label)}"><circle cx="${x(comfort(c.comfort_metric_C2_h))}" cy="${y(c.total_compensation_USD??c.compensation_USD)}" r="${c.id===S.case?9:6}" fill="${c.beta===0?C.blue:C.teal}" stroke="white" stroke-width="2"/><title>${esc(c.label)} · ${money(c.total_compensation_USD??c.compensation_USD)}</title></g>`).join('')}<text x="${W/2}" y="${H-3}" text-anchor="middle">Comfort · ${cunit()}</text></svg>`;
 simpleCurve('marginalChart',r=>S.data.summary.c0+S.data.summary.beta*r,'USD/kWh');
 simpleCurve('paymentChart',r=>(S.data.summary.fixed_reward_USD||0)+S.data.summary.c0*r+.5*S.data.summary.beta*r*r,'USD');
}
