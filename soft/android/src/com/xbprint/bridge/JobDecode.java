package com.xbprint.bridge;

import java.io.ByteArrayOutputStream;
import java.util.ArrayList;
import java.util.List;

/** 把一张已编码的页面反解回 1-bit 行，用于预览。 */
final class JobDecode {

    private JobDecode() {}

    static byte[][] decodePage(byte[] page, int widthDots, int modeHint) {
        int wb = (widthDots + 7) / 8;
        List<byte[]> rows = new ArrayList<byte[]>();
        int mode = modeHint;
        byte[] seed = new byte[wb];
        int i = 0;
        int n = page.length;
        while (i < n) {
            if (page[i] != 0x1B) { i++; continue; }
            if (i + 1 >= n) break;
            int c = page[i + 1];
            if (c == '*' || c == '&' || c == 'o' || c == '%') {
                int k = i + 2;
                int sub = k < n ? page[k] & 0xFF : 0;
                k++;
                int num = 0;
                boolean neg = false;
                if (k < n && page[k] == '-') { neg = true; k++; }
                while (k < n && page[k] >= '0' && page[k] <= '9') {
                    num = num * 10 + (page[k] - '0');
                    k++;
                }
                if (neg) num = -num;
                int letter = k < n ? page[k] & 0xFF : 0;
                k++;
                byte[] payload = new byte[0];
                if (num > 0 && (letter == 'W' || letter == 'V')) {
                    int end = Math.min(n, k + num);
                    payload = new byte[end - k];
                    System.arraycopy(page, k, payload, 0, payload.length);
                    k = end;
                }
                if (c == '*' && sub == 'r' && letter == 'S') {
                    widthDots = num;                    // 横版页的光栅更宽，以页面头的宽度为准
                    wb = (widthDots + 7) / 8;
                    seed = new byte[wb];
                } else if (c == '*' && sub == 'b' && letter == 'M') {
                    mode = num;
                } else if (c == '*' && sub == 'b' && (letter == 'W' || letter == 'V')) {
                    byte[] row = null;
                    if (mode == 2) row = unpacks(payload, wb);
                    else if (mode == 0) row = payload;
                    else if (mode == 9) row = payload.length == 0 ? null : decode9(payload, seed);
                    if (row != null) {
                        if (mode == 9) seed = row;
                        rows.add(row);
                    } else if (payload.length == 0) {
                        rows.add(seed.clone());
                    }
                }
                i = k;
                continue;
            }
            i += 2;
        }
        byte[][] out = new byte[rows.size()][];
        for (int r = 0; r < rows.size(); r++) out[r] = rows.get(r);
        return out;
    }

    private static byte[] unpacks(byte[] p, int width) {
        ByteArrayOutputStream o = new ByteArrayOutputStream(width);
        int i = 0;
        while (i < p.length && o.size() < width) {
            int b = p[i++] & 0xFF;
            if (b >= 0x80) {
                int cnt = 257 - b;
                if (i >= p.length) break;
                int v = p[i++] & 0xFF;
                for (int k = 0; k < cnt; k++) o.write(v);
            } else {
                int cnt = b + 1;
                for (int k = 0; k < cnt && i < p.length; k++) o.write(p[i++]);
            }
        }
        byte[] out = o.toByteArray();
        if (out.length == width) return out;
        byte[] fix = new byte[width];
        System.arraycopy(out, 0, fix, 0, Math.min(out.length, width));
        return fix;
    }

    private static byte[] decode9(byte[] p, byte[] seed) {
        byte[] row = seed.clone();
        int pos = 0, i = 0;
        try {
            while (i < p.length) {
                int cmd = p[i++] & 0xFF;
                int off, count;
                if ((cmd & 0x80) != 0) {
                    int roff = (cmd >> 5) & 0x03;
                    int cnt = cmd & 0x1F;
                    if (roff == 3) { int[] r = vli(p, i); i = r[1]; off = 3 + r[0]; } else off = roff;
                    if (cnt == 31) { int[] r = vli(p, i); i = r[1]; count = 33 + r[0]; } else count = cnt + 2;
                    int v = p[i++] & 0xFF;
                    pos += off;
                    for (int k = 0; k < count && pos + k < row.length; k++) row[pos + k] = (byte) v;
                    pos += count;
                } else {
                    int roff = (cmd >> 3) & 0x0F;
                    int cnt = cmd & 0x07;
                    if (roff == 15) { int[] r = vli(p, i); i = r[1]; off = 15 + r[0]; } else off = roff;
                    if (cnt == 7) { int[] r = vli(p, i); i = r[1]; count = 8 + r[0]; } else count = cnt + 1;
                    pos += off;
                    for (int k = 0; k < count && i < p.length && pos + k < row.length; k++) row[pos + k] = p[i++];
                    pos += count;
                }
            }
        } catch (Exception e) {
            return null;
        }
        return row;
    }

    private static int[] vli(byte[] p, int i) {
        int total = 0;
        while (i < p.length) {
            int b = p[i++] & 0xFF;
            total += b;
            if (b != 255) break;
        }
        return new int[]{total, i};
    }
}