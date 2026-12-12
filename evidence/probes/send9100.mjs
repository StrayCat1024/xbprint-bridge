
import net from "node:net";
import fs from "node:fs";
const HOST = "192.168.1.112";
const file = process.argv[2];
const data = fs.readFileSync(file);
console.log("sending", file, data.length, "bytes");
const s = new net.Socket();
s.setTimeout(20000);
let sent = 0;
s.once("connect", () => {
  console.log("connected");
  s.write(data, () => console.log("write flushed"));
  s.end();
});
s.on("data", (d) => console.log("resp:", d.length));
s.once("close", () => console.log("closed, sent=" + sent));
s.once("timeout", () => { console.log("timeout"); s.destroy(); });
s.once("error", (e) => console.log("error:", e.message));
s.connect(9100, HOST);
