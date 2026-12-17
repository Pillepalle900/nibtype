// Screenshots der echten App (V1.1) fuer Design-Referenz. Aufruf: node shots.js
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  const p = await ctx.newPage();
  await p.route(/cdnjs\.cloudflare\.com/, r => r.abort());
  await p.goto('file:///home/user/nibtype/index.html');
  await p.waitForTimeout(1200);
  await p.screenshot({ path: 'assets/ui/m_editor.png' });
  await p.click('[data-mobile-view="preview"]'); await p.waitForTimeout(700);
  await p.screenshot({ path: 'assets/ui/m_preview.png' });
  await p.click('[data-tab="handwriting"]'); await p.waitForTimeout(700);
  await p.screenshot({ path: 'assets/ui/m_pad.png' });
  await p.click('[data-tab="template"]'); await p.waitForTimeout(700);
  await p.screenshot({ path: 'assets/ui/m_tpl.png' });
  const ctx2 = await b.newContext({ viewport: { width: 1280, height: 860 }, deviceScaleFactor: 1 });
  const q = await ctx2.newPage(); await q.route(/cdnjs\.cloudflare\.com/, r => r.abort());
  await q.goto('file:///home/user/nibtype/index.html'); await q.waitForTimeout(1200);
  await q.screenshot({ path: 'assets/ui/d_editor.png' });
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
