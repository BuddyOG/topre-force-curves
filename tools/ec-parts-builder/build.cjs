'use strict';
// Builder-only overlay on the last shared release. No network, no raw-data generation.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const root=path.resolve(__dirname,'../..');
const parent='9c100ec482064c83fda25bf096aeee308651fb77';
const sha=data=>crypto.createHash('sha256').update(data).digest('hex');
const read=file=>fs.readFileSync(path.join(root,file));
function predecessor(file){
  return execFileSync('git',['show',parent+':'+file],{cwd:root,maxBuffer:5000000});
}
const previous=predecessor('dome-lab-parts.html');
assert.equal(sha(previous),'6296df3f26955aa19267ba79b0be101f01632ef8884b04ccbbc7cc178699c68c');
const template=read('tools/ec-parts-builder/page.html.in').toString();
const names=['EC','DOME_DB','RINGPARTS','MODPARTS','KEYBOARDS','STABILIZER_ASSEMBLIES_2U','NONE_PARTS','DOME_MEASUREMENTS','PICKER_BUILD','COMPAT_EVIDENCE','PRESETS'];
const pattern=new RegExp('^const ('+names.join('|')+')\\s*=\\s*(.*);(?: /\\* GENERATED:.*\\*/)?$','gm');
const source=Object.fromEntries([...previous.toString().matchAll(pattern)].map(m=>[m[1],m[2]]));
const data=Object.fromEntries(names.map(k=>[k,JSON.parse(source[k])]));
// The frozen predecessor retains the excluded supplier rows for historical
// reproduction. Remove them as complete records, not by rewriting product names.
const excluded=/meta(?:pulse|keebs)/i;
const drop=(name,sub,count)=>{
  const rows=sub?data[name][sub]:data[name];
  const ids=Object.keys(rows).filter(id=>excluded.test(id+JSON.stringify(rows[id])));
  assert.equal(ids.length,count,name+'.'+sub);
  for(const id of ids.reverse()){
    if(Array.isArray(rows))rows.splice(Number(id),1);
    else delete rows[id];
  }
  source[name]=JSON.stringify(data[name]).replaceAll('<','\\u003c');
};
drop("EC","PARTS",6);
drop("EC","NOTES",1);
drop("DOME_DB",null,11);
drop("RINGPARTS",null,1);
drop("STABILIZER_ASSEMBLIES_2U",null,1);
drop("PRESETS",null,1);
drop("COMPAT_EVIDENCE",null,31);
const tests=JSON.parse(read('generated/bench_tests.staged.json')).filter(t=>t.kind==='dome_baseline');
assert.equal(tests.length,68);
assert.equal(data.DOME_MEASUREMENTS.length,68);
assert.equal(new Set(data.DOME_MEASUREMENTS.map(m=>m.specimen_id)).size,68);
for(const m of data.DOME_MEASUREMENTS){
  const row=tests.find(t=>t.dome===m.specimen_id);
  assert.equal(row.travel_mm,m.force_wall_mm);
  assert.equal(row.collapse_force_gf,m.collapse_force_gf);
}
const identity={...data.PICKER_BUILD,library_build:'lib-6.2',
  base_parts_library_source_identity:data.PICKER_BUILD.parts_library_source_identity,
  parts_library_source_identity:sha(JSON.stringify([sha(template),names.filter(n=>n!=='PICKER_BUILD').map(n=>[n,sha(source[n])])])),
  source_template_sha256:sha(template)};
assert.equal(identity.mode,'release');
assert.equal(identity.presentation_role,'public_release');
assert.equal(identity.release_eligible,true);
const seen=[];
const html=template.replace(pattern,(_,k)=>{
  seen.push(k);
  return 'const '+k+' = '+(k==='PICKER_BUILD'?JSON.stringify(identity):source[k])+';';
});
assert.deepEqual(seen,names);
assert.doesNotMatch(html,excluded);
assert.doesNotMatch(html,/private preview|private_review|\/\* GENERATED:|C:\\Users|CADVault/i);
assert.equal(html.split('const EMBED_ORIGINS=')[1],previous.toString().split('const EMBED_ORIGINS=')[1]);
assert.equal(data.PRESETS.length,31);
const targets=['dome-lab-parts.html','generated/packs/picker.staged.html'];
if(require.main===module){
  assert(['--write','--check'].includes(process.argv[2]),'Specify --write or --check');
  for(const file of targets){
    if(process.argv[2]==='--write')fs.writeFileSync(path.join(root,file),html);
    assert.equal(sha(read(file)),sha(html),file);
  }
  console.log('EC Parts Builder',identity.library_build,sha(html));
}
module.exports={parent,predecessor,identity,targets,html};
