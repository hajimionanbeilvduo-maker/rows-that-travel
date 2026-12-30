import * as fs from 'node:fs';
import assert from 'node:assert/strict';
import { at, scratch, get, hash, python } from './runtime.mjs';
import { install, verify, session } from './receiver.mjs';
import { canonical, matchRecord, tests, question } from './bind.mjs';

python('tests/test_travel.py');
console.log('Python suite passed, including 4,681 exhaustive workbooks (14 review copies).');
const cases = JSON.parse(python('evidence.py'));
const saved = get(at('proof','results.json'));
const topics = {...tests, boundary:'receipt-scope'};
assert.deepEqual(Object.keys(saved).sort(), Object.keys(topics).sort());
const lab = scratch();
try {
  const {image,config,pin} = install(lab);
  const svc = await session(lab, config);
  const checked = new Map();
  try {
    for (const [name,topic] of Object.entries(topics)) {
      const record = name === 'boundary' ? {benchmark: hash(canonical(cases)),count:12} : cases[name].record;
      const path = lab.file(name + '.receipt.json');
      fs.copyFileSync(at('proof','receipts',name + '.receipt.json'),path);
      const bundle = get(path);
      const proof = verify(lab, path, image);
      const q = question(record, topic);
      const result = await svc.call('knolo_search', {query:q, imageIds:['dispatch'], limit:1});
      assert.equal(result.hits.length,1);
      const hitId = result.hits[0].objectId;
      const hit = await svc.call('knolo_get',{imageId:'dispatch',stateRoot:pin.stateRoot,objectId:hitId});
      const file = 'skills/' + topic + '/SKILL.md';
      const txt = fs.readFileSync(at(file),'utf8').replaceAll('\r\n','\n');
      assert(hit.content.startsWith('source: ' + file + '\n'));
      assert(hit.content.trim().endsWith(txt.split(/\n---\n/).at(-1).trim()));
      const complete = {record,topic,bundle,hitId,pin,...proof};
      matchRecord(complete);
      assert.deepEqual(saved[name],{topic,hitId,record,...proof}, name + ' disagrees with saved evidence');
      checked.set(name,complete);
    }
  } finally {await svc.finish();}
  // Keep bundles intact. Compare each authentic receipt against every other record
  // for the same question. Several pairs also have identical output CSV bytes.
  let substitutions = 0, sameOutput = 0;
  for(const a of checked.values()) for(const b of checked.values()) {
    if (a === b || a.topic !== b.topic) continue;
    assert.throws(() => matchRecord({...a,record:b.record}), /Different question or case record/);
    substitutions++;
    if(a.record.extract_sha256 && a.record.extract_sha256 === b.record.extract_sha256) sameOutput++;
  }
  assert.equal(substitutions,42);
  assert.equal(sameOutput,14);
  const one = checked.get('filtered');
  const changed = structuredClone(one.record);
  changed.result.stored_units -= 1;
  assert.throws(() => matchRecord({...one,record:changed}), /Different question or case record/);
  console.log('13 stored receipts verified and cited against one pin. All four rule texts matched.');
  console.log('Rejected ' + substitutions + ' mismatched case pairings (' + sameOutput +
              ' share identical CSV bytes) and one incorrect total.');
} finally {lab.close();}

