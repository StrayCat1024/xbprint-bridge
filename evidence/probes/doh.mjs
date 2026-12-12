
const domains = [
  "api-access.pangolin-sdk-toutiao.com",
  "adtracker.medproad.com",
  "sdk.richmob.cn",
  "sdk.1rtb.net",
  "alogus.umeng.com",
  "gdt.qq.com",
  "dp.funlinkads.com",
  "sf3-fe-tos.pglstatp-toutiao.com",
  "appgw.gongfudou.com",
  "api.xbxxhz.com",
  "epbox.gongfudou.com",
  "cdn-h.gongfudou.com",
];
import dns from "node:dns/promises";
async function doh(host) {
  const url = "https://dns.adguard-dns.com/dns-query?name=" + encodeURIComponent(host) + "&type=A";
  const r = await fetch(url, { headers: { accept: "application/dns-json" } });
  const j = await r.json();
  const answers = (j.Answer || []).map(a => a.data);
  return answers;
}
for (const d of domains) {
  try {
    const a = await doh(d);
    const blocked = a.length === 0 || a.every(x => x === "0.0.0.0" || x === "::");
    console.log((blocked ? "BLOCKED " : "ALLOWED ") + d.padEnd(42) + " -> " + (a.join(",") || "(no answer)"));
  } catch (e) {
    console.log("ERR     " + d + " :: " + e.message);
  }
}
