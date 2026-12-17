// Hochaufloesende Seiten-Renderings (scale 3.5) direkt aus der App-Renderfunktion. node capture3.js
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const LIBS = '/tmp/claude-0/s/690181142479/scratchpad/libs/node_modules';
const OUT = path.join(__dirname, 'assets/ui/seq');
const local = { 'jszip.min.js': LIBS + '/jszip/dist/jszip.min.js', 'jspdf.umd.min.js': LIBS + '/jspdf/dist/jspdf.umd.min.js',
  'pdf.min.js': LIBS + '/pdfjs-dist/build/pdf.min.js', 'pdf.worker.min.js': LIBS + '/pdfjs-dist/build/pdf.worker.min.js' };
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true });
  const p = await ctx.newPage();
  await p.route(/cdnjs\.cloudflare\.com/, r => { const f = Object.keys(local).find(k => r.request().url().endsWith(k)); return f ? r.fulfill({ path: local[f], contentType: 'application/javascript' }) : r.abort(); });
  p.on('pageerror', e => console.log('PAGEERR', e.message));
  await p.goto('file:///home/user/nibtype/index.html'); await p.waitForTimeout(1500);
  const hi = async (name, scale = 3.5) => {
    const d = await p.evaluate((s) => { const c = document.createElement('canvas'); renderPageToCanvas(c, 0, s, false); return c.toDataURL('image/png'); }, scale);
    fs.writeFileSync(`${OUT}/${name}.png`, Buffer.from(d.split(',')[1], 'base64'));
  };
  const setv = async (id, v) => p.evaluate(([id, v]) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); }, [id, String(v)]);
  const sw = async (id, on) => p.evaluate(([id, on]) => { const e = document.getElementById(id); e.checked = on; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); }, [id, on]);

  await setv('fontSize', 30);
  await p.fill('#textInput', '[rot]Mathe[/rot] [blau]&[/blau] [violett]Physik[/violett]\n\n$$x_{1,2} = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a}$$\nA = \\pi \\cdot r^2    H_2O    \\alpha + \\beta = 90°\n\\sum_{i=1}^{n} i = \\frac{n(n+1)}{2}    \\int_{a}^{b} x^2 dx');
  await p.waitForTimeout(300); await hi('h_math');
  await p.fill('#textInput', '[rot]Rot[/rot] [blau]Blau[/blau] [grün]Grün[/grün]\n[violett]Violett[/violett] [schwarz]Schwarz[/schwarz]\n\nMehrere Stiftfarben\nin einem Dokument.');
  await p.waitForTimeout(300); await hi('h_colors');
  await setv('fontSize', 34);
  await p.fill('#textInput', 'Mama kam spät nach Hause.\nHallo Welt, das ist NibType\nmit natürlicher Schrift.');
  await sw('imperfectionsEnabled', false); await setv('pressureMode', 'off'); await p.waitForTimeout(300); await hi('h_imp_off');
  await sw('imperfectionsEnabled', true); await setv('pressureMode', 'ballpoint'); await setv('jitterLevel', 1.0); await p.waitForTimeout(300); await hi('h_imp_ball');
  await setv('pressureMode', 'fountain'); await p.waitForTimeout(300); await hi('h_imp_fountain');
  await setv('jitterLevel', 0.6); await setv('fontSize', 22);

  // Pool: drei Varianten fuer "a" zeichnen
  await p.evaluate(() => document.querySelector('.bottom-nav [data-tab="handwriting"]').click()); await p.waitForTimeout(400);
  await p.evaluate(() => { const cells = [...document.querySelectorAll('#glyphGrid .glyph-cell')]; cells[26].click(); }); await p.waitForTimeout(300);
  const pad = await p.$('#glyphPad'); const bb = await pad.boundingBox();
  const draw = async (pts) => { await p.mouse.move(bb.x + pts[0][0] * bb.width, bb.y + pts[0][1] * bb.height); await p.mouse.down(); for (const q of pts.slice(1)) await p.mouse.move(bb.x + q[0] * bb.width, bb.y + q[1] * bb.height, { steps: 4 }); await p.mouse.up(); };
  const circ = (cx, cy, rx, ry, a0, a1) => { const o = []; for (let i = 0; i <= 18; i++) { const a = a0 + (a1 - a0) * i / 18; o.push([cx + rx * Math.cos(a), cy + ry * Math.sin(a)]); } return o; };
  const variants = [[circ(.42, .55, .12, .10, -0.5, 5.8), [[.54, .42], [.54, .66], [.57, .70]]], [circ(.44, .56, .10, .13, -0.3, 5.9), [[.55, .40], [.56, .70]]], [circ(.40, .54, .14, .09, -0.6, 5.7), [[.53, .43], [.52, .70], [.56, .72]]]];
  for (let v = 0; v < 3; v++) {
    await p.evaluate((v) => document.querySelector(`[data-variant="${v}"]`).click(), v); await p.waitForTimeout(200);
    for (const s of variants[v]) await draw(s);
    await p.click('#btnPadSaveNext'); await p.waitForTimeout(200);
    await p.evaluate(() => { document.querySelectorAll('#glyphGrid .glyph-cell')[26].click(); }); await p.waitForTimeout(150);
  }
  await p.evaluate(() => document.querySelector('.bottom-nav [data-tab="write"]').click()); await p.waitForTimeout(300);
  await setv('fontSize', 36);
  await p.fill('#textInput', 'Banane, Mama, Anna\nana ana a a a a a\nAbaaa Karaffa Bahama');
  await p.waitForTimeout(300); await hi('h_pool');
  await setv('fontSize', 22);

  // Arbeitsblatt hi-res
  await p.fill('#textInput', '');
  await p.evaluate(() => document.querySelector('[data-subtab="paper"]').click()); await p.waitForTimeout(250);
  await p.setInputFiles('#pdfUploadInput', path.join(__dirname, 'assets/ui/worksheet.pdf')); await p.waitForTimeout(2500);
  await hi('h_ws_empty', 2.2);
  await p.evaluate(() => document.querySelector('[data-subtab="text"]').click()); await p.waitForTimeout(250);
  await p.click('[data-mobile-view="preview"]'); await p.waitForTimeout(300);
  const answers = ['50', 'x = 7', 'α = 60°', 'a² + b² = c²']; const fy = [.282, .470, .658, .846];
  for (let i = 0; i < 4; i++) {
    await p.click('[data-mobile-view="editor"]'); await p.waitForTimeout(300); await p.click('#btnTogglePlaceMode'); await p.waitForTimeout(250);
    await p.click('[data-mobile-view="preview"]'); await p.waitForTimeout(300);
    const cb = await (await p.$('#previewCanvas')).boundingBox();
    await p.mouse.click(cb.x + cb.width * 0.20, cb.y + cb.height * fy[i]); await p.waitForTimeout(350);
    await p.click('[data-mobile-view="editor"]'); await p.waitForTimeout(300); await p.fill('#boxTextInput', answers[i]); await p.waitForTimeout(250);
    await p.click('[data-mobile-view="preview"]'); await p.waitForTimeout(300);
    await hi(`h_ws_${i + 1}`, 2.2);
  }
  await b.close(); console.log('fertig');
})().catch(e => { console.error(e); process.exit(1); });
