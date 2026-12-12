package com.xbprint.bridge;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.Socket;

/** 板子（ESP32-S3 打印桥）的网络接口：80 状态页 / 9100 裸流 / 9101 日志。 */
final class Board {

    interface Progress {
        void onProgress(long sent, long total);
    }

    static final class Status {
        boolean reachable;
        boolean ready;
        String raw = "";
        String product = "";
        String serial = "";
        String vidpid = "";
        String iface = "";
        int portStatus = -1;

        String summary() {
            if (!reachable) return "板子没有响应";
            StringBuilder sb = new StringBuilder();
            sb.append(ready ? "打印机就绪" : "打印机未就绪");
            if (!product.isEmpty()) sb.append(" · ").append(product);
            if (portStatus >= 0) {
                sb.append("\n端口状态 0x").append(Integer.toHexString(portStatus));
                // IEEE-1284 端口状态位：bit3=notError, bit4=selected, bit5=paperEmpty
                if ((portStatus & 0x20) != 0) sb.append("  缺纸");
                if ((portStatus & 0x08) == 0) sb.append("  打印机报错");
                if ((portStatus & 0x10) == 0) sb.append("  未选中");
            }
            if (!iface.isEmpty()) sb.append("\n接口 ").append(iface);
            return sb.toString();
        }
    }

    private Board() {}

    static Status probe(String host, int timeoutMs) {
        Status s = new Status();
        String text = httpGet(host, "/", timeoutMs);
        if (text == null) return s;
        s.reachable = true;
        s.raw = text;
        for (String line : text.split("\n")) {
            String t = line.trim();
            if (t.startsWith("printer ready")) {
                s.ready = t.toUpperCase().contains("YES");
            } else if (t.startsWith("product")) {
                s.product = after(t);
            } else if (t.startsWith("serial")) {
                s.serial = after(t);
            } else if (t.startsWith("VID:PID")) {
                s.vidpid = after(t);
            } else if (t.startsWith("interface")) {
                s.iface = after(t);
            } else if (t.startsWith("USB port status")) {
                int i = t.indexOf("0x");
                if (i > 0) {
                    try {
                        String hex = t.substring(i + 2).trim().split("\\s+")[0];
                        s.portStatus = Integer.parseInt(hex.replaceAll("[^0-9a-fA-F]", ""), 16);
                    } catch (Exception ignored) {
                    }
                }
            }
        }
        return s;
    }

    private static String after(String line) {
        int i = line.indexOf(':');
        return i < 0 ? "" : line.substring(i + 1).trim();
    }

    static String httpGet(String host, String path, int timeoutMs) {
        Socket s = new Socket();
        try {
            s.connect(new InetSocketAddress(host, 80), timeoutMs);
            s.setSoTimeout(timeoutMs);
            OutputStream os = s.getOutputStream();
            os.write(("GET " + path + " HTTP/1.0\r\nHost: " + host + "\r\nConnection: close\r\n\r\n")
                    .getBytes("ISO-8859-1"));
            os.flush();
            InputStream in = s.getInputStream();
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            String all = new String(out.toByteArray(), "UTF-8");
            int idx = all.indexOf("\r\n\r\n");
            return idx >= 0 ? all.substring(idx + 4) : all;
        } catch (Exception e) {
            return null;
        } finally {
            try { s.close(); } catch (Exception ignored) { }
        }
    }

    /** 把作业推到 9100。板子不回数据，发完即算成功。 */
    static void send(String host, byte[] data, int timeoutMs, Progress cb) throws Exception {
        Socket s = new Socket();
        try {
            s.connect(new InetSocketAddress(host, 9100), timeoutMs);
            s.setSoTimeout(30000);
            s.setTcpNoDelay(true);
            OutputStream os = s.getOutputStream();
            int chunk = 16 * 1024;
            int sent = 0;
            long t0 = System.currentTimeMillis();
            while (sent < data.length) {
                int n = Math.min(chunk, data.length - sent);
                os.write(data, sent, n);
                os.flush();
                sent += n;
                if (cb != null) cb.onProgress(sent, data.length);
                if (System.currentTimeMillis() - t0 > 120000) throw new Exception("发送超时");
            }
            try { s.shutdownOutput(); } catch (Exception ignored) { }
        } finally {
            try { s.close(); } catch (Exception ignored) { }
        }
    }

    /** POST /ota。data 是完整的 app bin。 */
    static String ota(String host, byte[] data, int timeoutMs) throws Exception {
        Socket s = new Socket();
        try {
            s.connect(new InetSocketAddress(host, 80), timeoutMs);
            s.setSoTimeout(180000);
            OutputStream os = s.getOutputStream();
            os.write(("POST /ota HTTP/1.0\r\nHost: " + host + "\r\nContent-Length: "
                    + data.length + "\r\nContent-Type: application/octet-stream\r\nConnection: close\r\n\r\n")
                    .getBytes("ISO-8859-1"));
            os.write(data);
            os.flush();
            InputStream in = s.getInputStream();
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            return new String(out.toByteArray(), "UTF-8");
        } finally {
            try { s.close(); } catch (Exception ignored) { }
        }
    }

    // ------------------------------------------------------------ 作业仓（9102）
    // 先把整包传进板子（PSRAM / SD），板子算 SHA-256，对上了才开打。
    // 多份打印时手机只传一次，份数由板子自己从内存/卡里重复喂。

    static class SpoolProgress {
        public void onUpload(long sent, long total) {}
        public void onPrint(int copy, int copies, int page, int pages) {}
    }

    /** 板子支持作业仓吗？（老固件没有 9102，会连不上，返回 false） */
    static boolean spoolAvailable(String host, int timeoutMs) {
        Socket s = new Socket();
        try {
            s.connect(new InetSocketAddress(host, 9102), timeoutMs);
            s.setSoTimeout(timeoutMs);
            OutputStream os = s.getOutputStream();
            os.write("INFO\r\n".getBytes("ISO-8859-1"));
            os.flush();
            String line = readLine(s.getInputStream());
            return line != null && line.startsWith("INFO spool");
        } catch (Exception e) {
            return false;
        } finally {
            try { s.close(); } catch (Exception ignored) { }
        }
    }

    /** INFO 里的 sd=0/1，判断 SD 卡挂上没有。 */
    static boolean spoolHasSd(String host, int timeoutMs) {
        String info = spoolInfo(host, timeoutMs);
        return info != null && info.contains("sd=1");
    }

    static String spoolInfo(String host, int timeoutMs) {
        Socket s = new Socket();
        try {
            s.connect(new InetSocketAddress(host, 9102), timeoutMs);
            s.setSoTimeout(timeoutMs);
            OutputStream os = s.getOutputStream();
            os.write("INFO\r\n".getBytes("ISO-8859-1"));
            os.flush();
            return readLine(s.getInputStream());
        } catch (Exception e) {
            return null;
        } finally {
            try { s.close(); } catch (Exception ignored) { }
        }
    }

    private static String readLine(InputStream in) throws Exception {
        ByteArrayOutputStream b = new ByteArrayOutputStream();
        while (true) {
            int c = in.read();
            if (c < 0) return b.size() == 0 ? null : b.toString("ISO-8859-1");
            if (c == '\n') break;
            if (c != '\r') b.write(c);
            if (b.size() > 4096) throw new Exception("板子回的数据太长");
        }
        return b.toString("ISO-8859-1");
    }

    private static String sha256hex(byte[] data, int off, int len, java.security.MessageDigest md) {
        md.update(data, off, len);
        byte[] d = md.digest();
        StringBuilder sb = new StringBuilder();
        for (byte x : d) sb.append(String.format("%02x", x & 0xFF));
        return sb.toString();
    }

    /**
     * 一次传完、核对哈希、再让板子打 copies 份。
     * pages 是每页一个完整的 PCL 作业（页尾带 UEL），顺序就是打印顺序。
     */
    static void spoolPrint(String host, java.util.List<byte[]> pages, int copies,
                           SpoolProgress cb, int connectTimeoutMs) throws Exception {
        int n = pages.size();
        if (n == 0) throw new Exception("没有可打印的页");
        long total = 0;
        StringBuilder lens = new StringBuilder();
        for (int i = 0; i < n; i++) {
            byte[] p = pages.get(i);
            total += p.length;
            if (i > 0) lens.append(',');
            lens.append(p.length);
        }
        if (total > 64L * 1024 * 1024) throw new Exception("作业太大（超过 64 MB）");

        Socket s = new Socket();
        try {
            s.connect(new InetSocketAddress(host, 9102), connectTimeoutMs);
            s.setTcpNoDelay(true);
            s.setSoTimeout(60000);
            OutputStream os = s.getOutputStream();
            InputStream in = s.getInputStream();

            String cmd = "JOB " + total + " " + n + " - auto " + lens + "\r\n";
            os.write(cmd.getBytes("ISO-8859-1"));
            os.flush();
            String ok = readLine(in);
            if (ok == null || !ok.startsWith("OK ")) {
                throw new Exception(spoolError(ok));
            }

            java.security.MessageDigest md = java.security.MessageDigest.getInstance("SHA-256");
            int chunk = 16 * 1024;
            long sent = 0;
            long t0 = System.currentTimeMillis();
            for (byte[] p : pages) {
                int off = 0;
                while (off < p.length) {
                    int k = Math.min(chunk, p.length - off);
                    os.write(p, off, k);
                    md.update(p, off, k);
                    off += k;
                    sent += k;
                    if (cb != null) cb.onUpload(sent, total);
                    if (System.currentTimeMillis() - t0 > 600000) throw new Exception("上传超时");
                }
            }
            os.flush();

            String done = readLine(in);
            if (done == null || !done.startsWith("DONE ")) {
                throw new Exception(spoolError(done));
            }
            String[] parts = done.split("\\s+");
            boolean match = parts.length >= 2 && "OK".equals(parts[1]);
            String boardSha = parts.length >= 3 ? parts[2] : "";
            String localSha = sha256hex(new byte[0], 0, 0, md);
            if (!match || !boardSha.equals(localSha)) {
                throw new Exception("哈希对不上，板子说 " + done + "，手机算出 " + localSha);
            }

            os.write(("PRINT " + copies + "\r\n").getBytes("ISO-8859-1"));
            os.flush();
            String start = readLine(in);
            if (start == null || !start.startsWith("START")) {
                throw new Exception(spoolError(start));
            }

            s.setSoTimeout(900000);
            while (true) {
                String line = readLine(in);
                if (line == null) throw new Exception("板子断开了连接（打印可能还在继续）");
                if (line.startsWith("P ")) {
                    String[] f = line.trim().split("\\s+");
                    if (f.length >= 3 && cb != null) {
                        try {
                            String[] c = f[1].split("/");
                            String[] pg = f[2].split("/");
                            cb.onPrint(Integer.parseInt(c[0]), Integer.parseInt(c[1]),
                                    Integer.parseInt(pg[0]), Integer.parseInt(pg[1]));
                        } catch (Exception ignored) {
                        }
                    }
                } else if (line.startsWith("END OK")) {
                    return;
                } else if (line.startsWith("END ")) {
                    throw new Exception(printError(line));
                }
            }
        } finally {
            try { s.close(); } catch (Exception ignored) { }
        }
    }

    private static String spoolError(String line) {
        if (line == null) return "板子没有回应";
        if (line.startsWith("ERR no-sd")) return "作业太大，板子又没认出 SD 卡（插好卡再试）";
        if (line.startsWith("ERR no-mem")) return "板子内存不够接这一包（先删掉几页再打）";
        if (line.startsWith("ERR busy")) return "板子正在打上一个作业，等它打完";
        if (line.startsWith("ERR sd-open")) return "SD 卡打不开这个作业文件";
        if (line.startsWith("ERR upload-aborted")) return "上传中断了，板子已丢掉这包数据";
        if (line.startsWith("ERR range")) return "作业大小/页数超出板子范围";
        if (line.startsWith("DONE BAD")) return "板子算出的哈希和要求的不一样，已丢弃";
        return line.trim();
    }

    private static String printError(String line) {
        String t = line.trim();
        if (t.contains("paper")) return "打印机没纸了：放好纸再点「再打一份」";
        if (t.contains("not ready")) return "打印机掉线了：检查 USB 线和电源";
        if (t.contains("not")) return "打印机出错：" + t;
        return "打印失败：" + t;
    }

}
