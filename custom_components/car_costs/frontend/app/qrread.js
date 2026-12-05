/* Reading a QR from a picture: a photo from the gallery, or a frame of the camera.
 *
 * A photo of a phone is 12 MP (4032 px) and the sticker on the station is small in it: brought down to
 * 800 px its modules are 1–2 px and nothing finds it. So the picture is tried several ways until one
 * works: whole at 800 and 1600 px, the middle 60 % and 40 %, a 3×3 grid of overlapping halves (these
 * at their own size, as sharp as the photo), then whole at full size (at most 3000 px); each one also
 * in grey with the contrast stretched. Within a time limit: a try that would not end in time is left
 * out (what a pixel costs is measured as it goes), and a pause between tries lets the page say
 * "Looking for the QR…".
 *
 * The photo is opened by an <img>: Safari reads HEIC there and turns it as the photo says (EXIF);
 * createImageBitmap only when that fails. Nothing is kept: the picture never leaves the phone. */

/** The decoder: BarcodeDetector where it reads QR codes, else the bundled jsQR (iPhone). */
export async function decoder() {
  if ("BarcodeDetector" in window) {
    try {
      if ((await window.BarcodeDetector.getSupportedFormats()).includes("qr_code")) {
        const detector = new window.BarcodeDetector({ formats: ["qr_code"] });
        return async (canvas) => (await detector.detect(canvas))[0]?.rawValue || null;
      }
    } catch { /* not usable here */ }
  }
  if (!self.jsQR) await import("./vendor/jsQR.js?v=__VERSION__");
  if (!self.jsQR) throw new Error("decoder");
  return async (canvas) => {
    const c = canvas.getContext("2d", { willReadFrequently: true });
    const img = c.getImageData(0, 0, canvas.width, canvas.height);
    return self.jsQR(img.data, img.width, img.height, { inversionAttempts: "attemptBoth" })?.data || null;
  };
}

/** A picture that cannot be opened (not an image, or a format this browser does not read). */
export class Unreadable extends Error {
  constructor(cause) { super("unreadable"); this.cause = cause; }
}

/** Open a file as a picture: { source, width, height, close }. Throws Unreadable. */
export async function loadPicture(file) {
  const url = URL.createObjectURL(file);
  try {
    const img = new Image();
    img.decoding = "async";
    img.src = url;
    await img.decode();
    if (!img.naturalWidth) throw new Error("empty");
    return { source: img, width: img.naturalWidth, height: img.naturalHeight, close: () => URL.revokeObjectURL(url) };
  } catch (first) {
    URL.revokeObjectURL(url);
    try {
      const bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
      return { source: bitmap, width: bitmap.width, height: bitmap.height, close: () => bitmap.close?.() };
    } catch {
      throw new Unreadable(first);
    }
  }
}

/** The parts of a w×h picture to try, in order: { x, y, w, h, side } (side: the long side drawn). */
export function stillTries(w, h, { from = 800 } = {}) {
  const long = Math.max(w, h), list = [], seen = new Set();
  const add = (x, y, cw, ch, side) => {
    const t = { x: Math.round(x), y: Math.round(y), w: Math.round(cw), h: Math.round(ch), side: Math.round(Math.min(side, Math.max(cw, ch))) };
    const key = `${t.x},${t.y},${t.w},${t.h},${t.side}`;
    if (t.w > 0 && t.h > 0 && !seen.has(key)) { seen.add(key); list.push(t); }
  };
  for (const side of [800, 1600]) if (side >= from) add(0, 0, w, h, Math.min(side, long));
  for (const part of [0.6, 0.4]) add(w * (1 - part) / 2, h * (1 - part) / 2, w * part, h * part, 1600);
  for (const fy of [0, 0.25, 0.5]) for (const fx of [0, 0.25, 0.5]) add(w * fx, h * fy, w / 2, h / 2, 1600);
  add(0, 0, w, h, Math.min(3000, long));
  return list;
}

/** Grey, with the darkest 2 % black and the lightest 2 % white. */
export function stretch(canvas) {
  const c = canvas.getContext("2d", { willReadFrequently: true });
  const img = c.getImageData(0, 0, canvas.width, canvas.height), d = img.data, n = d.length / 4;
  const grey = new Uint8ClampedArray(n), hist = new Uint32Array(256);
  for (let i = 0; i < n; i++) { const v = (d[i * 4] * 77 + d[i * 4 + 1] * 150 + d[i * 4 + 2] * 29) >> 8; grey[i] = v; hist[v]++; }
  let lo = 0, hi = 255, sum = 0;
  while (lo < 255 && (sum += hist[lo]) < n * 0.02) lo++;
  sum = 0;
  while (hi > 0 && (sum += hist[hi]) < n * 0.02) hi--;
  const span = Math.max(1, hi - lo);
  for (let i = 0; i < n; i++) { const v = ((grey[i] - lo) * 255) / span; d[i * 4] = d[i * 4 + 1] = d[i * 4 + 2] = v; }
  c.putImageData(img, 0, 0);
  return canvas;
}

function draw(canvas, source, t) {
  const scale = Math.min(1, t.side / Math.max(t.w, t.h));
  canvas.width = Math.max(1, Math.round(t.w * scale));
  canvas.height = Math.max(1, Math.round(t.h * scale));
  canvas.getContext("2d", { willReadFrequently: true }).drawImage(source, t.x, t.y, t.w, t.h, 0, 0, canvas.width, canvas.height);
  return canvas;
}

const pause = () => new Promise((r) => setTimeout(r, 0));

/** Try the parts of a picture until one gives a QR: { text, tries, ms, timeUp }. */
export async function readStill(source, width, height, read, { budget = 3000, from = 800, canvas = document.createElement("canvas"), stop = () => false } = {}) {
  const start = performance.now(), spent = () => performance.now() - start;
  let tries = 0, perPx = 0, timeUp = false;   // perPx: ms a pixel costs here, the slowest seen
  for (const t of stillTries(width, height, { from })) {
    const scale = Math.min(1, t.side / Math.max(t.w, t.h)), px = t.w * t.h * scale * scale;
    for (const grey of [false, true]) {
      if (stop()) return { text: null, tries, ms: spent(), timeUp: false };
      if (tries && spent() + px * perPx * (grey ? 1.5 : 1) > budget) { timeUp = true; continue; }
      const began = performance.now();
      tries++;
      draw(canvas, source, t);
      if (grey) stretch(canvas);
      let text = null;
      try { text = await read(canvas); } catch { /* this part, not the picture */ }
      if (text) return { text, tries, ms: spent(), timeUp: false };
      perPx = Math.max(perPx, (performance.now() - began) / px / (grey ? 1.5 : 1));
      await pause();
    }
  }
  return { text: null, tries, ms: spent(), timeUp };
}
