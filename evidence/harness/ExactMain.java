package com.xbprint.bridge;

import java.io.*;

public final class ExactMain {
    public static void main(String[] a) throws Exception {
        int W = Integer.parseInt(a[0]);
        int maxRows = a.length > 3 ? Integer.parseInt(a[3]) : Integer.MAX_VALUE;
        DataInputStream in = new DataInputStream(new BufferedInputStream(new FileInputStream(a[1]), 1 << 20));
        OutputStream fo = new BufferedOutputStream(new FileOutputStream(a[2]), 1 << 20);
        byte[] buf = new byte[W * 3];
        int[] cur = new int[W];
        int[] seed = new int[W];
        java.util.Arrays.fill(seed, 0xFFFFFF);
        int rows = 0;
        while (rows < maxRows && in.read(buf) == buf.length) {
            for (int x = 0; x < W; x++) {
                cur[x] = ((buf[3 * x] & 0xFF) << 16) | ((buf[3 * x + 1] & 0xFF) << 8) | (buf[3 * x + 2] & 0xFF);
            }
            BertExact.ROW = rows;
            if (a.length > 4) BertExact.TRACE_ROW = Integer.parseInt(a[4]);
            byte[] out = BertExact.encodeRow(cur, seed);
            System.arraycopy(cur, 0, seed, 0, W);
            fo.write((out.length + "\n").getBytes("ISO-8859-1"));
            fo.write(out);
            rows++;
        }
        fo.close();
        System.err.println("rows=" + rows);
    }
}
