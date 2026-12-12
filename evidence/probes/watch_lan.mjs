
import net from "node:net";
import { execSync } from "node:child_process";

const PORTS = [631, 9100, 515, 80, 8080];
const HOSTS = [];
for (let i = 1; i <= 254; i++) HOSTS.push("192.168.1." + i);

function probe(host, port, timeout = 250) {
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

const seen = new Set();
const started = Date.now();
const LIMIT_MS = 14 * 60 * 1000;

while (Date.now() - started < LIMIT_MS) {
  let echo = "";
  try {
    execSync("ping -n 1 -w 120 192.168.1.255", { stdio: "ignore" });
  } catch {}
  const jobs = [];
  for (const h of HOSTS) for (const p of PORTS) jobs.push([h, p]);
  const found = [];
  let idx = 0;
  async function worker() {
    while (idx < jobs.length) {
      const [h, p] = jobs[idx++];
      const r = await probe(h, p);
      if (r) found.push(r);
    }
  }
  await Promise.all(Array.from({ length: 140 }, worker));
  for (const r of found) {
    const key = r.host + ":" + r.port;
    if (seen.has(key)) continue;
    if (r.host === "192.168.1.1" && r.port === 80) { seen.add(key); continue; }
    if (r.host === "192.168.1.127") { seen.add(key); continue; }
    seen.add(key);
    console.log("NEW " + key + "  at " + new Date().toISOString());
  }
  await new Promise((r) => setTimeout(r, 8000));
}
console.log("WATCH DONE");
