
const pkg = "com.cspkyxyz.printserver";
const urls = [
  "https://sj.qq.com/appdetail/" + pkg,
  "https://a.app.qq.com/o/simple.jsp?pkgname=" + pkg,
  "https://android.myapp.com/myapp/detail.htm?apkName=" + pkg,
];
const UA = "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36";
for (const u of urls) {
  console.log("===== " + u);
  try {
    const r = await fetch(u, { headers: { "user-agent": UA, "accept-language": "zh-CN,zh" } });
    const h = await r.text();
    console.log("status", r.status, "final", r.url, "len", h.length);
    const pats = [
      /"appId"\s*:\s*"?([0-9]+)/g,
      /apkUrl["'\s:=]+([^"'\s,}]+)/g,
      /"pkgName"\s*:\s*"([^"]+)"/g,
      /https?:\/\/[^"'\s<>]+\.apk[^"'\s<>]*/g,
      /"versionName"\s*:\s*"([^"]+)"/g,
      /"fileSize"\s*:\s*"?([0-9]+)/g,
    ];
    for (const p of pats) {
      const m = [...h.matchAll(p)].slice(0, 4).map(x => x[0]);
      if (m.length) console.log("  " + p + " => " + m.join(" | "));
    }
  } catch (e) { console.log("  ERR", e.message); }
}
