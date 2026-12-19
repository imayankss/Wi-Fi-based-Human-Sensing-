'use strict';
const $ = id => document.getElementById(id);
const icons = {
  replay: 'M4 5v5h5M4 10a8.5 8.5 0 1 1 1 7M11 9l5 3-5 3z',
  wave: 'M2 12h4l3-8 5 16 3-8h5',
  chart: 'M4 3v17h17M9 15v-5m5 5V5m5 10v-3',
  stack: 'M2 8l10-5 10 5-10 5zM2 12l10 5 10-5M2 16l10 5 10-5',
  clock: 'M21 12a9 9 0 1 0-18 0 9 9 0 1 0 18 0M12 7v5l3 2',
  pose: 'M3 8V4h4m10 0h4v4M3 16v4h4m10 0h4v-4M14 7a2 2 0 1 0-4 0 2 2 0 0 0 4 0M7 10l5 1 5-1m-5 1v4m-3 4 3-4 3 4',
  signal: 'M3 10v4m4-8v12m5-15v18m5-13v8m4-6v4',
  probability: 'M4 6h16M4 12h12M4 18h7',
  down: 'M6 9l6 6 6-6',
  arrow: 'M4 12h16m-6-6 6 6-6 6',
  external: 'M6 18 18 6M7 6h11v11',
  previous: 'M5 5v14m13-14L8 12l10 7z',
  next: 'M19 5v14M6 5l10 7-10 7z',
  play: 'M7 5v14l12-7z',
  pause: 'M6 5h3v14H6zm9 0h3v14h-3z',
  close: 'M5 5l14 14M5 19 19 5',
};
function icon(node, name) {
  const fill = ['previous', 'next', 'play', 'pause'].includes(name) ? 'currentColor' : 'none';
  node.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true" fill="${fill}" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"><path d="${icons[name]}"/></svg>`;
}
document.querySelectorAll('[data-icon]').forEach(node => icon(node, node.dataset.icon));

const fmt = n => n == null ? '—' : n.toFixed(1);
const pct = n => n == null ? '—' : `${fmt(n * 100)}%`;
const mint = '#51e6c2', amber = '#ffb571';
const palette = ['#170e34','#271456','#3a208d','#4744c9','#337ada','#0fb7ce','#2ddfb5','#b7ed78','#ffe368','#ffc952','#ffaf42'];
document.querySelector('.scale b').style.background = `linear-gradient(to right,${palette.join(',')})`;
const jointNames = ['Nose', 'L eye', 'R eye', 'L ear', 'R ear', 'L shoulder', 'R shoulder',
  'L elbow', 'R elbow', 'L wrist', 'R wrist', 'L hip', 'R hip', 'L knee', 'R knee', 'L ankle', 'R ankle'];
const limbs = [[3,1],[1,0],[0,2],[2,4],[1,2],[5,6],[5,7],[6,8],[7,9],[8,10],
  [5,11],[6,12],[11,12],[11,13],[12,14],[13,15],[14,16]];

function surface(id) {
  const canvas = $(id), w = canvas.clientWidth, h = canvas.clientHeight;
  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.round(w * dpr);
  canvas.height = Math.round(h * dpr);
  const ctx = canvas.getContext('2d');
  ctx.scale(dpr, dpr);
  ctx.font = '11px ui-monospace, monospace';
  ctx.textBaseline = 'middle';
  ctx.fillStyle = '#9eacc0';
  ctx.strokeStyle = '#273141';
  return {ctx, w, h};
}

function line(ctx, a, b) {
  ctx.moveTo(...a);
  ctx.lineTo(...b);
}

function skeleton(ctx, points, color, scale, reference = false) {
  const size = Math.max(.68, Math.min(1.3, scale));
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = size * (reference ? 2 : 3);
  ctx.shadowBlur = reference ? 4 : 10;
  ctx.shadowColor = color;
  ctx.lineCap = 'round';
  if (reference) ctx.setLineDash([5, 5]);
  ctx.beginPath();
  for (const [i, j] of limbs) {
    if (points[i] && points[j]) line(ctx, points[i], points[j]);
  }
  if (points[0] && points[5] && points[6]) {
    const neck = points[5].map((v,i) => (v + points[6][i]) / 2);
    line(ctx, points[0], neck);
  }
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.shadowBlur = 0;
  if (!reference) {
    // A faint circular guide around the five facial landmarks helps read the head.
    const center = points[3].map((v,k) => (v + points[4][k]) / 2);
    const radius = Math.min(size * 26, Math.max(size * 13, ...points.slice(0,5).map(([x,y]) =>
      Math.hypot(x-center[0], y-center[1]) + 3)));
    ctx.beginPath();
    ctx.arc(...center, radius, 0, Math.PI*2);
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = color + 'ba';
    ctx.stroke();
    ctx.strokeStyle = color;
  }
  points.forEach((p, i) => {
    if (!p) return;
    const r = size * (i < 5 ? 3 : 5) * (reference ? .85 : 1);
    ctx.beginPath();
    ctx.arc(...p, r + 4, 0, Math.PI * 2);
    ctx.fillStyle = color + '24';
    ctx.fill();
    ctx.beginPath();
    ctx.arc(...p, r, 0, Math.PI * 2);
    ctx.fillStyle = reference ? '#151a23' : '#d9fff6';
    ctx.fill();
    ctx.lineWidth = 2 * size;
    ctx.stroke();
  });
  ctx.restore();
}

function drawPose(bounds, pose, reference) {
  const {ctx, w, h} = surface('pose');
  const [xmin, ymin, xmax, ymax] = bounds;
  const scale = Math.min((w - 64) / (xmax - xmin), (h - 40) / (ymax - ymin));
  const x0 = (w - scale * (xmax + xmin)) / 2;
  const y0 = (h - scale * (ymax + ymin)) / 2;
  const project = ([x,y]) => [x0 + x * scale, y0 + y * scale];
  const dx = w / Math.round(w / 18), dy = h / Math.round(h / 18);
  ctx.fillStyle = '#324151';
  for (let x = dx; x < w - 1; x += dx) {
    for (let y = dy; y < h - 1; y += dy) ctx.fillRect(x, y, 1.2, 1.2);
  }
  ctx.strokeStyle = '#38485b';
  ctx.fillStyle = '#8091a9';
  ctx.font = '10px ui-monospace, monospace';
  ctx.beginPath();
  for (const x of [16, w-16]) {
    for (const y of [15,h-15]) {
      line(ctx, [x,y], [x + (x < w/2 ? 10 : -10),y]);
      line(ctx, [x,y], [x,y + (y < h/2 ? 10 : -10)]);
    }
  }
  const step = [10,20,25,50,100,200,250,500,1000].find(n => scale * n >= 72) || 2000;
  for (let x = x0 % (scale * step); x < w; x += scale * step) {
    if (x < 45 || x > w - 45) continue;
    ctx.textAlign = 'center';
    ctx.fillText(Math.round((x - x0) / scale), x, h - 15);
    line(ctx, [x,h], [x,h-5]);
    line(ctx, [x,0], [x,5]);
  }
  for (let y = y0 % (scale * step); y < h; y += scale * step) {
    if (y < 35 || y > h - 35) continue;
    ctx.textAlign = 'left';
    ctx.fillText(Math.round((y - y0) / scale), 11, y);
    line(ctx, [0,y], [5,y]);
    line(ctx, [w,y], [w-5,y]);
  }
  ctx.stroke();
  if (reference) skeleton(ctx, reference.map(p => p[2] >= .3 ? project(p) : null), amber, h/400, true);
  skeleton(ctx, pose.map(project), mint, h/400);
}

// One cell per measured bin, with the same color scale across all frames.
const swatches = palette.map(c => [1,3,5].map(i => parseInt(c.slice(i,i+2),16)));
const lut = Array.from({length: 256}, (_, value) => {
  const idx = value * (swatches.length - 1) / 255, lo = Math.floor(idx);
  const rgb = swatches[lo].map((c,k) => c + (idx-lo) * (swatches[Math.ceil(idx)][k] - c));
  return [...rgb, 255];
});
const heatSource = document.createElement('canvas');
function drawHeat(heat) {
  const {ctx,w,h} = surface('heat');
  const rows = heat.length, cols = heat[0].length;
  heatSource.width = cols;
  heatSource.height = rows;
  const src = heatSource.getContext('2d');
  const pixels = src.createImageData(cols, rows);
  heat.forEach((row, j) => row.forEach((v,i) => pixels.data.set(lut[v], 4 * (j*cols + i))));
  src.putImageData(pixels, 0, 0);
  const left = 48, top = 5, width = w - left - 8, height = h - 34;
  ctx.save();
  ctx.beginPath();
  ctx.roundRect(left, top, width, height, 5);
  ctx.clip();
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(heatSource, left, top, width, height);
  ctx.fillStyle = '#050c2238';
  for (let i = 1; i < cols; i++) ctx.fillRect(left + width*i/cols, top, 1, height);
  for (let j = 1; j < rows; j++) ctx.fillRect(left, top + height*j/rows, width, .6);
  ctx.restore();
  ctx.textAlign = 'right';
  for (let i = 0; i <= 4; i++) {
    const j = Math.round((rows-1) * i / 4);
    ctx.fillText(j+1, left-9, top + (j+.5)*height/rows);
  }
  ctx.textAlign = 'center';
  ctx.save();
  ctx.translate(10, top+height/2);
  ctx.rotate(-Math.PI/2);
  ctx.font = '12px Arial, sans-serif';
  ctx.fillText('Subcarrier', 0, 0);
  ctx.restore();
  ['−1 s','−0.75','−0.50','−0.25','0 s'].forEach((text,i) => {
    ctx.textAlign = i === 0 ? 'left' : i === 4 ? 'right' : 'center';
    ctx.fillText(text, left + width*i/4, h-11);
  });
}

function bar(name, amount, label, className = 'measure') {
  const row = document.createElement('div');
  row.className = className;
  row.innerHTML = '<span></span><div class="track"><b></b></div><span></span>';
  row.firstChild.textContent = name;
  row.querySelector('b').style.width = `${100 * (amount || 0)}%`;
  row.lastChild.textContent = label;
  return row;
}

function showErrors(pose, frame) {
  const visible = frame.reference.filter(p => p[2] >= .3);
  const span = k => Math.max(...visible.map(p=>p[k])) - Math.min(...visible.map(p=>p[k]));
  const tolerance = .1 * Math.hypot(span(0),span(1));
  const errors = frame.reference.map(([x,y,c],i) =>
    c >= .3 ? Math.hypot(pose[i][0]-x,pose[i][1]-y) : null);
  const valid = errors.filter(e => e != null);
  const pck = valid.filter(e => e <= tolerance).length / valid.length;
  $('actual-label').textContent = `Reference · ${replay.labels[frame.label]}`;
  $('pose-score').textContent = visible.length >= 6 && tolerance > 0
    ? `PCK@0.10 is ${pct(pck)} within ${fmt(tolerance)} px of the reference. Showing ${valid.length} visible joints.`
    : 'Insufficient reference points. PCK unavailable.';
  const max = Math.max(1, ...valid);
  $('joint-errors').replaceChildren(...errors.map((e,i) =>
    bar(jointNames[i], e/max, e == null ? '—' : `${fmt(e)} px`)));
}

let replay, clip, cursor = 0, animationId;
const play = $('play'), seek = $('seek'), speed = $('speed');
const timeCode = ms => `${String(Math.floor(ms/60000)).padStart(2,'0')}:${(ms/1000%60).toFixed(1).padStart(4,'0')}`;

function drawFrame(index) {
  cursor = Math.min(+seek.max, Math.max(0, index));
  const frame = clip.frames[cursor];
  const mismatch = $('mismatch').checked;
  const input = mismatch ? frame.mismatch : frame.actual;
  const reveal = $('reference').checked;
  seek.value = cursor;
  seek.style.setProperty('--played', `${100 * cursor / (+seek.max || 1)}%`);
  $('previous').disabled = cursor === 0;
  $('next').disabled = cursor === +seek.max;
  $('elapsed').textContent = timeCode(frame.time - clip.frames[0].time);
  seek.setAttribute('aria-valuetext', `${$('elapsed').textContent} · Frame ${cursor+1}`);
  document.querySelector('.source').classList.toggle('mismatched', mismatch);
  const utc = timestamp => new Date(timestamp).toISOString().slice(11,23);
  const source = input?.time ?? frame.time;
  $('timestamp').dateTime = new Date(source).toISOString();
  $('timestamp').textContent = `${utc(source)} UTC`;
  $('info').textContent = mismatch ? `Mismatched input · Target ${utc(frame.time)} UTC`
    : `${clip.project} · Frame ${cursor+1} of ${clip.frames.length}`;
  $('pose').hidden = $('heat').hidden = $('all').disabled = !input;
  $('missing').hidden = $('missing-heat').hidden = Boolean(input);
  $('reference-key').hidden = $('errors').hidden = !input || !reveal || !frame.reference;
  $('top').replaceChildren();
  if (!input) {
    $('top').textContent = 'No probabilities available';
    return;
  }
  const best = input.prob.indexOf(Math.max(...input.prob));
  const pose = $('model').value === 'template' ? replay.templates[best] : input.pose;
  drawHeat(input.heat);
  drawPose(clip.bounds, pose, reveal ? frame.reference : null);
  if (reveal && frame.reference) showErrors(pose, frame);
  const ranked = input.prob.map((p,i) => [replay.labels[i],p]).sort((a,b) => b[1]-a[1]);
  const prob = ([label,p]) => bar(label, p, pct(p), 'prob');
  $('top').replaceChildren(...ranked.slice(0,3).map(prob));
  $('probabilities').replaceChildren(...ranked.map(prob));
}

function pause() {
  cancelAnimationFrame(animationId);
  animationId = null;
  play.setAttribute('aria-label', 'Play');
  icon(play, 'play');
}
function start() {
  if (cursor === +seek.max) drawFrame(0);
  play.setAttribute('aria-label', 'Pause');
  icon(play, 'pause');
  const wallStart = performance.now(), sourceStart = clip.frames[cursor].time;
  function tick(now) {
    const sourceNow = sourceStart + (now - wallStart) * +speed.value;
    let next = cursor;
    while (clip.frames[next+1]?.time <= sourceNow) next++;
    if (next !== cursor) drawFrame(next);
    if (cursor < +seek.max) animationId = requestAnimationFrame(tick);
    else pause();
  }
  animationId = requestAnimationFrame(tick);
}
function openClip() {
  pause();
  clip = replay.clips[$('session').selectedIndex];
  $('reference').checked = $('mismatch').checked = false;
  seek.max = clip.frames.length - 1;
  $('duration').textContent = timeCode(clip.frames.at(-1).time - clip.frames[0].time);
  drawFrame(0);
}
function step(index) {
  pause();
  drawFrame(index);
}
play.onclick = () => animationId ? pause() : start();
$('previous').onclick = () => step(cursor-1);
$('next').onclick = () => step(cursor+1);
seek.oninput = () => step(+seek.value);
speed.onchange = () => { if (animationId) { pause(); start(); } };
$('session').onchange = openClip;
$('reference').onchange = $('mismatch').onchange = $('model').onchange = () => drawFrame(cursor);
$('all').onclick = () => { pause(); $('classes').showModal(); };
document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });

function plot(id, values, ticks, min, color) {
  const {ctx,w,h} = surface(id);
  if (!values?.length) {
    ctx.fillText('No usable signal', 8, 20);
    return;
  }
  const width = w - 72, height = h - 44;
  const x = t => 38 + t*width, y = v => 14 + height * (1-v)/(1-min);
  ctx.beginPath();
  ctx.textAlign = 'right';
  for (let i = 0; i <= 4; i++) {
    const v = min + i*(1-min)/4;
    line(ctx,[x(0),y(v)],[x(1),y(v)]);
    ctx.fillText(v, x(0)-7,y(v));
  }
  ctx.stroke();
  ctx.textAlign = 'center';
  ticks.forEach((label,i) => ctx.fillText(label, x(i/(ticks.length-1)), h-10));
  ctx.beginPath();
  values.forEach((v,i) => ctx.lineTo(x(i/(values.length-1)), y(v)));
  ctx.strokeStyle = color;
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.lineTo(x(1),y(min));
  ctx.lineTo(x(0),y(min));
  const gradient = ctx.createLinearGradient(0,0,0,h);
  gradient.addColorStop(0,color+'48');
  gradient.addColorStop(1,color+'03');
  ctx.fillStyle = gradient;
  ctx.fill();
}

function breathing(data) {
  const segment = $('segment');
  const draw = () => {
    const row = data.segments[segment.selectedIndex];
    $('rate').classList.toggle('rejected', row.rate == null);
    $('rate').textContent = row.rate == null ? `Rejected · ${row.reason}` : `${row.rate} breaths/min`;
    $('breath-reference').hidden = !$('breath-toggle').checked;
    $('breath-reference').textContent = row.reference == null ? 'Reference unavailable' : `Reference ${fmt(row.reference)} breaths/min`;
    plot('trace',row.trace,['0 s','5','10','15','20','25','30 s'],-1,mint);
    plot('spectrum',row.spectrum,['6','10','14','18','22','26','30 bpm'],0,'#9886ff');
  };
  if (!segment.options.length) {
    data.segments.forEach(row => segment.add(new Option(`${row.id} · ${row.condition}`)));
    segment.onchange = () => {
      $('breath-toggle').checked = false;
      draw();
    };
    $('breath-toggle').onchange = draw;
    const coverage = data.valid ? pct(data.accepted/data.valid) : '—';
    if (data.conditions) {
      const rows = Object.entries(data.conditions).map(([condition,d]) => [
        condition, d.accepted + ' / ' + d.valid, fmt(d.mae), d.ci95.mae.map(fmt).join('–'), fmt(d.baseline)]);
      table('conditions', ['Condition','Accepted','MAE','95% CI','Baseline'], rows);
    }
    $('breath-summary').textContent = `${data.valid} of ${data.total} segments had a valid reference. The estimator accepted ${data.accepted} of those (${coverage}). Mean absolute error was ${fmt(data.mae)} breaths/min on accepted segments. The development median baseline scored ${fmt(data.baseline)} breaths/min.`;
  }
  draw();
}

function table(id, cols, rows, matrix = false) {
  const el = document.createElement('table');
  [cols,...rows].forEach((row,i) => {
    const tr = el.insertRow();
    const sum = matrix && i ? row.slice(1).reduce((a,b)=>a+b,0) : 0;
    row.forEach((val,j) => {
      const cell = document.createElement(!i || !j ? 'th' : 'td');
      cell.textContent = val;
      if (!i || !j) cell.scope = !i ? 'col' : 'row';
      else if (sum) {
        const fraction = val/sum;
        cell.style.backgroundColor = `rgba(81,230,194,${fraction})`;
        if (fraction > .48) cell.style.color = '#050d12';
      }
      tr.append(cell);
    });
  });
  $(id).replaceChildren(el);
}

function evaluate(data, labels) {
  $('results-summary').textContent = `${data.recordings} test recordings · ${data.windows.toLocaleString()} windows · ${pct(data.coverage)} coverage`;
  const classifier = data.posture.find(m => m.task === 'All actions' && m.name === data.selected);
  const pck = name => pct(data.pose.find(m => m.name === name)?.pck);
  $('classifier').textContent = data.selected;
  $('model-summary').textContent = `Replay uses ${data.selected} to score nine actions. The default template averages training keypoints for the most probable action. Its PCK of ${pck('Class template')} exceeded the temporal CNN’s ${pck('Temporal CNN')}. Both methods frequently miss the recorded joint positions.`;
  $('control-summary').textContent = `Shuffling inputs within the same action gave the CNN ${pck('CNN · same action')} PCK. Swapping inputs across actions gave it ${pck('CNN · mismatched')}. These small changes provide little evidence that the CNN tracks precise movement.`;
  if (data.latencyMsP50P95) {
    const [median, p95] = data.latencyMsP50P95;
    $('latency').textContent = `CPU inference for the classifier and CNN took ${fmt(median)} ms at the median and ${fmt(p95)} ms at the 95th percentile, excluding the one-second signal history. Replay uses saved predictions.`;
  }
  if (classifier) {
    const poseScores = name => data.pose.find(m => m.name === name).byAction;
    const template = poseScores('Class template'), cnn = poseScores('Temporal CNN');
    table('by-action',['Action','Precision','Recall','Windows','Template PCK','CNN PCK'],
      labels.map((label,i) => [label, pct(classifier.precision[i]), pct(classifier.recall[i]),
        classifier.support[i], pct(template[i]), pct(cnn[i])]));
  }
  if (data.groups) {
    $('recordings').hidden = false;
    table('recording-table',['Recording','Accuracy','Macro F1','CNN PCK'],
      data.groups.map((g,i) => [String(i+1).padStart(2,'0'), pct(g.posture.accuracy),
        pct(g.posture.f1), pct(g.pose.pck)]));
  }
  table('posture-table',['Model','Task','Macro F1','Accuracy'],
    data.posture.map(m => [m.name,m.task,pct(m.f1),pct(m.accuracy)]));
  table('pose-table',['Model','PCK','Median (px)','Transition PCK'],
    data.pose.map(m => [m.name,pct(m.pck),fmt(m.median),pct(m.transition)]));
  table('confusion',['Action',...labels],data.confusion.map((row,i) => [labels[i], ...row]),true);
  $('joints').replaceChildren(...data.joints.map(j => bar(j.name,j.pck,pct(j.pck))));
}

const cache = {};
async function load(name) {
  if (!cache[name]) {
    const response = await fetch(`${name}.json`);
    if (!response.ok) throw new Error(name);
    cache[name] = await response.json();
  }
  return cache[name];
}
function current() {
  return ['breathing','evaluation'].includes(location.hash.slice(1)) ? location.hash.slice(1) : 'replay';
}
async function navigate() {
  pause();
  $('classes').close();
  const id = current();
  document.querySelectorAll('nav a').forEach(a => {
    if (a.hash === '#' + id) a.setAttribute('aria-current','page');
    else a.removeAttribute('aria-current');
  });
  document.querySelectorAll('main section').forEach(s => s.hidden = true);
  $('status').hidden = false;
  $('status').textContent = 'Loading recordings…';
  window.scrollTo(0,0);
  try {
    const data = await load({replay:'replay',breathing:'breath',evaluation:'results'}[id]);
    const labels = id === 'evaluation' ? (await load('replay')).labels : null;
    if (current() !== id) return;
    $('status').hidden = true;
    $(id).hidden = false;
    if (id === 'replay') {
      if (!clip) {
        replay = data;
        $('model').options[0].disabled = !replay.templates;
        $('model').value = replay.templates ? 'template' : 'cnn';
        replay.clips.forEach(c => $('session').add(new Option(c.name)));
        openClip();
        // Start paused on a window with visible signal variation. Home returns to frame 1.
        if (clip.frames[36]?.actual) drawFrame(36);
      } else drawFrame(cursor);
    } else if (id === 'breathing') breathing(data);
    else evaluate(data,labels);
  } catch (error) {
    console.error(error);
    if (current() !== id) return;
    $(id).hidden = true;
    $('status').hidden = false;
    $('status').textContent = 'Recordings unavailable. Check the data files and reload this page over HTTP.';
  }
}
window.addEventListener('hashchange', navigate);
window.addEventListener('resize', () => {
  if (!$('replay').hidden && clip) drawFrame(cursor);
  if (!$('breathing').hidden && cache.breath) breathing(cache.breath);
});
navigate();
