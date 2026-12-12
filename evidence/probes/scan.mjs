
import fs from "node:fs";
const dir = "C:/Users/38110/Documents/deepseek_harness/xb/out/dex";
const files = fs.readdirSync(dir).filter(f => f.endsWith(".dex"));
const sdkHints = ["com.bytedance.sdk.openadsdk","com.qq.e","com.kwad","com.baidu.mobads","com.sigmob","com.mintegral","com.mbridge","com.anythink","com.mobvista","com.tencent.gdt","com.pangle","com.adscope","com.yomob","com.iskyworth","com.huawei.hms.ads"];
const all = Buffer.concat(files.map(f => fs.readFileSync(dir + "/" + f)));
const txt = all.toString("latin1");
const hosts = new Map();
for (const m of txt.matchAll(/[a-z0-9][a-z0-9\-]{1,40}(?:\.[a-z0-9][a-z0-9\-]{1,40})+\.(?:com|cn|net|io|xyz|top|vip|cc|org|info|me|tv|app)\b/gi)) {
  const h = m[0].toLowerCase();
  if (/^(android|schemas|example|java|kotlin|google)\./.test(h)) continue;
  hosts.set(h, (hosts.get(h) || 0) + 1);
}
const top = [...hosts.entries()].sort((a,b)=>b[1]-a[1]).slice(0, 80);
console.log("=== SDK present ===");
for (const s of sdkHints) if (txt.includes(s)) console.log("  " + s);
console.log("=== top hosts ===");
for (const [h,c] of top) console.log(String(c).padStart(4), h);
console.log("=== print-related classes ===");
const cls = new Set();
for (const m of txt.matchAll(/Lcom\/[a-z0-9_]+\/(?:[a-z0-9_]+\/){0,3}[A-Za-z0-9_]*(?:[Pp]rint|Socket|Ipp|Pcl|Escp|Tspl|Zpl)[A-Za-z0-9_]*;/g)) cls.add(m[0]);
console.log([...cls].slice(0,60).join("\n"));
