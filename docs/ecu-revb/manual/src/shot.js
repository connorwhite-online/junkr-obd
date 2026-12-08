// node shot.js in.html out.png [widthpx]   or   node shot.js in.html out.pdf
const { chromium } = require('playwright');
(async () => {
  const [,, inp, out, w] = process.argv;
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: parseInt(w || '1100'), height: 800 }, deviceScaleFactor: 1 });
  await p.goto('file://' + require('path').resolve(inp));
  await p.waitForTimeout(300);
  if (out.endsWith('.pdf')) {
    await p.pdf({ path: out, preferCSSPageSize: true, printBackground: true });
  } else {
    await p.screenshot({ path: out, fullPage: true });
  }
  await b.close();
})();
