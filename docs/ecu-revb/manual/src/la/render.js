// node render.js jobs.json   (each job: {..., out: "file.png"}); writes out + out.json (anchors, mm/px)
// Serves / from LA_ROOT (must contain node_modules/three and the GLBs) and this folder's render.html.
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const ROOT = process.env.LA_ROOT || '/home/user/la';
const HTML = path.join(__dirname, 'render.html');
const types = { '.js': 'text/javascript', '.html': 'text/html', '.glb': 'model/gltf-binary' };
const srv = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]);
  const f = u === '/render.html' ? HTML : path.join(ROOT, u);
  fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); return; }
    r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); r.end(d); });
});
srv.listen(0, async () => {
  const port = srv.address().port;
  const jobs = JSON.parse(fs.readFileSync(process.argv[2]));
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage();
  p.on('console', m => { if (m.type() === 'error') console.log('page:', m.text()); });
  p.on('pageerror', e => console.log('pageerror:', e.message));
  await p.goto(`http://localhost:${port}/render.html`);
  await p.waitForFunction('window.ready === true');
  for (const j of jobs) {
    await p.setViewportSize({ width: j.width, height: j.height });
    const r = await p.evaluate(job => window.render(job), j);
    fs.writeFileSync(j.out, Buffer.from(r.png.split(',')[1], 'base64'));
    fs.writeFileSync(j.out + '.json', JSON.stringify({ anchors: r.anchors, mmPerPx: r.mmPerPx, width: r.width, height: r.height }));
    console.log('wrote', j.out);
  }
  await b.close(); srv.close();
});
