import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";

const file = process.argv[2];
if (!file) {
  console.error("usage: node extract_usb.mjs <capture.pcapng>");
  process.exit(1);
}
const TSHARK = "C:\\Program Files\\Wireshark\\tshark.exe";

function run(args) {
  return execFileSync(TSHARK, args, { encoding: "utf8", maxBuffer: 1024 * 1024 * 512 });
}

// 所有 bulk 传输的端点与方向
const endpoints = run(["-r", file, "-Y", "usb.transfer_type==0x02", "-T",
  "fields", "-e", "usb.endpoint_address", "-e", "usb.endpoint_address.direction"])
  .split("\n").filter(Boolean);

const counts = {};
for (let i = 0; i < endpoints.length; i += 2) {
  const addr = endpoints[i], dir = endpoints[i + 1];
  const key = addr + " dir=" + dir;
  counts[key] = (counts[key] || 0) + 1;
}

// 取 OUT 方向的 bulk 数据
const outAddr = Object.keys(counts).find(k => k.includes("dir=0"));
const rows = run(["-r", file, "-Y",
  `usb.transfer_type==0x02 && usb.endpoint_address.direction==0`,
  "-T", "fields", "-e", "usb.capdata", "-e", "usb.data_fragment"]).split("\n");

const chunks = [];
for (const line of rows) {
  const hex = line.replace(/:/g, "").trim();
  if (hex.length >= 2) chunks.push(Buffer.from(hex, "hex"));
}
const buf = Buffer.concat(chunks);

const base = file.replace(/\.pcapng?$/i, "");
fs.writeFileSync(base + ".stream.bin", buf);

const info = [
  "file: " + path.basename(file),
  "bulk endpoints: " + JSON.stringify(counts, null, 2),
  "bulk OUT addr: " + (outAddr || "n/a"),
  "packets: " + chunks.length,
  "bytes: " + buf.length,
  "",
  "first 256 bytes:",
  buf.subarray(0, 256).toString("hex").replace(/(..)/g, "$1 "),
  "",
  "ascii preview:",
  JSON.stringify(buf.subarray(0, 256).toString("latin1")),
].join("\n");
fs.writeFileSync(base + ".info.txt", info);
console.log(info);
