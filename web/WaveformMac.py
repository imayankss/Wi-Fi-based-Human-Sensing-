"""Waveform Mac receiver. Run python3 WaveformMac.py. Stop with Control-C."""

import ctypes as ct
import errno
import json
import re
import secrets
import sys
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

PAGE = '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n<title>Live Wi-Fi · Waveform</title>\n<style>:root {\n  color-scheme: dark;\n  --bg: #090d13;\n  --panel: #10161f;\n  --line: #25303e;\n  --text: #eef3fb;\n  --muted: #9eacc0;\n  --accent: #51e6c2;\n  --warm: #ffb571;\n  --gap: 18px;\n  --pad: 22px;\n  font: 14px/1.5 Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif;\n  font-variant-numeric: tabular-nums;\n  background: var(--bg);\n  color: var(--text);\n}\n* { box-sizing: border-box }\n[hidden] { display: none !important }\nbody, h1, h2, figure, p { margin: 0 }\nbutton, select, input { color: inherit; font: inherit; cursor: pointer; padding: 0; margin: 0; border: 0 }\nbutton { background: none }\n:focus-visible, .switch input:focus-visible { outline: 2px solid var(--accent); outline-offset: 3px }\na { color: var(--accent); text-decoration: none }\nbutton:hover, a:hover { color: #fff }\nbutton:disabled { opacity: .4; cursor: default }\nsvg { width: 18px; height: 18px; display: block; flex: none }\ni { display: inline-flex; vertical-align: middle }\n.wrap { width: min(1240px, 91%); margin-inline: auto }\nheader { border-bottom: 1px solid #202833; background: #0c1118 }\nheader .wrap, header a, nav, .heading, .badge, .panel-head, h2, .legend, .key,\n.switch, .player, .transport, .source, .source span, .scale, .estimate, #all {\n  display: flex; align-items: center;\n}\nheader .wrap { height: 68px; gap: clamp(32px, 5vw, 78px) }\nheader a { color: var(--muted); gap: 9px; font-weight: 500 }\n.brand { color: var(--text); font-weight: 650; font-size: 21px; letter-spacing: -.7px; gap: 11px }\n.brand svg { stroke: var(--accent); stroke-width: 3.4; stroke-linecap: round; width: 33px; height: 32px }\nnav { height: 100%; gap: 32px }\nnav a { height: 100%; position: relative }\nnav [aria-current] { color: var(--accent) }\nnav [aria-current]::after {\n  content: ""; position: absolute; bottom: -1px; left: 0; right: 0; height: 2px; background: currentColor;\n}\n.repo { margin-left: auto; color: #c5cdd8; font-size: 13px }\n.repo i svg, .report a svg { width: 14px; height: 14px }\nmain { padding-bottom: 28px }\n#status, noscript { display: block; margin-top: 30px }\n.heading { gap: 16px; padding: clamp(22px, 3.5vh, 38px) 0 clamp(18px, 2.8vh, 30px) }\nh1 { font-size: 32px; font-weight: 600; letter-spacing: -1.1px; line-height: 1.25 }\n.badge {\n  gap: 8px; padding: 4px 10px; border-radius: 20px; border: 1px solid #20433e;\n  color: #74e7cb; background: #0f2725; font-size: 12px; font-weight: 500; white-space: nowrap;\n}\n.badge::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: var(--accent) }\n.select { position: relative; margin-left: auto; max-width: 46%; display: flex }\n.select i { position: absolute; top: 50%; transform: translateY(-50%); pointer-events: none; color: #b1bfd1 }\n.select i:first-child { left: 13px }\n.select i:last-child { right: 12px }\nselect {\n  background: var(--panel); border: 1px solid #303b4b; border-radius: 9px; appearance: none;\n  font-size: 13px; font-weight: 500; height: 39px; padding: 0 40px 0 41px; min-width: 0; text-overflow: ellipsis;\n}\nselect:hover { border-color: #4e6076 }\n.dashboard {\n  display: grid; grid-template-columns: minmax(0, 1.14fr) minmax(0, 1fr);\n  grid-template-rows: clamp(285px, 36vh, 390px) clamp(185px, 22vh, 221px); gap: var(--gap);\n}\n.panel, dialog {\n  background: var(--panel); border: 1px solid var(--line); border-radius: 15px;\n  min-width: 0; color: inherit;\n}\n.panel-head { justify-content: space-between; padding: 0 var(--pad); min-height: 62px; gap: 10px }\nh2 { font-size: 16px; line-height: 1.3; font-weight: 600; letter-spacing: -.25px; gap: 10px }\nh2 i { color: var(--accent) }\nh2 svg { width: 20px; height: 20px }\n.switch { cursor: pointer; font-size: 13px; gap: 10px; color: #bec9d8; padding-block: 7px }\n.switch:hover { color: white }\n.switch input {\n  appearance: none; width: 32px; height: 18px; border-radius: 12px; background: #384454;\n  position: relative; order: 1; transition: background .15s;\n}\n.switch input::after {\n  content: ""; position: absolute; top: 3px; left: 3px; width: 12px; height: 12px;\n  border-radius: 50%; background: #eff4fb; transition: transform .15s;\n}\n.switch input:checked { background: var(--warm) }\n.switch input:checked::after { transform: translateX(14px); background: var(--bg) }\n.pose, .signal, .posture { display: flex; flex-direction: column }\n.pose { grid-row: 1 / 3 }\n.field, .heatbox { flex: 1; position: relative; min-height: 0 }\n.field {\n  border-block: 1px solid #202935;\n  background: radial-gradient(ellipse at 50% 45%, #10212a 0%, transparent 67%), #0b111a;\n}\ncanvas { display: block; width: 100%; height: 100% }\n.field canvas, .heatbox canvas { position: absolute; inset: 0 }\n.empty { position: absolute; top: 50%; left: 0; right: 0; transform: translateY(-50%); text-align: center; color: var(--muted) }\n.legend { min-height: 49px; padding-inline: var(--pad); color: var(--muted); gap: 20px; font-size: 12px }\n.key { gap: 9px; color: #cfdae9 }\n.key::before { content: ""; width: 8px; height: 8px; background: var(--accent); border-radius: 50% }\n.ref::before { background: var(--warm) }\n#model { height: 32px; font-size: 12px; padding-inline: 10px 32px; background-color: #161d28 }\n.legend .select i { right: 7px }\n.heatbox { margin-inline: calc(var(--pad) - 4px) var(--pad) }\n.scale { color: var(--muted); padding: 8px var(--pad) 17px; gap: 9px; font-size: 12px; justify-content: flex-end }\n.scale span { margin-left: 5px }\n.scale b { width: 25%; height: 7px; border-radius: 3px }\n#all { color: var(--accent); font-size: 13px; gap: 5px; padding-block: 6px }\n#all:hover { color: white }\n#all svg { width: 15px }\n#top, #probabilities, #joint-errors, #joints { padding-inline: var(--pad); font-size: 14px }\n#top { display: grid; grid-template-rows: repeat(3, 1fr); flex: 1; padding-bottom: 17px }\n.prob, .measure { display: grid; grid-template-columns: 100px 1fr 56px; gap: 12px; align-items: center }\n.prob:first-child { color: var(--accent); font-weight: 600 }\n.prob:nth-child(2) { --bar: #688fe8 }\n.prob:nth-child(n+3) { --bar: #9886dd }\n.prob span:last-child, .measure span:last-child { text-align: right }\n.track { height: 8px; background: #26303e; border-radius: 8px; overflow: hidden }\n.track b { display: block; height: 100%; border-radius: inherit; background: var(--bar, var(--accent)) }\n.player { margin-top: var(--gap); gap: 25px; min-height: 84px; padding: 14px var(--pad) }\n.transport { gap: 10px }\n.transport button, dialog button { display: grid; place-items: center; width: 32px; height: 36px }\n.transport svg { width: 21px; height: 21px }\n#play { width: 44px; height: 44px; border-radius: 50%; color: #07191a; background: var(--accent) }\n#play:hover { background: #85f5da }\n.counter, .source { color: var(--muted); font-size: 13px }\n.counter { white-space: nowrap; word-spacing: 3px }\n#elapsed { color: var(--text) }\n#seek { appearance: none; height: 30px; flex: 1; min-width: 0; background: transparent; accent-color: var(--accent) }\n#seek::-webkit-slider-runnable-track { height: 5px; border-radius: 3px; background: linear-gradient(to right, var(--accent) var(--played), #34404f var(--played)) }\n#seek::-webkit-slider-thumb { appearance: none; width: 13px; height: 13px; border-radius: 50%; background: var(--accent); margin-top: -4px }\n#seek::-moz-range-track { height: 5px; border-radius: 3px; background: #34404f }\n#seek::-moz-range-progress { height: 5px; background: var(--accent) }\n#seek::-moz-range-thumb { border: 0; background: var(--accent) }\n#speed { padding: 0 28px 0 10px; height: 34px; text-align: center; background: #161d28 }\n.player .select i { right: 7px }\n.source { justify-content: space-between; margin-top: 15px; gap: 10px; flex-wrap: wrap; font-size: 12px }\n.source span { gap: 8px }\n.source svg { width: 15px }\n.source.mismatched { color: var(--warm) }\ndialog { padding: 0; width: min(465px, 94%); margin: auto }\ndialog::backdrop { background: #03070dc7 }\n#probabilities { padding-bottom: 20px }\n#probabilities .prob { min-height: 37px }\n\n.report { padding: var(--pad) }\nsection > .panel + .report, .tables, .tables + .report, #errors { margin-top: var(--gap) }\n#recordings { margin-top: 24px }\n#recordings h2 { font-size: 15px }\n.report h2 span { margin-left: auto; color: var(--muted); font-weight: 400; font-size: 13px }\n.report p { margin-top: 12px; line-height: 1.65; color: #b7c4d6 }\n.report .credit { font-size: 12px }\nsummary { margin-top: 16px; color: var(--accent); cursor: pointer }\n#joint-errors, #joints { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 13px 32px; padding: 20px 0 0 }\n.measure { grid-template-columns: 104px 1fr 64px; font-size: 13px }\n#joint-errors { --bar: var(--warm) }\n.estimate { padding: 0 var(--pad) 18px; color: var(--warm); gap: 16px; flex-wrap: wrap }\n.estimate strong { font-size: 25px; color: var(--accent); font-weight: 500 }\n.estimate .rejected { color: var(--warm) }\n.plots, .tables { display: grid; gap: var(--gap); grid-template-columns: 1fr 1fr }\n.plots { padding: var(--pad); border-top: 1px solid var(--line) }\nfigure { min-width: 0 }\nfigure canvas { height: 235px }\nfigcaption { margin-bottom: 10px }\ntable { border-collapse: collapse; width: 100%; margin-top: 16px; font-size: 13px }\ntd, th { border-bottom: 1px solid var(--line); text-align: right; padding: 10px 6px }\nth { color: var(--muted); font-size: 12px; font-weight: 500 }\nth:first-child { text-align: left; color: var(--text); font-size: 13px }\n#confusion { overflow-x: auto }\n#confusion table { white-space: nowrap }\n#confusion td, #confusion th { padding: 10px 12px }\n@media (min-width: 851px) and (max-height: 800px) {\n  :root { --gap: 14px }\n  header .wrap { height: 60px }\n  .heading { padding: 18px 0 }\n  .panel-head { min-height: 54px }\n  .player { min-height: 72px; padding-block: 11px }\n  .dashboard { grid-template-rows: 273px 170px }\n}\n@media (max-width: 1030px) {\n  :root { --gap: 14px; --pad: 16px }\n  .wrap { width: 94% }\n  .dashboard { grid-template-columns: 1fr 1fr }\n  .panel-head { min-height: 55px }\n  h2 { font-size: 15px; gap: 7px }\n  .prob { grid-template-columns: 92px 1fr 47px; font-size: 13px }\n  .player { gap: 18px }\n}\n@media (max-width: 850px) {\n  .wrap { width: min(94%, 660px) }\n  header .wrap { flex-wrap: wrap; height: auto; gap: 0; padding-top: 13px }\n  nav { width: 100%; order: 1; height: 50px; gap: 0; justify-content: space-between }\n  #replay, .plots, .tables { display: flex; flex-direction: column }\n  .dashboard { display: contents }\n  .pose { height: 460px }\n  .signal { order: 1; margin-top: var(--gap); height: 290px }\n  .posture { order: 2; margin-top: var(--gap); height: 178px }\n  #errors { order: 3 }\n  .player { position: sticky; z-index: 1; top: 6px; background: #121925; border-color: #354154; box-shadow: 0 3px 20px #0005 }\n  .heading { flex-wrap: wrap; padding: 20px 0 16px }\n  h1 { font-size: 27px }\n  .heading .select { max-width: 100% }\n}\n@media (max-width: 640px) {\n  :root { --pad: 14px; --gap: 12px }\n  .brand { font-size: 19px; gap: 8px }\n  .brand svg { width: 28px }\n  nav { font-size: 13px }\n  nav a { gap: 6px }\n  nav svg { width: 16px }\n  .heading { gap: 12px }\n  .heading .select, .heading select { width: 100% }\n  .pose { height: clamp(330px, 51svh, 430px) }\n  .legend { min-height: 43px; gap: 12px; font-size: 11px }\n  .legend .key { gap: 5px }\n  #model { font-size: 11px; padding-inline: 7px 23px }\n  .switch { gap: 7px; font-size: 12px }\n  .panel-head { gap: 5px }\n  .player { flex-wrap: wrap; gap: 0; padding: 5px 10px 10px; justify-content: space-between }\n  .player .select { margin: 0 }\n  #seek { order: -1; flex-basis: 100% }\n  .transport { gap: 0 }\n  #play { width: 36px; height: 36px }\n  .counter { font-size: 12px; word-spacing: 0 }\n  .source { gap: 6px; font-size: 11px }\n  .tables table { font-size: 12px }\n  #conditions, #by-action { overflow-x: auto }\n  td, th { padding-inline: 3px }\n  #joint-errors, #joints { grid-template-columns: 1fr }\n  #info { overflow-wrap: anywhere }\n}\n@media (max-width: 380px) {\n  .switch { font-size: 11px }\n  h2 { font-size: 14px; gap: 4px }\n  .panel-head h2 svg { width: 17px }\n  .prob { gap: 8px }\n  #speed { padding: 0 21px 0 6px }\n  .player .select i { right: 3px }\n  nav svg { display: none }\n}\n@media(max-width:500px){nav svg{display:none}nav a{gap:0}}\n</style>\n<style>\n.live-brand{color:var(--accent);font-size:24px}\n.live-page{max-width:1110px}\n.setup,.readouts,.actions,.steps{display:flex;gap:16px;flex-wrap:wrap}\n.setup{padding:24px;gap:24px;margin-bottom:20px;align-items:center}\n.setup>div{flex:1 1 310px;min-width:0}\n.live-page p{color:#aabbcc;margin:9px 0 14px;max-width:75ch}\n.live-page .btn,.live-page input{border-radius:8px;border:1px solid #37465a;display:inline-block;padding:10px 16px;color:var(--text);font-weight:550;background:#182331}\n.live-page .primary{background:var(--accent);border-color:var(--accent);color:#082a21}\n.live-page .btn:hover{filter:brightness(1.09)}\n.live-page input{background:#090d13;max-width:100%;width:170px}\n.live-page code{display:block;background:#090d13;border-radius:7px;overflow-wrap:anywhere;padding:12px;margin-top:12px;color:var(--accent);user-select:all}\n.live-page .readouts>div{flex:1 1 140px;padding:18px 22px;color:var(--muted)}\n.live-page strong{color:var(--text);font-size:30px;display:block;font-weight:550;letter-spacing:-1px}\n.live-page .panel-head{flex-wrap:wrap;padding:16px 20px}\n.live-page .chart{margin:16px 0}\n.live-page canvas{display:block;width:100%;height:250px}\n.live-page .actions{gap:10px;align-items:center}\n.live-page .actions output{color:var(--muted)}\n.live-page #state[data-off]{background:#1c2430;color:#b7c4d4;border-color:#354254}\n.live-page #state[data-off]::before{background:#8a99ac}\n.live-page .test{padding:22px}\n.live-page .test h2{justify-content:space-between;flex-wrap:wrap}\n.live-page .steps{margin:16px 0;gap:10px}\n.steps span{flex:1;padding:10px 14px;border:1px solid var(--line);border-radius:8px;color:var(--muted);min-width:92px}\n.steps .active{border-color:var(--accent);color:var(--accent)}\n.steps b{display:block;font-size:15px}\n#motion{color:var(--accent);font-size:16px}\n#prompt{color:#ffca89}\n#setup-msg:empty{display:none}\n#setup-msg{color:#ffbd72}\n@media(max-width:600px){.live-page .readouts{gap:8px}.live-page .readouts>div{padding:11px;flex-basis:42%}.live-page .readouts strong{font-size:23px}.live-page .setup{padding:16px}.live-page canvas{height:195px}.live-page .btn{padding:9px 12px}.live-page .chart .panel-head{gap:10px}}\n</style>\n</head>\n<body data-receiver>\n<header><div class="wrap"><a class="brand" href="/"><span class="live-brand">∿</span> Waveform</a>\n<nav aria-label="Views"><a href="/" aria-current="page">Live</a></nav>\n<a class="repo" href="https://github.com/imayankss/Wi-Fi-based-Human-Sensing-">GitHub</a></div></header>\n<main class="wrap live-page">\n<div class="heading"><h1>Live Wi-Fi</h1><span class="badge" id="state" data-off role="status">Disconnected</span></div>\n<section class="panel setup" id="setup">\n<div><h2>1. Start the Mac receiver</h2>\n<p>Download the helper, then run this command in Terminal. A local dashboard opens automatically. Keep Terminal open during the session.</p>\n<a id="download" class="btn primary" href="WaveformMac.py" download="WaveformMac-v2.py">Download Mac helper</a>\n<code>python3 ~/Downloads/WaveformMac-v2.py</code></div>\n<div><h2>2. Pair this tab <small>Optional</small></h2>\n<p>Enter the full code from Terminal to view your Mac’s signal here. Allow local network access if prompted. If your browser blocks it, open the local address printed in Terminal.</p>\n<form class="actions" id="connect"><input id="code" aria-label="Pairing code" autocomplete="off" placeholder="Pairing code" required><button class="btn">Connect</button></form>\n<p id="setup-msg" role="alert"></p></div>\n</section>\n<div class="readouts">\n<div class="panel">Signal · dBm<strong id="rssi">—</strong></div>\n<div class="panel">Noise · dBm<strong id="noise">—</strong></div>\n<div class="panel">Signal to noise · dB<strong id="snr">—</strong></div>\n<div class="panel">10 s variation · dB<strong id="variation">—</strong></div>\n</div>\n<section class="panel chart">\n<div class="panel-head"><h2>Last 60 seconds</h2><div class="actions"><output id="count">Waiting for receiver</output><button class="btn" id="csv" disabled>Save CSV</button><button id="stop" class="btn" disabled>Disconnect</button></div></div>\n<canvas id="plot" aria-label="Live signal strength and noise over the past minute"></canvas>\n<div class="legend"><span class="key">Signal</span><span class="key ref">Noise</span><span id="last"></span></div>\n</section>\n<section class="test panel">\n<h2>Movement experiment <span id="motion">Waiting for signal</span></h2>\n<p>Keep the Mac and router fixed. Stay still for the first trial, then walk across the Wi-Fi path. Repeat both trials to check the result. Each lasts 10 seconds after a 3-second countdown.</p>\n<div class="steps" id="steps"></div>\n<div class="actions"><button type="button" class="btn primary" id="begin" disabled>Start calibration</button><button class="btn" id="reset" disabled>Reset</button><output id="prompt" role="status"></output></div>\n</section>\n<p>Source · macOS CoreWLAN on your current Wi-Fi connection. Readings can repeat or change because of interference. This experiment compares signal variation and cannot establish presence, posture, joint positions or breathing. The other tabs use recorded data.</p>\n<p>Readings stay on this Mac. The CSV contains up to one hour of samples. Stop the receiver with Control-C in Terminal.</p>\n</main>\n<script>// Compare local RSSI variation against two labeled trials, then check a fresh pair.\nfunction spread(points) {\n  if (points.length < 14 || points.at(-1).time - points[0].time < 8500 ||\n      points.some((p,i)=> !Number.isFinite(p.rssi) || (i && (p.time <= points[i-1].time || p.time-points[i-1].time>1500)))) return null;\n  const mean=points.reduce((sum,p)=>sum+p.rssi,0)/points.length;\n  return Math.sqrt(points.reduce((sum,p)=>sum+(p.rssi-mean)**2,0)/points.length);\n}\nfunction calibrate(trials) {\n  const [quiet,walk,checkQuiet,checkWalk]=trials.map(spread);\n  if ([quiet,walk,checkQuiet,checkWalk].some(x=>x==null))\n    return {reason:\'Too few timely samples. Keep this tab visible during the test.\'};\n  if (walk-quiet<0.75) return {reason:\'Walking did not increase variation enough. Reposition the Mac or repeat later.\'};\n  const threshold=(quiet+walk)/2;\n  if (checkQuiet>=threshold || checkWalk<=threshold)\n    return {reason:\'The second pair did not confirm the first. Movement estimates are disabled.\'};\n  return {threshold};\n}\nfunction decide(profile,points) {\n  const value=spread(points);\n  if(value==null) return \'Insufficient samples\';\n  if(value===0) return \'Unchanged readings\';\n  if(profile?.threshold==null) return \'Uncalibrated\';\n  return value>profile.threshold ? \'Walking-like variation\' : \'Still-like variation\';\n}\nif(typeof module!==\'undefined\') module.exports={spread,calibrate,decide};\n</script>\n<script>\'use strict\';\nconst el=id=>document.getElementById(id);\nconst local=document.body.hasAttribute(\'data-receiver\') && location.hostname===\'127.0.0.1\';\nconst names=[\'Still\',\'Walk\',\'Still check\',\'Walk check\'];\nlet rows=[], trials=[], profile=null, running=false, start=0, connected=false, generation=0;\nconst signed=n=>n==null?\'—\':String(n).replace(\'-\',\'−\');\nconst recent=ms=>rows.filter(p=>p.time>rows.at(-1).time-ms);\n\nfunction plot(){\n  const canvas=el(\'plot\'), w=canvas.clientWidth, h=canvas.clientHeight;\n  const scale=devicePixelRatio||1;\n  canvas.width=w*scale; canvas.height=h*scale;\n  const c=canvas.getContext(\'2d\');\n  c.scale(scale,scale);\n  const end=rows.at(-1)?.time||Date.now();\n  const samples=recent(60000);\n  const x=t=>46+(1+(t-end)/60000)*(w-72);\n  const y=v=>12+(-v-10)/115*(h-45);\n  c.textAlign=\'right\';c.font=\'12px system-ui\';c.fillStyle=\'#a7b5cb\';\n  for(let db=-20;db>=-120;db-=20){\n    c.fillText(signed(db),36,y(db)+4);\n    c.strokeStyle=\'#273241\'; c.beginPath();c.moveTo(46,y(db));c.lineTo(w-26,y(db));c.stroke();\n  }\n  c.textAlign=\'center\';\n  for(let sec=-60;sec<=0;sec+=w<500?20:10)\n    c.fillText(sec===0?\'Now\':sec+\'s\',x(end+sec*1000),h-10);\n  for(const [key,color] of [[\'noise\',\'#ffb571\'],[\'rssi\',\'#51e6c2\']]){\n    c.strokeStyle=c.fillStyle=color;c.lineWidth=2;c.beginPath();\n    let prev=null;\n    for(const p of samples){\n      if(p[key]==null){prev=null;continue;}\n      if(!prev||p.time-prev.time>1500)c.moveTo(x(p.time),y(p[key]));\n      else c.lineTo(x(p.time),y(p[key]));\n      prev=p;\n    }\n    c.stroke();\n    if(prev){c.beginPath();c.arc(x(prev.time),y(prev[key]),3,0,Math.PI*2);c.fill();}\n  }\n  if(!samples.length){\n    c.fillStyle=\'#b6c3d6\';c.font=\'14px system-ui\';\n    c.fillText(\'Waiting for Wi-Fi samples\',w/2+7,h/2-10);\n  }\n}\n\nfunction steps(){\n  el(\'steps\').replaceChildren(...names.map((name,i)=>{\n    const span=document.createElement(\'span\');\n    span.textContent=(i+1)+\' · \'+name;\n    const label=document.createElement(\'b\');\n    const value=trials[i]&&spread(trials[i]);\n    label.textContent=value==null?\'—\':value.toFixed(2)+\' dB\';\n    span.append(label);\n    if(running&&i===trials.length)span.className=\'active\';\n    return span;\n  }));\n}\nfunction reset(){\n  trials=[];running=false;profile=null;\n  el(\'reset\').disabled=true;el(\'begin\').disabled=!connected;\n  el(\'begin\').textContent=\'Start calibration\';el(\'prompt\').textContent=\'\';\n  el(\'motion\').textContent=connected?\'Uncalibrated\':\'Waiting for signal\';\n  steps();\n}\nfunction tick(p){\n  const window=recent(10000);\n  const value=spread(window);\n  el(\'variation\').textContent=value==null?\'—\':value.toFixed(2);\n  if(!running){\n    el(\'motion\').textContent=profile?.reason?\'Inconclusive\':decide(profile,window);\n    return;\n  }\n  const label=names[trials.length];\n  const elapsed=p.time-start;\n  el(\'motion\').textContent=\'Calibrating\';\n  if(elapsed<0){\n    el(\'prompt\').textContent=label+\' · Get ready in \'+Math.ceil(-elapsed/1000)+\' s\';\n  }else if(elapsed<10000){\n    el(\'prompt\').textContent=label+\' · \'+Math.ceil((10000-elapsed)/1000)+\' s left\';\n  }else{\n    trials.push(rows.filter(r=>r.time>=start&&r.time<start+10000));\n    if(trials.length===4){\n      running=false;profile=calibrate(trials);\n      el(\'begin\').disabled=false;el(\'begin\').textContent=\'Repeat test\';\n      el(\'prompt\').textContent=profile.reason||\'Check passed. Threshold \'+profile.threshold.toFixed(2)+\' dB. Compare the next 10 seconds.\';\n      el(\'motion\').textContent=profile.reason?\'Inconclusive\':decide(profile,window);\n    }else{\n      start=p.time+3000;\n      el(\'prompt\').textContent=names[trials.length]+\' · Get ready in 3 s\';\n    }\n    steps();\n  }\n}\nfunction show(sample){\n  connected=true;el(\'state\').textContent=\'Connected\';delete el(\'state\').dataset.off;\n  el(\'setup\').hidden=true;\n  el(\'csv\').disabled=el(\'stop\').disabled=false;\n  el(\'begin\').disabled=running;\n  rows.push(sample);\n  while(rows[0].time<sample.time-3600000)rows.shift();\n  el(\'rssi\').textContent=signed(sample.rssi);\n  el(\'noise\').textContent=signed(sample.noise);\n  el(\'snr\').textContent=sample.noise==null?\'—\':sample.rssi-sample.noise;\n  el(\'last\').textContent=new Date(sample.time).toLocaleTimeString();\n  el(\'count\').textContent=rows.length.toLocaleString()+\' samples\';\n  tick(sample);plot();\n}\nfunction disconnect(reason){\n  generation++;connected=false;reset();\n  el(\'state\').textContent=\'Disconnected\';el(\'state\').dataset.off=\'\';\n  el(\'stop\').disabled=true;\n  for(const id of [\'rssi\',\'noise\',\'snr\',\'variation\'])el(id).textContent=\'—\';\n  el(\'count\').textContent=rows.length?\'Paused · Last available minute\':\'Waiting for receiver\';\n  el(\'setup\').hidden=false;el(\'setup-msg\').textContent=reason;\n  el(\'connect\').querySelector(\'button\').disabled=false;\n}\nasync function connect(){\n  const session=++generation;\n  // A plain code is compatible with receivers on the original port.\n  const pairing=el(\'code\').value.trim().match(/^(?:(\\d{4,5})-)?([a-f0-9]{12})$/i);\n  const port=Number(pairing?.[1] || 8765);\n  if(!local && (!pairing || port<1024 || port>65535)){\n    return disconnect(\'Paste the full pairing code printed in Terminal, including any port prefix.\');\n  }\n  const base=local?location.origin:\'http://127.0.0.1:\'+port;\n  const headers=local?{}:{Authorization:\'Bearer \'+pairing[2]};\n  el(\'code\').value=\'\';\n  el(\'connect\').querySelector(\'button\').disabled=true;\n  el(\'state\').textContent=\'Connecting\';el(\'setup-msg\').textContent=\'\';\n  let first=true;\n  async function poll(){\n    if(session!==generation)return;\n    const before=performance.now();\n    const controller=new AbortController();\n    const timeout=setTimeout(()=>controller.abort(),first?20000:3500);\n    try{\n      const response=await fetch(base+\'/sample\',{headers,cache:\'no-store\',credentials:\'omit\',\n        redirect:\'error\',referrerPolicy:\'no-referrer\',signal:controller.signal});\n      const p=await response.json();\n      if(session!==generation)return;\n      if(!response.ok)return disconnect(p.error||\'Receiver unavailable.\');\n      if(!Number.isFinite(p.time)||!Number.isFinite(p.rssi)||p.rssi>=0||p.rssi< -125||\n         !(p.noise===null||Number.isFinite(p.noise)))return disconnect(\'Invalid sample from receiver.\');\n      if(first){rows=[];first=false;}\n      if(rows.length&&p.time<=rows.at(-1).time)return disconnect(\'Clock changed. Reconnect to restart the session.\');\n      show(p);\n      setTimeout(poll,Math.max(0,500-(performance.now()-before)));\n    }catch{\n      if(session===generation)disconnect(\'Cannot reach the receiver. Check Terminal and open the local dashboard on the same Mac.\');\n    }finally{clearTimeout(timeout);}\n  }\n  await poll();\n}\nel(\'connect\').onsubmit=e=>{e.preventDefault();connect();};\nel(\'stop\').onclick=()=>disconnect(\'Disconnected. Reconnecting starts a new session. Save any data you need first.\');\nel(\'begin\').onclick=()=>{\n  reset();running=true;start=rows.at(-1).time+3000;steps();\n  el(\'prompt\').textContent=\'Still · Get ready in 3 s\';\n  el(\'reset\').disabled=false;el(\'begin\').disabled=true;\n};\nel(\'reset\').onclick=reset;\nel(\'csv\').onclick=()=>{\n  const csv=[\'time_ms,rssi_dbm,noise_dbm\',...rows.map(p=>[p.time,p.rssi,p.noise].join(\',\'))].join(\'\\n\');\n  const a=document.createElement(\'a\');\n  a.download=\'waveform-\'+Date.now()+\'.csv\';\n  a.href=URL.createObjectURL(new Blob([csv],{type:\'text/csv\'}));\n  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);\n};\nwindow.addEventListener(\'resize\',plot);\nsteps();plot();\nif(local){\n  el(\'setup\').hidden=true;\n  el(\'setup\').firstElementChild.hidden=true;\n  el(\'code\').required=false;el(\'code\').hidden=true;\n  el(\'connect\').querySelector(\'button\').textContent=\'Reconnect\';\n  const parent=el(\'connect\').parentElement;\n  parent.querySelector(\'h2\').textContent=\'Local receiver\';\n  parent.querySelector(\'p\').textContent=\'Keep Terminal open and check your Wi-Fi connection.\';\n  connect();\n}\n</script>\n</body>\n</html>\n'  # The standalone download embeds the local UI here.
PORT = 8765


def clean(rssi, noise):
    if not -125 <= rssi < 0:
        raise ValueError("Wi-Fi signal unavailable. Check that Wi-Fi is connected.")
    return {"rssi": rssi, "noise": noise if -125 <= noise < 0 else None}


class Receiver:
    """Use only the public CoreWLAN measurements on the default interface."""

    def __init__(self):
        if sys.platform != "darwin":
            raise RuntimeError(
                "This receiver needs macOS with an active Wi-Fi connection."
            )
        self.framework = ct.CDLL(
            "/System/Library/Frameworks/CoreWLAN.framework/CoreWLAN"
        )
        objc = ct.CDLL("/usr/lib/libobjc.A.dylib")
        self.objc = objc
        ptr = ct.c_void_p
        for name, result, args in [
            ("objc_getClass", ptr, [ct.c_char_p]),
            ("sel_registerName", ptr, [ct.c_char_p]),
            ("objc_autoreleasePoolPush", ptr, []),
            ("objc_autoreleasePoolPop", None, [ptr]),
        ]:
            fn = getattr(objc, name)
            fn.restype = result
            fn.argtypes = args
        self.client_class = objc.objc_getClass(b"CWWiFiClient")
        if not self.client_class:
            raise RuntimeError("macOS could not load CWWiFiClient.")
        # Use the correct return ABI for each no-argument Objective-C method.
        self.obj = ct.CFUNCTYPE(ptr, ptr, ptr)(("objc_msgSend", objc))
        self.integer = ct.CFUNCTYPE(ct.c_long, ptr, ptr)(("objc_msgSend", objc))
        self.selectors = {
            name: objc.sel_registerName(name.encode())
            for name in (
                "sharedWiFiClient",
                "interface",
                "rssiValue",
                "noiseMeasurement",
            )
        }

    def __call__(self):
        pool = self.objc.objc_autoreleasePoolPush()
        try:
            s = self.selectors
            client = self.obj(self.client_class, s["sharedWiFiClient"])
            interface = self.obj(client, s["interface"])
            if not interface:
                raise ValueError("No Wi-Fi interface. Enable Wi-Fi and join a network.")
            return clean(
                self.integer(interface, s["rssiValue"]),
                self.integer(interface, s["noiseMeasurement"]),
            )
        finally:
            self.objc.objc_autoreleasePoolPop(pool)


def make_handler(read, code, page):
    class Handler(BaseHTTPRequestHandler):
        timeout = 3

        def log_message(self, *args):
            pass

        def reply(
            self, status, data=None, content_type="application/json", origin=None
        ):
            payload = (
                b""
                if data is None
                else (
                    data if content_type.startswith("text") else json.dumps(data)
                ).encode()
            )
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            if origin:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Access-Control-Allow-Headers", "Authorization")
                self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
                self.send_header("Access-Control-Allow-Private-Network", "true")
                self.send_header("Vary", "Origin")
            self.end_headers()
            if payload:
                self.wfile.write(payload)

        def do_GET(self):
            host = "127.0.0.1:" + str(self.server.server_port)
            if self.headers.get("Host") != host:
                return self.reply(403)
            origin = self.headers.get("Origin")
            remote = origin and origin != "http://" + host
            if (
                remote
                and origin not in {"http://127.0.0.1:3000", "http://localhost:3000"}
                and not re.fullmatch(
                    r"https://[a-z0-9-]+--3000--preview\.chatgpt\.site", origin
                )
            ):
                return self.reply(403)
            if (
                self.path != "/"
                and not origin
                and self.headers.get("Sec-Fetch-Site") == "cross-site"
            ):
                return self.reply(403)
            if self.path == "/" and not remote:
                return self.reply(200, page, "text/html; charset=utf-8")
            if self.path != "/sample":
                return self.reply(404)
            if self.command == "OPTIONS":
                return self.reply(204, origin=origin)
            if remote and not secrets.compare_digest(
                self.headers.get("Authorization", "").encode(),
                b"Bearer " + code.encode(),
            ):
                return self.reply(
                    401,
                    {"error": "Incorrect pairing code. Check Terminal."},
                    origin=origin,
                )
            try:
                reading = read()
                self.reply(
                    200, dict(reading, time=round(time.time() * 1000)), origin=origin
                )
            except ValueError as error:
                self.reply(503, {"error": str(error)}, origin=origin)

        do_OPTIONS = do_GET

    return Handler


def open_server(handler, port=PORT):
    """Keep the default when available. Let the OS allocate the fallback atomically."""
    try:
        return HTTPServer(("127.0.0.1", port), handler)
    except OSError as exc:
        if exc.errno != errno.EADDRINUSE:
            raise
        return HTTPServer(("127.0.0.1", 0), handler)


def pairing_code(port, code):
    return code if port == PORT else f"{port}-{code}"


def main():
    if PAGE is None:
        raise RuntimeError(
            "Run web/WaveformMac.py from the project or download the helper on the Live page."
        )
    receiver = Receiver()
    code = secrets.token_hex(6)
    with open_server(make_handler(receiver, code, PAGE)) as server:
        port = server.server_port
        if port != PORT:
            print(f"Port {PORT} is busy. Using port {port} for this session.")
        address = "http://127.0.0.1:" + str(port) + "/"
        print("Local dashboard", address)
        print(
            "Optional pairing code for the hosted Live page", pairing_code(port, code)
        )
        print(
            "Keep Terminal open. Press Control-C to stop. No readings are saved by the helper."
        )
        webbrowser.open(address)
        server.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Receiver stopped.")
    except (OSError, RuntimeError) as error:
        sys.exit(str(error))
