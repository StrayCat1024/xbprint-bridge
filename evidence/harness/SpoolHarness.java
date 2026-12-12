package com.xbprint.bridge;

import java.util.*;

public class SpoolHarness {
    public static void main(String[] args) throws Exception {
        final int[] lastCopy = {0};
        byte[] a = new byte[54674];
        for (int i = 0; i < a.length; i++) a[i] = (byte) (i * 31 + 7);
        byte[] b = new byte[30000];
        for (int i = 0; i < b.length; i++) b[i] = (byte) (i * 17 + 3);
        List<byte[]> pages = new ArrayList<byte[]>();
        pages.add(a);
        pages.add(b);
        Board.SpoolProgress cb = new Board.SpoolProgress() {
            public void onUpload(long sent, long total) { }
            public void onPrint(int copy, int copies, int page, int pages2) {
                lastCopy[0] = copy;
                System.out.println("print " + copy + "/" + copies + " page " + page + "/" + pages2);
            }
        };
        System.out.println("available=" + Board.spoolAvailable("127.0.0.1", 2000));
        Board.spoolPrint("127.0.0.1", pages, 2, cb, 2000);
        System.out.println("done, lastCopy=" + lastCopy[0]);
    }
}
