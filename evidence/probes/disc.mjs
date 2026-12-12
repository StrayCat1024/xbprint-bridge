
import dgram from "node:dgram";
const HOST = "192.168.1.112";

function udpSend(target, port, payload, wait = 2000) {
  return new Promise((resolve) => {
    const s = dgram.createSocket({ type: "udp4", reuseAddr: true });
    const got = [];
    s.on("message", (m, r) => got.push({ from: r.address, data: m }));
    s.on("error", () => {});
    s.bind(0, () => {
      try { s.setBroadcast(true); } catch {}
      s.send(payload, port, target);
      setTimeout(() => { try { s.close(); } catch {} resolve(got); }, wait);
    });
  });
}

const ssdp = Buffer.from("M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\nMX: 2\r\nST: ssdp:all\r\n\r\n", "latin1");
const r1 = await udpSend("239.255.255.250", 1900, ssdp, 3000);
console.log("SSDP replies:", r1.length);
for (const x of r1.slice(0, 6)) console.log("  from " + x.from + " :: " + x.data.toString("latin1").split("\r\n").slice(0, 4).join(" | ").slice(0, 200));

function dnsName(labels) {
  const parts = [];
  for (const l of labels) { parts.push(Buffer.from([l.length]), Buffer.from(l, "latin1")); }
  parts.push(Buffer.from([0]));
  return Buffer.concat(parts);
}
function mdnsQuery(name) {
  const q = Buffer.from([0,0, 0,0, 0,1, 0,0, 0,0, 0,0]);
  const tail = Buffer.from([0x00, 0x0c, 0x00, 0x01]);
  return Buffer.concat([q, dnsName(name), tail]);
}
for (const name of [["_services","_dns-sd","_udp","local"], ["_ipp","_tcp","local"], ["_pdl-datastream","_tcp","local"], ["_http","_tcp","local"]]) {
  const r = await udpSend(HOST, 5353, mdnsQuery(name), 1500);
  console.log("mDNS " + name.join(".") + " -> " + r.length + " replies" + (r[0] ? " :: " + r[0].data.toString("latin1").replace(/[^\x20-\x7e]/g, ".").slice(0, 160) : ""));
}

// 直接对 25/110/143 发 HTTP GET
import net from "node:net";
for (const p of [25, 110, 143]) {
  await new Promise((res) => {
    const s = net.connect(p, HOST, () => { s.write("GET / HTTP/1.0\r\n\r\n"); });
    const c = [];
    s.on("data", (d) => c.push(d));
    s.setTimeout(1500);
    const fin = () => { console.log("port " + p + " GET -> " + JSON.stringify(Buffer.concat(c).toString("latin1").slice(0, 120))); try { s.destroy(); } catch {} res(); };
    s.once("timeout", fin); s.once("close", fin); s.once("error", () => res());
  });
}
