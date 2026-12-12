
import net from "node:net";
const HOST = "192.168.1.112";

function talk(port, payload, wait = 1800) {
  return new Promise((resolve) => {
    const s = new net.Socket();
    const c = [];
    s.setTimeout(wait);
    s.on("data", (d) => c.push(d));
    const fin = () => { try { s.destroy(); } catch {} resolve(Buffer.concat(c).toString("latin1")); };
    s.once("timeout", fin);
    s.once("close", fin);
    s.once("error", () => resolve("ERR"));
    s.connect(port, HOST, () => { if (payload) s.write(payload); });
  });
}
const tests = [
  [25, "EHLO test.local\r\n"],
  [110, "CAPA\r\n"],
  [143, "a001 CAPABILITY\r\n"],
  [9100, "GET / HTTP/1.0\r\n\r\n"],
];
for (const [p, payload] of tests) {
  const r = await talk(p, payload);
  console.log("port " + p + " -> " + JSON.stringify(r.slice(0, 200)));
}
