import * as fs from 'node:fs';
import assert from 'node:assert/strict';
import {at,scratch,get,put,hash,python} from './runtime.mjs';
import {install,session,verify} from './receiver.mjs';
import {canonical,tests,question,matchRecord} from './bind.mjs';

const save = process.argv.includes('--save-examples');
assert(!save || process.argv[2] === '--save-examples');
const cases = JSON.parse(python('evidence.py'));
assert.deepEqual(Object.keys(cases).sort(), Object.keys(tests).sort());
const lab = scratch();
try {
  const {image,config,pin} = install(lab);
  const svc = await session(lab, config);
  const reports = {}, ids = {};
  try {
    const state = await svc.call('knolo_status');
    assert.equal(state.mounts.length, 1);
    assert.equal(state.mounts[0].source, 'local');
    assert.equal(state.mounts[0].status, 'ready');
    const v = (await svc.call('knolo_verify', {imageId:'dispatch'})).results[0];
    assert(v.valid && v.byteSha256 === pin.sha256 && v.stateRoot === pin.stateRoot);
    for (const [name, topic] of Object.entries({...tests, boundary:'receipt-scope'})) {
      const record = name === 'boundary' ? {benchmark: hash(canonical(cases)), count: 12} : cases[name].record;
      if (name !== 'boundary') assert.equal(hash(canonical(record)), cases[name].key);
      const query = question(record, topic);
      const result = await svc.call('knolo_search', {query, imageIds:['dispatch'], limit:1});
      assert.equal(result.hits.length, 1);
      assert.equal(result.receipts.length, 1);
      const hitId = result.hits[0].objectId;
      const detail = await svc.call('knolo_get',{imageId:'dispatch',stateRoot:pin.stateRoot,objectId:hitId});
      const file = 'skills/' + topic + '/SKILL.md';
      const text = fs.readFileSync(at(file),'utf8').replaceAll('\r\n','\n');
      assert(detail.content.startsWith('source: ' + file + '\n'), 'Unexpected hit for ' + name);
      assert(detail.content.trim().endsWith(text.split(/\n---\n/).at(-1).trim()), 'Rule text drift');
      assert.equal(detail.stateRoot, pin.stateRoot);
      if (ids[topic]) assert.equal(hitId, ids[topic]);
      ids[topic] = hitId;
      const id = result.receipts[0].receiptId;
      assert(/^qr_[\da-f]{24}$/.test(id));
      const fileName = name + '.receipt.json';
      const path = lab.file(fileName);
      lab.run('cli','receipt','export',id,'--config',config,'--out',path);
      const proof = verify(lab, path, image);
      matchRecord({record, topic, bundle:get(path), hitId, pin, ...proof});
      reports[name] = {topic, hitId, record, ...proof};
      const label = record.result?.candidate || 'SCOPE';
      console.log(name.padEnd(17), label.padEnd(11), topic.padEnd(14), 'verified + cited');
    }
    assert.equal(Object.keys(ids).length, 4);
    if (save) {
      const folder = at('proof','receipts');
      assert(!fs.existsSync(folder) && !fs.existsSync(at('proof','results.json')),
             'Recorded examples already exist');
      fs.mkdirSync(folder);
      for (const name of Object.keys(reports)) {
        const file = name + '.receipt.json';
        fs.copyFileSync(lab.file(file), at('proof','receipts',file));
      }
      put(at('proof','results.json'),reports);
    } else {
      const saved = get(at('proof','results.json'));
      for (const [name,{hitId, record, topic}] of Object.entries(reports)) {
        assert.equal(saved[name].topic, topic);
        assert.equal(saved[name].hitId, hitId);
        assert.deepEqual(saved[name].record, record);
      }
    }
  } finally {await svc.finish();}
} finally {lab.close();}

