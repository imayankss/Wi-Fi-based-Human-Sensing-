'use strict';

function roomView() {
  const ui=id=>document.getElementById(id);
  const map=ui('room-map'), marker=ui('room-marker'), prompt=ui('zone-prompt');
  const edit=ui('zone-edit'), options=ui('zone-options'), start=ui('zone-start');
  const positions=['Back left','Back middle','Back right','Middle left','Center','Middle right','Front left','Front middle','Front right'];
  const defaults=[{name:'Left',pos:3},{name:'Right',pos:5},{name:'Center',pos:1}];
  let zones=defaults.slice(0,2), visits=[], model=null, active=false, since=0, last=0, readyAt=0;
  let online=false, motionBusy=false;
  const place=pos=>'translate('+[126,320,514][pos%3]+' '+[72,163,254][Math.floor(pos/3)]+')';
  const svg=(name,attrs={})=>{
    const obj=document.createElementNS('http://www.w3.org/2000/svg',name);
    for(const [k,v] of Object.entries(attrs))obj.setAttribute(k,v);
    return obj;
  };

  function drawZones(){
    ui('room-zones').replaceChildren(...zones.map(({name,pos},i)=>{
      const group=svg('g',{transform:place(pos)});
      const letter=svg('text',{y:8,class:'zone-letter'});
      letter.textContent='ABC'[i];
      const label=svg('text',{y:52});
      label.textContent=name;
      if(name.length>11){
        label.setAttribute('textLength','150');
        label.setAttribute('lengthAdjust','spacingAndGlyphs');
      }
      group.append(svg('circle',{r:31,class:'zone-ring'}),letter,label);
      return group;
    }));
  }

  function display(match=null,target=null) {
    const name=match==null?'Unknown':zones[match].name;
    ui('zone-estimate').textContent=name;
    map.setAttribute('aria-label','Room schematic. Possible zone: '+name);
    Array.from(ui('room-zones').children).forEach((g,i)=>{
      g.classList.toggle('target',target===i);
      g.classList.toggle('match',match===i);
      g.querySelector('.zone-letter').style.display=match===i?'none':'';
    });
    marker.style.display=match==null?'none':'';
    if(match!=null) marker.setAttribute('transform',place(zones[match].pos));
  }

  function activity(result){
    const kind=result==='Walking-like variation'?'walk':result==='Still-like variation'?'still':'unknown';
    ui('room-activity').textContent=kind==='unknown'?'Unknown':result;
    for(const k of ['walk','still','unknown'])ui('activity-'+k).style.display=k===kind?'':'none';
  }

  function controls(){
    start.disabled=!online||active||motionBusy||!options.hidden;
    edit.disabled=active;
    ui('zone-reset').hidden=!active&&!model;
    ui('begin').disabled=!online||active||motionBusy;
    start.textContent=model?'Relearn zones':'Learn zones';
    prompt.toggleAttribute('data-active',active);
  }

  function clear(){
    visits=[];model=null;active=false;readyAt=0;
    display();controls();
    prompt.textContent=online?'Visit each spot twice. Take 5 seconds to move, then stand still for 10 seconds.':'Connect the Mac receiver to learn your zones.';
  }

  function renderFields(){
    const values=Array.from(ui('zone-fields').children).map((_,i)=>({
      name:ui('zone-name-'+i).value,pos:Number(ui('zone-pos-'+i).value)
    }));
    const fields=Array.from({length:Number(ui('zone-count').value)},(_,i)=>{
      const zone=values[i]||zones[i]||defaults[i];
      const label=document.createElement('label');
      label.textContent='ABC'[i];
      const input=document.createElement('input');
      input.id='zone-name-'+i;input.value=zone.name;input.required=true;input.maxLength=14;
      input.setAttribute('aria-label','Zone '+'ABC'[i]+' name');
      const select=document.createElement('select');
      select.id='zone-pos-'+i;select.setAttribute('aria-label','Zone '+'ABC'[i]+' position');
      positions.forEach((text,n)=>select.add(new Option(text,n)));
      select.value=zone.pos;
      label.append(input,select);
      return label;
    });
    ui('zone-fields').replaceChildren(...fields);
  }
  function toggleOptions(show){
    options.hidden=!show;
    edit.setAttribute('aria-expanded',String(show));
    if(show){
      ui('zone-error').textContent='';
      ui('zone-fields').replaceChildren();
      ui('zone-count').value=zones.length;
      renderFields();
    }
    controls();
  }
  edit.onclick=()=>toggleOptions(options.hidden);
  ui('zone-count').onchange=renderFields;
  ui('zone-cancel').onclick=()=>toggleOptions(false);
  options.onsubmit=event=>{
    event.preventDefault();
    const proposed=Array.from(ui('zone-fields').children).map((_,i)=>({
      name:ui('zone-name-'+i).value.trim(),pos:Number(ui('zone-pos-'+i).value)
    }));
    if(proposed.some((z,i)=> !z.name || proposed.some((other,j)=>i!==j &&
      (z.pos===other.pos||z.name.toLowerCase()===other.name.toLowerCase())))){
      ui('zone-error').textContent='Use distinct names and positions.';
      return;
    }
    zones=proposed;
    toggleOptions(false);drawZones();clear();
  };

  function guide(time){
    const order=zoneSequence(zones.length), index=order[visits.length];
    display(null,index);
    const remaining=since-time;
    const direction=remaining>0?'Move to ':'Stand still at ';
    const seconds=Math.ceil((remaining>0?remaining:remaining+10000)/1000);
    prompt.textContent=(visits.length+1)+' / '+order.length+' · '+direction+zones[index].name+' · '+seconds+' s';
  }

  start.onclick=()=>{
    clear();active=true;
    since=last+5000;
    activity(null);guide(last);controls();
  };
  ui('zone-reset').onclick=clear;

  function update(p,rows,movement,busy){
    const time=p.time;
    if(!online){online=true;clear();}
    motionBusy=busy;
    last=time;
    controls();
    activity(active||busy?null:movement);
    if(active){
      const order=zoneSequence(zones.length);
      if(time>=since+10000){
        visits.push({index:order[visits.length],points:rows.filter(r=>r.time>=since&&r.time<since+10000)});
        if(visits.length===order.length){
          model=fitZones(visits,zones.length);
          active=false;readyAt=time+10000;
          display();controls();
          prompt.textContent=model.reason||'Zone checks passed. Waiting for 10 seconds of fresh readings.';
          return;
        }
        since=time+5000;
      }
      guide(time);
      return;
    }
    if(!model?.centers) {
      if(!busy) prompt.textContent=model?.reason||'Visit each spot twice. Take 5 seconds to move, then stand still for 10 seconds.';
      return;
    }
    if(busy || movement==='Walking-like variation'){
      display();
      prompt.textContent='Zone paused during motion. Stand still at a learned spot.';
      if(busy)readyAt=time+10000;
      return;
    }
    if(time<readyAt){
      display();
      prompt.textContent='Waiting for fresh readings · '+Math.ceil((readyAt-time)/1000)+' s';
      return;
    }
    const match=matchZone(model,rows.filter(r=>r.time>time-10000));
    display(match);
    prompt.textContent=match==null?'No clear match. The last 10 seconds may be flat, noisy or between zones.':'Signal similar to '+zones[match].name+' over the last 10 seconds.';
  }
  drawZones();clear();
  return {
    update,
    disconnect(){online=false;motionBusy=false;activity(null);clear();},
    motionStart(){motionBusy=true;activity(null);display();controls();prompt.textContent='Movement calibration in progress.';},
    motionReset(){motionBusy=false;activity(null);controls();if(!model)clear();}
  };
}
