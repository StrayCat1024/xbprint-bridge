
import fs from "node:fs";
const dir = "C:/Users/38110/Documents/deepseek_harness/xb/out/dex";
const files = fs.readdirSync(dir).filter(f => f.endsWith(".dex"));
const buf = Buffer.concat(files.map(f => fs.readFileSync(dir + "/" + f)));
const txt = buf.toString("latin1");
const urls = new Set();
for (const m of txt.matchAll(/https?:\/\/[A-Za-z0-9._~:\/?#\[\]@!$&'()*+,;=%-]{4,150}/g)) {
  let u = m[0].replace(/[.,;:)\]]+$/, "");
  if (/w3\.org|apache\.org|xml|json-schema|schema\.org|adobe\.com|slf4j|openjsse/i.test(u)) continue;
  urls.add(u);
}
const list = [...urls].sort();
console.log("unique urls:", list.length);
for (const u of list) console.log("  " + u);
