package com.xbprint.bridge;

import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * 在手机所在网段里找打印桥：谁家 80 端口回 "PCLBRIDGE" 就是它。
 * 板子既可能开热点（192.168.4.1），也可能接了你家 WiFi（路由器随便发个 IP），所以得会找。
 */
final class Finder {

    interface Sink {
        void onFound(String host);
        void onProgress(int done);
        void onDone(int found);
    }

    private Finder() {}

    static void scan(String selfIp, Sink sink) {
        if (selfIp == null) { sink.onDone(0); return; }
        String[] p = selfIp.split("\\.");
        if (p.length != 4) { sink.onDone(0); return; }
        final String prefix = p[0] + "." + p[1] + "." + p[2] + ".";
        final AtomicInteger done = new AtomicInteger();
        final AtomicInteger found = new AtomicInteger();
        ExecutorService pool = Executors.newFixedThreadPool(48);
        for (int i = 1; i <= 254; i++) {
            final String ip = prefix + i;
            pool.submit(new Runnable() {
                public void run() {
                    if (probe(ip)) {
                        found.incrementAndGet();
                        sink.onFound(ip);
                    }
                    int d = done.incrementAndGet();
                    if (d % 16 == 0) sink.onProgress(d);
                }
            });
        }
        pool.shutdown();
        try {
            pool.awaitTermination(25, TimeUnit.SECONDS);
        } catch (InterruptedException ignored) {
        }
        sink.onDone(found.get());
    }

    static boolean probe(String ip) {
        Socket s = null;
        try {
            s = new Socket();
            s.connect(new InetSocketAddress(ip, 80), 800);
            s.setSoTimeout(1500);
            OutputStream o = s.getOutputStream();
            o.write("GET / HTTP/1.0\r\n\r\n".getBytes("UTF-8"));
            o.flush();
            byte[] buf = new byte[2048];
            int n = s.getInputStream().read(buf);
            if (n <= 0) return false;
            return new String(buf, 0, n, "ISO-8859-1").contains("PCLBRIDGE");
        } catch (Throwable t) {
            return false;
        } finally {
            if (s != null) {
                try { s.close(); } catch (Throwable ignored) {}
            }
        }
    }
}
