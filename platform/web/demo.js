'use strict';

// Presentation-only storyboard. All engineering curves come from the
// accepted scenario API; the optimizer and archival data stay unchanged.
const Demo = (() => {
  const CASE_MAIN = 'main_5pct';
  const CASE_NO_CAP = 'comparison_no_cap';
  const chapters = [
    ['Portfolio', '180 homes, one coordinated response'],
    ['Rebound', 'Same reduction, safer power profile'],
    ['Network', 'Inspect every modeled node'],
    ['Customer', 'Comfort and rewards, together']
  ];
  const state = {step:0, bus:null, data:null, loading:null, error:null, timer:null, tour:null, tick:0};
  const storyCues = [
    {step:0, frames:[0,4,8,12,16,20,23]},
    {step:1, frames:[16,18,20,21,22,23,23]},
    {step:2, frames:[0,4,8,12,16,20,23]},
    {step:3, frames:[23,23,23,23]}
  ];

  const r = (x,n=2) => fmt(x,n);
  const dollars = x => money(x,2);
  const tlabel = i => hour(i)+'–'+hour(i+1)+' EST';
  const card = (name,value,unit,detail) => `<article class="demo-kpi"><span>${name}</span><strong>${value}<small>${unit}</small></strong><em>${detail}</em></article>`;
  const statusText = () => 'SAVED V2 SOLUTION · NOT LIVE TELEMETRY';

  function page() {
    return `<div class="demo-shell" id="demoRoot">
      <header class="demo-header">
        <div class="demo-identity"><span class="demo-logo">V</span><div><strong>VELAGRID <i>COMMAND CENTER</i></strong><small>WINTER DEMAND RESPONSE / JAN 25, 2026</small></div></div>
        <div class="demo-header-right"><span class="demo-live"><span></span> RESEARCH SIMULATION</span><button type="button" data-demo-fullscreen class="demo-outline">Full screen</button><button type="button" data-demo-exit class="demo-outline">Exit demo</button></div>
      </header>
      <nav class="demo-chapters" aria-label="Presentation chapters">
        ${chapters.map(([label,sub],i)=>`<button type="button" data-demo-step="${i}" class="${state.step===i?'active':''}" aria-current="${state.step===i?'step':'false'}"><span>0${i+1}</span><span><b>${label}</b><small>${sub}</small></span></button>`).join('')}
      </nav>
      <div class="demo-stage" id="demoStage"><div class="demo-loading"><span class="demo-spinner"></span><strong>Loading verified V2 scenarios</strong><small>Reading the saved 180-household trajectories. No solve is running.</small></div></div>
      <footer class="demo-footer">
        <div class="demo-controls">
          <button type="button" class="demo-control" data-demo-play aria-label="Play timeline">▶ Play</button>
          <button type="button" class="demo-tour-button" data-demo-tour>Start guided tour</button>
          <span class="demo-time" id="demoTime">${tlabel(S.t)}</span>
        </div>
        <label class="demo-scrub"><span class="sr-only">Six-hour event, fifteen-minute interval</span><input id="demoSlider" type="range" min="0" max="23" value="${S.t}" step="1" aria-label="Event timeline, fifteen-minute intervals"><span class="demo-ticks"><span>12 PM</span><span>2 PM</span><span>4 PM</span><span>6 PM</span></span></label>
        <span class="demo-footer-note">24 × 15 MIN · OPEN-LOOP</span>
      </footer>
    </div>`;
  }

  function load() {
    if(state.data) return Promise.resolve(state.data);
    if(state.loading) return state.loading;
    state.loading = Promise.all([CASE_MAIN,CASE_NO_CAP].map(c=>api('/api/scenarios/'+c)))
      .then(([main,without])=>{
        if(main.summary.aggregate_cap!==true || without.summary.aggregate_cap!==false)
          throw Error('Expected one capped and one uncapped archived scenario.');
        if(main.time.step_minutes!==15 || main.houses.length!==180 || main.network.nodes.length!==33)
          throw Error('Unexpected scenario geometry or time resolution.');
        if(Math.abs(main.summary.reduction_kWh-without.summary.reduction_kWh)>0.001)
          throw Error('The scenario reductions are not directly comparable.');
        state.data={main,without};state.error=null;return state.data;
      }).catch(e=>{state.error=e.message;state.loading=null;throw e;});
    return state.loading;
  }

  function draw() {
    if(S.page!=='demo')return;
    document.body.classList.add('demo-view');
    updateControls();
    if(state.error){
      $('demoStage').innerHTML=`<div class="demo-error" role="alert"><strong>Saved scenarios unavailable</strong><p>${esc(state.error)}</p><button class="demo-outline" data-demo-retry>Retry loading</button></div>`;
      return;
    }
    if(!state.data){load().then(()=>{if(S.page==='demo')draw()}).catch(()=>{if(S.page==='demo')draw()});return;}
    const main=state.data.main,without=state.data.without,t=S.t;
    const elements=[portfolio,rebound,network,customer];
    $('demoStage').innerHTML=elements[state.step](main,without,t);
  }

  function updateControls(){
    const slider=$('demoSlider');if(slider){slider.value=String(S.t);slider.style.setProperty('--demo-progress',100*S.t/23+'%')}
    if($('demoTime'))$('demoTime').textContent=tlabel(S.t);
    document.querySelectorAll('[data-demo-step]').forEach(b=>{
      const active=Number(b.dataset.demoStep)===state.step;
      b.classList.toggle('active',active);b.setAttribute('aria-current',active?'step':'false');
    });
    const play=document.querySelector('[data-demo-play]');
    if(play){play.textContent=state.timer?'Ⅱ Pause':'▶ Play';play.setAttribute('aria-label',state.timer?'Pause timeline':'Play timeline')}
    const tour=document.querySelector('[data-demo-tour]');
    if(tour){tour.textContent=state.tour?'■ Stop guided tour':'▶ Start guided tour';tour.classList.toggle('active',!!state.tour)}
  }

  function move(time){
    S.t=Math.max(0,Math.min(23,Math.round(time)));
    draw();
  }

  function stop(){
    if(state.timer)clearInterval(state.timer);
    if(state.tour)clearInterval(state.tour);
    state.timer=null;state.tour=null;state.tick=0;
    updateControls();
  }

  function play(){
    if(state.timer){stop();return;}
    stop();
    state.timer=setInterval(()=>{
      if(S.page!=='demo'){stop();return;}
      move((S.t+1)%24);
    },850);
    updateControls();
  }

  function guidedTour(){
    if(state.tour){stop();return;}
    stop();
    state.tick=0;
    function advance(){
      if(S.page!=='demo'){stop();return;}
      let index=state.tick;
      for(const cue of storyCues){
        if(index<cue.frames.length){
          state.step=cue.step;S.t=cue.frames[index];draw();state.tick++;return;
        }
        index-=cue.frames.length;
      }
      stop();
    }
    advance();
    state.tour=setInterval(advance,950);
    updateControls();
  }

  function changeStep(step){
    stop();
    state.step=Math.max(0,Math.min(chapters.length-1,step));
    if(state.step===1)S.t=23;
    if(state.step===2&&state.data&&!state.bus){
      const first=state.data.main.network.nodes.find(n=>n.house_indices.length>0);
      state.bus=first?first.id:1;
    }
    draw();
  }

  // One time coordinate is shared by the chart, the feeder map and the home inspector.
  function powerChart(series,t){
    const W=940,H=318,p={l:62,r:18,t:20,b:42},pw=W-p.l-p.r,ph=H-p.t-p.b;
    const values=series.flatMap(s=>s.values);
    let lo=Math.floor((Math.min(...values)-20)/100)*100,hi=Math.ceil((Math.max(...values)+20)/100)*100;
    if(hi===lo)hi=lo+100;
    const x=i=>p.l+pw*i/24,y=v=>p.t+(hi-v)/(hi-lo)*ph;
    const path=arr=>arr.map((v,i)=>{
      if(i===0)return 'M'+x(0)+','+y(v);
      return 'H'+x(i)+'V'+y(v);
    }).join(' ')+`H${x(24)}`;
    const grids=Array.from({length:5},(_,i)=>{
      const v=lo+(hi-lo)*i/4;
      return `<line x1="${p.l}" x2="${W-p.r}" y1="${y(v)}" y2="${y(v)}" class="demo-chart-grid"/><text x="${p.l-13}" y="${y(v)+5}" text-anchor="end">${r(v,0)}</text>`;
    }).join('');
    const xticks=Array.from({length:7},(_,i)=>`<text x="${x(i*4)}" y="${H-13}" text-anchor="middle">${hour(i*4)}</text>`).join('');
    const marker=`<rect x="${x(t)}" y="${p.t}" width="${pw/24}" height="${ph}" fill="#57d6b2" opacity=".12"/><line x1="${x(t+.5)}" x2="${x(t+.5)}" y1="${p.t}" y2="${H-p.b}" stroke="#57d6b2" stroke-width="1.7" stroke-dasharray="5 5"/>`;
    const curves=series.map(s=>`<path d="${path(s.values)}" fill="none" stroke="${s.color}" stroke-width="${s.dash?2.1:3.4}" ${s.dash?'stroke-dasharray="7 6"':''} stroke-linejoin="round" stroke-linecap="round"/>`).join('');
    const hits=Array.from({length:24},(_,i)=>`<rect x="${x(i)}" y="${p.t}" width="${pw/24}" height="${ph}" data-demo-time="${i}" aria-label="${tlabel(i)}" fill="transparent" tabindex="-1"><title>${tlabel(i)}</title></rect>`).join('');
    return `<div class="demo-chart-wrap"><svg class="demo-chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Archived 15-minute portfolio electrical power trajectories, kilowatts"><g>${grids}${xticks}</g><text x="16" y="18">kW</text>${marker}${curves}${hits}</svg></div><div class="demo-chart-key">${series.map(s=>`<span><i style="background:${s.color};${s.dash?'opacity:.55':''}"></i>${s.name}</span>`).join('')}</div>`;
  }

  function title(eyebrow,heading,sub){
    return `<div class="demo-stage-title"><div><span class="demo-eyebrow">${eyebrow}</span><h1>${heading}</h1><p>${sub}</p></div><span class="demo-data-label">${statusText()}</span></div>`;
  }

  function portfolio(main,without,t){
    const s=main.summary,b=main.aggregate.P_base_kW[t],a=main.aggregate.P_control_kW[t],e=main.aggregate.cumulative_reduction_kWh[t];
    const series=[
      {name:'Baseline',values:main.aggregate.P_base_kW,color:'#94acb5',dash:true},
      {name:'Optimized',values:main.aggregate.P_control_kW,color:'#55d5b4'}
    ];
    return title('01 / PORTFOLIO DISPATCH','180 homes. One coordinated response.','Fixed cold-snap event · 25 January 2026 · 12:00–18:00 Eastern')+
      `<div class="demo-kpi-grid">${card('Homes coordinated','180','','90 A / 54 B / 36 C')}${card('Required net reduction',r(s.required_kWh),' kWh','5% of modeled HVAC baseline')}${card('Feeder benchmark','33',' buses','32 closed branches')}${card('Event excess','0',' kW','Capped to baseline (within tolerance)')}</div>
      <div class="demo-hero-grid"><section class="demo-panel demo-plot-panel"><div class="demo-panel-head"><h2>Portfolio electrical demand</h2><span class="demo-chip">15-minute data</span></div>${powerChart(series,t)}</section>
      <aside class="demo-panel demo-inspector"><span class="demo-eyebrow">CURRENT INTERVAL</span><h2>${tlabel(t)}</h2><div class="demo-feature-number">${r(b-a,1)}<small> kW</small></div><p>Power below baseline at this interval</p><div class="demo-split-metric"><span>Baseline</span><strong>${r(b,1)} kW</strong></div><div class="demo-split-metric"><span>Controlled</span><strong>${r(a,1)} kW</strong></div><div class="demo-progress-track"><i style="width:${Math.max(0,Math.min(100,100*e/s.required_kWh))}%"></i></div><div class="demo-split-metric"><span>Cumulative reduction</span><strong>${r(e,2)} kWh</strong></div><button class="demo-primary" data-demo-step="1">Inspect the rebound →</button></aside></div>
      <p class="demo-disclaimer">Research model: deterministic six-hour open-loop optimization, not live utility dispatch or a full-day savings claim.</p>`;
  }

  function rebound(main,without,t){
    const base=main.aggregate.P_base_kW[t],a=main.aggregate.P_control_kW[t],b=without.aggregate.P_control_kW[t];
    const excess=Math.max(0,without.summary.maximum_aggregate_excess_kW);
    const series=[
      {name:'Baseline',values:main.aggregate.P_base_kW,color:'#94acb5',dash:true},
      {name:'Without cap',values:without.aggregate.P_control_kW,color:'#f5b36f'},
      {name:'With cap',values:main.aggregate.P_control_kW,color:'#55d5b4'}
    ];
    return title('02 / SAVED SCENARIO COMPARISON','Same energy target. Different power trajectory.','Both scenarios meet the same 215.77 kWh cumulative reduction requirement; only the event-period power cap changes.')+
      `<div class="demo-kpi-grid">${card('Reduction with cap',r(main.summary.reduction_kWh),' kWh','Exactly the 5% task')}${card('Reduction without cap',r(without.summary.reduction_kWh),' kWh','Same six-hour total')}${card('No-cap event rebound','+'+r(excess),' kW','Maximum above baseline')}${card('Capped event rebound','0',' kW','Within numerical tolerance')}</div>
      <div class="demo-hero-grid"><section class="demo-panel demo-plot-panel"><div class="demo-panel-head"><h2>Before / after — aggregate power cap</h2><span class="demo-chip">Move to 17:45 for the reveal</span></div>${powerChart(series,t)}</section>
      <aside class="demo-panel demo-inspector"><span class="demo-eyebrow">CURRENT INTERVAL</span><h2>${tlabel(t)}</h2><div class="demo-rebound-comparison"><div><span>No cap vs baseline</span><strong class="${b>base+0.0001?'demo-warning':''}">${b>=base?'+':''}${r(b-base,2)} kW</strong></div><div><span>With cap vs baseline</span><strong>${a>=base?'+':''}${r(a-base,2)} kW</strong></div></div><div class="demo-impact"><strong>+${r(excess,2)} kW</strong><span>Peak above-baseline demand in the uncapped comparison, at 17:45</span></div><button class="demo-primary" data-demo-jump="23">Jump to 17:45 →</button></aside></div>
      <p class="demo-disclaimer">This constraint prevents aggregate exceedance during the modeled six-hour event only. Post-event rebound was not simulated.</p>`;
  }

  function network(main,without,t){
    const n=main.network, pos=positions();
    const selectedId=(state.bus && n.nodes.some(x=>x.id===state.bus))?state.bus:(n.nodes.find(x=>x.house_indices.length)?.id||1);
    state.bus=selectedId;
    const node=n.nodes.find(x=>x.id===selectedId),houseIds=node.house_indices;
    const selectedHouse=houseIds.length?main.houses[houseIds[0]]:null;
    const edges=n.branches.map(b=>{
      const [x,y]=pos[b.from_bus],[x2,y2]=pos[b.to_bus],q=b.loading_percent[t],near=b.from_bus===selectedId||b.to_bus===selectedId;
      return `<path d="M${x},${y}L${x2},${y2}" stroke="${near?'#53d9ae':'#426969'}" stroke-width="${near?5:1.8+q/40}" stroke-linecap="round" fill="none"><title>Branch ${b.from_bus}–${b.to_bus}: ${r(q,1)}% loaded</title></path>`;
    }).join('');
    const circles=n.nodes.map(bus=>{
      const [x,y]=pos[bus.id],sel=bus.id===selectedId,v=bus.V_pu[t];
      const col=v<.92?'#d7a76b':v<.95?'#9ac5a5':'#4ed0ab';
      return `<g class="demo-bus" data-demo-bus="${bus.id}" tabindex="0" role="button" aria-label="Inspect bus ${bus.id}, voltage ${r(v,4)} pu"><circle cx="${x}" cy="${y}" r="${sel?16:11}" fill="${col}" stroke="${sel?'#f4ffff':'#133b3e'}" stroke-width="${sel?3:2}"/><text x="${x}" y="${y+3.5}" text-anchor="middle" fill="#06252b" font-weight="700" font-size="10">${bus.id}</text></g>`;
    }).join('');
    const busHouse=`<span class="demo-eyebrow">BUS ${selectedId} INSPECTOR</span><h2>${selectedId===1?'Slack bus':'Distribution bus '+selectedId}</h2><div class="demo-feature-number">${r(node.V_pu[t],4)}<small> pu</small></div><p>Modeled node voltage at ${hour(t)} EST</p><div class="demo-split-metric"><span>Active load</span><strong>${r(node.P_kW[t],1)} kW</strong></div><div class="demo-split-metric"><span>Reactive load</span><strong>${r(node.Q_kvar[t],1)} kvar</strong></div><div class="demo-split-metric"><span>Enrolled households</span><strong>${houseIds.length}</strong></div>${selectedHouse?`<div class="demo-home-sample"><span>${selectedHouse.house_id} · Type ${selectedHouse.archetype}</span><strong>${r(main.arrays.power[houseIds[0]][t],2)} kW HP</strong><small>Indoor air ${r(temp(main.arrays.air_C[houseIds[0]][t+1]),1)}${tunit()}</small></div><button class="demo-primary" data-demo-house="${houseIds[0]}">Open household trajectory →</button>`:'<p class="demo-hint">Select a populated bus to inspect a home.</p>'}`;
    return title('03 / FEEDER MODEL','Every node is visible. Every limit is checked.','33-bus radial benchmark · LinDistFlow · 0.90–1.05 pu voltage limits')+
      `<div class="demo-kpi-grid">${card('Minimum voltage',r(main.summary.min_voltage_pu,4),' pu','Lower limit: 0.9000 pu')}${card('Maximum branch loading',r(main.summary.max_branch_loading_percent,2),'%','Capacity ceiling: 100%')}${card('Valid solution','OPTIMAL','','Verified saved trajectories')}${card('Network constraints','INACTIVE','','Limits are satisfied, not binding')}</div>
      <div class="demo-hero-grid"><section class="demo-panel demo-plot-panel"><div class="demo-panel-head"><h2>Electrical distribution network</h2><span class="demo-chip">Select any bus to inspect</span></div><div class="demo-feeder"><svg viewBox="0 0 1100 490" role="img" aria-label="Interactive 33-bus test feeder">${edges}${circles}</svg></div><div class="demo-chart-key"><span><i style="background:#d7a76b"></i>Lower voltage</span><span><i style="background:#4ed0ab"></i>Higher voltage</span><span>Line width = branch loading</span></div></section>
      <aside class="demo-panel demo-inspector">${busHouse}</aside></div>
      <p class="demo-disclaimer">Synthetic Baran–Wu/MATPOWER 33-bus feeder. The limits are feasible but not active, and it is not a measured New England utility network.</p>`;
  }

  function customer(main,without,t){
    // Rounded values from reports/customer_review.md (H001, 68.9/66.2/72.5°F).
    // This is deliberately read-only: the interactive live customer workflow
    // invokes the real 180-household solve and must not promise instant output.
    const prefF=68.9,minF=66.2,maxF=72.5;
    const val=f=>S.unit==='F'?f:(f-32)/1.8;
    return title('04 / CUSTOMER EXPERIENCE','Stay warm. Get rewarded.','A verified H001 example connects a resident’s comfort choice to modeled compensation.')+
      `<div class="demo-customer-grid"><section class="demo-panel demo-customer-form"><span class="demo-eyebrow">ARCHIVED CUSTOMER PREVIEW</span><h2>My comfort preferences</h2><p>Home H001 · Type A · 1,600 ft² · Heat pump</p><div class="demo-pref"><label>Preferred temperature</label><strong>${r(val(prefF),1)}${tunit()}</strong></div><div class="demo-pref-row"><div class="demo-pref"><label>Minimum acceptable</label><strong>${r(val(minF),1)}${tunit()}</strong></div><div class="demo-pref"><label>Maximum acceptable</label><strong>${r(val(maxF),1)}${tunit()}</strong></div></div><p class="demo-hint">Values shown are from the saved verified example. Open My Savings to modify preferences and run a new optimization.</p><button class="demo-primary" data-demo-customer>Open My Savings →</button></section>
      <section class="demo-panel demo-customer-money"><span class="demo-eyebrow">VERIFIED SIX-HOUR RESULT</span><h2>Your modeled benefit</h2><div class="demo-customer-amount">$3.89</div><div class="demo-reward-item"><span>Demand response reward</span><strong>$3.54</strong></div><div class="demo-reward-item"><span>Retail bill savings</span><strong>$0.35</strong></div><div class="demo-reward-item total"><span>Combined benefit</span><strong>$3.89</strong></div><div class="demo-customer-foot"><span>Energy reduced</span><strong>≈1.15 kWh</strong></div></section></div>
      <div class="demo-customer-bottom"><div><strong>ONE SHARED OPTIMIZATION ENGINE</strong><p>Individual preference → full 180-household schedule → comfort, network and compensation validation</p></div><button class="demo-outline" data-demo-step="0">Replay the system →</button></div>
      <p class="demo-disclaimer">Archived personalized Winter Emergency result. Reward schedule differs from the original V2 academic case and is a research assumption, not an available utility tariff.</p>`;
  }

  async function inspectHouse(index){
    if(!Number.isInteger(index)||index<0||index>=180)return;
    stop();
    if(S.case!==CASE_MAIN)await loadCase(CASE_MAIN);
    S.h=index;
    navigate('households');
  }

  async function openNetwork(){
    stop();
    if(S.case!==CASE_MAIN)await loadCase(CASE_MAIN);
    S.bus=state.bus||1;S.branch=null;
    navigate('network');
  }

  function click(e){
    if(S.page!=='demo')return;
    const a=e.target.closest('[data-demo-step]');if(a){changeStep(Number(a.dataset.demoStep));return;}
    const retry=e.target.closest('[data-demo-retry]');if(retry){state.error=null;state.loading=null;draw();return;}
    const jump=e.target.closest('[data-demo-jump]');if(jump){stop();move(Number(jump.dataset.demoJump));return;}
    const time=e.target.closest('[data-demo-time]');if(time){stop();move(Number(time.dataset.demoTime));return;}
    const bus=e.target.closest('[data-demo-bus]');if(bus){state.bus=Number(bus.dataset.demoBus);draw();return;}
    const house=e.target.closest('[data-demo-house]');if(house){inspectHouse(Number(house.dataset.demoHouse)).catch(err=>notify(err.message));return;}
    if(e.target.closest('[data-demo-customer]')){stop();navigate('customer');return;}
    if(e.target.closest('[data-demo-network]')){openNetwork().catch(err=>notify(err.message));return;}
    if(e.target.closest('[data-demo-play]')){play();return;}
    if(e.target.closest('[data-demo-tour]')){guidedTour();return;}
    if(e.target.closest('[data-demo-exit]')){stop();navigate('overview');return;}
    if(e.target.closest('[data-demo-fullscreen]')){
      if(document.fullscreenElement)document.exitFullscreen?.();
      else document.documentElement.requestFullscreen?.().catch(()=>notify('Full screen is not available in this browser.'));
    }
  }

  function input(e){
    if(S.page!=='demo')return;
    if(e.target.id==='demoSlider'){stop();move(Number(e.target.value));}
  }

  function key(e){
    if(S.page!=='demo'||e.altKey||e.ctrlKey||e.metaKey)return;
    if(e.target.closest('input,select,textarea,button,[contenteditable="true"]'))return;
    if(/^[1-4]$/.test(e.key)){e.preventDefault();changeStep(Number(e.key)-1);return;}
    if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();stop();move(S.t+(e.key==='ArrowRight'?1:-1));return;}
    if(e.code==='Space'){e.preventDefault();play();return;}
    if(e.key==='Escape'){e.preventDefault();stop();navigate('overview');}
  }

  document.addEventListener('click',click);
  document.addEventListener('input',input);
  document.addEventListener('keydown',key);
  document.addEventListener('keydown',e=>{
    if(S.page==='demo'&&(e.key==='Enter'||e.key===' ')&&e.target.matches('[data-demo-bus]')){
      e.preventDefault();e.target.dispatchEvent(new MouseEvent('click',{bubbles:true}));
    }
  });

  return {page,draw,stop,changeStep};
})();
