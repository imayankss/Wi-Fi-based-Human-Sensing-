'use strict';

// RSSI is a single aggregate number. Only accept a close, unambiguous match.
const zoneSpread = typeof module === 'undefined' ? spread : require('./motion.js').spread;
function zoneSequence(n) {
  return n===2 ? [0,1,0,1] : [0,1,2,1,0,2];
}

function zoneStats(points) {
  const deviation=zoneSpread(points);
  if (deviation==null || deviation===0 || deviation>2.5) return null;
  const sorted=points.map(p=>p.rssi).sort((a,b)=>a-b);
  const mid=Math.floor(sorted.length/2);
  return {level:(sorted[mid]+sorted[sorted.length-1-mid])/2, deviation};
}

function matchZone(model,points) {
  const signal=zoneStats(points);
  if (!model?.centers || !signal) return null;
  const distances=model.centers.map(({level},i)=>({i,d:Math.abs(signal.level-level)}))
    .sort((a,b)=>a.d-b.d);
  const {i,d}=distances[0], center=model.centers[i];
  if (d>Math.max(1.5,center.deviation) || distances[1].d-d<2 ||
      signal.deviation>center.deviation+1) return null;
  return i;
}

function fitZones(visits,n) {
  const centers=[];
  for(let i=0;i<n;i++) {
    const pair=visits.filter(v=>v.index===i);
    if(pair.length!==2)return {reason:'Each zone needs two complete visits.'};
    const stats=zoneStats(pair[0].points);
    if(!stats || !zoneStats(pair[1].points))
      return {reason:'A visit had flat, unstable or missing readings. Keep the tab visible and stand still during each reading.'};
    if(centers.some(s=>Math.abs(s.level-stats.level)<Math.max(4,2*(s.deviation+stats.deviation))))
      return {reason:'These zones look alike to the receiver. Try two spots farther apart, with one between the Mac and router.'};
    centers.push(stats);
  }
  const model={centers};
  for (let i=0;i<n;i++) {
    const check=visits.filter(v=>v.index===i)[1];
    if(matchZone(model,check.points)!==i)
      return {reason:'The second visits did not match the first. Position is unavailable for this setup.'};
  }
  return model;
}

if(typeof module!=='undefined') module.exports={zoneSequence,fitZones,matchZone};
