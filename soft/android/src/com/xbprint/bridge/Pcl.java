package com.xbprint.bridge;

import java.io.ByteArrayOutputStream;
import java.util.List;

/**
 * PCL3GUI 作业编码器（与 PC 端 pcl3gui.py 保持同一套命令序）。
 *
 * 页面头：ESC&l0S ESC&l1H ESC*o5W 0D 03 00 xx xx ESC*o0M ESC&l26A ESC&l0M
 *         ESC&u600D ESC*t600R ESC*r<w>S <CRD> ESC&l-2H ESC*r1A ESC*b<mode>M ESC*b0S ESC*p<top>Y
 * 行数据：ESC*b<len>W + payload
 * 收尾  ：ESC*rC 0x0C
 */
final class Pcl {

    static final int A4_W = 4821;      // 600dpi A4 光栅宽（真机抓包实测）
    static final int A4_H = 7016;      // 600dpi A4 高
    static final byte ESC = 0x1B;

    private Pcl() {}

    // ---------------------------------------------------------------- VLI
    /** hpcups 风格变长整数：255 表示继续，末字节 < 255 结束。 */
    static byte[] vli(int value) {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        while (value > 0) {
            int step = Math.min(value, 255);
            out.write(step);
            value -= step;
            if (value == 0 && step == 255) out.write(0);
        }
        if (out.size() == 0) out.write(0);
        return out.toByteArray();
    }

    // -------------------------------------------------------------- mode 2
    /** PCL Mode 2（TIFF / PackBits 变体）。 */
    static byte[] packbits(byte[] row) {
        ByteArrayOutputStream out = new ByteArrayOutputStream(row.length / 2 + 8);
        int n = row.length;
        int i = 0;
        while (i < n) {
            if (i + 1 < n && row[i] == row[i + 1]) {
                int run = 1;
                while (i + run < n && run < 127 && row[i + run] == row[i]) run++;
                if (run >= 2) {
                    out.write((257 - run) & 0xFF);
                    out.write(row[i]);
                    i += run;
                    continue;
                }
            }
            int start = i;
            int lit = 0;
            while (i < n && lit < 128) {
                if (i + 1 < n && row[i] == row[i + 1]) break;
                lit++;
                i++;
            }
            if (lit == 0) { lit = 1; i++; }
            out.write(lit - 1);
            out.write(row, start, lit);
        }
        return out.toByteArray();
    }

    // -------------------------------------------------------------- mode 9
    /** 相对种子行的差量编码（每页种子从全 0 开始）。返回每行载荷，空数组表示与上一行相同。 */
    static byte[][] mode9Rows(byte[][] rows, int widthBytes) {
        byte[][] out = new byte[rows.length][];
        byte[] seed = new byte[widthBytes];
        for (int r = 0; r < rows.length; r++) {
            byte[] row = rows[r];
            int first = -1, last = -1;
            for (int i = 0; i < widthBytes; i++) {
                if (row[i] != seed[i]) {
                    if (first < 0) first = i;
                    last = i;
                }
            }
            if (first < 0) { out[r] = new byte[0]; continue; }
            int count = last - first + 1;
            ByteArrayOutputStream p = new ByteArrayOutputStream(count + 8);
            boolean uniform = true;
            for (int i = first + 1; i <= last; i++) {
                if (row[i] != row[first]) { uniform = false; break; }
            }
            if (uniform && count >= 2) {
                int cfield = count <= 32 ? count - 2 : 31;
                int roff = first <= 2 ? first : 3;
                p.write(0x80 | (roff << 5) | cfield);
                if (roff == 3) { byte[] e = vli(first - 3); p.write(e, 0, e.length); }
                if (count > 32) { byte[] e = vli(count - 33); p.write(e, 0, e.length); }
                p.write(row[first]);
            } else {
                int cfield = count - 1;
                int roff = first <= 14 ? first : 15;
                p.write((roff << 3) | (cfield < 7 ? cfield : 7));
                if (roff == 15) { byte[] e = vli(first - 15); p.write(e, 0, e.length); }
                if (cfield >= 7) { byte[] e = vli(count - 8); p.write(e, 0, e.length); }
                p.write(row, first, count);
            }
            out[r] = p.toByteArray();
            System.arraycopy(row, first, seed, first, count);
        }
        return out;
    }

    // ------------------------------------------------------------ 页面/作业
    static byte[] crd(int format, int dpi) {
        ByteArrayOutputStream p = new ByteArrayOutputStream();
        if (format == 2) {
            p.write(0x02); p.write(0x01);
            writeBE16(p, dpi); writeBE16(p, dpi); writeBE16(p, 2);
        } else {
            byte[] f6 = {0x06, 0x07, 0x00, 0x01, 0x02, 0x58, 0x02, 0x58, 0x0A, 0x01, 0x20, 0x01};
            p.write(f6, 0, f6.length);
        }
        byte[] payload = p.toByteArray();
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        writeAscii(out, "\u001b*g" + payload.length + "W");
        out.write(payload, 0, payload.length);
        return out.toByteArray();
    }

    /** 彩色分辨率固定 300dpi：一张 A4 的 RGB 光栅约 5MB，600dpi 会大到传不动。 */
    static final int CDPI = 300;
    static final int A4_300_W = 2410;
    static final int A4_300_H = 3508;
    /**
     * 横版：纸永远竖着走，所谓横版就是把内容转 90° 画进同一张竖版光栅
     * （打印机只认竖版光栅宽度，实测把光栅画宽了右边会被切掉）。
     * 所以这两个是「内容坐标系」的尺寸，光栅仍然是 A4_300_W × A4_300_H。
     */
    static final int A4L_300_W = 3508;   // 297mm
    static final int A4L_300_H = 2300;   // 195mm（实测可打印宽度）
    static final int A4L_W = 7016;
    static final int A4L_H = 4600;

    /** CRD format 6（hpcups crd_sequence_both：K 平面 + RGB 平面，共 26 字节）。 */
    static byte[] crdRgb(int dpi) {
        byte hi = (byte) ((dpi >> 8) & 0xFF), lo = (byte) (dpi & 0xFF);
        byte[] payload = {0x06, 0x1F, 0x00, 0x02, hi, lo, hi, lo,
                0x09, 0x00, 0x01, 0x01, hi, lo, hi, lo,
                0x0A, 0x01, 0x20, 0x01};
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        writeAscii(out, "\u001b*g" + payload.length + "W");
        out.write(payload, 0, payload.length);
        return out.toByteArray();
    }

    /**
     * 彩色页构建器：一行一行喂 RGB（每像素 0xRRGGBB），内部做 Bert 压缩。
     *
     * 页面头按 hpcups Pcl3Gui2::StartPage 的顺序发，行数据用 `ESC*b<len>W`。
     */
    static final class ColorPage {
        private final ByteArrayOutputStream out = new ByteArrayOutputStream(1 << 20);
        private final int width;
        private int[] seed;
        private int rows;

        ColorPage(int widthDots, int dpi) {
            width = widthDots;
            seed = new int[widthDots];
            java.util.Arrays.fill(seed, Bert.KWHITE);
            writeAscii(out, "\u001b&l0H");
            writeAscii(out, "\u001b&l0M");
            writeAscii(out, "\u001b&l26A");
            writeAscii(out, "\u001b*o0M");
            byte[] sub = {ESC, '*', 'o', '5', 'W', 0x0D, 0x03, 0x00, 0x00, 0x00};
            out.write(sub, 0, sub.length);
            byte[] crd = crdRgb(dpi);
            out.write(crd, 0, crd.length);
            writeAscii(out, "\u001b&u" + dpi + "D");
            writeAscii(out, "\u001b*t" + dpi + "R");
            writeAscii(out, "\u001b*r" + widthDots + "S");
            writeAscii(out, "\u001b*o5W\u000e\r\u0000\u0000\u0001");
            writeAscii(out, "\u001b&l-2H");
            writeAscii(out, "\u001b*r1A");
            writeAscii(out, "\u001b*p0Y");
        }

        void row(int[] rgb) {
            byte[] enc = Bert.encodeRow(rgb, seed);
            writeAscii(out, "\u001b*b0V");     // 黑平面（空，彩色由打印机合成）
            writeAscii(out, "\u001b*b" + enc.length + "W");
            out.write(enc, 0, enc.length);
            seed = rgb.clone();
            rows++;
        }

        int rows() { return rows; }

        byte[] finish() {
            writeAscii(out, "\u001b*rC");
            out.write(0x0C);
            return out.toByteArray();
        }
    }

    /** 取消/清空：只发复位，丢掉打印机里没打完的那一页，**不换页、不吐纸**。 */
    static byte[] cancel() {
        ByteArrayOutputStream out = new ByteArrayOutputStream(64);
        writeAscii(out, "\u001bE\u001b%-12345X");
        writeAscii(out, "@PJL ENTER LANGUAGE=PCL3GUI\n");
        writeAscii(out, "\u001bE");
        writeAscii(out, "\u001bE\u001b%-12345X");
        return out.toByteArray();
    }

    /** 编码一页。rows 里 1 = 有墨。 */
    static byte[] page(byte[][] rows, int widthDots, int mode, int crdFormat) {
        int widthBytes = (widthDots + 7) / 8;
        int first = 0, last = rows.length;
        while (first < rows.length && isBlank(rows[first])) first++;
        while (last > first && isBlank(rows[last - 1])) last--;

        ByteArrayOutputStream out = new ByteArrayOutputStream(64 * 1024);
        writeAscii(out, "\u001b&l0S");
        writeAscii(out, "\u001b&l1H");
        byte[] sub = {ESC, '*', 'o', '5', 'W', 0x0D, 0x03, 0x00, 0x00, 0x00};
        out.write(sub, 0, sub.length);
        writeAscii(out, "\u001b*o0M");
        writeAscii(out, "\u001b&l26A");
        writeAscii(out, "\u001b&l0M");
        writeAscii(out, "\u001b&u600D");
        writeAscii(out, "\u001b*t600R");
        writeAscii(out, "\u001b*r" + widthDots + "S");
        byte[] c = crd(crdFormat, 600);
        out.write(c, 0, c.length);
        writeAscii(out, "\u001b&l-2H");
        writeAscii(out, "\u001b*r1A");
        writeAscii(out, "\u001b*b" + mode + "M");
        writeAscii(out, "\u001b*b0S");
        if (first > 0) writeAscii(out, "\u001b*p" + first + "Y");

        byte[][] body = new byte[Math.max(0, last - first)][];
        System.arraycopy(rows, first, body, 0, body.length);
        if (mode == 2) {
            for (byte[] row : body) {
                byte[] p = packbits(row);
                writeAscii(out, "\u001b*b" + p.length + "W");
                out.write(p, 0, p.length);
            }
        } else if (mode == 0) {
            for (byte[] row : body) {
                writeAscii(out, "\u001b*b" + widthBytes + "W");
                out.write(row, 0, widthBytes);
            }
        } else {
            byte[][] enc = mode9Rows(body, widthBytes);
            for (byte[] p : enc) {
                writeAscii(out, "\u001b*b" + p.length + "W");
                out.write(p, 0, p.length);
            }
        }
        writeAscii(out, "\u001b*rC");
        out.write(0x0C);
        return out.toByteArray();
    }

    static byte[] job(List<byte[]> pages, String name) {
        ByteArrayOutputStream out = new ByteArrayOutputStream(128 * 1024);
        writeAscii(out, "\u001bE\u001b%-12345X");
        writeAscii(out, "@PJL SET STRINGCODESET=UTF8\n");
        writeAscii(out, "@PJL JOB NAME=\"" + name + "\"\n");
        writeAscii(out, "@PJL SET JOB NAME=\"" + name + "\"\n");
        writeAscii(out, "@PJL COMMENT=\"xb pcl3gui bridge (android)\"\n");
        writeAscii(out, "@PJL ENTER LANGUAGE=PCL3GUI\n");
        writeAscii(out, "\u001bE");
        for (byte[] p : pages) out.write(p, 0, p.length);
        writeAscii(out, "\u001bE\u001b%-12345X");
        return out.toByteArray();
    }

    // ------------------------------------------------------------- 小工具
    static boolean isBlank(byte[] row) {
        for (byte b : row) if (b != 0) return false;
        return true;
    }

    static void writeAscii(ByteArrayOutputStream o, String s) {
        byte[] b = s.getBytes(java.nio.charset.Charset.forName("ISO-8859-1"));
        o.write(b, 0, b.length);
    }

    static void writeBE16(ByteArrayOutputStream o, int v) {
        o.write((v >> 8) & 0xFF);
        o.write(v & 0xFF);
    }
}