// Compare local RSSI variation against two labeled trials, then check a fresh pair.
function spread(points) {
  if (points.length < 14 || points.at(-1).time - points[0].time < 8500 ||
      points.some((p,i)=> !Number.isFinite(p.rssi) || (i && (p.time <= points[i-1].time || p.time-points[i-1].time>1500)))) return null;
  const mean=points.reduce((sum,p)=>sum+p.rssi,0)/points.length;
  return Math.sqrt(points.reduce((sum,p)=>sum+(p.rssi-mean)**2,0)/points.length);
}
function calibrate(trials) {
  const [quiet,walk,checkQuiet,checkWalk]=trials.map(spread);
  if ([quiet,walk,checkQuiet,checkWalk].some(x=>x==null))
    return {reason:'Too few timely samples. Keep this tab visible during the test.'};
  if (walk-quiet<0.75) return {reason:'Walking did not increase variation enough. Reposition the Mac or repeat later.'};
  const threshold=(quiet+walk)/2;
  if (checkQuiet>=threshold || checkWalk<=threshold)
    return {reason:'The second pair did not confirm the first. Movement estimates are disabled.'};
  return {threshold};
}
function decide(profile,points) {
  const value=spread(points);
  if(value==null) return 'Insufficient samples';
  if(value===0) return 'Unchanged readings';
  if(profile?.threshold==null) return 'Uncalibrated';
  return value>profile.threshold ? 'Walking-like variation' : 'Still-like variation';
}
if(typeof module!=='undefined') module.exports={spread,calibrate,decide};
