
import net from "node:net";
const HOST = "192.168.1.112", PORT = 9100;

// 探测：发送不同内容后，保持连接，观察对端是否主动关闭（FIN/RST）及耗时
function probe(label, payload, holdMs = 6000) {
  return new Promise((resolve) => {
    const s = new net.Socket();
    const t0 = Date.now();
    let remoteClosed = false, localEnded = false, err = null;
    s.once("connect", () => {
      probe.t0 = t0;
      s.write(payload);
    });
    s.on("error", (e) => { err = e.code; });
    s.once("close", (hadErr) => {
      const dt = Date.now() - t0;
      if (!localEnded) remoteClosed = true;
      resolve({ label, remoteClosed, dt, err, hadErr });
    });
    setTimeout(() => { localEnded = true; s.destroy(); }, holdMs);
    setTimeout(() => { try { s.destroy(); } catch {} }, holdMs + 500);
    s.connect(PORT, HOST);
  });
}

const results = [];
results.push(await probe("1byte", Buffer.from([0x41])));
results.push(await probe("pcl-text", Buffer.from("\x1bEhello\x0c\x1bE", "latin1")));
results.push(await probe("pjl", Buffer.from("\x1b%-12345X@PJL INFO ID\r\n\x1b%-12345X", "latin1")));
results.push(await probe("json", Buffer.from('{"cmd":"print","data":""}', "latin1")));
results.push(await probe("len-BE", (() => { const d = Buffer.from("ABC"); const h = Buffer.alloc(4); h.writeUInt32BE(d.length); return Buffer.concat([h, d]); })()));
for (const r of results) {
  console.log(r.label.padEnd(10), "remoteClosed=" + r.remoteClosed, "dt=" + r.dt + "ms", "err=" + r.err);
}
