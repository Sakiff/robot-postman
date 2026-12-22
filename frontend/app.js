const byId = (id) => document.getElementById(id);
const start = byId('start');
const end = byId('end');
const energy = byId('energy');
const create = byId('create');
const preview = byId('preview-form');
const presets = byId('presets');
const canvas = byId('map-canvas');
const marker = byId('robot-marker');
const tripBar = byId('trip-bar');
const tripStatus = byId('trip-status');
const replay = byId('replay-trip');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const resultPanel = byId('result');
const resultStatus = byId('result-status');
const historyList = byId('history-list');
const batteryCapacity = Number(energy.max);
const demoPositions = { A: [0.14, 0.50], B: [0.86, 0.50], C: [0.50, 0.18], D: [0.50, 0.82] };
let map = null;
let currentOrder = null;
let currentRoute = [];
let resultRequest = 0;
let mapPositions = new Map();
let tripVersion = 0;
let movement = null;
let robotPoint = null;

function element(tag, content, className) {
  const node = document.createElement(tag);
  node.textContent = content;
  if (className) node.className = className;
  return node;
}

async function request(path, body) {
  let response;
  try {
    response = await fetch(path, body === undefined ? {} : {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error('Proqrama qoşulmaq olmadı. Terminalda işlədiyini yoxla və yenidən cəhd et.');
  }
  if (response.ok) return response.json();
  const { detail } = await response.json().catch(() => ({}));
  if (typeof detail === 'string') throw new Error(detail);
  if (detail?.message) throw new Error(detail.message);
  if (response.status === 422) throw new Error('Məntəqələri və enerji dəyərini yoxla.');
  throw new Error('Sorğunu yerinə yetirmək olmadı. Bir az sonra yenidən cəhd et.');
}

function feedback(id, message, error = false) {
  const node = byId(id);
  node.textContent = message;
  node.hidden = !message;
  node.classList.toggle('error', error);
}

function fieldFeedback(input, id, message = '') {
  if (message) input.setAttribute('aria-invalid', 'true');
  else input.removeAttribute('aria-invalid');
  feedback(id, message, Boolean(message));
}

function validateNumber(input, id, message) {
  if (input.validity.valid) return true;
  fieldFeedback(input, id, message);
  input.focus();
  return false;
}

function updateEnergy() {
  const amount = energy.validity.valid ? Number(energy.value) : 0;
  for (const [index, segment] of [...byId('battery-meter').children].entries()) {
    segment.classList.toggle('charged', index < amount);
  }
  for (const button of presets.querySelectorAll('button')) {
    const active = start.value === 'A' && end.value === 'B' && energy.value === button.dataset.energy;
    button.setAttribute('aria-pressed', String(active));
  }
}

function showMapData() {
  const nodes = element('ul', '');
  const roads = element('ul', '');
  for (const node of map.nodes) {
    nodes.append(element('li', node.charger ? node.name + ' · batareya doldurulur' : node.name));
  }
  for (const road of map.roads) {
    roads.append(element('li', road.origin + ' → ' + road.destination + ' · ' + road.cost + ' vahid'));
  }
  if (!nodes.children.length) nodes.append(element('li', 'Məntəqə yoxdur.'));
  if (!roads.children.length) roads.append(element('li', 'Yol yoxdur.'));
  byId('map-data').replaceChildren(nodes, roads);
}

function drawMap() {
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.round(width * ratio);
  canvas.height = Math.round(height * ratio);
  const ctx = canvas.getContext('2d');
  ctx.scale(ratio, ratio);
  if (!map || !width || !height) return;

  const demo = map.nodes.length === 4 && map.nodes.every((node) => Object.hasOwn(demoPositions, node.name));
  const positions = new Map(map.nodes.map((node, index) => {
    const angle = index * 2 * Math.PI / map.nodes.length - Math.PI / 2;
    const [x, y] = demo ? demoPositions[node.name] : [0.5 + Math.cos(angle) * 0.34, 0.5 + Math.sin(angle) * 0.31];
    return [node.name, [x * width, y * height]];
  }));
  mapPositions = positions;
  if (robotPoint && !movement) placeRobot(robotPoint);
  const activeRoads = new Set(currentRoute.slice(1).map((node, index) => JSON.stringify([currentRoute[index], node])));

  function drawRoad(road, active) {
    const [x1, y1] = positions.get(road.origin);
    const [x2, y2] = positions.get(road.destination);
    const angle = Math.atan2(y2 - y1, x2 - x1);
    const dx = Math.cos(angle);
    const dy = Math.sin(angle);
    const hasReverse = map.roads.some((other) => other.origin === road.destination && other.destination === road.origin);
    const offset = hasReverse ? 6 : 0;
    const endX = x2 - dx * 27 - dy * offset;
    const endY = y2 - dy * 27 + dx * offset;
    const exceedsCapacity = road.cost > batteryCapacity;
    ctx.strokeStyle = active ? '#d5f68b' : exceedsCapacity ? '#c19b83' : '#86a091';
    ctx.setLineDash(exceedsCapacity ? [5, 5] : []);
    ctx.fillStyle = ctx.strokeStyle;
    ctx.lineWidth = active ? 4 : 2;
    ctx.beginPath();
    if (road.origin === road.destination) {
      ctx.arc(x1 + 20, y1 - 22, 15, 0, 2 * Math.PI);
      ctx.stroke();
    } else {
      ctx.moveTo(x1 + dx * 25 - dy * offset, y1 + dy * 25 + dx * offset);
      ctx.lineTo(endX, endY);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(endX, endY);
      ctx.lineTo(endX - 10 * Math.cos(angle - 0.48), endY - 10 * Math.sin(angle - 0.48));
      ctx.lineTo(endX - 10 * Math.cos(angle + 0.48), endY - 10 * Math.sin(angle + 0.48));
      ctx.closePath();
      ctx.fill();
    }
    ctx.setLineDash([]);
    const mx = road.origin === road.destination ? x1 + 34 : (x1 + x2) / 2 - dy * offset * 2;
    const my = road.origin === road.destination ? y1 - 39 : (y1 + y2) / 2 + dx * offset * 2;
    ctx.font = 'bold 14px "Segoe UI", sans-serif';
    const labelWidth = ctx.measureText(road.cost).width + 16;
    ctx.fillStyle = active ? '#d5f68b' : '#203f34';
    ctx.beginPath();
    ctx.roundRect(mx - labelWidth / 2, my - 11, labelWidth, 22, 5);
    ctx.fill();
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = active ? '#172c26' : '#edf4ed';
    ctx.fillText(road.cost, mx, my);
  }

  const isActive = (road) => activeRoads.has(JSON.stringify([road.origin, road.destination]));
  for (const road of map.roads.filter((road) => !isActive(road))) drawRoad(road, false);
  for (const road of map.roads.filter(isActive)) drawRoad(road, true);
  for (const node of map.nodes) {
    const [x, y] = positions.get(node.name);
    const active = currentRoute.includes(node.name);
    ctx.beginPath();
    ctx.arc(x, y, 22, 0, 2 * Math.PI);
    ctx.fillStyle = active ? '#d5f68b' : node.charger ? '#365e48' : '#f3f7ef';
    ctx.fill();
    ctx.strokeStyle = node.charger ? '#bfe582' : '#dce8df';
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.fillStyle = active || !node.charger ? '#172c26' : '#fff';
    ctx.font = 'bold 16px "Segoe UI", sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(node.name, x, y, 33);
  }
}

function robotPosition(point) {
  const [x, y] = mapPositions.get(point);
  return 'translate3d(' + x + 'px,' + y + 'px,0)';
}

function placeRobot(point) {
  if (!mapPositions.has(point)) return;
  robotPoint = point;
  marker.style.transform = robotPosition(point);
  marker.hidden = false;
}

function stopTrip() {
  tripVersion++;
  movement?.cancel();
  movement = null;
  robotPoint = null;
  marker.hidden = true;
  marker.dataset.state = 'idle';
  replay.disabled = false;
  tripBar.hidden = true;
}

async function runTrip(order, result, animate = true) {
  stopTrip();
  const version = tripVersion;
  tripBar.hidden = false;
  replay.hidden = result.route.length < 2;
  const destination = result.route.at(-1);

  if (!destination) {
    placeRobot(order.start);
    tripStatus.textContent = 'Robot ' + order.start + ' nöqtəsində qaldı. Ünvana yol tapılmadı.';
    return;
  }

  const arrival = result.stops.at(-1).arrival;
  const arrived = () => {
    placeRobot(destination);
    marker.dataset.state = 'arrived';
    tripStatus.textContent = destination + ' nöqtəsinə çatdı · ' + arrival + ' vahid enerji qaldı';
    replay.disabled = false;
  };
  if (!animate || reducedMotion.matches || result.route.length < 2 ||
      result.route.some((point) => !mapPositions.has(point))) {
    arrived();
    return;
  }

  placeRobot(result.route[0]);
  replay.disabled = true;
  for (const [index, from] of result.route.slice(0, -1).entries()) {
    const to = result.route[index + 1];
    const stop = result.stops[index];
    try {
      if (stop.departure > stop.arrival) {
        marker.dataset.state = 'charging';
        tripStatus.textContent = from + ' nöqtəsində doldurur · ' + stop.arrival + ' → ' + stop.departure + ' vahid';
        movement = marker.animate(
          [{ opacity: 1 }, { opacity: 0.72 }, { opacity: 1 }],
          { duration: 550, easing: 'ease-in-out' },
        );
        await movement.finished;
        if (version !== tripVersion) return;
      }

      marker.dataset.state = 'moving';
      tripStatus.textContent = from + ' nöqtəsindən ' + to + ' nöqtəsinə gedir';
      movement = marker.animate(
        [{ transform: robotPosition(from) }, { transform: robotPosition(to) }],
        { duration: 670, easing: 'cubic-bezier(0.45, 0, 0.55, 1)', fill: 'forwards' },
      );
      await movement.finished;
      if (version !== tripVersion) return;
      placeRobot(to);
      movement.cancel();
      movement = null;
    } catch (error) {
      if (error.name !== 'AbortError') throw error;
      return;
    }
  }
  arrived();
}

function resultTable(stops, chargingStops) {
  const table = document.createElement('table');
  table.setAttribute('aria-label', 'Dayanacaqlarda enerji, vahid');
  const heading = table.createTHead().insertRow();
  for (const label of ['Məntəqə', 'Çatanda', 'Çıxanda']) {
    const column = element('th', label);
    column.scope = 'col';
    heading.append(column);
  }
  const body = table.createTBody();
  for (const stop of stops) {
    const row = body.insertRow();
    const name = chargingStops.includes(stop.node) ? stop.node + ' · doldurma' : stop.node;
    for (const value of [name, stop.arrival, stop.departure]) row.append(element('td', value));
  }
  return table;
}

let displayedResult = null;

function showResult(order, result, previewEnergy = null, animate = false) {
  currentOrder = order;
  displayedResult = result;
  currentRoute = result.route;
  const isPreview = previewEnergy !== null;
  const found = result.route.length > 0;
  byId('order-number').textContent = 'Sifariş #' + order.id;
  resultStatus.textContent = (isPreview ? previewEnergy + ' vahidlə sınaq · ' : '') +
    (found ? 'Robot ünvana çata bilər.' : 'Çatdırılma üçün mümkün yol yoxdur.');
  resultStatus.classList.toggle('error', !found);
  const detail = byId('result-content');
  detail.replaceChildren();
  if (found) {
    detail.append(element('p', result.route.join(' → '), 'route-line'), resultTable(result.stops, result.charging_stops));
  }
  if (!isPreview) {
    byId('preview-energy').value = order.energy;
    fieldFeedback(byId('preview-energy'), 'preview-error');
  }
  preview.hidden = false;
  for (const button of historyList.querySelectorAll('[data-id]')) {
    button.setAttribute('aria-current', String(Number(button.dataset.id) === order.id));
  }
  drawMap();
  runTrip(order, result, animate);
  (animate ? canvas : resultPanel).scrollIntoView({ block: 'nearest' });
}

async function refreshHistory() {
  try {
    const orders = await request('/orders');
    historyList.replaceChildren();
    feedback('history-status', orders.length ? '' : 'Hələ sifariş yoxdur. İlk sifarişi yuxarıda yarat.');
    for (const order of orders) {
      const item = document.createElement('li');
      const button = element('button', '');
      button.type = 'button';
      button.dataset.id = order.id;
      button.setAttribute('aria-current', String(order.id === currentOrder?.id));
      button.append(element('span', '#' + order.id + ' · ' + order.start + ' → ' + order.end),
        element('span', order.found ? 'Yol tapıldı' : 'Yol tapılmadı'));
      button.addEventListener('click', () => showOrder(order.id));
      item.append(button);
      historyList.append(item);
    }
  } catch (error) {
    feedback('history-status', error.message, true);
  }
}

async function showOrder(id) {
  const current = ++resultRequest;
  feedback('history-status', 'Sifariş açılır…');
  try {
    const order = await request('/orders/' + id);
    if (current !== resultRequest) return;
    showResult(order, order.result);
    feedback('history-status', '');
  } catch (error) {
    if (current === resultRequest) feedback('history-status', error.message, true);
  }
}

for (let index = 0; index < batteryCapacity; index++) byId('battery-meter').append(element('span', ''));
for (const input of [start, end, energy]) input.addEventListener('input', updateEnergy);
for (const [field, message] of [['energy', 'energy-error'], ['preview-energy', 'preview-error'], ['lookup-id', 'lookup-error']]) {
  byId(field).addEventListener('input', () => fieldFeedback(byId(field), message));
}
const energyError = 'Enerjini 0–20 arasında tam ədədlə yaz. Məsələn, 10.';
replay.addEventListener('click', () => runTrip(currentOrder, displayedResult));
reducedMotion.addEventListener('change', () => {
  if (reducedMotion.matches && currentOrder && displayedResult) runTrip(currentOrder, displayedResult, false);
});
presets.addEventListener('click', (event) => {
  const button = event.target.closest('[data-energy]');
  if (!button) return;
  start.value = 'A';
  end.value = 'B';
  energy.value = button.dataset.energy;
  fieldFeedback(energy, 'energy-error');
  updateEnergy();
});
byId('order-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  if (!validateNumber(energy, 'energy-error', energyError)) return;
  if (!start.value || !end.value || create.disabled) return;
  const current = ++resultRequest;
  const details = { start: start.value, end: end.value, energy: Number(energy.value) };
  feedback('order-error', '');
  create.disabled = true;
  create.textContent = 'Yol hesablanır…';
  try {
    const order = await request('/orders', details);
    if (current === resultRequest) showResult(order, order.result, null, true);
    await refreshHistory();
  } catch (error) {
    feedback('order-error', error.message, true);
  } finally {
    create.disabled = false;
    create.textContent = 'Çatdırılmanı başlat';
  }
});
byId('lookup-form').addEventListener('submit', (event) => {
  event.preventDefault();
  const input = byId('lookup-id');
  if (validateNumber(input, 'lookup-error', 'Sifariş nömrəsini müsbət tam ədədlə yaz.')) {
    showOrder(Number(input.value));
  }
});
preview.addEventListener('submit', async (event) => {
  event.preventDefault();
  const input = byId('preview-energy');
  if (!validateNumber(input, 'preview-error', energyError)) return;
  const order = currentOrder;
  const current = ++resultRequest;
  const amount = Number(input.value);
  const button = preview.querySelector('button');
  button.disabled = true;
  resultStatus.classList.remove('error');
  resultStatus.textContent = 'Yeni enerji ilə yol hesablanır…';
  try {
    const result = await request('/orders/' + order.id + '/preview', { energy: amount });
    if (current === resultRequest) showResult(order, result, amount, true);
  } catch (error) {
    if (current === resultRequest) {
      resultStatus.textContent = error.message;
      resultStatus.classList.add('error');
    }
  } finally {
    button.disabled = false;
  }
});

async function loadMap() {
  try {
    map = await request('/map');
    showMapData();
    for (const select of [start, end]) {
      select.replaceChildren(...map.nodes.map((node) => new Option(node.name + (node.charger ? ' · doldurma' : ''), node.name)));
      select.disabled = !map.nodes.length;
    }
    if (map.nodes.some((node) => node.name === 'A')) start.value = 'A';
    if (map.nodes.some((node) => node.name === 'B')) end.value = 'B';
    presets.hidden = !map.nodes.some((node) => node.name === 'A') || !map.nodes.some((node) => node.name === 'B');
    presets.disabled = !map.nodes.length;
    create.disabled = !map.nodes.length;
    byId('map-status').textContent = map.nodes.length ? map.nodes.length + ' məntəqə · ' + map.roads.length + ' istiqamətli yol' : 'Xəritə boşdur.';
    drawMap();
    updateEnergy();
  } catch (error) {
    byId('map-status').textContent = error.message;
  }
}

document.querySelector('nav a[href="#guide"]').addEventListener('click', () => {
  byId('guide').open = true;
});
new ResizeObserver(drawMap).observe(canvas);
updateEnergy();
loadMap();
refreshHistory();
