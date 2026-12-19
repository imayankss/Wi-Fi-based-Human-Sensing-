const assert = require('node:assert/strict');
const {fitZones, matchZone, zoneSequence} = require('../web/zones.js');

const sample=(level,range=1,shift=0)=>Array.from({length:20},(_,i)=>({
  time:shift+500*i, rssi:level+(i%2?range:-range)
}));
const a=sample(-52), b=sample(-63), c=sample(-72);
const make=(blocks)=>fitZones(blocks.map((points,i)=>({index:[0,1,2,1,0,2][i],points})),3);
const model=make([a,b,c,b,a,c]);
assert.equal(model.reason,undefined);
assert.equal(matchZone(model,a),0);
assert.equal(matchZone(model,b),1);
assert.equal(matchZone(model,c),2);
assert.equal(matchZone(model,sample(-58)),null);
assert.equal(matchZone(model,sample(-91)),null);
assert.equal(matchZone(model,sample(-52,0)),null);
assert.equal(matchZone(model,sample(-52,7)),null);
assert.equal(matchZone(model,a.slice(0,6)),null);
assert.ok(make([a,b,c,b,c,a]).reason);
assert.ok(make([a,a,c,a,a,c]).reason);
assert.ok(make([a,b,c,b,a]).reason);
assert.ok(make([a,b,c,b,a,sample(-72,0)]).reason);
for(const n of [2,3]){
 const seq=zoneSequence(n);
 assert.equal(seq.length,n*2);
 assert.equal(new Set(seq.slice(0,n)).size,n);
 assert.equal(new Set(seq.slice(n)).size,n);
 assert.ok(seq.every((v,i)=>v>=0&&v<n&&v!==seq[i-1]));
}
console.log('Room reference, validation and unknown cases passed');
