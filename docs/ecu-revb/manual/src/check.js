// node check.js manual.html : list pages whose body overflows
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.goto('file://' + require('path').resolve(process.argv[2]));
  await p.emulateMedia({ media: 'print' });
  const r = await p.evaluate(() => [...document.querySelectorAll('.page')].map((pg, i) => {
    const bd = pg.querySelector('.body') || pg;
    const lab = (pg.querySelector('.hdr .r') || {}).textContent || ('#' + (i + 1));
    return [i + 1, lab, bd.scrollHeight - bd.clientHeight];
  }).filter(x => x[2] > 1));
  console.log(r.length ? r.map(x => `p${x[0]} ${x[1]} over by ${x[2]}px`).join('\n') : 'no overflow');
  await b.close();
})();
