
import fs from "node:fs";
const r = await fetch("https://api.github.com/repos/emanuele-f/PCAPdroid/releases/latest", { headers: { "user-agent": "x" } });
const j = await r.json();
console.log("tag:", j.tag_name);
const assets = (j.assets || []).filter(a => a.name.endsWith(".apk"));
for (const a of assets) console.log("  asset:", a.name, (a.size/1048576).toFixed(1) + "MB");
const pick = assets.find(a => /universal/i.test(a.name)) || assets[0];
if (!pick) { console.log("no apk"); process.exit(0); }
const buf = await fetch(pick.browser_download_url, { redirect: "follow" }).then(x => x.arrayBuffer());
fs.writeFileSync("C:/Users/38110/Documents/deepseek_harness/xb/tools/pcapdroid.apk", Buffer.from(buf));
console.log("saved", (buf.byteLength/1048576).toFixed(1) + "MB");
