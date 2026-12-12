
import fs from "node:fs";
const dir = "C:/Users/38110/Documents/deepseek_harness/xb/out/dex_xb";
const files = fs.readdirSync(dir).filter(f => f.endsWith(".dex"));
const buf = Buffer.concat(files.map(f => fs.readFileSync(dir + "/" + f)));
const txt = buf.toString("latin1");
const hits = (kw) => txt.split(kw).length - 1;
console.log("=== 协议关键字 ===");
for (const kw of ["PWG", "pwg-raster", "URF", "application/ipp", "ipp-print", "printJob", "print_job",
                  "boxId", "box_id", "deviceSn", "device_sn", "mqtt", "MQTT", "wss://", "coap", "CoAP",
                  "XB900", "protocolVersion", "aes", "AES/CBC", "DES", "hmac", "sign="]) {
  const n = hits(kw);
  if (n) console.log("  " + kw + " x" + n);
}
console.log("=== 9100 附近的字符串 ===");
let idx = 0, shown = 0;
while ((idx = txt.indexOf("9100", idx)) !== -1 && shown < 12) {
  const s = txt.slice(Math.max(0, idx - 60), idx + 60).replace(/[^\x20-\x7e]/g, " ");
  console.log("  ..." + s + "...");
  idx += 4; shown++;
}
console.log("=== 疑似自定义端口/协约 ===");
for (const m of new Set([...txt.matchAll(/\b(?:port|PORT)[A-Za-z_]{0,10}[=: ]{1,3}(\d{2,5})\b/g)].map(x => x[0]))) {
  console.log("  " + m);
}
