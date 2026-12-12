
import net from "node:net";
const hosts = [];
for (let i = 1; i <= 254; i++) hosts.push("192.168.1." + i);
const ports = [9100, 631, 515, 445, 80, 8080, 8081, 3000, 5000];
function probe(host, port, timeout = 350) {
  return new Promise((resolve) => {
    const s = new net.Socket();
    let done = false;
    const fin = (ok) => { if (done) return; done = true; s.destroy(); resolve(ok ? { host, port } : null); };
    s.setTimeout(timeout);
    s.once("connect", () => fin(true));
    s.once("timeout", () => fin(false));
    s.once("error", () => fin(false));
    s.connect(port, host);
  });
}
const jobs = [];
for (const h of hosts) for (const p of ports) jobs.push([h, p]);
const results = [];
const CONC = 120;
let idx = 0;
async function worker() {
  while (idx < jobs.length) {
    const [h, p] = jobs[idx++];
    const r = await probe(h, p);
    if (r) results.push(r);
  }
}
await Promise.all(Array.from({ length: CONC }, worker));
results.sort((a, b) => a.host.localeCompare(b.host, undefined, { numeric: true }) || a.port - b.port);
console.log("open services:", results.length);
for (const r of results) console.log("  " + r.host + ":" + r.port);
