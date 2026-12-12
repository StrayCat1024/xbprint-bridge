
import fs from "node:fs";
const dir = "C:/Users/38110/Documents/deepseek_harness/xb/out/dex_xb";
const files = fs.readdirSync(dir).filter(f => f.endsWith(".dex"));
const set = new Set();
for (const f of files) {
  const t = fs.readFileSync(dir + "/" + f).toString("latin1");
  for (const m of t.matchAll(/L(?:com|cn|org)\/[a-zA-Z0-9_$\/]{3,110};/g)) set.add(m[0].slice(1, -1).replace(/\//g, "."));
}
const all = [...set];
console.log("unique classes:", all.length);
const pick = (re, n = 40) => all.filter(c => re.test(c)).slice(0, n);
console.log("\n=== gongfudou 核心包 ===");
const gfd = all.filter(c => c.startsWith("com.gongfudou"));
const top = {};
for (const c of gfd) { const k = c.split(".").slice(0, 5).join("."); top[k] = (top[k]||0)+1; }
for (const [k,v] of Object.entries(top).sort((a,b)=>b[1]-a[1]).slice(0,35)) console.log(String(v).padStart(5), k);
console.log("\n=== LAN / IPP / RAW / socket ===");
for (const c of pick(/\b(Ipp|IPP|Raw|RAW|Lan|LAN|Local|Socket|Tcp|Mdns|Nsd|Bonjour)\b/)) console.log("  " + c);
console.log("\n=== BLE ===");
for (const c of pick(/\b(Ble|BLE|Bluetooth|Gatt)\b/)) console.log("  " + c);
