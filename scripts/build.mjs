import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import { at, scratch, get, put, hash } from './runtime.mjs';

const target = process.argv[2] || 'rebuilt';
assert(/^[a-z][-a-z0-9]{0,40}$/.test(target));
assert(!fs.existsSync(at(target)), 'Choose a new, empty output name');
const lab = scratch();
try {
  const config = lab.file('box.config.json');
  for (const key of ['skills', 'managed', 'export']) fs.mkdirSync(lab.file(key));
  const skills = ['view-state', 'roster-match', 'narrow-output', 'receipt-scope'];
  for (const name of skills) {
    fs.mkdirSync(lab.file('skills', name));
    const src = fs.readFileSync(at('skills', name, 'SKILL.md'), 'utf8').replaceAll('\r\n', '\n');
    fs.writeFileSync(lab.file('skills', name, 'SKILL.md'), src, {flag: 'wx'});
  }
  lab.run('box', 'init', '--config', config, '--skills', lab.file('skills'),
          '--managed-skills', lab.file('managed'), '--agent', 'dispatch-author');
  lab.run('box', 'build', '--config', config);
  lab.run('box', 'export', '--config', config, '--out', lab.file('export'), '--license', 'Apache-2.0');
  const from = lab.file('export', 'skills.v5');
  const pin = get(lab.file('.knolo', 'box', 'pins.json')).scopes.skills;
  const bytes = fs.readFileSync(from);
  assert.equal(hash(bytes), pin.sha256);
  assert(!bytes.includes(Buffer.from(lab.home)));
  const result = lab.run('cli', 'verify', from);
  fs.mkdirSync(at(target));
  fs.copyFileSync(from, at(target, 'skills.v5'));
  fs.copyFileSync(lab.file('.knolo', 'box', 'policy.json'), at(target, 'policy.json'));
  put(at(target, 'pin.json'), {sha256: pin.sha256, stateRoot: pin.stateRoot});
  console.log('Exported four original rules.', result.slice(0, 220));
  console.log('Pin', pin.sha256, pin.stateRoot);
} finally {
  lab.close();
}
