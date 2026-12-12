
import fs from "node:fs";
const dir = "C:/Users/38110/Documents/deepseek_harness/xb/out/dex_xb";
const files = fs.readdirSync(dir).filter(f => f.endsWith(".dex"));
const buf = Buffer.concat(files.map(f => fs.readFileSync(dir + "/" + f)));
const txt = buf.toString("latin1");
const uniq = (arr) => [...new Set(arr)].sort();
console.log("total MB:", (buf.length/1048576).toFixed(0));

const urls = [];
for (const m of txt.matchAll(/https?:\/\/[A-Za-z0-9._~:\/?#\[\]@!$&'()*+,;=%-]{6,120}/g)) {
  const u = m[0].replace(/[.,;:)\]'"]+$/, "");
  if (/w3\.org|apache\.org|schemas|adobe\.com|json-schema|xmlns|github|kotlin|slf4j|openjsse|ietf|rfc-editor|example\.com/i.test(u)) continue;
  urls.push(u);
}
const hosts = {};
for (const u of urls) {
  try { const h = new URL(u).hostname; hosts[h] = (hosts[h]||0)+1; } catch {}
}
console.log("=== top hosts ===");
for (const [h,c] of Object.entries(hosts).sort((a,b)=>b[1]-a[1]).slice(0,30)) console.log(String(c).padStart(5), h);

console.log("=== print protocol hints ===");
for (const kw of ["9100", "_ipp._tcp", "_pdl-datastream", "_printer._tcp", "_ipps._tcp", "ipp://", "IPPS", "RAW", "JetDirect", "PCL", "ESC/P", "TSPL", "socketPrint", "printserver"]) {
  const n = txt.split(kw).length - 1;
  if (n > 0) console.log("  " + kw + " x" + n);
}
console.log("=== BLE / device strings ===");
const uuids = uniq([...txt.matchAll(/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}/g)].map(m=>m[0].toLowerCase()));
console.log("  uuids:", uuids.slice(0,12).join(", ") || "none");
for (const kw of ["XB900", "xb900", "gongfudou", "xiaobai", "xbxxhz"]) {
  const n = txt.split(kw).length - 1;
  if (n) console.log("  " + kw + " x" + n);
}
console.log("=== candidate API paths ===");
const paths = uniq([...txt.matchAll(/\/[a-zA-Z][a-zA-Z0-9_\/]{4,60}(?=["\x00])/g)].map(m=>m[0])).filter(p=>/box|print|device|ble|wifi|lan|local/i.test(p));
console.log(paths.slice(0,40).join("\n"));
