// Hochaufloesende Seiten-Canvas + Arbeitsblatt-Sequenz der echten App. node capture2.js
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const LIBS = '/tmp/claude-0/s/690181142479/scratchpad/libs/node_modules';
const OUT = path.join(__dirname, 'assets/ui/seq');
const local = { 'jszip.min.js': LIBS + '/jszip/dist/jszip.min.js', 'jspdf.umd.min.js': LIBS + '/jspdf/dist/jspdf.umd.min.js',
  'pdf.min.js': LIBS + '/pdfjs-dist/build/pdf.min.js', 'pdf.worker.min.js': LIBS + '/pdfjs-dist/build/pdf.worker.min.js' };
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true, acceptDownloads: true });
  const p = await ctx.newPage();
  await p.route(/cdnjs\.cloudflare\.com/, r => { const f = Object.keys(local).find(k => r.request().url().endsWith(k)); return f ? r.fulfill({ path: local[f], contentType: 'application/javascript' }) : r.abort(); });
  p.on('pageerror', e => console.log('PAGEERR', e.message));
  await p.goto('file:///home/user/nibtype/index.html'); await p.waitForTimeout(1500);
  const shot = async (name) => { await p.waitForTimeout(150); await p.screenshot({ path: `${OUT}/${name}.png` }); };
  const view = async (v) => { await p.click(`[data-mobile-view="${v}"]`); await p.waitForTimeout(450); };
  const dump = async (name) => {
    const d = await p.evaluate(() => document.getElementById('previewCanvas').toDataURL('image/png'));
    fs.writeFileSync(`${OUT}/${name}.png`, Buffer.from(d.split(',')[1], 'base64'));
  };
  const setv = async (id, v) => p.evaluate(([id, v]) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); }, [id, String(v)]);
  const sw = async (id, on) => p.evaluate(([id, on]) => { const e = document.getElementById(id); e.checked = on; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); }, [id, on]);

  // Seiten-Dumps (Papier + Farben)
  await setv('fontSize', 30);
  await p.fill('#textInput', '[rot]Mathe[/rot] [blau]&[/blau] [violett]Physik[/violett]\n\n$$x_{1,2} = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a}$$\nA = \\pi \\cdot r^2    H_2O    \\alpha + \\beta = 90°\n\\sum_{i=1}^{n} i = \\frac{n(n+1)}{2}    \\int_{a}^{b} x^2 dx');
  await p.waitForTimeout(400); await dump('d_math');
  await p.fill('#textInput', '[rot]Rot[/rot] [blau]Blau[/blau] [grün]Grün[/grün]\n[violett]Violett[/violett] [schwarz]Schwarz[/schwarz]\n\nMehrere Stiftfarben\nin einem Dokument.');
  await p.waitForTimeout(400); await dump('d_colors');
  await p.fill('#textInput', 'Mama kam spät nach Hause.\nHallo Welt, das ist NibType\nmit natürlicher Schrift.');
  await sw('imperfectionsEnabled', false); await setv('pressureMode', 'off'); await p.waitForTimeout(400); await dump('d_imp_off');
  await sw('imperfectionsEnabled', true); await setv('pressureMode', 'ballpoint'); await p.waitForTimeout(400); await dump('d_imp_ball');
  await setv('pressureMode', 'fountain'); await setv('jitterLevel', 1.0); await p.waitForTimeout(400); await dump('d_imp_fountain');
  await setv('jitterLevel', 0.6); await setv('fontSize', 22);

  // Arbeitsblatt-Sequenz
  await p.fill('#textInput', '');
  await p.evaluate(() => document.querySelector('[data-subtab="paper"]').click()); await p.waitForTimeout(250);
  await p.setInputFiles('#pdfUploadInput', path.join(__dirname, 'assets/ui/worksheet.pdf')); await p.waitForTimeout(2500);
  await p.evaluate(() => document.querySelector('[data-subtab="text"]').click()); await p.waitForTimeout(250);
  await view('preview'); await dump('d_ws_empty'); await shot('c6_ws_prev0');
  const answers = ['50', 'x = 7', 'α = 60°', 'a² + b² = c²'];
  const fy = [.282, .470, .658, .846];
  for (let i = 0; i < 4; i++) {
    await view('editor'); await p.click('#btnTogglePlaceMode'); await p.waitForTimeout(250);
    if (i === 0) await shot('c6_place_mode');
    await view('preview');
    const cv = await p.$('#previewCanvas'); const cb = await cv.boundingBox();
    await p.mouse.click(cb.x + cb.width * 0.20, cb.y + cb.height * fy[i]); await p.waitForTimeout(400);
    await shot(`c6_b${i + 1}_placed`);
    await view('editor'); await p.fill('#boxTextInput', answers[i]); await p.waitForTimeout(300);
    if (i === 0) await shot('c6_b1_boxeditor');
    await view('preview'); await p.waitForTimeout(300); await shot(`c6_b${i + 1}_filled`);
    await dump(`d_ws_${i + 1}`);
  }
  // Export-Test (zeigt den verifizierten Exporter + Toast)
  const [dl] = await Promise.all([p.waitForEvent('download', { timeout: 15000 }).catch(() => null), p.click('#btnExportGoodNotesTop')]);
  await p.waitForTimeout(400); await shot('c6_export_toast');
  if (dl) { await dl.saveAs('/tmp/claude-0/s/690181142479/scratchpad/test.goodnotes'); console.log('download', dl.suggestedFilename()); }
  await b.close(); console.log('fertig');
})().catch(e => { console.error(e); process.exit(1); });
