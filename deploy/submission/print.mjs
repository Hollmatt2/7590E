// Prints an HTML file to PDF with headless Chrome, waiting until the page's title ends in "(ready)".
// Usage: node print.mjs <cdp-port> <file-url> <out.pdf>
const [port, url, out] = process.argv.slice(2);
const fs = await import('node:fs');
const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
const ws = new WebSocket(list.find(t => t.type === 'page').webSocketDebuggerUrl);
await new Promise(r => ws.onopen = r);
let id = 0; const pending = new Map();
ws.onmessage = e => { const m = JSON.parse(e.data); if (pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } };
const send = (method, params = {}) => new Promise(r => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
await send('Page.navigate', { url });
for (let i = 0; i < 120; i++) {
  const r = await send('Runtime.evaluate', { expression: 'document.title' });
  if (String(r.result.result.value).endsWith('(ready)')) break;
  if (i === 119) throw new Error('page never finished drawing the diagrams');
  await new Promise(r => setTimeout(r, 500));
}
const pdf = await send('Page.printToPDF', { printBackground: true, preferCSSPageSize: true, displayHeaderFooter: false });
fs.writeFileSync(out, Buffer.from(pdf.result.data, 'base64'));
ws.close();
