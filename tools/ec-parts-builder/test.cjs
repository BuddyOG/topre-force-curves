'use strict';
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {predecessor}=require('./build.cjs');
const html=fs.readFileSync(path.resolve(__dirname,'../../dome-lab-parts.html'),'utf8');
const r6=predecessor('dome-lab-parts.html').toString();
function evaluate(source){
  const js=source.split('<script>')[1].split('\ndocument.')[0];
  const c=vm.createContext({});
  vm.runInContext(js+'\ninitCatalog();',c);
  return code=>vm.runInContext(code,c);
}
const old=evaluate(r6),next=evaluate(html);
assert.doesNotMatch(html,/meta(pulse|keebs)/i);
const starters='JSON.stringify(PRESETS.filter(p=>p.id!=="kit::metakeebs").map(p=>{applyKeyboardPreset(p);return [p.id,{...build}]}))';
const expectedStarters=JSON.parse(old(starters));
for(const [id,sel] of expectedStarters){
  if(id==='kbd::realforce_r2')sel.dome='dm-topre-r2-45g';
  if(/^kbd::hhkb_pro_2(_jp)?(_type_s)?$/.test(id))sel.dome='dm-topre-hhkb-pro2-45g';
}
assert.deepEqual(JSON.parse(next(starters)),expectedStarters,'starting selections drifted');
const audit=next('('+auditCore.toString()+')()');
function auditCore(){
  const stats={starters:0,assemblies:0,keyboardBlocked:0,projections:0,ringCases:0,pairs:0,measurements:0};
  const check=(test,name)=>{if(!test)throw Error(name+' '+JSON.stringify(build));};
  const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const reset=id=>{if(id)applyKeyboardPreset(presetById(id));else resetBuildState();};
  const shells={'assembly2u::hhkb':'shell::hhkb','assembly2u::hhkb_type_s':'shell::hhkb','assembly2u::realforce_rc1':'shell::rc1'};
  for(const p of qualifiedKeyboardPresets()){
    stats.starters++;
    reset(p.id);
    const r=assessBuild();
    check(!isPresetModified()&&!isAssemblyModified(),'new preset changed');
    check(!/note_/.test(presetNotice),'internal placeholder');
    if(p.kind==='keyboard')check(r.state==='good','keyboard status');
    else check(r.state!=='good'&&r.copy.includes('dome'),'kit status');
    for(const a of CATALOG.stabilizerAssemblies2u){
      stats.assemblies++;
      reset(p.id);
      const mismatch=!!shells[a.id]&&build.shell!==shells[a.id];
      const before=captureBuildState();
      const badge=assessCandidate('stab2uAssembly',{part:a});
      check((badge.state==='blocked')===mismatch,'assembly guard '+a.name);
      const projected=mismatch?null:projectChoice('stab2uAssembly',a);
      applyStabilizerAssembly(a);
      if(mismatch){
        if(p.kind==='keyboard')stats.keyboardBlocked++;
        check(eq(captureBuildState(),before),'blocked assembly mutated state');
      }else{
        check(eq(projected.selection,build)&&eq(projected.context,selectionContext()),'assembly projection');
        check(build.h2&&build.sl2&&build.ring2u&&!isAssemblyModified(),'missing assembly parts');
      }
    }
    for(const slot of SLOT_DEFS){
      if(['dome','stab2uAssembly'].includes(slot.key))continue;
      for(const c of candidatesForSlot(slot.key)){
        reset(p.id);
        const k=slot.key, part=c.part, before=captureBuildState();
        const prediction=assessCandidate(k,c);
        check(eq(before,captureBuildState()),'preview mutated state');
        if(prediction.state==='blocked'){
          check(k==='ring'&&part.id==='silencing_ring::topre_2u_poron_1_0','unexpected block');
          continue;
        }
        stats.projections++;
        const plan=projectChoice(k,part);
        if(build.shell&&['h1','h2'].includes(k)&&build[k]===build.shell)detachIntegratedContext();
        build[k]=k==='sb'&&build.shell==='shell::rc1'&&part.stem==='topre'?build.shell:part.id;
        check(eq(plan.selection,build)&&eq(plan.context,selectionContext()),'projection mismatch '+k);
        const result=assessBuild();
        const affected=result.relations.filter(r=>r.keys.includes(k));
        check(eq(affected,prediction.relations),'candidate relations '+k);
        if(affected.some(r=>r.state==='bad'))check(prediction.state==='bad','hidden conflict');
        if(affected.some(r=>r.state==='unverified'))check(prediction.state!=='works','unverified positive');
        const station=RING_STATIONS.find(s=>[s.slider,s.housing,s.ring].includes(k));
        if(station&&stationFit(station,build)?.warning)
          check(['bad','conditional'].includes(prediction.state)||(k===station.ring&&prediction.label==='Rail interference'&&
            result.relations.some(r=>r.basis==='rail_interference'&&r.keys.includes(station.housing))),'missed ring warning');
        check(result.relations.every(r=>!r.keys.includes('ring')&&!r.keys.includes('ring2u')),'ring pair leaked');
        if(result.state==='good')check(!result.counts.bad&&!result.counts.unverified&&!result.counts.conditional&&!result.geometry.some(g=>g.warning),'false positive');
      }
    }
  }
  check(stats.keyboardBlocked===59&&stats.assemblies===279&&stats.starters===31,'matrix size');
  stats.moldedFits=0;
  for(const shell of CATALOG.shells){
    for(const slider of [...CATALOG.sliders,...CATALOG.sliders2u]){
      const loose=PARTIDX[slider.cat==='Sliders'?'housings::topre':'stabilizer_housing_2u::topre_standard'];
      check(relationFor(shell,slider).state===relationFor(loose,slider).state,'shell fit '+slider.id);
      check(relationFor(slider,shell).state===relationFor(shell,slider).state,'shell order');
      stats.moldedFits++;
    }
  }
  for(const id of ['kbd::hhkb_pro_2','kbd::hhkb_pro_2_type_s','kbd::hhkb_pro_2_jp','kbd::hhkb_pro_2_jp_type_s']){
    reset(id);
    check(mainSwitchDimensions().forceWallMm===3.945&&!isPresetModified(),'family reference '+id);
  }
  reset('kbd::realforce_rc1');
  Object.assign(build,{slider:'slider::novatouch',sl2:'stabilizer_slider_2u::novatouch',ring:'ring::none',ring2u:'ring::none',keycap:'keycap::mx'});
  check(assessBuild().relations.some(r=>r.basis==='rc1_swap'&&r.state==='bad'),'RC1 stock plunger mismatch');
  for(const donor of CATALOG.spacebars.filter(part=>part.stem==='mx')){
    const plan=projectChoice('sb',donor);
    check(!plan.detach&&plan.selection.h2==='shell::rc1'&&plan.selection.h1==='shell::rc1','RC1 retained');
    build.sb=donor.id;
    check(assessBuild().state==='conditional'&&assessBuild().copy.includes('unique original RC1')&&assessBuild().copy.includes('clearance holes'),'RC1 mandatory bar');
    check(projectChoice('h1',PARTIDX['housings::topre']).selection.sb===null,'detached donor leaked');
  }
  reset('kbd::hhkb_pro_2');
  check(!assessCandidate('sb',{part:PARTIDX['spacebar_stabilizer::novatouch']}).reason?.includes('RC1'),'RC1 leaked');
  reset();
  for(const [key,edge] of Object.entries(COMPAT_EVIDENCE)){
    stats.pairs++;
    const [a,b]=key.split('||').map(rid=>PARTIDX[catalogIdForRid(rid)]);
    const observed=relationFor(a,b),reverse=relationFor(b,a);
    check(observed?.state===reverse?.state,'asymmetry');
    if(['keycap::topre||stabilizer_housing::novatouch','keycap::topre||stabilizer_housing::klc_playground'].includes(key)){
      check(observed?.state==='conditional'&&observed.basis==='crown_clearance','conditional crown clearance');continue;
    }
    if(['keycap::mx||stabilizer_housing::topre_standard','keycap::mx||stabilizer_housing::topre_silenced'].includes(key)){
      check(observed?.state==='conditional'&&observed.basis==='mx_holes','MX conversion');continue;
    }
    if(key.startsWith('housing::dynacaps||slider::')&&b.rid!=='slider::dynacaps'){
      check(observed.state==='bad'&&observed.basis==='rail_interference','DynaCaps rail conflict '+key);continue;
    }
    if(key==='housing::deskeys||keycap::topre'){
      check(!observed,'ring depth wrongly treated as a keycap restriction');continue;
    }
    if(key.startsWith('housing::deskeys||slider::')){
      check(observed?.basis==='owner_deskeys_housing_1u','Deskeys 1u fit override');continue;
    }
    if([a,b].some(v=>v.cat==='Keycaps')&&[a,b].some(v=>v.cat==='Conical Springs')){
      check(!observed,'spring/keycap leakage');continue;
    }
    if(edge.adj==='owner_pending'&&key.includes('conical_spring::dynacaps')){
      check(!observed,'unconfirmed spring claim');continue;
    }
    if(key.startsWith('slider::')&&key.includes('||stabilizer_housing::')||
       key.startsWith('conical_spring::')&&key.includes('||spacebar_stabilizer::')){
      check(!observed&&!reverse&&!compatibilityApplicable(a,b),'independent assemblies '+key);
      continue;
    }
    if(stemPair(a,b)){
      check(observed.state===(a.stem===b.stem?'works':'bad')&&observed.basis==='stem','stem only '+key);continue;
    }
    const expected=key.includes("dynacaps")&&edge.st==='compatible'?'unverified':
      ({pending:'unverified',incompatible:'bad',conditional:'conditional',compatible:'works'})[edge.st];
    check(observed?.state===expected,'changed evidence '+key);
  }
  stats.stemCases=0;
  for(const bar of CATALOG.spacebars){
    const stem=bar.rid==='spacebar_stabilizer::topre'?'topre':'mx';
    check(bar.stem===stem,'spacebar classification');
    for(const other of [...CATALOG.sliders,...CATALOG.sliders2u,...CATALOG.keycaps]){
      check(relationFor(bar,other)?.state===(stem===other.stem?'works':'bad'),'spacebar stem');
      stats.stemCases++;
    }
    for(const housing of [...CATALOG.housings1u,...CATALOG.housings2u,...CATALOG.springs])
      check(!relationFor(bar,housing),'cross-station spacebar');
  }
  for(const slider of CATALOG.sliders)for(const housing of CATALOG.housings2u)
    check(!relationFor(slider,housing),'no 1u slider vs 2u housing constraint');
  check(relationFor(PARTIDX['stabilizer_slider_2u::deskeys'],PARTIDX['stabilizer_housing_2u::dynacaps'])?.state==='bad','2u interference lost');
  check(relationFor(PARTIDX['slider::deskeys'],PARTIDX['housings::dynacaps'])?.state==='bad','1u interference lost');
  for(const h of [...CATALOG.housings1u,...CATALOG.shells])
    check(h.off===(h.rid==='housing::deskeys'?0.20:0),'unexpected 1u seat offset');
  stats.deskeysFits=0;
  stats.klcMxFits=0;
  for(const s of CATALOG.sliders2u){
    const h=PARTIDX['stabilizer_housing_2u::klc_playground'];
    const rel=relationFor(s,h);
    if(s.stem!=='mx'){
      check(rel?.state==='works','KLC accepts Topre slider');continue;
    }
    const t=s.rid==='stabilizer_slider::dynacaps'?0.30:s.seat;
    const selection={h2:h.id,sl2:s.id,ring2u:CATALOG.rings.find(r=>r.t===t).id};
    const fit=stationFit(RING_STATIONS.find(r=>r.ring==='ring2u'),selection);
    check(rel.state==='works'&&rel.basis==='reviewed_2u'&&!fit?.warning,'KLC 2u '+s.id);
    check(t===0?!fit:fit?.kind===(t===0.30?'nominal-ring':'flush'),'KLC 2u ring '+s.id);
    stats.klcMxFits++;
  }
  for(const [sid,ringId] of Object.entries({novatouch:'ring::none',klc_playground:'ring::none',deskeys:'silencing_ring::des_poron_0_5',dynacaps:'silencing_ring::dynacaps_poron_0_3'})){
    reset();
    build.slider='slider::'+sid;build.h1='housings::klc_playground';build.ring=ringId;
    const rel=relationFor(PARTIDX[build.slider],PARTIDX[build.h1]);
    check(rel?.state==='works'&&rel.text.includes('KLC 1u')&&!ringGeometryAssessment1u()?.warning,'KLC fit '+sid);
    build.spring='conical_springs::klc_playground';
    check(assessBuild().state==='bad','KLC spring not masked '+sid);
    stats.klcMxFits++;
  }
  for(const s of CATALOG.sliders2u)
    check(relationFor(s,PARTIDX['stabilizer_housing_2u::deskeys'])?.state==='unverified','no general Deskeys 2u approval');
  stats.loose2u={works:0,conditional:0,bad:0,unverified:0};
  for(const h of CATALOG.housings2u)for(const s of CATALOG.sliders2u){
    const outcome=relationFor(h,s);
    const expected=h.rid==='stabilizer_housing::deskeys'?'unverified':
      h.rid==='stabilizer_housing::dynacaps'?(s.rid==='stabilizer_slider::dynacaps'?'unverified':'bad'):
      (h.rid.startsWith('stabilizer_housing::topre_')&&s.stem==='mx'?'conditional':'works');
    check(outcome.state===expected&&relationFor(s,h).state===expected,'reviewed pair '+h.id+' '+s.id);
    stats.loose2u[expected]++;
    reset();
    build.h2=h.id;build.sl2=s.id;
    build.keycap='keycap::'+s.stem;
    if(h.rid==='stabilizer_housing::topre_silenced'){
      for(const ring of [null,'ring::none','silencing_ring::des_poron_0_7']){
        build.ring2u=ring;
        check(assessBuild().state==='bad'&&assessBuild().copy.includes('1.00 mm'),'mandatory housing ring');
      }
      build.ring2u='silencing_ring::topre_2u_poron_1_0';
      check(!!stabilizerRingGeometryAssessment().required===(s.seat>0),'required additive seat');
      if(s.seat){
        const id=s.seat===0.5?'stack2u::silencing_ring::topre_poron_0_5':'stack2u::silencing_ring::dynacaps_poron_0_3';
        const choice=candidatesForSlot('ring2u').find(c=>c.key===id);
        check(choice&&!candidatesForSlot('ring').some(c=>c.part.stack),'2u-only stack choice');
        build.ring2u=id;
        check(!stabilizerRingGeometryAssessment().warning&&!assessBuild().counts.bad,'correct ring stack');
      }
    }
    if(['stabilizer_housing::novatouch','stabilizer_housing::klc_playground'].includes(h.rid)){
      const result=assessBuild();
      check(!result.counts.bad&&result.copy.includes('crowns')===(s.stem==='topre'),'cap-specific crown warning');
    }
  }
  reset('kit::deskeys');
  check(assessBuild().relations.some(r=>r.basis==='deskeys_2u_pending')&&assessBuild().copy.includes('untested'),'no approval by starter');
  for(const s of CATALOG.sliders){
    reset();
    build.slider=s.id;build.h1='housings::deskeys';
    const thickness=s.id==='slider::dynacaps'?0.50:s.seat===0?0.20:0.70;
    build.ring=CATALOG.rings.find(r=>r.t===thickness).id;
    const fit=relationFor(s,PARTIDX[build.h1]);
    check(fit?.state==='works'&&fit.text.includes(thickness.toFixed(2)+' mm'),'Deskeys fit '+s.id);
    check(!ringGeometryAssessment1u().warning,'Deskeys correct ring '+s.id);
    build.ring='ring::none';
    check(ringGeometryAssessment1u().warning,'Deskeys missing ring '+s.id);
    stats.deskeysFits++;
  }
  reset('kbd::novatouch');
  detachIntegratedContext();
  check(assessBuild().state==='good','NovaTouch on detachment');
  for(const spring of CATALOG.springs){
    reset('kbd::realforce_r2');
    build.spring=spring.id;
    const result=assessBuild();
    const fail=['conical_spring::deskeys','conical_spring::klc_playground'].includes(spring.rid);
    check(fail?result.state==='bad'&&result.copy.includes('100%')&&result.title.startsWith('Does not work'):!result.counts.bad&&!result.partFindings.length,'spring verdict');
  }
  reset();
  build.slider='slider::deskeys';
  build.h1='housings::topre';
  build.ring='ring::none';
  check(assessBuild().counts.works===1&&assessBuild().copy.includes('extra wobble')&&!assessBuild().counts.bad,'Deskeys bare fit');
  build.ring='silencing_ring::unreal_keyboards_poron_0_5';
  check(ringGeometryAssessment1u().kind==='flush'&&!assessBuild().counts.unverified,'Deskeys seated fit');
  build.slider='slider::dynacaps';
  build.ring='silencing_ring::dynacaps_poron_0_3';
  check(assessBuild().relations.some(r=>r.basis==='manufacturer_data')&&ringGeometryAssessment1u().kind==='nominal-ring'&&
    Math.abs(mainSwitchDimensions().compressionMm-0.05)<1e-8&&!ringGeometryAssessment1u().warning,'DynaCaps specified ring');
  build.ring='ring::none';
  check(assessBuild().copy.includes('extra wobble'),'DynaCaps unseated');
  build.slider='slider::klc_playground';
  check(assessBuild().relations.some(r=>r.basis==='owner_klc_1u'&&r.state==='works')&&
    !ringGeometryAssessment1u()&&mainSwitchDimensions().compressionMm===0,'KLC bare fit');
  build.spring='conical_springs::klc_playground';
  check(assessBuild().state==='bad','KLC slider must not override spring failure');
  build.ring='silencing_ring::klc_poron_0_3';
  check(ringGeometryAssessment1u().warning,'KLC added ring still checked');
  reset('kbd::realforce_r3');
  build.ring='silencing_ring::unreal_keyboards_poron_0_5';
  check(ringGeometryAssessments().every(r=>r.kind==='flush')&&assessBuild().counts.unverified===0,'independent ring seats');
  reset('kit::dynacaps');
  check(assessBuild().copy.includes('scratchy')&&assessBuild().state==='conditional','matched DynaCaps warning');
  check(assessCandidate('kbd',{preset:presetById('kit::dynacaps')}).reason.includes('scratchy'),'DynaCaps starter warning');
  stats.blockedByRails=0;
  check(assessBuild().copy.includes('1u and 2u')&&assessBuild().partFindings.length===2,'DynaCaps kit warning');
  reset();
  check(assessCandidate('stab2uAssembly',{part:PARTIDX['assembly2u::dynacaps']}).reason.includes('scratchy'),'2u assembly warning');
  for(const station of RING_STATIONS)for(const slider of station.housing==='h1'?CATALOG.sliders:CATALOG.sliders2u){
    const housing=PARTIDX[station.housing==='h1'?'housings::dynacaps':'stabilizer_housing_2u::dynacaps'];
    const matched=slider.rid.endsWith('::dynacaps');
    reset();
    build[station.housing]=housing.id;
    const predicted=assessCandidate(station.slider,{part:slider});
    build[station.slider]=slider.id;
    const reverse=assessCandidate(station.housing,{part:housing});
    for(const item of [predicted,reverse]){
      check(matched?item.state==='conditional'&&item.reason.includes('0.01 mm'):
        item.state==='bad'&&item.label==='DOES NOT WORK'&&item.reason.includes('rail-to-rail'),'DynaCaps chooser '+slider.id);
    }
    if(!matched){
      stats.blockedByRails++;
      for(const ring of CATALOG.rings){
        if(slotBlock(station.ring,ring))continue;
        build[station.ring]=ring.id;
        check(assessCandidate(station.ring,{part:ring}).label==='Rail interference','blocked fit not fixable by ring');
        if(station.housing==='h1')check(mainSwitchDimensions().travelMm===null,'travel for incompatible rails');
      }
    }
    if(!matched)for(const spring of [null,'conical_springs::deskeys_conical']){
      build.spring=spring;
      const result=assessBuild();
      check(result.state==='bad'&&result.copy.includes('DOES NOT WORK')&&result.copy.includes('rail-to-rail')&&
        (!spring||result.copy.includes('100%')),'DynaCaps warning lost '+slider.id);
    }
  }
  reset('kit::dynacaps');
  check(assessBuild().counts.unverified>0&&assessBuild().copy.includes("manufacturer data")&&!assessBuild().relations.some(r=>r.keys.includes('spring')),'spring exemption');
  check(mainSwitchDimensions().travelMm===3.75,'supported compression');
  build.ring='silencing_ring::dynacaps_poron_0_3';
  check(mainSwitchDimensions().travelMm===3.95,'supported alternative');
  build.ring='ring::none';
  check(mainSwitchDimensions().travelWithheld,'hidden stroke');
  reset('kbd::hhkb_pro_2');
  check(mainSwitchDimensions().forceWallMm===3.945,'Pro 2 reference');
  reset('kbd::realforce_r2');
  check(mainSwitchDimensions().forceWallMm===3.9575,'R2 reference');
  reset('kbd::hhkb_pro_2');
  build.dome='dm-topre-45g';
  check(mainSwitchDimensions().forceWallMm===null,'generic 45g wrongly assigned a trace');
  for(const d of CATALOG.domes){
    build.dome=d.id;build.domeSpec=null;
    if(d.measurements.length!==1)check(mainSwitchDimensions().forceWallMm===null,'invented family measurement');
    for(const m of d.measurements){
      stats.measurements++;build.domeSpec=m.specimen_id;
      const result=mainSwitchDimensions();
      check(result.forceWallMm===m.force_wall_mm&&result.travelMm===4,'wall overrides travel');
      const original=m.force_wall_mm;
      const reference=new Intl.NumberFormat('en-US',{minimumFractionDigits:2,maximumFractionDigits:2}).format(original);
      check(forceWallText([m])===reference+' mm','decimal rounding '+m.specimen_id);
      m.force_wall_mm=null;
      check(mainSwitchDimensions().forceWallMm===null&&mainSwitchDimensions().travelMm===4,'wall missing');
      m.force_wall_mm=original;
    }
  }
  reset();
  for(const station of RING_STATIONS){
    const one=station.ring==='ring';
    const housings=(one?CATALOG.housings1u:CATALOG.housings2u).concat(CATALOG.shells);
    for(const slider of one?CATALOG.sliders:CATALOG.sliders2u)for(const housing of housings)for(const ring of CATALOG.rings){
      stats.ringCases++;
      const selection={[station.ring]:ring.id,[station.slider]:slider.id,[station.housing]:housing.id};
      const fit=stationFit(station,selection),diff=Math.round((slider.seat+housing.off-ring.t)*100);
      const intentional=slider.ringFit&&slider.ringFit.housing_rid===housing.rid&&slider.ringFit.ring_rids.includes(ring.id);
      const standardSeat=['housings::topre','housings::klc_playground','shell::rc1','shell::hhkb'].includes(housing.id);
      const wobble=['slider::deskeys','slider::dynacaps'].includes(slider.id)&&standardSeat&&ring.pseudo;
      const zero2u=['stabilizer_housing_2u::klc_playground','stabilizer_housing_2u::novatouch','stabilizer_housing_2u::topre_standard','shell::rc1','shell::hhkb'].includes(housing.id);
      const nominal=slider.id==='slider::dynacaps'&&((standardSeat&&ring.t===0.30)||(housing.id==='housings::deskeys'&&ring.t===0.50))||
        slider.id==='stabilizer_slider_2u::dynacaps'&&zero2u&&ring.t===0.30;
      const required=housing.id==='stabilizer_housing_2u::topre_silenced'&&diff>0;
      const extra=zero2u&&slider.id==='stabilizer_slider_2u::topre_silenced'&&ring.t>0;
      const expected=required?'required':extra?'added-compression':nominal?'nominal-ring':wobble?'wobble':diff>0?'chatter':diff<0?(intentional?'intentional-compression':'compression'):ring.pseudo?undefined:'flush';
      check(fit?.kind===expected,'geometry '+JSON.stringify(selection));
    }
  }
  return stats;
}
console.log('Passed:',createHash('sha256').update(html).digest('hex'),audit);
