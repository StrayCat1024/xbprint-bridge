
import net from "node:net";
const HOST = "192.168.1.112", PORT = 9100;

function send(buf, label) {
  return new Promise((resolve) => {
    const s = new net.Socket();
    s.setTimeout(15000);
    s.once("connect", () => {
      s.write(buf, () => {
        s.end();
        setTimeout(() => { try { s.destroy(); } catch {} resolve(); }, 1500);
      });
    });
    s.once("error", (e) => { console.log(label + " error: " + e.message); resolve(); });
    s.once("close", () => resolve());
    s.connect(PORT, HOST);
  });
}

// ---- A: 纯文本模式 + 换页 ----
const A = Buffer.from("\x1bE" + "TEST A - PCL TEXT MODE\r\n" +
  "If you can read this, the box is a plain RAW bridge\r\n" +
  "and the printer speaks PCL text.\r\n\x0c\x1bE", "latin1");
await send(A, "A");
console.log("A sent:", A.length, "bytes");
await new Promise((r) => setTimeout(r, 6000));

// ---- B: 100dpi 单色光栅（黑框 + 对角线）----
function raster() {
  const W = 800, H = 400;
  const bytesPerRow = W / 8;
  const header = Buffer.from("\x1bE\x1b*t100R\x1b&l0O\x1b*r1A\x1b*b0M", "latin1");
  const rows = [];
  for (let y = 0; y < H; y++) {
    const row = Buffer.alloc(bytesPerRow, 0x00);
    for (let x = 0; x < W; x++) {
      const edge = x < 6 || x >= W - 6 || y < 6 || y >= H - 6;
      const diag = Math.abs((y * W) / H - x) < 8;
      if (edge || diag) row[x >> 3] |= 0x80 >> (x & 7);
    }
    const cmd = Buffer.from("\x1b*b" + bytesPerRow + "W", "latin1");
    rows.push(Buffer.concat([cmd, row]));
  }
  return Buffer.concat([header, ...rows, Buffer.from("\x1b*rB\x0c\x1bE", "latin1")]);
}
const B = raster();
await send(B, "B");
console.log("B sent:", B.length, "bytes");
