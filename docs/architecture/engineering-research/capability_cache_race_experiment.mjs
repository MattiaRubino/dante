// EXP-06b: isolated model of the exact Map/promise cleanup interleaving.
// This does not import the DANTE module or exercise real HTTP.
import assert from 'node:assert/strict';
import { writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

function deferred() {
  let resolve, reject;
  const promise = new Promise((ok, no) => {resolve=ok;reject=no;});
  return {promise,resolve,reject};
}

async function run(guarded) {
  const cache = new Map();
  const requests = [];
  function read(key) {
    const existing = cache.get(key);
    if (existing) return existing;
    const request = deferred();
    requests.push(request);
    const pending = request.promise.catch(error => {
      if (!guarded || cache.get(key) === pending) cache.delete(key);
      throw error;
    });
    cache.set(key,pending);
    return pending;
  }
  const p1 = read('activity');
  const failed = p1.catch(e => e.message);
  cache.delete('activity');
  const p2 = read('activity');
  requests[0].reject(new Error('old request failed'));
  await failed;
  const p2Retained = cache.get('activity') === p2;
  const p3 = read('activity');
  const p3Reused = p3 === p2;
  for(const request of requests.slice(1)) request.resolve('valid');
  await Promise.all([p2,p3]);
  return {p2Retained,p3Reused,requests:requests.length};
}
const original = await run(false);
const guarded = await run(true);
assert.equal(original.p2Retained,false);
assert.equal(original.requests,3);
assert.equal(guarded.p2Retained,true);
assert.equal(guarded.requests,2);
const result = {experiment:'EXP-06b',node:process.version,original,guarded,limitations:['Isolated Promise/Map model of code at ed69b121; not actual DANTE import, network, UI or security test.','Guard only prevents deleting a replacement entry; it does not solve stale reads, lifecycle, scope or cancellation.']};
const payload = JSON.stringify(result,null,2)+'\n';
writeFileSync(fileURLToPath(new URL('./capability_cache_race_experiment_results.json',import.meta.url)),payload);
process.stdout.write(payload);
