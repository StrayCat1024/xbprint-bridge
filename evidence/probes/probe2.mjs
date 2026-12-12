
import net from "node:net";
import dgram from "node:dgram";

const HOST = "192.168.1.112";

function banner(port, wait = 1500) {
  return new Promise((resolve) => {
    const s = new net.Socket();
    const c = [];
    s.setTimeout(wait);
    s.on("data", (d) => c.push(d));
    const fin = () => { try { s.destroy(); } catch {} resolve(Buffer.concat(c).toString("latin1")); };
    s.once("timeout", fin);
    s.once("close", fin);
    s.once("error", () => resolve(""));
    s.connect(port, HOST);
  });
}
for (const p of [25, 110, 143]) {
  const b = await banner(p);
  console.log("port " + p + " banner:", JSON.stringify(b.slice(0, 160)));
}

// minimal SNMPv2c GET
function berLen(n) {
  if (n < 128) return Buffer.from([n]);
  const bytes = [];
  while (n > 0) { bytes.unshift(n & 0xff); n >>= 8; }
  return Buffer.from([0x80 | bytes.length, ...bytes]);
}
function tlv(tag, val) { return Buffer.concat([Buffer.from([tag]), berLen(val.length), val]); }
function oidEncode(nums) {
  const out = [40 * nums[0] + nums[1]];
  for (let i = 2; i < nums.length; i++) {
    let v = nums[i];
    const stack = [v & 0x7f];
    v >>= 7;
    while (v > 0) { stack.unshift((v & 0x7f) | 0x80); v >>= 7; }
    out.push(...stack);
  }
  return Buffer.from(out);
}
function snmpGet(oid, community = "public") {
  const oidBytes = oidEncode(oid);
  const varbind = tlv(0x30, Buffer.concat([tlv(0x06, oidBytes), tlv(0x05, Buffer.alloc(0))]));
  const varbindList = tlv(0x30, varbind);
  const pdu = tlv(0xa0, Buffer.concat([tlv(0x02, Buffer.from([1])), tlv(0x02, Buffer.from([0])), tlv(0x02, Buffer.from([0])), varbindList]));
  return Buffer.concat([tlv(0x30, Buffer.concat([tlv(0x02, Buffer.from([1])), tlv(0x04, Buffer.from(community)), pdu]))]);
}
function udp(port, payload, wait = 1500) {
  return new Promise((resolve) => {
    const s = dgram.createSocket("udp4");
    const c = [];
    s.on("message", (m) => c.push(m));
    s.bind(() => {
      s.send(payload, port, HOST);
      setTimeout(() => { try { s.close(); } catch {} resolve(Buffer.concat(c)); }, wait);
    });
    s.on("error", () => resolve(Buffer.alloc(0)));
  });
}
for (const oid of [[1,3,6,1,2,1,1,1,0], [1,3,6,1,2,1,1,5,0]]) {
  const r = await udp(161, snmpGet(oid));
  const printable = r.toString("latin1").replace(/[^\x20-\x7e]/g, " ").replace(/\s+/g, " ").trim();
  console.log("SNMP " + oid.join(".") + ": " + r.length + " bytes | " + printable.slice(0, 200));
}
