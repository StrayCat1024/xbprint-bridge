
import fs from "node:fs";
async function get(url, out) {
  const r = await fetch(url, { redirect: "follow", headers: { "user-agent": "Mozilla/5.0" } });
  if (!r.ok) throw new Error(url + " -> " + r.status);
  const b = Buffer.from(await r.arrayBuffer());
  fs.writeFileSync(out, b);
  console.log(out.split(/[\\/]/).pop(), (b.length/1048576).toFixed(2) + " MB");
}
const gh = async (repo, match) => {
  const r = await fetch("https://api.github.com/repos/" + repo + "/releases/latest", { headers: { "user-agent": "x" } });
  const j = await r.json();
  return j.assets.find(a => match.test(a.name)).browser_download_url;
};
await get(await gh("iBotPeaches/Apktool", /^apktool_.*\.jar$/), "C:/Users/38110/Documents/deepseek_harness/xb/tools/apktool.jar");
await get(await gh("skylot/jadx", /^jadx-.*\.zip$/), "C:/Users/38110/Documents/deepseek_harness/xb/tools/jadx.zip");
