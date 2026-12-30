import assert from 'node:assert/strict';
import { hash } from './runtime.mjs';

// These questions contain no real spreadsheet content. The final token is a local case binding.
const topics = {
  'view-state': 'what travels with unhidden rows in a filtered workbook',
  'roster-match': 'independent dispatch roster approved units per shipment ID',
  'narrow-output': 'new review CSV columns ASCII CRLF order',
  'receipt-scope': 'offline case fingerprint search receipt image pin',
};
export const tests = {
  filtered:'view-state', manual:'view-state', cropped:'view-state',
  archive:'view-state', notes:'narrow-output', stale:'view-state',
  formula:'roster-match', replaced:'roster-match', 'hidden-approved':'roster-match',
  duplicate:'roster-match', unapplied:'narrow-output', 'split-quantity':'roster-match',
};
export function canonical(v) {
  if (Array.isArray(v)) return '[' + v.map(canonical).join(',') + ']';
  if (v !== null && typeof v === 'object') return '{' + Object.keys(v).sort().map(
    k => JSON.stringify(k) + ':' + canonical(v[k])).join(',') + '}';
  return JSON.stringify(v);
}

export function question(record, topic) {
  assert(Object.hasOwn(topics, topic));
  const canonicalText = canonical(record);
  assert(/^[\x20-\x7e]+$/.test(canonicalText), 'Demo evidence must be printable ASCII');
  return topics[topic] + ' ' + hash(canonicalText);
}

// Call this only AFTER the official CLI has verified and cited the unmodified bundle.
// It adds an application-level case comparison, not an identity or authority check.
export function matchRecord({record, topic, bundle, hitId, pin, verified, cite}) {
  assert.equal(verified.ok, true);
  assert.equal(verified.decision, 'allow');
  assert.equal(verified.integrity, 'record-and-replay');
  assert.equal(verified.receiptId, bundle.receipt.receiptId);
  assert.equal(verified.stateRoot, pin.stateRoot);
  assert.equal(verified.byteSha256, pin.sha256);
  assert.equal(cite.pack.byteSha256, pin.sha256);
  assert.equal(cite.pack.stateRoot, pin.stateRoot);
  const r = bundle.receipt;
  assert.equal(r.imageId, 'dispatch');
  assert.equal(r.stateRoot, pin.stateRoot);
  assert.equal(r.query, question(record, topic), 'Different question or case record');
  assert.equal(r.queryResult.plan.textQuery.terms.at(-1).text, hash(canonical(record)));
  assert.equal(r.returned.length, 1);
  assert.equal(r.returned[0].objectId, hitId, 'Different rule');
  assert.equal(r.authorization.allowedHits[0].objectId, hitId);
  assert.equal(r.queryResult.hits[0].objectId, hitId);
}

