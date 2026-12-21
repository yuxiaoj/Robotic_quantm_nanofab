// The endpoints are intersections with the visible surfaces, in metres.
// Project them again when the viewer orbits, pans or changes the zoom.
export function ruler(container, canvas, hit, redraw) {
  const overlay = document.createElement('div');
  overlay.className = 'ruler';
  const line = document.createElement('span');
  const ends = [document.createElement('i'), document.createElement('i')];
  const reading = document.createElement('output');
  overlay.append(line, ...ends, reading);
  container.append(overlay);
  const points = [];
  let enabled = false, down;

  function clear() {
    points.length = 0;
    overlay.hidden = true;
    down = null;
  }
  clear();

  function press(event) {
    // A second finger starts a pan or zoom. Only accept a clean tap.
    down = enabled && event.button === 0 && event.isPrimary ? event : null;
  }
  function drag(event) {
    if (!down) return;
    if (Math.hypot(event.clientX - down.clientX, event.clientY - down.clientY) > 4) down = null;
  }
  function pick(event) {
    if (down?.pointerId !== event.pointerId) return;
    down = null;
    const surface = hit(event);
    if (!surface) return;
    if (points.length === 2) clear();
    points.push(surface.point);
    if (points.length === 2) {
      const mm = 1000*points[0].distanceTo(points[1]);
      reading.textContent = mm.toFixed(mm < 10 ? 2 : 1) + ' mm';
    }
    redraw();
  }
  canvas.addEventListener('pointerdown', press);
  canvas.addEventListener('pointermove', drag);
  canvas.addEventListener('pointerup', pick);

  return {
    clear,
    get active() { return enabled; },
    toggle(on) {
      enabled = on;
      clear();
      canvas.style.cursor = on ? 'crosshair' : '';
    },
    draw(camera, width, height) {
      if (!points.length) return;
      const coords = points.map(p => p.clone().project(camera));
      overlay.hidden = coords.some(p => Math.abs(p.z) > 1);
      if (overlay.hidden) return;
      coords.forEach((p, i) => {
        p.x = (1+p.x)*width/2;
        p.y = (1-p.y)*height/2;
        ends[i].style.transform = `translate(${p.x}px,${p.y}px)`;
      });
      const [a, b] = coords;
      line.hidden = reading.hidden = ends[1].hidden = !b;
      if (!b) return;
      line.style.width = Math.hypot(b.x-a.x,b.y-a.y)+'px';
      line.style.transform = `translate(${a.x}px,${a.y}px) rotate(${Math.atan2(b.y-a.y,b.x-a.x)}rad)`;
      reading.style.left = Math.max(57, Math.min(width-57, (a.x+b.x)/2))+'px';
      reading.style.top = Math.max(28, Math.min(height-4, (a.y+b.y)/2-9))+'px';
    },
    dispose() {
      canvas.removeEventListener('pointerdown', press);
      canvas.removeEventListener('pointermove', drag);
      canvas.removeEventListener('pointerup', pick);
      overlay.remove();
    },
  };
}
