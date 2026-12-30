import * as fs from 'node:fs';
import * as readline from 'node:readline';
import assert from 'node:assert/strict';
import { once } from 'node:events';
import { at, get, hash } from './runtime.mjs';

export function install(lab, dir = 'proof') {
  const pin = get(at(dir, 'pin.json'));
  const image = lab.file('skills.v5');
  const policy = lab.file('policy.json');
  const config = lab.file('receiver.json');
  const audit = lab.file('audit');
  fs.mkdirSync(audit);
  fs.copyFileSync(at(dir, 'skills.v5'), image);
  fs.copyFileSync(at(dir, 'policy.json'), policy);
  assert.equal(hash(fs.readFileSync(image)), pin.sha256);
  const checked = JSON.parse(lab.run('cli', 'verify', image));
  assert.equal(checked.verified, true);
  assert.equal(checked.stateRoot, pin.stateRoot);
  lab.run('cli', 'mount', 'add', 'sha256:' + pin.sha256, '--path', image,
          '--policy', policy, '--config', config, '--id', 'dispatch', '--agent',
          'handoff-review', '--audit-dir', audit);
  return {image, audit, config, pin};
}

export async function session(lab, config) {
  const child = lab.server(config);
  const lines = readline.createInterface({input: child.stdout, crlfDelay: Infinity});
  const queue = new Map();
  const closed = once(child, 'close');
  let id = 0, err = '';
  child.stderr.on('data', chunk => {err = (err + chunk.toString()).slice(-1000);});
  function fail(error) {
    for (const {reject} of queue.values()) reject(error);
    queue.clear();
  }
  child.on('error', fail);
  child.stdin.on('error', fail);
  child.on('close', code => fail(new Error('MCP closed ' + code + ' ' + err)));
  lines.on('line', line => {
    try {
      const msg = JSON.parse(line);
      const entry = queue.get(msg.id);
      if (!entry) return;
      if (msg.error) entry.reject(new Error(msg.error.message));
      else entry.resolve(msg.result);
    } catch (error) {fail(error);}
  });
  function write(method, params, tag) {
    child.stdin.write(JSON.stringify({jsonrpc:'2.0', id: tag, method, params}) + '\n');
  }
  async function request(method, params) {
    const tag = ++id;
    let timer;
    try {
      return await new Promise((resolve, reject) => {
        timer = setTimeout(() => reject(new Error('MCP timeout: ' + method)), 20000);
        queue.set(tag, {resolve, reject});
        write(method, params, tag);
      });
    } finally {
      clearTimeout(timer);
      queue.delete(tag);
    }
  }
  async function finish() {
    child.stdin.end();
    const stop = setTimeout(() => child.kill(), 3500);
    try {await closed;} finally {clearTimeout(stop); lines.close();}
  }
  async function call(name, args = {}) {
    const res = await request('tools/call', {name, arguments: args});
    const txt = res.content?.[0]?.text;
    if (res.isError) throw new Error(name + ' failed: ' + txt);
    return res.structuredContent || JSON.parse(txt);
  }
  try {
    const init = await request('initialize', {protocolVersion: '2025-11-25',
      capabilities: {}, clientInfo: {name:'rows-that-travel', version:'1.0.0'}});
    assert(init.capabilities.tools);
    write('notifications/initialized', {});
    const list = await request('tools/list', {});
    assert(list.tools.some(t => t.name === 'knolo_search'));
    return {call, finish};
  } catch (error) {
    await finish();
    throw error;
  }
}

export function verify(lab, path, image) {
  const raw = lab.run('cli', 'receipt', 'verify', path, '--pack', image);
  const cite = JSON.parse(lab.run('cli', 'receipt', 'cite', path, '--pack', image));
  assert.equal(cite.version, 'knolo-verified-answer-v1');
  assert.equal(cite.bundleSha256, 'sha256-' + hash(fs.readFileSync(path)));
  return {verified: JSON.parse(raw), cite};
}
