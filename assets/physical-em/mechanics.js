// Measurements from the three MuJoCo reports in mechanics.zip, rounded for display.
const sem = {
  label: "SEM",
  method: "The fixture pushes and turns the tools, door, adapter and holder. The loose stub moves through contact with the tweezer tips, the bore and the set screw. The driver turns the screw by pressing against the faces of the hex socket.",
  results: [
    "All nine SEM tasks passed in fixture runs. The simulator rejected all 16 altered procedures. Across the successful runs, the largest instantaneous overlap between two contact surfaces was 0.0982 mm. MuJoCo allows a small overlap when solving for contact forces.",
    "The geometry test sent 2,470 rays through 19 bores in the four-arm holder, disk, sleeve and stage. All rays cleared the visible surfaces and the collision shapes.",
    "The door slid 317 mm. In full loading tests, the specimen cleared the MAX gauge by 1.16 mm on the four-arm holder and 1.43 mm on the disk. In the room task the gap was 4.11 mm. Closing the door over a high specimen or leaving the gauge on the stage triggered a fault."
  ],
  dimensions: "The PELCO 16111 stub has a 12.7 mm head and a 3.2 mm pin, 8 mm long. The 15417 disk holds 12 stubs and measures 62 mm across by 10.7 mm thick.",
  sources: {
    "Stub drawing": "https://tedpella.com/SEM_html/16111dr.jpg",
    "Pin lengths": "https://tedpella.com/SEM_html/SEMpinmount.aspx",
    "Disk catalog (PDF)": "https://www.tedpella.com/pdfs_html/PELCO-SEM-Holders-Modular-Concept.pdf"
  },
  assumptions: [
    "Estimated dimensions include the pin bores (3.40 mm in the four-arm holder, 3.30 mm in the disk), the 55 mm gauge and the 0.75 mm mounting pitch. Set screws in the model are M3 × 0.5 and 6-32 UNC, respectively.",
    "The mount engages after 30° of rotation in contact, within 0.12 mm radially, 0.10 mm axially and 1.5° of alignment. A constraint then couples the parts to a helical follower. The shaped collision surfaces, compliant screw tip and sliding friction coefficients (0.45 at the tweezers, 0.42 on parts and 0.26 in the socket) are approximations."
  ]
};

const bench = {
  label: "TEM bench",
  method: "The fixture prescribes the motion of the tweezers and pin tool and applies torque to the spring-loaded tweezer leaves. Contact with the points lifts the grid, spacer and clip. In robot trials the grader also checks loads on both leaves from the hands.",
  results: [
    "Both holders passed the loading and unloading tests. The tweezers returned each grid to a slot in its box. During the loading tests both holders retained the grid under reversed gravity for 250 ms and passed again when gravity was restored.",
    "In a separate check from the single-tilt starting pose, an inverse-kinematics solver used the full model geometry to command the robot’s right arm and hand. Its thumb and index pads lifted the tweezers 33.2 mm. Loads of 1.244 N and 1.250 N on the leaves closed the tips with 39.55 mN of contact force. The tips reopened to 2.59 mm in midair. The grid stayed in its box.",
    "In single-tilt controls, a 0.10 mN pinch setting failed to lift the grid. At 1.00 mN the grid rose 11 mm. A 1.2 mm miss left it in the box. The simulator rejected a test step that started with the grid embedded in the box.",
    "With the grid held vertically above its box, the measured normal load was 1.004 mN at each tip. The upward force balanced the grid’s 7.99 µN weight. At sliding friction coefficients of 0.15, 0.30 and 0.45, the height changed by less than 1 µm in 25 ms.",
    "Starting from the same grip, reducing tip friction to 0.001 let the grid slip free and fall 2.77 mm in 25 ms. Opening the tweezers at the usual coefficient of 0.30 let it fall 2.49 mm. Both tests ended with zero contact force at the tips.",
    "Grid overlap is the greatest instantaneous penetration of the grid into another contact surface during a run. MuJoCo models contacts as slightly compliant."
  ],
  dimensions: "The 200-mesh copper grid is 3.05 mm across and 20 µm thick. The visible Gilder pattern has 90 µm holes on a 125 µm pitch. The mass (0.815 mg) and inertia account for the open mesh. The collision surface is a solid disk.",
  sources: {
    "Grid catalog (PDF)": "https://www.tedpella.com/pdfs_html/TEM-Grids-Ted-Pella.pdf",
    "SPI G200 dimensions": "https://www.2spi.com/item/2020c-xa/"
  },
  assumptions: [
    "The estimated single-tilt seat and aperture diameters are 3.50 mm and 2.30 mm. The double-tilt values are 3.24 mm and 2.20 mm. The lever bore is 0.90 mm across and 3 mm deep.",
    "Spring stiffness, the 0.50 N crush threshold and sliding friction coefficients are estimates. The model uses 0.30 at the tweezer tips, 0.25 at seats and clips and 0.82 at the handles."
  ]
};

const column = {
  label: "TEM column",
  method: "The fixture moves a pair of jaws that grip the holder knob by friction. A second pair handles the double-tilt plug. The column guide and keeper block out-of-sequence motions. The fixture also applies force at the enclosure door.",
  results: [
    "The insertion and removal tests passed for both holders. After removal, the jaws supported 2.75 N with the single-tilt holder and 2.78 N with the double-tilt holder. With just 0.60 N of grip per jaw, the single-tilt holder slipped.",
    "All 650 test rays cleared both the visible surfaces and the collision shapes. Of these, 130 ran from 7.5 mm outside the port to 206 mm inside the column. The other 520 passed through the two storage tubes and their bushings.",
    "Both original TEM models excluded contact between the enclosure door panel and its frame through their MuJoCo collision masks. The revised models enable contact between those parts. In both versions, the parked single-tilt holder cleared the moving panel by at least 232.5 mm and the double-tilt holder by at least 216.8 mm.",
    "A 112° door sweep at 450 positions cleared both parked and seated holders, the cable and the robot at its starting pose. The robot had at least 29.5 mm of clearance. In a motion test the door opened 111.28° freely and stopped at 39.47° against an obstruction.",
    "MuJoCo allows some surface overlap to model contact. The largest overlaps in double-tilt insertion and removal were 0.295 mm at the connector and 0.484 mm at the cable. The reports measure compression of the fixture’s jaw pads separately."
  ],
  dimensions: "The guide pin follows a slot, pauses at the airlock and turns before the final slide. The Tecnai instructions describe an approximately 120° counterclockwise turn. The Princeton Titan manual gives a three-minute pump cycle. The simulation shortens the cycle to three seconds.",
  sources: {
    "Tecnai column guide (PDF)": "https://www.dartmouth.edu/emlab/docs/fei_tecnai_f20_column_description_doc.pdf",
    "Titan manual (PDF)": "https://iac.princeton.edu/manuals/FEI%20Operations%20Manual%20Titan_2017_03.pdf"
  },
  assumptions: [
    "Model dimensions include a 17.44 mm liner bore, an airlock stop at 165.2 mm and a 214.2 mm stroke. The nominal turn is −120°. Holder mass is 280 g. The keeper retracts on a timer once the holder reaches the stop.",
    "The liner, lock, rests and flexible cable are engineering approximations. Sliding friction coefficients are 0.095 at the liner, 0.78 at the holder and rests, 0.39 at the keeper and 0.44 on the cable."
  ]
};

const tests = {
  "sem.clamp": {
    family: sem,
    label: "Stub fit",
    title: "Seat a stub pin",
    action: "The tweezers first miss the four-arm holder’s bore, then recenter the pin and release the stub. Separate tests tighten the side screw on both holders.",
    readings: {
      "Pin depth after release": "8.00 mm",
      "Force at each tweezer tip": "0.388 N",
      "Pin clamping force, four-arm holder": "1.18 N",
      "Pin clamping force, disk": "1.68 N"
    },
    failures: "At a 1.50 mm offset, the pin stopped within 0.19 µm of the holder face. A hex driver 3 mm off-center transferred zero turns to either screw.",
    tasks: {
      "Four-arm": {"sem.clamp": "Clamp stub"}
    }
  },
  "sem.mount": {
    family: sem,
    label: "Stage mount",
    title: "Mount the four-arm holder",
    action: "The fixture places the height sleeve on the stage and presses the stem against the bore. Clockwise turns lower the flange onto the sleeve.",
    readings: {
      "Travel under an 8 N press": "0 mm",
      "Clockwise turns": "7.93",
      "Stem travel after turning": "5.95 mm",
      "Load on the sleeve": "0.91 N"
    },
    failures: "Reversing the turn, tilting by 4° or shifting the thread by 0.42 mm gave zero travel on either mount. Without the sleeve, the four-arm stem threaded in but the flange failed the seating check.",
    tasks: {
      "Four-arm": {"sem.open": "Open", "sem.mount": "Mount", "sem.load": "Load"},
      "Room": {"sem_room.mount": "Mount and check height"}
    }
  },
  "sem_disk.clamp": {
    family: sem,
    label: "Disk clamp",
    title: "Secure the pin with a radial screw",
    action: "The fixture seats the stub in the disk. A hex driver engages the screw and turns it until the pin bears against the bore wall.",
    readings: {
      "Pin depth after release": "8.00 mm",
      "Set screw travel": "0.804 mm",
      "Driver torque": "2.23 mN·m",
      "Pin clamping force": "1.68 N"
    },
    failures: "With the pin 1.50 mm off center, the insertion depth was zero. The driver started 3 mm above the socket axis and 2.7 mm farther out to clear the disk. It missed the socket and the screw applied no force.",
    tasks: {"Disk": {"sem_disk.clamp": "Clamp stub"}}
  },
  "sem_disk.load": {
    family: sem,
    label: "Disk mount",
    title: "Mount the disk and check clearance",
    action: "The base threads into the stage. The loaded disk turns down onto the rod and rests on the height wheel. The MAX gauge checks the specimen height.",
    readings: {
      "Base turns in the stage": "5.87",
      "Base travel along the thread": "4.41 mm",
      "Disk turns": "7.46",
      "Disk travel along the thread": "5.60 mm",
      "Specimen height": "53.57 mm",
      "Clearance below the gauge": "1.43 mm"
    },
    failures: "At the original height setting the specimen stood 57.27 mm above the stage. Closing the door in that configuration failed the 55 mm height check.",
    tasks: {"Disk": {"sem_disk.open": "Open", "sem_disk.mount": "Mount", "sem_disk.load": "Load"}}
  },
  "tem_bench.st_load": {
    family: bench,
    label: "Single tilt",
    title: "Clamp a grid under the lever",
    action: "A pin tool raises the retaining ring. The tweezers lift the grid by its rim, lay it flat in the seat and withdraw before the ring closes.",
    readings: {
      "Grid lift": "62.0 mm",
      "Closed clamp force": "6.31 mN",
      "Peak grid overlap, loading": "4.90 µm",
      "Peak grid overlap, unloading": "0.75 µm"
    },
    failures: "With the ring open, the grid rose 24.06 mm in 70 ms under reversed gravity. Pinching at 0.55 N triggered the grid crush fault.",
    tasks: {
      "Single tilt": {"tem_bench.st_load": "Load grid", "tem_bench.st_unload": "Unload grid"}
    }
  },
  "tem_bench.dt_load": {
    family: bench,
    label: "Double tilt",
    title: "Secure a grid with a clip",
    action: "The tweezers place the grid and spacer, slide the clip’s rear tabs under two lips and press the front past a spring catch.",
    readings: {
      "Peak load on the clip": "45.8 mN",
      "Peak catch travel": "93.1 µm",
      "Peak grid overlap, loading": "3.86 µm",
      "Peak grid overlap, unloading": "4.08 µm"
    },
    failures: "The loading check failed with the grid and spacer seated and the clip unlatched. With the catch engaged, the grid remained in the holder through 250 ms of reversed gravity.",
    tasks: {
      "Double tilt": {"tem_bench.dt_load": "Load grid", "tem_bench.dt_unload": "Unload grid"}
    }
  },
  "tem_room.insert": {
    family: column,
    label: "Single tilt",
    title: "Carry a holder to the column",
    action: "Test jaws carry the single-tilt holder from its storage tube to the airlock. After pumping, the jaws turn and seat the holder. The enclosure closes.",
    readings: {
      "Final insertion depth": "214.37 mm",
      "Final rotation": "−119.15°",
      "Peak contact overlap": "0.099 mm",
      "Total simulated time": "28.20 s"
    },
    failures: "Starting 60° out of alignment stopped the holder at a depth of 120.79 mm. A 30 mm lateral miss stopped it at 26.99 mm. Both fell short of the airlock.",
    tasks: {
      "Single tilt": {"tem.open": "Open", "tem.insert": "Insert", "tem.remove": "Remove"},
      "Room": {"tem_room.insert": "Carry and insert"}
    }
  },
  "tem_dt.insert": {
    family: column,
    label: "Double tilt",
    title: "Insert a double-tilt holder",
    action: "One pair of test jaws guides the holder into the airlock. A second pair connects the tilt cable while the airlock pumps. The holder then turns and slides into its seat.",
    readings: {
      "Cable connected": "6.30 s",
      "Airlock ready": "7.02 s",
      "Final insertion depth": "214.09 mm",
      "Final rotation": "−116.41°"
    },
    failures: "In a single-tilt test of the shared airlock, the jaws tried a −45° turn before pumping finished. The keeper stopped the holder at −10.62°.",
    tasks: {
      "Double tilt": {"tem_dt.open": "Open", "tem_dt.insert": "Insert", "tem_dt.remove": "Remove"}
    }
  }
};

const $ = selector => document.querySelector(selector);
const clips = $("#clips");
const player = $(".player");
const video = $("video");
const chapter = $("#chapter");
const controls = $("fieldset");
const frame = $("#frame");
const start = $("#start");
const play = $(".play");
const speed = $("#speed");
const status = $("#status");
const links = new Map();
const clipFor = new Map();
let catalog;
let current;
let recording;
let request;
let objectURL;
const section = $("#section");
const sectionToggle = $("#section-toggle");
const sectionCanvas = $("#section-drawing");
const sectionColors = ["#49596d", "#bd5315", "#08776c", "#7a54a7", "#28699d"];
const planes = {
  "sem.clamp": "Through the stub bore and the side screw.",
  "sem.mount": "Through the stage bore and height sleeve. The lip follows the thread as it turns.",
  "sem_disk.clamp": "Through the disk bore and the side screw.",
  "sem_disk.load": "Through the stage axis. The plane turns with the disk to show the specimen beneath the gauge.",
  "tem_bench.st_load": "Across the holder aperture and retaining ring.",
  "tem_bench.dt_load": "Across the holder aperture, spacer and clip.",
  "tem_dt.insert": "Along the column bore. The holder enters from the left.",
  "tem_room.insert": "Along the column bore. The holder enters from the left."
};
let profile;
let zoomCenter;
let pageToSection;

function node(tag, text = "") {
  const element = document.createElement(tag);
  element.textContent = text;
  return element;
}

function link(text, href) {
  const anchor = node("a", text);
  anchor.href = href;
  return anchor;
}

const trial = id => "./physical-em.html?task=" + id;
const media = stem => catalog.media + "mechanics/" + stem;

for (const [stem, test] of Object.entries(tests)) {
  const item = link("", "?task=" + stem);
  const name = node("span", test.label);
  name.prepend(node("small", test.family.label));
  item.append(name);
  item.addEventListener("click", event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (current === stem) return;
    history.pushState(null, "", item.href);
    selectTest();
  });
  for (const group of Object.values(test.tasks)) {
    for (const id of Object.keys(group)) clipFor.set(id, stem);
  }
  links.set(stem, item);
  clips.append(item);
}

function selectTest() {
  const task = new URLSearchParams(location.search).get("task");
  const stem = clipFor.get(task) || "sem.clamp";
  $("#robot").href = trial(clipFor.has(task) ? task : stem);
  if (current === stem) return;
  links.get(current)?.removeAttribute("aria-current");
  current = stem;
  const item = links.get(stem);
  item.setAttribute("aria-current", "page");
  clips.scrollLeft = item.offsetLeft - clips.offsetLeft - (clips.clientWidth - item.offsetWidth) / 2;
  const test = tests[stem];
  const family = test.family;
  document.title = test.title + " · Microscope mechanics · Quantum Lab";
  $("#case").textContent = test.title;
  $("#action").textContent = test.action;
  $("#failures").textContent = test.failures;
  $("#method").textContent = family.method;
  const numbers = $("#numbers");
  numbers.replaceChildren();
  for (const [key, value] of Object.entries(test.readings)) {
    numbers.append(node("dt", key), node("dd", value));
  }
  const p = text => node("p", text);
  $("#further").replaceChildren(...family.results.map(p));
  if (family === column) {
    const address = "./physical-em.html?task=tem.open&mode=images&angle=clearance-";
    const door = p("Compare the end of the two enclosure tests. ");
    door.append(link("Free to open", address + "free"), " · ", link("Fixed block in the doorway", address + "block"));
    $("#further").append(door);
  }
  const sources = node("p");
  for (const [label, href] of Object.entries(family.sources)) {
    sources.append(link(label, href), " ");
  }
  $("#model").replaceChildren(p(family.dimensions), sources, ...family.assumptions.map(p));
  const tasks = $("#tasks");
  tasks.replaceChildren();
  for (const [group, entries] of Object.entries(test.tasks)) {
    const row = node("div");
    row.className = "task";
    row.append(node("span", group));
    for (const [id, label] of Object.entries(entries)) {
      const anchor = link(label, trial(id));
      anchor.setAttribute("aria-label", family.label + ", " + group + ", " + label);
      anchor.title = id;
      row.append(anchor);
    }
    tasks.append(row);
  }
  if (catalog) loadClip();
}

function message(text, failed = false) {
  status.hidden = false;
  $("#status span").textContent = text;
  $("#status button").hidden = !failed;
  controls.disabled = chapter.disabled = true;
  sectionToggle.disabled = true;
  start.hidden = true;
}

async function get(url, signal) {
  const response = await fetch(url, { signal });
  if (!response.ok) throw new Error("HTTP " + response.status);
  return response;
}

async function loadClip() {
  request?.abort();
  request = new AbortController();
  const { signal } = request;
  recording = null;
  profile = null;
  zoomCenter = null;
  section.hidden = $("#section-note").hidden = sectionCanvas.hidden = true;
  sectionToggle.setAttribute("aria-pressed", "false");
  video.pause();
  video.removeAttribute("src");
  video.load();
  if (objectURL) URL.revokeObjectURL(objectURL);
  message("Loading recording…");
  frame.value = frame.max = 0;
  chapter.replaceChildren();
  $("#chapter-text").textContent = tests[current].title;
  $("#frame-count").textContent = $("#seconds").textContent = "—";
  const path = media(current);
  video.poster = path + ".webp";
  video.setAttribute("aria-label", tests[current].title);
  $("#movie").href = path + ".mp4";
  $("#times").href = path + ".json";
  try {
    const [timeline, movie] = await Promise.all([
      get(path + ".json", signal).then(r => r.json()),
      get(path + ".mp4", signal).then(r => r.blob())
    ]);
    if (signal.aborted) return;
    const { fps, times, titles } = timeline;
    if (!(fps > 0) || !times?.length || !times.every(Number.isFinite) || titles?.length !== times.length) {
      throw new Error("Invalid frame data");
    }
    recording = { fps, times, titles, chapters: [] };
    titles.forEach((title, i) => {
      if (i === 0 || title !== titles[i - 1]) chapter.add(new Option(title, i));
      recording.chapters.push(chapter.length - 1);
    });
    frame.max = times.length - 1;
    // The media server may serve MP4 as binary data or ignore range requests.
    objectURL = URL.createObjectURL(movie.slice(0, movie.size, "video/mp4"));
    video.src = objectURL;
  } catch (error) {
    if (signal.aborted) return;
    request.abort();
    message("Unable to load the recording. " + error.message, true);
  }
}

function displayFrame(i) {
  const { titles, times, chapters } = recording;
  chapter.selectedIndex = chapters[i];
  frame.value = i;
  $("#chapter-text").textContent = titles[i];
  $("#seconds").textContent = times[i].toFixed(3) + " s";
  $("#frame-count").textContent = (i + 1) + " / " + times.length;
  frame.setAttribute("aria-valuetext", "Frame " + (i + 1) + " of " + times.length);
  $("#previous").disabled = i === 0;
  $("#next-frame").disabled = i === times.length - 1;
  if (!section.hidden && profile) drawSection(i);
}

// Draw the plane intersections in millimetres, at the same scale on both axes.
function drawSection(i) {
  const width = sectionCanvas.clientWidth;
  const height = sectionCanvas.clientHeight;
  if (!width || !height) return;
  const ctx = sectionCanvas.getContext("2d");
  const density = window.devicePixelRatio || 1;
  const w = Math.round(width * density);
  const h = Math.round(height * density);
  if (sectionCanvas.width !== w || sectionCanvas.height !== h) {
    sectionCanvas.width = w;
    sectionCanvas.height = h;
  }
  ctx.setTransform(density, 0, 0, density, 0, 0);
  ctx.clearRect(0, 0, width, height);
  const [left, right, bottom, top] = profile.bounds;
  const zoom = zoomCenter ? 4 : 1;
  const k = zoom * Math.min((width - 16) / (right - left), (height - 34) / (top - bottom));
  if (k <= 0) return;
  ctx.save();
  ctx.beginPath();
  ctx.rect(5, 5, width - 10, height - 29);
  ctx.clip();
  ctx.translate(width / 2, (height - 20) / 2);
  ctx.scale(k, -k);
  ctx.translate(-(zoomCenter?.x ?? (left + right) / 2), -(zoomCenter?.y ?? (top + bottom) / 2));
  pageToSection = ctx.getTransform().inverse().scale(density);
  ctx.beginPath();
  ctx.rect(left, bottom, right - left, top - bottom);
  ctx.clip();
  // Parts are unions of convex MuJoCo geoms. Fill each union as one path
  // to avoid drawing outlines along artificial seams inside the same part.
  Object.values(profile.frames[i]).forEach((indices, layer) => {
    ctx.beginPath();
    for (const index of indices) {
      const xy = profile.paths[index];
      ctx.moveTo(xy[0] / 1e5, xy[1] / 1e5);
      for (let j = 2; j < xy.length; j += 2) ctx.lineTo(xy[j] / 1e5, xy[j + 1] / 1e5);
      ctx.closePath();
    }
    ctx.fillStyle = sectionColors[layer];
    ctx.fill();
  });
  ctx.restore();
  const scale = profile.scale / zoom;
  const end = 12 + k * scale;
  ctx.fillStyle = "#142d33";
  ctx.fillRect(12, height - 12, end - 12, 2);
  for (const x of [12, end]) ctx.fillRect(x - 1, height - 15, 2, 8);
  ctx.font = "600 13px " + getComputedStyle(sectionCanvas).fontFamily;
  ctx.fillText(scale + " mm", end + 8, height - 7);
  ctx.textAlign = "right";
  ctx.fillText(zoomCenter ? "Zoom out" : "Zoom in", width - 10, height - 7);
  ctx.textAlign = "start";
  sectionCanvas.setAttribute("aria-pressed", String(Boolean(zoomCenter)));
}

sectionCanvas.onclick = event => {
  if (!profile) return;
  const [left, right, bottom, top] = profile.bounds;
  const point = pageToSection.transformPoint({ x: event.offsetX, y: event.offsetY });
  const center = point.x >= left && point.x <= right && point.y >= bottom && point.y <= top
    ? point : { x: (left + right) / 2, y: (top + bottom) / 2 };
  zoomCenter = zoomCenter ? null : center;
  drawSection(Number(frame.value));
};
sectionCanvas.onkeydown = event => {
  if (![" ", "Enter"].includes(event.key)) return;
  event.preventDefault();
  event.stopPropagation();
  sectionCanvas.click();
};

async function sectionView() {
  const show = section.hidden;
  section.hidden = !show;
  $("#section-note").hidden = !show;
  sectionToggle.setAttribute("aria-pressed", String(show));
  if (!show) return;
  start.hidden = true;
  $("#section-note").textContent = planes[current] +
    " Select a point to magnify it 4×. Colors show the MuJoCo contact shapes that intersect this plane. Curved edges are approximated.";
  if (profile) {
    drawSection(Number(frame.value));
    return;
  }
  const { signal } = request;
  const info = $("#section-message");
  info.hidden = false;
  info.textContent = "Loading cross-section…";
  $("#section-key").replaceChildren();
  try {
    const response = await get(media(current) + ".section.gz", signal);
    const stream = response.body.pipeThrough(new DecompressionStream("gzip"));
    const data = await new Response(stream).json();
    if (signal.aborted) return;
    if (data.task !== current || data.frames.length !== recording.times.length ||
        recording.times.some((t, i) => t !== data.times[i])) throw Error("Frame mismatch");
    profile = data;
    info.hidden = true;
    sectionCanvas.hidden = false;
    sectionCanvas.setAttribute("aria-label", "Magnify the section. " + planes[current]);
    const labels = Object.keys(profile.frames[0]).map((name, index) => {
      const tag = node("li", name);
      tag.style.setProperty("--part-color", sectionColors[index]);
      return tag;
    });
    $("#section-key").replaceChildren(...labels);
    drawSection(Number(frame.value));
  } catch (error) {
    if (!signal.aborted) info.textContent = "Unable to load this section. Toggle the section to retry.";
  }
}

sectionToggle.onclick = sectionView;
new ResizeObserver(() => {
  if (profile && !section.hidden) drawSection(Number(frame.value));
}).observe(sectionCanvas);

function seek(index) {
  const i = Math.max(0, Math.min(index, frame.max));
  video.pause();
  play.textContent = "Play";
  start.hidden = true;
  // Seek inside the frame to avoid rounding to the preceding one.
  video.currentTime = (i + .1) / recording.fps;
  displayFrame(i);
}

video.addEventListener("loadeddata", () => {
  if (!recording) return;
  status.hidden = true;
  controls.disabled = chapter.disabled = false;
  sectionToggle.disabled = false;
  video.playbackRate = Number(speed.value);
  seek(0);
  start.hidden = false;
});

video.addEventListener("error", () => {
  if (video.error) message("Unable to play this recording. Try the MP4 link below.", true);
});

function sync() {
  if (!recording || controls.disabled || video.seeking) return;
  const i = Math.floor(video.currentTime * recording.fps + .0001);
  displayFrame(Math.min(i, Number(frame.max)));
}

if (video.requestVideoFrameCallback) {
  const follow = (now, { mediaTime }) => {
    if (recording && !video.paused && !video.seeking) {
      displayFrame(Math.min(Math.round(mediaTime * recording.fps), Number(frame.max)));
    }
    video.requestVideoFrameCallback(follow);
  };
  video.requestVideoFrameCallback(follow);
} else {
  video.addEventListener("timeupdate", sync);
}
video.addEventListener("seeked", sync);
video.addEventListener("pause", () => {
  play.textContent = "Play";
  sync();
});
video.addEventListener("play", () => {
  play.textContent = "Pause";
  start.hidden = true;
});

function toggle() {
  if (controls.disabled) return;
  if (document.activeElement === start) player.focus({ preventScroll: true });
  if (video.paused) {
    if (video.ended) seek(0);
    video.play().catch(error => {
      if (error.name !== "AbortError") message("Unable to start playback.", true);
    });
  } else {
    // The media clock can advance beyond the last presented frame at pause.
    seek(Number(frame.value));
  }
}

play.onclick = start.onclick = video.onclick = toggle;
frame.oninput = () => seek(Number(frame.value));
chapter.onchange = () => seek(Number(chapter.value));
speed.onchange = () => { video.playbackRate = Number(speed.value); };
$("#previous").onclick = () => seek(Number(frame.value) - 1);
$("#next-frame").onclick = () => seek(Number(frame.value) + 1);

player.addEventListener("keydown", event => {
  if (controls.disabled || event.target.matches("input,select") || event.altKey || event.metaKey || event.ctrlKey) return;
  if (event.key === "ArrowRight") seek(Number(frame.value) + 1);
  else if (event.key === "ArrowLeft") seek(Number(frame.value) - 1);
  else if (event.key === " " && !event.target.matches("button")) toggle();
  else return;
  event.preventDefault();
});
const fullScreen = $("#full-screen");
fullScreen.hidden = !document.fullscreenEnabled && !video.webkitEnterFullscreen;
fullScreen.onclick = () => {
  if (document.fullscreenElement) document.exitFullscreen();
  else if (document.fullscreenEnabled) player.requestFullscreen();
  else video.webkitEnterFullscreen();
};

async function loadCatalog() {
  message("Loading recording…");
  try {
    const response = await get("./physical-em/catalog.json");
    catalog = await response.json();
    for (const [stem, item] of links) {
      const image = new Image();
      image.alt = "";
      image.src = media(stem) + ".webp";
      item.prepend(image);
    }
    $("#data").href = catalog.repo + "/releases/download/" + catalog.release + "/mechanics.zip";
    $("#files").hidden = false;
    loadClip();
  } catch (error) {
    message("Unable to load the catalog. " + error.message, true);
  }
}

$("#status button").onclick = () => catalog ? loadClip() : loadCatalog();
window.addEventListener("popstate", selectTest);
$(".workspace").hidden = false;
selectTest();
loadCatalog();
