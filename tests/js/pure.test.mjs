import test from "node:test";
import assert from "node:assert/strict";
import { hexToRgb, pack, unpack, codeToT, tColor, tLut, roiLut } from "../../site/js/colormap.js";
import { compose, decodeLabels, decodeCodes } from "../../site/js/compose.js";
import { toCanvas, panelSize } from "../../site/js/outline.js";
import { fromWindow, intoWindow, pixelToSlice, sliceToPixel } from "../../site/js/zoom.js";

test("colours pack and unpack", () => {
  assert.deepEqual(hexToRgb("#ef4444"), [239, 68, 68]);
  assert.deepEqual(unpack(pack(1, 2, 3, 4)), [1, 2, 3, 4]);
});

test("value codes and threshold", () => {
  assert.ok(Number.isNaN(codeToT(0, 20)));
  assert.equal(codeToT(128, 20), 0);
  assert.equal(codeToT(255, 20), 20);
  const o = { threshold: 3.72, clip: 20, negative: false };
  assert.equal(tColor(3, o), null);
  assert.equal(tColor(-10, o), null);
  assert.ok(tColor(-10, { ...o, negative: true }));
  const lut = tLut(o);
  assert.equal(lut[0], 0);
  assert.equal(lut[128], 0);
  assert.notEqual(lut[255], 0);
});

test("compose: ROI over t-map, hidden ROIs show the t-map", () => {
  const labels = new Uint16Array([0, 1, 2, 0]);
  const codes = new Uint8Array([0, 255, 255, 255]);
  const rois = [{ key: "A", color: "#ff0000" }, { key: "B", color: "#00ff00" }];
  const tl = tLut({ threshold: 3, clip: 20, negative: false });
  const out = compose(new Uint32Array(4), { labels, roiLut: roiLut(rois, (r) => r.key !== "B"), codes, tLut: tl });
  assert.equal(out[0], 0);
  assert.equal(out[1], pack(255, 0, 0));
  assert.equal(out[2], tl[255]);
  assert.equal(out[3], tl[255]);
});

test("decoders", () => {
  const rgba = new Uint8ClampedArray([3, 1, 0, 255, 0, 0, 0, 0]);
  assert.deepEqual([...decodeLabels(rgba)], [259, 0]);
  assert.deepEqual([...decodeCodes(rgba)], [3, 0]);
});

test("outline transform", () => {
  const rect = { x: 10, y: 20, width: 200, height: 100 };
  assert.deepEqual(toCanvas([[50, 25]], rect, 100, 50), [[110, 70]]);
  // a 100 x 50 window whose top-left pixel is (40, 30)
  assert.deepEqual(toCanvas([[90, 55]], rect, 100, 50, [40, 30]), [[110, 70]]);
  assert.deepEqual(panelSize("X", { X: 1, Y: 7, Z: 5 }), { w: 7, h: 5 });
  assert.deepEqual(panelSize("Z", { X: 3, Y: 7, Z: 5 }), { w: 3, h: 7 });
});

test("zoom window: picture pixels <-> window <-> brainsprite slices", () => {
  const win = { x: 40, y: 30, w: 100, h: 50 };
  assert.deepEqual(intoWindow([40, 30], win), [0, 0]);
  assert.deepEqual(intoWindow([139, 79], win), [99, 49]);
  assert.equal(intoWindow([140, 79], win), null);
  assert.equal(intoWindow([39, 50], win), null);
  assert.deepEqual(fromWindow(intoWindow([77, 66], win), win), [77, 66]);
  assert.deepEqual(pixelToSlice([5, 0], 50), [5, 49]);
  assert.deepEqual(sliceToPixel(pixelToSlice([5, 12], 50), 50), [5, 12]);
});
