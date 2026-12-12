
import net from "node:net";
import dgram from "node:dgram";

const HOST = "192.168.1.112";

function scanPort(host, port, timeout = 400) {
  return new Promise((resolve) => {
    const s = new net.Socket();
    let done = false;
    const fin = (ok) => { if (done) return; done = true; s.destroy(); resolve(ok ? port : null); };
    s.setTimeout(timeout);
    s.once("connect", () => fin(true));
    s.once("timeout", () => fin(false));
    s.once("error", () => fin(false));
    s.connect(port, host);
  });
}

const all = [];
for (let p = 1; p <= 65535; p++) all.push(p);
const open = [];
let i = 0;
async function w() {
  while (i < all.length) {
    const p = all[i++];
    const r = await scanPort(HOST, p, 300);
    if (r) open.push(r);
  }
}
await Promise.all(Array.from({ length: 400 }, w));
open.sort((a,b)=>a-b);
console.log("OPEN PORTS on " + HOST + ": " + open.join(", "));

// 9100 banner + PJL
async function tcpTalk(port, payload, waitMs = 2500) {
  return new Promise((resolve) => {
    const s = new net.Socket();
    const chunks = [];
    s.setTimeout(waitMs);
    s.once("connect", () => { if (payload) s.write(payload); });
    s.on("data", (d) => chunks.push(d));
    const fin = () => { try { s.destroy(); } catch {} resolve(Buffer.concat(chunks)); };
    s.once("timeout", fin);
    s.once("close", fin);
    s.once("error", () => resolve(Buffer.alloc(0)));
    s.connect(port, HOST);
  });
}
const banner = await tcpTalk(9100, null, 1500);
console.log("9100 banner (" + banner.length + " bytes):", JSON.stringify(banner.toString("latin1").slice(0, 200)));

const pjl = Buffer.from("\x1b%-12345X@PJL INFO ID\r\n@PJL INFO STATUS\r\n\x1b%-12345X\r\n", "latin1");
const resp = await tcpTalk(9100, pjl, 3000);
console.log("PJL response (" + resp.length + " bytes):", JSON.stringify(resp.toString("latin1").slice(0, 400)));

// mDNS query: _pdl-datastream._tcp.local + _ipp._tcp.local
function mdnsQuery() {
  return new Promise((resolve) => {
    const sock = dgram.createSocket("udp4");
    const parts = [];
    const name = Buffer.from([0x09,0x5f,0x70,0x64,0x6c,0x2d,0x64,0x61,0x74,0x61,0x73,0x74,0x72,0x65,0x61,0x6d,0x04,0x5f,0x74,0x63,0x70,0x05,0x6c,0x6f,0x63,0x61,0x6c,0x00]);
    const q = Buffer.alloc(12);
    q.writeUInt16BE(0, 0); q.writeUInt16BE(0, 2); q.writeUInt16BE(1, 4); q.writeUInt16BE(0, 6);
    q.writeUInt16BE(0, 8); q.writeUInt16BE(0, 10);
    const tail = Buffer.from([0x00, 0x0c, 0x80, 0x01]);
    sock.on("message", (m) => parts.push(m));
    sock.bind(() => {
      sock.send(Buffer.concat([q, name, tail]), 5353, "224.0.0.251");
      setTimeout(() => { try { sock.close(); } catch {} resolve(Buffer.concat(parts)); }, 2500);
    });
  });
}
const md = await mdnsQuery();
const txt = md.toString("latin1");
const names = [...new Set([...txt.matchAll(/[\x20-\x7e]{4,}/g)].map(m => m[0]))].slice(0, 25);
console.log("mDNS printable strings:", names.join(" | ").slice(0, 800));
