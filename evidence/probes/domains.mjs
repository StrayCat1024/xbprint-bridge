
import fs from "node:fs";
const dir = "C:/Users/38110/Documents/deepseek_harness/xb/out/dex_xb";
const files = fs.readdirSync(dir).filter(f => f.endsWith(".dex"));
const set = new Set();
for (const f of files) {
  const t = fs.readFileSync(dir + "/" + f).toString("latin1");
  for (const m of t.matchAll(/[a-z0-9][a-z0-9\-]{1,40}(?:\.[a-z0-9][a-z0-9\-]{1,40})+\.(?:com|cn|net|io|top|vip|cc|cn|org|xyz|me|tv|info)\b/gi)) {
    set.add(m[0].toLowerCase());
  }
}
const all = [...set].filter(d => !/^(www\.|schemas\.|xml\.|android\.|java\.|kotlin\.)/.test(d));
console.log("total domains:", all.length);
const adHints = /pglstatp|pangolin|toutiao|snssdk|csjplatform|bytedance|oceanengine|gdt|qq\.com|kuaishou|kwad|baidu\.com\/mobads|sigmob|mintegral|mbridge|richmob|1rtb|funlink|medproad|umeng|cnzz|growingio|sensorsdata|adjust|appsflyer|bugly|adview|yomob|vungle|chartboost|unityads|ironsource|adcolony|inmobi|mopub|applovin|facebook\.com\/ads|doubleclick|googleads|adservice|admaster|miaozhen|iresearch|talkingdata/i;
const ad = all.filter(d => adHints.test(d));
console.log("=== 疑似广告/统计域名 (" + ad.length + ") ===");
for (const d of ad.sort()) console.log("  " + d);
console.log("=== 可能影响打印的域名（不能拦） ===");
for (const d of all.filter(d => /gongfudou|xbxxhz|epbox/i.test(d)).sort()) console.log("  " + d);
