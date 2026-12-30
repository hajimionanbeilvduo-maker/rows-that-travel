import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import * as fs from 'node:fs';
import * as path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawn, spawnSync } from 'node:child_process';

export const root = fileURLToPath(new URL('../', import.meta.url));
export const at = (...xs) => path.join(root, ...xs);
export const get = file => JSON.parse(fs.readFileSync(file, 'utf8'));
export const put = (file, value) => fs.writeFileSync(file, JSON.stringify(value, null, 2) + '\n', {flag: 'wx'});
export const hash = raw => createHash('sha256').update(raw).digest('hex');
export const image = at('proof', 'skills.v5');
const modules = at('node_modules');
const programs = {cli: 'cli/bin/knolo.mjs', mcp: 'mcp/bin/knolo-mcp.mjs', box: 'box/bin/knolo-box.mjs'};

function environment(folder) {
  const env = {HOME: folder, USERPROFILE: folder, TEMP: folder, TMP: folder,
               LANG: 'C.UTF-8', TZ: 'UTC', FORCE_COLOR: '0'};
  for (const k of ['SystemRoot', 'WINDIR', 'SystemDrive']) if (process.env[k]) env[k] = process.env[k];
  return env;
}

export function scratch() {
  // Each operation gets a fresh publisher or receiver, including its HOME.
  const home = fs.mkdtempSync(at('.local-run-'));
  function params(name, args) {
    assert(Object.hasOwn(programs, name));
    return ['--permission', '--no-addons',
      '--allow-fs-read=' + modules, '--allow-fs-read=' + at('package.json'),
      '--allow-fs-read=' + home, '--allow-fs-write=' + home,
      path.join(modules, '@knolo', programs[name]), ...args];
  }
  const options = {cwd: home, env: environment(home), windowsHide: true};
  function run(name, ...args) {
    const r = spawnSync(process.execPath, params(name, args), {...options, encoding: 'utf8',
      timeout: 60000, maxBuffer: 4 * 1024 * 1024});
    if (r.error) throw r.error;
    if (r.status !== 0) throw new Error([name, args[0], args[1], r.status, r.stderr, r.stdout].join(' ').slice(0, 1450));
    return r.stdout.trim();
  }
  function server(config) {
    return spawn(process.execPath, params('mcp', ['--config', config]), {...options, stdio: 'pipe'});
  }
  return {home, file: (...xs) => path.join(home, ...xs), run, server, close() {
    assert.equal(path.dirname(home), path.resolve(root));
    assert(path.basename(home).startsWith('.local-run-'));
    fs.rmSync(home, {recursive: true, force: true, maxRetries: 4});
  }};
}

export function python(...args) {
  const bin = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
  const proc = spawnSync(bin, ['-B', '-E', '-s', ...args], {cwd: root,
                         windowsHide: true, encoding: 'utf8', timeout: 60000});
  if (proc.error) throw proc.error;
  if (proc.status !== 0) throw new Error((proc.stderr + proc.stdout).slice(-1800));
  return proc.stdout.trim();
}

