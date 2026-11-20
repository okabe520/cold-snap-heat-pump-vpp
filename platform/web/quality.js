'use strict';
const Quality=(()=>{
 const isOK=(v,tol=1e-6)=>Number.isFinite(Number(v))&&Math.abs(Number(v))<=tol;
 const number=(v,n=5)=>Number.isFinite(Number(v))?fmt(v,n):'Not recorded';
 const check=(label,passed,detail,unit='')=>`<article class="quality-check ${passed?'passed':'failed'}"><span aria-label="${passed?'Pass':'Review'}" class="quality-symbol">${passed?'✓':'!'}</span><div><strong>${label}</strong><p>${detail}</p></div><span class="quality-state">${passed?'PASS':'REVIEW'}</span></article>`;
 const row=(label,value)=>`<div class="quality-row"><span>${label}</span><strong>${value}</strong></div>`;
 function page(){
  const d=S.data,s=d.summary;
  const taskResidual=Math.max(0,s.required_kWh-s.reduction_kWh);
  const electricResidual=Math.abs(s.baseline_HVAC_kWh-s.controlled_HVAC_kWh-s.reduction_kWh);
  const tolerance=1e-5;
  const grid=s.min_voltage_pu>=.9-tolerance&&s.min_voltage_pu<=1.05+tolerance&&s.max_branch_loading_percent<=100+tolerance&&isOK(s.voltage_max_violation_pu,tolerance)&&isOK(s.branch_max_violation_kVA,tolerance);
  const comfort=isOK(s.air_bound_max_violation_C,tolerance)&&isOK(s.terminal_air_max_violation_C,tolerance)&&isOK(s.setpoint_bound_max_violation_C,tolerance);
  const plant=isOK(s.plant_max_abs_C,tolerance)&&isOK(s.controller_max_abs_kW,tolerance)&&isOK(s.heat_conversion_max_abs_kWth,tolerance);
  const cap=!s.aggregate_cap||s.maximum_aggregate_excess_kW<=tolerance;
  const checks=[s.validation_pass===true&&s.solver_status==='optimal',isOK(taskResidual,tolerance),isOK(electricResidual,tolerance),grid,comfort,plant,cap];
  const all=checks.every(Boolean);
  const archive=s.solution_method||'Not recorded';
  const stamp=s.scenario||S.case;
  return heading('REPRODUCIBILITY / SCENARIO','Verification & provenance','Inspect saved physical residuals, solved constraints and modeling boundaries',pill(all?'Archived checks passed':'Review required',all?'':'warning'))+`
    <div class="quality-banner ${all?'passed':'failed'}"><div><strong>${all?'Verified archived scenario':'Scenario needs review'}</strong><p>${all?'The saved solution passes numerical and physical checks reported by the research implementation.':'One or more validation metrics need investigation before interpretation.'}</p></div><div class="quality-badge">${checks.filter(Boolean).length} / ${checks.length}<small>checks</small></div></div>
    <section class="metrics">${metric('Net reduction',number(s.reduction_kWh,2),'kWh','Same six-hour accounting','energy',true)}${metric('Minimum voltage',number(s.min_voltage_pu,4),'pu','0.90–1.05 pu allowed','network')}${metric('Highest branch loading',number(s.max_branch_loading_percent,2),'%','100% rated limit','energy')}${metric('Solver',esc(s.solver_status||'—'),'',esc(s.solver_name||'—'),'check')}</section>
    <div class="grid-two quality-panels"><section class="card"><div class="card-head"><h2>Engineering validation</h2><span class="badge-num">Actual saved residuals</span></div><div class="quality-checks">
     ${check('Solver accepted',checks[0],`Status: ${esc(s.solver_status||'unknown')}; engine: ${esc(s.solver_name||'unknown')}`)}
     ${check('Demand response target',checks[1],`Requirement ${number(s.required_kWh,3)} kWh, actual ${number(s.reduction_kWh,3)} kWh`)}
     ${check('Energy accounting',checks[2],`|Ebaseline − Econtrolled − Ereduced| = ${number(electricResidual,9)} kWh`)}
     ${check('Network safety',checks[3],`Voltage ${number(s.min_voltage_pu,4)} pu minimum; branch ${number(s.max_branch_loading_percent,2)}% maximum`)}
     ${check('Thermostat & indoor comfort',checks[4],`Max terminal air-bound violation: ${number(s.terminal_air_max_violation_C,8)} °C`)}
     ${check('Building and heat pump model',checks[5],`Plant residual: ${number(s.plant_max_abs_C,9)} °C; controller residual: ${number(s.controller_max_abs_kW,9)} kW`)}
     ${check('Event-period aggregate cap',checks[6],s.aggregate_cap?'Maximum above baseline: '+number(Math.max(0,s.maximum_aggregate_excess_kW),6)+' kW':'Constraint disabled in this comparison scenario')}
    </div></section><section class="card"><div class="card-head"><h2>Run provenance</h2><span class="badge-num">Saved optimization</span></div>
     ${row('Scenario identifier',esc(stamp))}
     ${row('Solution method',esc(archive.replaceAll('_',' ')))}
     ${row('Households',number(s.physical_households,0))}
     ${row('Time horizon','24 × 15 minutes')}
     ${row('Event','January 25, 2026 · 12:00–18:00 EST')}
     ${row('Network included in solve',s.network_in_solver?'Full network':'Feasible relaxation certificate')}
     ${row('Demand response target',number(s.rho*100,2)+'%')}
     ${row('Compensation c₀',money(s.c0,4)+'/kWh')}
     ${row('Compensation β',number(s.beta,6)+' USD/kWh²')}
     ${row('Comfort γ',number(s.gamma,6)+' USD/(°C²·h)')}
     ${row('Aggregate power cap',s.aggregate_cap?'Enabled':'Disabled')}
     ${row('Residual tolerance for this viewer','1e−5 (display gate)')}
     <div class="quality-links"><a href="/documents/report" target="_blank" rel="noopener">Technical report</a><a href="/documents/sources" target="_blank" rel="noopener">Data provenance</a><a href="/documents/decisions" target="_blank" rel="noopener">Research decisions</a><button class="button secondary" data-quality-export>Export scenario files</button></div>
    </section></div>
    <section class="card quality-limitations"><div class="card-head"><h2>Scope & interpretation</h2></div><div class="grid-three"><div><strong>Retrospective fixed inputs</strong><p>No forecast error, receding-horizon MPC or online corrections. This is one deterministic optimization over six hours.</p></div><div><strong>Synthetic feeder</strong><p>33-bus Baran–Wu benchmark, not a calibrated New England distribution feeder. Existing voltage/branch constraints are generally inactive.</p></div><div><strong>Event boundary</strong><p>The power cap prevents exceedance within the event. Complete post-event rebound and thermal-mass recovery were not simulated.</p></div></div><p class="quality-disclosure">The active verification card reports saved checks and selected recomputed arithmetic, not a claim that an independent physical model was rerun by this browser.</p></section>`;
 }
 function click(e){
  if(S.page!=='quality')return false;
  if(e.target.closest('[data-quality-export]')){
   location.href='/api/export?case='+encodeURIComponent(S.case);return true;
  }
  return false;
 }
 return {page,click};
})();
