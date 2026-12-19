'use strict';
const el=id=>document.getElementById(id);
const local=document.body.hasAttribute('data-receiver') && location.hostname==='127.0.0.1';
const names=['Still','Walk','Still check','Walk check'];
let rows=[], trials=[], profile=null, running=false, start=0, connected=false, generation=0;
const signed=n=>n==null?'—':String(n).replace('-','−');
const recent=ms=>rows.filter(p=>p.time>rows.at(-1).time-ms);

const room=roomView();

function plot(){
  const canvas=el('plot'), w=canvas.clientWidth, h=canvas.clientHeight;
  const scale=devicePixelRatio||1;
  canvas.width=w*scale; canvas.height=h*scale;
  const c=canvas.getContext('2d');
  c.scale(scale,scale);
  const end=rows.at(-1)?.time||Date.now();
  const samples=recent(60000);
  const x=t=>46+(1+(t-end)/60000)*(w-72);
  const y=v=>12+(-v-10)/115*(h-45);
  c.textAlign='right';c.font='12px system-ui';c.fillStyle='#a7b5cb';
  for(let db=-20;db>=-120;db-=20){
    c.fillText(signed(db),36,y(db)+4);
    c.strokeStyle='#273241'; c.beginPath();c.moveTo(46,y(db));c.lineTo(w-26,y(db));c.stroke();
  }
  c.textAlign='center';
  for(let sec=-60;sec<=0;sec+=w<500?20:10)
    c.fillText(sec===0?'Now':sec+'s',x(end+sec*1000),h-10);
  for(const [key,color] of [['noise','#ffb571'],['rssi','#51e6c2']]){
    c.strokeStyle=c.fillStyle=color;c.lineWidth=2;c.beginPath();
    let prev=null;
    for(const p of samples){
      if(p[key]==null){prev=null;continue;}
      if(!prev||p.time-prev.time>1500)c.moveTo(x(p.time),y(p[key]));
      else c.lineTo(x(p.time),y(p[key]));
      prev=p;
    }
    c.stroke();
    if(prev){c.beginPath();c.arc(x(prev.time),y(prev[key]),3,0,Math.PI*2);c.fill();}
  }
  if(!samples.length){
    c.fillStyle='#b6c3d6';c.font='14px system-ui';
    c.fillText('Waiting for Wi-Fi samples',w/2+7,h/2-10);
  }
}

function steps(){
  el('steps').replaceChildren(...names.map((name,i)=>{
    const span=document.createElement('span');
    span.textContent=(i+1)+' · '+name;
    const label=document.createElement('b');
    const value=trials[i]&&spread(trials[i]);
    label.textContent=value==null?'—':value.toFixed(2)+' dB';
    span.append(label);
    if(running&&i===trials.length)span.className='active';
    return span;
  }));
}
function reset(){
  trials=[];running=false;profile=null;
  el('reset').disabled=true;el('begin').disabled=!connected;
  el('begin').textContent='Start calibration';el('prompt').textContent='';
  el('motion').textContent=connected?'Uncalibrated':'Waiting for signal';
  steps();
}
function tick(p){
  const window=recent(10000);
  const value=spread(window);
  el('variation').textContent=value==null?'—':value.toFixed(2);
  if(!running){
    el('motion').textContent=profile?.reason?'Inconclusive':decide(profile,window);
    return;
  }
  const label=names[trials.length];
  const elapsed=p.time-start;
  el('motion').textContent='Calibrating';
  if(elapsed<0){
    el('prompt').textContent=label+' · Get ready in '+Math.ceil(-elapsed/1000)+' s';
  }else if(elapsed<10000){
    el('prompt').textContent=label+' · '+Math.ceil((10000-elapsed)/1000)+' s left';
  }else{
    trials.push(rows.filter(r=>r.time>=start&&r.time<start+10000));
    if(trials.length===4){
      running=false;profile=calibrate(trials);
      el('begin').disabled=false;el('begin').textContent='Repeat test';
      el('prompt').textContent=profile.reason||'Check passed. Threshold '+profile.threshold.toFixed(2)+' dB. Compare the next 10 seconds.';
      el('motion').textContent=profile.reason?'Inconclusive':decide(profile,window);
    }else{
      start=p.time+3000;
      el('prompt').textContent=names[trials.length]+' · Get ready in 3 s';
    }
    steps();
  }
}
function show(sample){
  connected=true;el('state').textContent='Connected';delete el('state').dataset.off;
  el('setup').hidden=true;
  el('csv').disabled=el('stop').disabled=false;
  el('begin').disabled=running;
  rows.push(sample);
  while(rows[0].time<sample.time-3600000)rows.shift();
  el('rssi').textContent=signed(sample.rssi);
  el('noise').textContent=signed(sample.noise);
  el('snr').textContent=sample.noise==null?'—':sample.rssi-sample.noise;
  el('last').textContent=new Date(sample.time).toLocaleTimeString();
  el('count').textContent=rows.length.toLocaleString()+' samples';
  tick(sample);
  room.update(sample,rows,el('motion').textContent,running);
  plot();
}
function disconnect(reason){
  generation++;connected=false;reset();room.disconnect();
  el('state').textContent='Disconnected';el('state').dataset.off='';
  el('stop').disabled=true;
  for(const id of ['rssi','noise','snr','variation'])el(id).textContent='—';
  el('count').textContent=rows.length?'Paused · Last available minute':'Waiting for receiver';
  el('setup').hidden=false;el('setup-msg').textContent=reason;
  el('connect').querySelector('button').disabled=false;
}
async function connect(){
  const session=++generation;
  // A plain code is compatible with receivers on the original port.
  const pairing=el('code').value.trim().match(/^(?:(\d{4,5})-)?([a-f0-9]{12})$/i);
  const port=Number(pairing?.[1] || 8765);
  if(!local && (!pairing || port<1024 || port>65535)){
    return disconnect('Paste the full pairing code printed in Terminal, including any port prefix.');
  }
  const base=local?location.origin:'http://127.0.0.1:'+port;
  const headers=local?{}:{Authorization:'Bearer '+pairing[2]};
  el('code').value='';
  el('connect').querySelector('button').disabled=true;
  el('state').textContent='Connecting';el('setup-msg').textContent='';
  let first=true;
  async function poll(){
    if(session!==generation)return;
    const before=performance.now();
    const controller=new AbortController();
    const timeout=setTimeout(()=>controller.abort(),first?20000:3500);
    try{
      const response=await fetch(base+'/sample',{headers,cache:'no-store',credentials:'omit',
        redirect:'error',referrerPolicy:'no-referrer',signal:controller.signal});
      const p=await response.json();
      if(session!==generation)return;
      if(!response.ok)return disconnect(p.error||'Receiver unavailable.');
      if(!Number.isFinite(p.time)||!Number.isFinite(p.rssi)||p.rssi>=0||p.rssi< -125||
         !(p.noise===null||Number.isFinite(p.noise)))return disconnect('Invalid sample from receiver.');
      if(first){rows=[];first=false;}
      if(rows.length&&p.time<=rows.at(-1).time)return disconnect('Clock changed. Reconnect to restart the session.');
      show(p);
      setTimeout(poll,Math.max(0,500-(performance.now()-before)));
    }catch{
      if(session===generation)disconnect('Cannot reach the receiver. Check Terminal and open the local dashboard on the same Mac.');
    }finally{clearTimeout(timeout);}
  }
  await poll();
}
el('connect').onsubmit=e=>{e.preventDefault();connect();};
el('stop').onclick=()=>disconnect('Disconnected. Reconnecting starts a new session. Save any data you need first.');
el('begin').onclick=()=>{
  reset();room.motionStart();running=true;start=rows.at(-1).time+3000;steps();
  el('prompt').textContent='Still · Get ready in 3 s';
  el('reset').disabled=false;el('begin').disabled=true;
};
el('reset').onclick=()=>{reset();room.motionReset();};
el('csv').onclick=()=>{
  const csv=['time_ms,rssi_dbm,noise_dbm',...rows.map(p=>[p.time,p.rssi,p.noise].join(','))].join('\n');
  const a=document.createElement('a');
  a.download='waveform-'+Date.now()+'.csv';
  a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
window.addEventListener('resize',plot);
steps();plot();
if(local){
  el('setup').hidden=true;
  el('setup').firstElementChild.hidden=true;
  el('code').required=false;el('code').hidden=true;
  el('connect').querySelector('button').textContent='Reconnect';
  const parent=el('connect').parentElement;
  parent.querySelector('h2').textContent='Local receiver';
  parent.querySelector('p').textContent='Keep Terminal open and check your Wi-Fi connection.';
  connect();
}
