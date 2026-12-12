package com.xbprint.bridge;

import java.io.ByteArrayOutputStream;

/** Faithful line-for-line port of hpcups Mode10::Process. */
final class BertExact {

    static final int KWHITE = 0xFFFFFE;   // hpcups kWhite: blue lsb dropped

    private static int px(int[] r, int i) {
        return r[i] & KWHITE;
    }

    static int shortDelta(int pix, int seed) {
        int dr = ((pix >> 24) & 0xFF) - ((seed >> 24) & 0xFF);
        int dg = ((pix >> 16) & 0xFF) - ((seed >> 16) & 0xFF);
        int db = ((pix >> 8) & 0xFF) - ((seed >> 8) & 0xFF);
        if ((dr <= 15) && (dr >= -16) && (dg <= 15) && (dg >= -16) && (db <= 30) && (db >= -32)) {
            return ((dr << 10) & 0x007C00) | (((dg << 5) & 0x0003E0) | ((db >> 1) & 0x01F) | 0x8000);
        }
        return 0;
    }

    private static void vli(ByteArrayOutputStream o, int number) {
        do {
            int v = Math.min(number, 255);
            o.write(v);
            if (number == 255) o.write(0);
            number -= v;
        } while (number != 0);
    }

    private static void emit(ByteArrayOutputStream o, int[] cur, int[] seed, int idx) {
        int d = shortDelta(px(cur, idx), px(seed, idx));
        if (d != 0) {
            o.write((d >> 8) & 0xFF);
            o.write(d & 0xFF);
        } else {
            int v = px(cur, idx) >> 1;
            o.write((v >> 16) & 0xFF);
            o.write((v >> 8) & 0xFF);
            o.write(v & 0xFF);
        }
    }

    static int ROW = 0;
    static int TRACE_ROW = -1;

    static byte[] encodeRow(int[] cur, int[] seed) {
        int n = cur.length;
        int last = n - 1;
        ByteArrayOutputStream o = new ByteArrayOutputStream(Math.max(1024, n));

        int realLast = px(cur, last);
        int newLast = realLast;
        while ((px(cur, last - 1) == newLast) || (px(seed, last) == newLast)) {
            newLast = (newLast + 0x100) & KWHITE;
            cur[last] = newLast;
        }

        int curPixel = 0;
        int cached = KWHITE;
        boolean done = false;

        do {
            int cmd = 0;
            int replacementCount = 0;
            int source = 0;

            int seedStart = curPixel;
            while (px(seed, curPixel) == px(cur, curPixel)) curPixel++;
            int seedCopy = curPixel - seedStart;

            if (curPixel == last) {
                cur[last] = realLast;
                if (px(seed, curPixel) == realLast) {
                    done = true;
                } else {
                    cmd = 0;
                    source = 0;
                    replacementCount = 1;
                    curPixel++;
                }
            } else {
                int rc = curPixel;
                int rle = px(cur, curPixel);
                curPixel++;
                while (rle == px(cur, curPixel)) curPixel++;
                curPixel--;
                replacementCount = curPixel - rc;
                if (replacementCount > 0) {
                    curPixel++;
                    replacementCount++;
                    if (cached == rle) {
                        source = 0x60;
                    } else if (px(seed, curPixel - replacementCount + 1) == rle) {
                        source = 0x40;
                    } else if ((curPixel - replacementCount > 0)
                            && (px(cur, curPixel - replacementCount - 1) == rle)) {
                        source = 0x20;
                    } else {
                        source = 0x00;
                        cached = rle;
                    }
                    cmd = 0x80;
                }
                if (curPixel == last) {
                    if (realLast == rle) {
                        cur[last] = realLast;
                        replacementCount++;
                        curPixel++;
                    }
                }
                if (replacementCount == 0) {
                    int temp = px(cur, curPixel);
                    cmd = 0;
                    if (cached == temp) {
                        source = 0x60;
                    } else if (px(seed, curPixel + 1) == temp) {
                        source = 0x40;
                    } else if (curPixel > 0 && (px(cur, curPixel - 1) == temp)) {
                        source = 0x20;
                    } else {
                        source = 0x00;
                        cached = temp;
                    }
                    int litStart = curPixel;
                    int nextPix = px(cur, curPixel + 1);
                    while (true) {
                        curPixel++;
                        if (curPixel == last) {
                            cur[last] = realLast;
                            curPixel++;
                            break;
                        }
                        int cachePixel = nextPix;
                        nextPix = px(cur, curPixel + 1);
                        if (!((cachePixel != nextPix) && (cachePixel != px(seed, curPixel)))) break;
                    }
                    replacementCount = curPixel - litStart;
                }
            }

            if (TRACE_ROW == ROW) {
                System.err.println("T row=" + ROW + " cp=" + curPixel + " off=" + o.size()
                        + " cmd=" + cmd + " sc=" + seedCopy + " rc=" + replacementCount + " src=" + source);
            }
            if (!done) {
                if (cmd == 0) {
                    replacementCount -= 1;
                    o.write(cmd | source | (Math.min(3, seedCopy) << 3) | Math.min(7, replacementCount));
                    if (seedCopy >= 3) vli(o, seedCopy - 3);
                    replacementCount += 1;
                    int total = replacementCount;
                    int up = 1;
                    if (source != 0) {
                        replacementCount -= 1;
                        up = 2;
                    }
                    for (; up <= total; up++) {
                        emit(o, cur, seed, curPixel - replacementCount);
                        if (((up - 8) % 255) == 0) {
                            o.write(Math.min(255, total - up));
                        }
                        replacementCount--;
                    }
                } else {
                    replacementCount -= 2;
                    o.write(cmd | source | (Math.min(3, seedCopy) << 3) | Math.min(7, replacementCount));
                    if (seedCopy >= 3) vli(o, seedCopy - 3);
                    replacementCount += 2;
                    if (source == 0x00) {
                        emit(o, cur, seed, curPixel - replacementCount);
                    }
                    if (replacementCount - 2 >= 7) vli(o, replacementCount - (7 + 2));
                }
            }
        } while (curPixel <= last && !done);

        return o.toByteArray();
    }
}
