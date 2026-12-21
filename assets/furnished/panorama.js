// Sample the same rays as the shader. Match wrapped longitudes, even when
// the camera points straight across the seam or tilts past a pole.
function visibleCells(yaw, pitch, extentX, extentY, columns) {
  const rows = columns / 2;
  const cells = new Map();
  const sine = Math.sin(pitch), cosine = Math.cos(pitch);
  const steps = 16;
  for (let j = -steps; j <= steps; j++) {
    const y = j * extentY / steps;
    const up = sine + cosine * y, forward = cosine - sine * y;
    for (let i = -steps; i <= steps; i++) {
      const x = i * extentX / steps;
      const u = .5 + (yaw + Math.atan2(x, forward)) / (2 * Math.PI);
      const v = .5 - Math.atan2(up, Math.hypot(x, forward)) / Math.PI;
      const col = Math.floor(columns * (u - Math.floor(u)));
      const row = Math.min(rows - 1, Math.floor(rows * v));
      const id = row * columns + col;
      const distance = i*i + j*j;
      if (!cells.has(id) || distance < cells.get(id)) cells.set(id, distance);
    }
  }
  return [...cells.keys()].sort((a, b) => cells.get(a) - cells.get(b));
}

// Each slot holds either half-resolution coverage of one tile or a native
// resolution quadrant. A small lookup texture maps spherical cells to slots.
function panoramaDetail(gl, program, paint) {
  const canvas = gl.canvas;
  const status = canvas.nextElementSibling;
  const enabled = gl.getUniformLocation(program, 'hasDetail');
  const border = gl.getUniformLocation(program, 'border');
  gl.uniform1i(gl.getUniformLocation(program, 'slots'), 1);
  gl.uniform1i(gl.getUniformLocation(program, 'detail'), 2);

  const limit = navigator.deviceMemory <= 4 || matchMedia('(pointer: coarse)').matches ? 16 : 24;
  const layers = new Map(), requests = new Map(), failed = new Set();
  let tiles, atlas, lookup, crop, wanted, columns, timer, notice;

  function settle(message = '') {
    clearTimeout(notice);
    if (canvas.dataset.detail) status.hidden = !message;
    if (message) status.textContent = message;
  }

  function stop() {
    settle();
    clearTimeout(timer);
    timer = null;
    for (const image of requests.values()) image.removeAttribute('src');
    requests.clear();
    failed.clear();
    gl.uniform1i(enabled, 0);
    delete canvas.dataset.detail;
  }

  function reset(next) {
    stop();
    gl.deleteTexture(atlas);
    gl.deleteTexture(lookup);
    atlas = lookup = crop = null;
    layers.clear();
    tiles = next;
  }

  function allocate() {
    const side = tiles.size / 2 + tiles.gutter;
    const image = document.createElement('canvas');
    image.width = image.height = side;
    crop = image.getContext('2d', {alpha:false});
    crop.imageSmoothingQuality = 'high';
    gl.uniform1f(border, tiles.gutter / (tiles.size + 2 * tiles.gutter));
    gl.activeTexture(gl.TEXTURE1);
    lookup = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, lookup);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.activeTexture(gl.TEXTURE2);
    atlas = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, atlas);
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 1, gl.RGBA8, side, side, limit);
    gl.activeTexture(gl.TEXTURE0);
    if (gl.getError() !== gl.NO_ERROR) throw new Error('Insufficient texture memory.');
  }

  function display() {
    const slots = new Uint8Array(columns * columns / 2);
    for (const [id, layer] of layers) slots[id] = layer + 1;
    gl.activeTexture(gl.TEXTURE1);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, columns, columns / 2, 0, gl.RED, gl.UNSIGNED_BYTE, slots);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
    gl.activeTexture(gl.TEXTURE0);
    gl.uniform1i(enabled, layers.size > 0);
    paint();
  }

  function upload(image, id) {
    let layer = layers.size;
    if (layer === limit) {
      const oldest = [...layers.keys()].find(key => !wanted.has(key));
      layer = layers.get(oldest);
      layers.delete(oldest);
    }
    const side = crop.canvas.width;
    if (columns === tiles.columns) {
      crop.drawImage(image, 0, 0, side, side);
    } else {
      const x = (id % 2) * tiles.size / 2 + tiles.gutter / 2;
      const y = (Math.floor(id / columns) % 2) * tiles.size / 2 + tiles.gutter / 2;
      crop.drawImage(image, x, y, side, side, 0, 0, side, side);
    }
    gl.activeTexture(gl.TEXTURE2);
    gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, layer, side, side, 1,
                     gl.RGBA, gl.UNSIGNED_BYTE, crop.canvas);
    gl.activeTexture(gl.TEXTURE0);
    if (gl.getError() !== gl.NO_ERROR) throw new Error('Unable to upload zoom tile.');
    layers.set(id, layer);
  }

  async function load(file) {
    const image = new Image();
    requests.set(file, image);
    image.crossOrigin = 'anonymous';
    image.src = tiles.path + file;
    try {
      await image.decode();
      if (requests.get(file) !== image) return;
      const size = tiles.size + 2 * tiles.gutter;
      if (image.naturalWidth !== size || image.naturalHeight !== size) throw new Error('Wrong tile size.');
      for (const [id, source] of wanted) {
        if (source === file && !layers.has(id)) upload(image, id);
      }
    } catch {
      if (requests.get(file) !== image) return;
      failed.add(file);
    }
    requests.delete(file);
    display();
    if (timer === null) fill();
  }

  function fill() {
    for (const [id, file] of wanted) {
      if (requests.size >= 3) break;
      if (!layers.has(id) && !requests.has(file) && !failed.has(file)) load(file);
    }
    if (!requests.size) {
      canvas.dataset.detail = failed.size ? 'partial' : 'ready';
      settle(failed.size ? 'Some detail couldn’t load. Pan or zoom to retry.' : '');
    }
  }

  function select(yaw, pitch, extentX, extentY) {
    timer = null;
    if (!atlas) {
      try { allocate() } catch {
        reset(null);
        canvas.dataset.detail = 'partial';
        settle('Showing the standard resolution on this device.');
        return;
      }
    }
    let ids = visibleCells(yaw, pitch, extentX, extentY, tiles.columns * 2);
    const division = ids.length <= limit ? 2 : 1;
    if (division === 1) ids = visibleCells(yaw, pitch, extentX, extentY, tiles.columns);
    if (columns !== tiles.columns * division) layers.clear();
    columns = tiles.columns * division;
    wanted = new Map();
    for (const id of ids.slice(0, limit)) {
      const x = Math.floor((id % columns) / division);
      const y = Math.floor(id / (columns * division));
      wanted.set(id, x + '-' + y + '.webp');
    }
    const files = new Set(wanted.values());
    for (const [file, image] of requests) {
      if (files.has(file)) continue;
      requests.delete(file);
      image.removeAttribute('src');
    }
    failed.clear();
    display();
    fill();
  }

  function aim(yaw, pitch, extentX, extentY, zoom) {
    if (!tiles) return;
    if (zoom > 1.3) {
      if (canvas.dataset.detail) stop();
      return;
    }
    // Let a wheel, pinch or drag settle before requesting images. The
    // current texture stays responsive throughout the gesture.
    clearTimeout(timer);
    settle();
    canvas.dataset.detail = 'loading';
    notice = setTimeout(() => {
      status.textContent = 'Loading detail…';
      status.hidden = false;
    }, 800);
    timer = setTimeout(() => select(yaw, pitch, extentX, extentY), 120);
  }
  return {reset, aim};
}

// Project north-facing Cycles panoramas with a level, variable-FOV camera.
function panoramaRenderer(canvas) {
  const gl = canvas.getContext('webgl2', {alpha: false, antialias: false, depth: false});
  if (!gl) throw new Error('WebGL 2 is unavailable.');
  const program = gl.createProgram();
  function attach(type, source) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, '#version 300 es\n' + source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
    gl.attachShader(program, shader);
    gl.deleteShader(shader);
  }
  attach(gl.VERTEX_SHADER, `
    out vec2 point;
    void main() {
      point = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2) * 2.0 - 1.0;
      gl_Position = vec4(point, 0.0, 1.0);
    }`);
  attach(gl.FRAGMENT_SHADER, `
    precision highp float;
    uniform sampler2D scene;
    uniform highp sampler2DArray detail;
    uniform sampler2D slots;
    uniform bool hasDetail;
    uniform float border;
    uniform vec2 angles;
    uniform vec2 extent;
    in vec2 point;
    out vec4 color;
    const float PI = 3.14159265359;
    vec3 sampleScene(vec2 uv) {
      if (hasDetail) {
        vec2 grid = vec2(textureSize(slots, 0));
        vec2 point = vec2(fract(uv.x), min(uv.y, 0.99999994)) * grid;
        float slot = round(255.0 * texelFetch(slots, ivec2(point), 0).r);
        if (slot > 0.0) {
          vec2 local = fract(point) * (1.0 - 2.0 * border) + border;
          return texture(detail, vec3(local, slot - 1.0)).rgb;
        }
      }
      return texture(scene, uv).rgb;
    }
    void main() {
      vec3 ray = normalize(vec3(point * extent, 1.0));
      float c = cos(angles.y), s = sin(angles.y);
      float latitude = asin(clamp(c * ray.y + s * ray.z, -1.0, 1.0));
      float longitude = angles.x + atan(ray.x, c * ray.z - s * ray.y);
      vec2 uv = vec2(0.5 + longitude/(2.0*PI), 0.5 - latitude/PI);
      float falloff = 1.0 - 0.045 * dot(point, point);
      color = vec4(sampleScene(uv) * falloff, 1.0);
    }`);
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  const angles = gl.getUniformLocation(program, 'angles');
  const extent = gl.getUniformLocation(program, 'extent');
  const paint = () => gl.drawArrays(gl.TRIANGLES, 0, 3);
  const detail = panoramaDetail(gl, program, paint);
  const viewport = gl.getParameter(gl.MAX_VIEWPORT_DIMS);
  let texture;

  function clear(tiles) {
    if (texture) gl.deleteTexture(texture);
    texture = null;
    detail.reset(tiles);
  }
  function load(image, tiles) {
    const limit = Math.min(gl.getParameter(gl.MAX_TEXTURE_SIZE), navigator.deviceMemory <= 4 ? 4096 : 8192);
    if (image.naturalWidth > limit) {
      const copy = document.createElement('canvas');
      copy.width = limit;
      copy.height = Math.round(limit * image.naturalHeight/image.naturalWidth);
      copy.getContext('2d').drawImage(image, 0, 0, copy.width, copy.height);
      image = copy;
    }
    const next = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, next);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    try {
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, image);
      if (gl.getError() !== gl.NO_ERROR) throw new Error('Unable to display this panorama.');
    } catch (error) {
      gl.deleteTexture(next);
      gl.bindTexture(gl.TEXTURE_2D, texture);
      throw error;
    }
    clear(tiles);
    texture = next;
  }
  function draw(yaw, pitch, zoom) {
    if (!texture || !canvas.clientHeight) return;
    const scale = Math.min(devicePixelRatio, viewport[0]/canvas.clientWidth, viewport[1]/canvas.clientHeight,
                           Math.sqrt(12000000/(canvas.clientWidth * canvas.clientHeight)));
    const width = Math.round(canvas.clientWidth * scale);
    const height = Math.round(canvas.clientHeight * scale);
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    gl.viewport(0, 0, width, height);
    // Bound the longer side on ultrawide monitors and narrow phones.
    const diagonal = Math.hypot(width, height);
    const x = width * zoom / diagonal, y = height * zoom / diagonal;
    gl.uniform2f(extent, x, y);
    gl.uniform2f(angles, yaw, pitch);
    detail.aim(yaw, pitch, x, y, zoom);
    paint();
  }
  return {clear, load, draw};
}


export function panorama(panel) {
  const canvas = document.createElement('canvas');
  canvas.tabIndex = 0;
  canvas.setAttribute('aria-label','Panorama. Use arrow keys to look around, plus or minus to zoom and Home to reset.');
  const status = document.createElement('p');
  status.hidden = true;
  status.setAttribute('role','status');
  panel.replaceChildren(canvas,status);
  let renderer = panoramaRenderer(canvas);
  let view, yaw = 0, pitch = 0, zoom = 1.1, token = 0;
  const pointers = new Map();
  function draw() {
    yaw %= 2*Math.PI;
    pitch = Math.max(-1.52,Math.min(1.52,pitch));
    zoom = Math.max(.18,Math.min(1.45,zoom));
    renderer.draw(yaw,pitch,zoom);
  }
  function center() {
    if (!view) return;
    [yaw,pitch,zoom] = view;
    draw();
  }
  new ResizeObserver(draw).observe(canvas);
  canvas.onpointerdown = event => {
    if (event.button) return;
    canvas.setPointerCapture(event.pointerId);
    pointers.set(event.pointerId, [event.clientX, event.clientY]);
    status.hidden = true;
  };
  canvas.onlostpointercapture = event => pointers.delete(event.pointerId);
  canvas.onpointermove = event => {
    const last = pointers.get(event.pointerId);
    if (!last) return;
    const x = event.clientX, y = event.clientY;
    pointers.set(event.pointerId, [x,y]);
    if (pointers.size === 1) {
      const gain = 2 * zoom / Math.hypot(canvas.clientWidth, canvas.clientHeight);
      yaw -= gain * (x - last[0]);
      pitch += gain * (y - last[1]);
    } else if (pointers.size === 2) {
      const [a,b] = [...pointers].find(([key]) => key !== event.pointerId)[1];
      zoom *= Math.hypot(last[0]-a,last[1]-b) / Math.max(1,Math.hypot(x-a,y-b));
    }
    draw();
  };
  canvas.addEventListener('wheel', event => {
    event.preventDefault();
    status.hidden = true;
    zoom *= Math.exp(event.deltaY * (event.deltaMode ? 0.055 : 0.0016));
    draw();
  }, {passive:false});
  canvas.onkeydown = event => {
    const step = 0.09 * zoom;
    switch (event.key) {
      case 'ArrowLeft': yaw -= step; break;
      case 'ArrowRight': yaw += step; break;
      case 'ArrowUp': pitch += step; break;
      case 'ArrowDown': pitch -= step; break;
      case '=': case '+': zoom /= 1.2; break;
      case '-': zoom *= 1.2; break;
      case 'Home': center(); break;
      default: return;
    }
    event.preventDefault();
    event.stopPropagation();
    status.hidden = true;
    draw();
  };

  canvas.addEventListener('webglcontextlost',event => {
    event.preventDefault();
    status.textContent = 'Graphics paused. Choose 360° again to reload the view.';
    status.hidden = false;
  });
  canvas.addEventListener('webglcontextrestored',() => { renderer = panoramaRenderer(canvas); });
  return {
    async load(source,angles,columns=8) {
      const id = ++token;
      const image = new Image();
      image.crossOrigin = 'anonymous';
      image.src = source+'preview.webp';
      await image.decode();
      if (token !== id) return;
      renderer.load(image,{columns,size:1536,gutter:6,path:source});
      status.hidden = true;
      view = angles;
      center();
    },
    clear() {
      token++;
      renderer.clear();
    },
    turn(angles) {
      view = angles;
      center();
    },
    viewpoint(eye) {
      // Match the edge rays of this panorama to the live perspective
      // camera, including its fit to a resized or full-screen viewport.
      const aspect = canvas.clientWidth / canvas.clientHeight;
      const lens = Math.max(12,18/aspect)*Math.hypot(1,aspect)/zoom;
      const look = [Math.sin(yaw)*Math.cos(pitch),Math.cos(yaw)*Math.cos(pitch),Math.sin(pitch)];
      return {eye, lens, target:eye.map((x,i)=>x+2*look[i]), autoFocus:true};
    }
  };
}
