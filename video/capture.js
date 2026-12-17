// Echte App-Zustaende (V1.1) in Bildfolgen aufnehmen. node capture.js
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const LIBS = '/tmp/claude-0/s/690181142479/scratchpad/libs/node_modules';
const OUT = path.join(__dirname, 'assets/ui/seq'); fs.mkdirSync(OUT, { recursive: true });
const local = {
  'jszip.min.js': LIBS + '/jszip/dist/jszip.min.js',
  'jspdf.umd.min.js': LIBS + '/jspdf/dist/jspdf.umd.min.js',
  'pdf.min.js': LIBS + '/pdfjs-dist/build/pdf.min.js',
  'pdf.worker.min.js': LIBS + '/pdfjs-dist/build/pdf.worker.min.js',
};
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true, acceptDownloads: true });
  const p = await ctx.newPage();
  await p.route(/cdnjs\.cloudflare\.com/, r => {
    const f = Object.keys(local).find(k => r.request().url().endsWith(k));
    return f ? r.fulfill({ path: local[f], contentType: 'application/javascript' }) : r.abort();
  });
  p.on('pageerror', e => console.log('PAGEERR', e.message));
  await p.goto('file:///home/user/nibtype/index.html'); await p.waitForTimeout(1500);
  let n = 0;
  const shot = async (name) => { await p.waitForTimeout(120); await p.screenshot({ path: `${OUT}/${name}.png` }); };
  const tab = async (t) => { await p.click(`.bottom-nav [data-tab="${t}"]`); await p.waitForTimeout(500); };
  const view = async (v) => { await p.click(`[data-mobile-view="${v}"]`); await p.waitForTimeout(450); };

  // --- 1. Hero / Clean Black: Editor und Vorschau
  await p.fill('#textInput', '');
  await p.evaluate(() => document.querySelector('[data-preset="note"]').click()); await p.waitForTimeout(300);
  await shot('c1_editor'); await view('preview'); await shot('c1_preview'); await view('editor');

  // --- 2. Glyph-Pool: Pad mit V1..V3
  await tab('handwriting');
  await p.evaluate(() => { const cells=[...document.querySelectorAll('#glyphGrid .glyph-cell')]; const c=cells.find(x=>x.textContent.trim().endsWith('a')&&!x.textContent.includes('A')); (cells[26]||c).click(); });
  await p.waitForTimeout(300);
  const pad = await p.$('#glyphPad'); const bb = await pad.boundingBox();
  const draw = async (pts) => {
    await p.mouse.move(bb.x + pts[0][0] * bb.width, bb.y + pts[0][1] * bb.height); await p.mouse.down();
    for (const q of pts.slice(1)) await p.mouse.move(bb.x + q[0] * bb.width, bb.y + q[1] * bb.height, { steps: 4 });
    await p.mouse.up();
  };
  const circ = (cx, cy, rx, ry, a0, a1) => { const o = []; for (let i = 0; i <= 18; i++) { const a = a0 + (a1 - a0) * i / 18; o.push([cx + rx * Math.cos(a), cy + ry * Math.sin(a)]); } return o; };
  const variants = [
    [circ(.42, .55, .12, .10, -0.5, 5.8), [[.54, .42], [.54, .66], [.57, .70]]],
    [circ(.44, .56, .10, .13, -0.3, 5.9), [[.55, .40], [.56, .70]]],
    [circ(.40, .54, .14, .09, -0.6, 5.7), [[.53, .43], [.52, .70], [.56, .72]]],
  ];
  await p.evaluate(() => document.querySelector('[data-variant="0"]').click());
  for (let v = 0; v < 3; v++) {
    await p.evaluate((v) => document.querySelector(`[data-variant="${v}"]`).click(), v); await p.waitForTimeout(250);
    await shot(`c2_pad_v${v + 1}_empty`);
    for (const s of variants[v]) await draw(s);
    await shot(`c2_pad_v${v + 1}`);
    await p.click('#btnPadSaveNext'); await p.waitForTimeout(250);
    await p.evaluate(() => { const cells=[...document.querySelectorAll('#glyphGrid .glyph-cell')]; cells[26].click(); }); await p.waitForTimeout(200);
  }
  await shot('c2_pad_pool');

  // --- 3. Imperfektionen: Stil-Tab, Schalter an/aus + Druck
  await tab('write'); await p.fill('#textInput', 'Natürliche Handschrift:\nHallo Welt, das ist NibType.\nMama kam spät nach Hause.');
  await p.evaluate(() => document.querySelector('[data-subtab="style"]').click()); await p.waitForTimeout(300);
  await shot('c3_style_on');
  await p.evaluate(() => { const e = document.getElementById('imperfectionsEnabled'); e.checked = false; e.dispatchEvent(new Event('input', {bubbles:true})); e.dispatchEvent(new Event('change', {bubbles:true})); }); await p.waitForTimeout(300);
  await shot('c3_style_off');
  await view('preview'); await shot('c3_prev_off'); await view('editor');
  await p.evaluate(() => { const e = document.getElementById('imperfectionsEnabled'); e.checked = true; e.dispatchEvent(new Event('input', {bubbles:true})); e.dispatchEvent(new Event('change', {bubbles:true})); }); await p.waitForTimeout(300);
  await view('preview'); await shot('c3_prev_on'); await view('editor');

  // --- 4. Mathe: tippen
  await p.evaluate(() => document.querySelector('[data-subtab="text"]').click()); await p.waitForTimeout(200);
  await p.fill('#textInput', '');
  const math = 'Satz: x^2 + \\frac{a}{b} = \\sqrt{y}\n\\alpha + \\pi = \\sum_{i=1}^{n} i';
  await p.click('#textInput'); let k = 0;
  for (const ch of math) { await p.keyboard.type(ch); k++; if (k % 3 === 0 || ch === '\n') await shot(`c4_type_${String(k).padStart(3, '0')}`); }
  await shot('c4_type_end'); await view('preview'); await shot('c4_math_preview'); await view('editor');

  // --- 5. Farben
  await p.fill('#textInput', '[rot]Wichtig:[/rot] [blau]Formeln[/blau] und [grün]Farben[/grün]\n[violett]Mehrere Stiftfarben[/violett] in [schwarz]einem[/schwarz] Dokument');
  await p.waitForTimeout(300); await shot('c5_editor'); await view('preview'); await shot('c5_preview'); await view('editor');

  // --- 6. PDF-Import
  await p.fill('#textInput', ''); await p.evaluate(() => document.querySelector('[data-subtab="paper"]').click()); await p.waitForTimeout(300);
  await shot('c6_paper_tab');
  await p.setInputFiles('#pdfUploadInput', path.join(__dirname, 'assets/ui/worksheet.pdf')); await p.waitForTimeout(2500);
  await shot('c6_pdf_loaded');
  await p.evaluate(() => document.querySelector('[data-subtab="text"]').click()); await p.waitForTimeout(300);
  await view('preview'); await shot('c6_preview_pdf');
  await view('editor'); await p.click('#btnTogglePlaceMode'); await p.waitForTimeout(300); await shot('c6_place_mode');
  await view('preview'); await p.waitForTimeout(300);
  const cv = await p.$('#previewCanvas'); const cb = await cv.boundingBox();
  console.log('canvas bbox', JSON.stringify(cb));
  const spots = [[.40, .30], [.40, .45], [.30, .60]];
  let bi = 0;
  for (const [fx, fy] of spots) {
    await p.mouse.click(cb.x + cb.width * fx, cb.y + cb.height * fy); await p.waitForTimeout(350); bi++;
    await shot(`c6_box${bi}`);
  }
  await b.close();
  console.log('fertig');
})().catch(e => { console.error(e); process.exit(1); });
