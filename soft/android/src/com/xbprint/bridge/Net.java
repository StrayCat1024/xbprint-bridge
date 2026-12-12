package com.xbprint.bridge;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.net.wifi.WifiManager;
import android.os.Build;
import android.provider.Settings;

/** 网络小工具：打印桥是手机/电脑直连它的热点，所以「连没连对网」得看得见。 */
final class Net {

    static final String SSID = "PCLBRIDGE";
    static final String PASS = "12345678";

    private Net() {}

    /** 当前 WiFi 名称；没有定位权限时系统会返回 <unknown ssid>，这里统一当"看不到"处理。 */
    static String ssid(Context c) {
        try {
            WifiManager wm = (WifiManager) c.getApplicationContext().getSystemService(Context.WIFI_SERVICE);
            if (wm == null) return null;
            android.net.wifi.WifiInfo wi = wm.getConnectionInfo();
            if (wi == null) return null;
            String s = wi.getSSID();
            if (s == null) return null;
            s = s.replace("\"", "");
            if (s.length() == 0 || s.startsWith("<")) return null;
            return s;
        } catch (Throwable t) {
            return null;
        }
    }

    /** 枚举本机所有 IPv4（手机常同时开着移动数据 + WiFi，只看默认路由会看错）。 */
    static java.util.List<String> localIps() {
        java.util.LinkedList<String> out = new java.util.LinkedList<String>();
        try {
            java.util.Enumeration<java.net.NetworkInterface> en =
                    java.net.NetworkInterface.getNetworkInterfaces();
            while (en != null && en.hasMoreElements()) {
                java.net.NetworkInterface ni = en.nextElement();
                if (ni == null || ni.isLoopback() || !ni.isUp()) continue;
                java.util.Enumeration<java.net.InetAddress> as = ni.getInetAddresses();
                while (as.hasMoreElements()) {
                    java.net.InetAddress a = as.nextElement();
                    if (a instanceof java.net.Inet4Address) out.add(a.getHostAddress());
                }
            }
        } catch (Throwable ignored) {
        }
        return out;
    }

    /** 和板子同网段的那个本机地址；没有就返回 null。 */
    static String localIpFor(String host) {
        for (String ip : localIps()) {
            if (sameSubnet(ip, host)) return ip;
        }
        return null;
    }

    static boolean sameSubnet(String a, String b) {
        if (a == null || b == null) return false;
        String[] x = a.split("\\."), y = b.split("\\.");
        if (x.length != 4 || y.length != 4) return false;
        return x[0].equals(y[0]) && x[1].equals(y[1]) && x[2].equals(y[2]);
    }

    /**
     * 手机常开着移动数据，系统默认网络会走流量，导致发往局域网/热点的包出不去。
     * 这里把本进程绑到 WiFi 上，局域网才真的通。
     */
    static void bindWifi(final Context c) {
        try {
            final android.net.ConnectivityManager cm =
                    (android.net.ConnectivityManager) c.getSystemService(Context.CONNECTIVITY_SERVICE);
            if (cm == null) return;
            android.net.NetworkRequest req = new android.net.NetworkRequest.Builder()
                    .addTransportType(android.net.NetworkCapabilities.TRANSPORT_WIFI)
                    .build();
            cm.requestNetwork(req, new android.net.ConnectivityManager.NetworkCallback() {
                @Override
                public void onAvailable(android.net.Network n) {
                    try { cm.bindProcessToNetwork(n); } catch (Throwable ignored) {}
                }

                @Override
                public void onLost(android.net.Network n) {
                    try { cm.bindProcessToNetwork(null); } catch (Throwable ignored) {}
                }
            });
        } catch (Throwable ignored) {
        }
    }

    /**
     * 打印期间把手机钉在板子的热点上。
     *
     * 直接用系统里存的那个 PCLBRIDGE：Android 发现它"没有互联网"，过一会儿就会
     * 自己切回家里那个 WiFi（日志里 `station ... leave, reason = 3`），
     * 打印打到一半就断，剩下的页全废。用 WifiNetworkSpecifier 申请的连接是
     * "本进程专用、不需要互联网"的，只要回调还挂着，系统就不会把它切走。
     */
    static final class BridgeHold {
        private android.net.ConnectivityManager cm;
        private android.net.ConnectivityManager.NetworkCallback cb;
        private android.net.Network net;

        static BridgeHold start(Context c, String host, long waitMs) {
            final BridgeHold h = new BridgeHold();
            try {
                h.cm = (android.net.ConnectivityManager) c.getSystemService(Context.CONNECTIVITY_SERVICE);
                if (h.cm == null) return h;
                if (Build.VERSION.SDK_INT < 29) return h;
                if (localIpFor(host) != null) return h;      // 已经和板子同网段，不用折腾
                android.net.wifi.WifiNetworkSpecifier spec =
                        new android.net.wifi.WifiNetworkSpecifier.Builder()
                                .setSsid(SSID)
                                .setWpa2Passphrase(PASS)
                                .build();
                android.net.NetworkRequest req = new android.net.NetworkRequest.Builder()
                        .addTransportType(android.net.NetworkCapabilities.TRANSPORT_WIFI)
                        .removeCapability(android.net.NetworkCapabilities.NET_CAPABILITY_INTERNET)
                        .setNetworkSpecifier(spec)
                        .build();
                final java.util.concurrent.CountDownLatch latch =
                        new java.util.concurrent.CountDownLatch(1);
                h.cb = new android.net.ConnectivityManager.NetworkCallback() {
                    @Override
                    public void onAvailable(android.net.Network n) {
                        h.net = n;
                        try { h.cm.bindProcessToNetwork(n); } catch (Throwable ignored) { }
                        latch.countDown();
                    }
                };
                h.cm.requestNetwork(req, h.cb, (int) Math.max(1000, waitMs));
                latch.await(Math.max(1000, waitMs), java.util.concurrent.TimeUnit.MILLISECONDS);
            } catch (Throwable ignored) {
            }
            return h;
        }

        void stop() {
            try { if (cm != null && cb != null) cm.unregisterNetworkCallback(cb); } catch (Throwable ignored) { }
            try { if (cm != null) cm.bindProcessToNetwork(null); } catch (Throwable ignored) { }
        }
    }

    static void openWifiSettings(Activity a) {
        try {
            if (Build.VERSION.SDK_INT >= 29) {
                a.startActivity(new Intent(Settings.Panel.ACTION_WIFI));
                return;
            }
        } catch (Throwable ignored) {
        }
        try {
            a.startActivity(new Intent(Settings.ACTION_WIFI_SETTINGS));
        } catch (Throwable t) {
            a.startActivity(new Intent(Settings.ACTION_SETTINGS));
        }
    }

    static String describe(Context c, String host) {
        String ssid = ssid(c);
        java.util.List<String> ips = localIps();
        String mine = localIpFor(host);
        StringBuilder sb = new StringBuilder();
        sb.append("当前 WiFi  ").append(ssid == null ? "看不到（给个定位权限就能显示）" : ssid);
        if (ssid != null && !SSID.equals(ssid)) sb.append("   ← 不是 ").append(SSID);
        sb.append('\n');
        if (mine != null) {
            sb.append("本机地址  ").append(mine).append("  →  板子 ").append(host)
              .append("（同一网段 ✓）");
        } else if (ips.isEmpty()) {
            sb.append("本机地址  没有可用的无线网卡");
        } else {
            sb.append("本机地址  ").append(ips.get(0)).append("  →  板子 ").append(host)
              .append("（不同网段 ✗ 没连 ").append(SSID).append("）");
        }
        return sb.toString();
    }
}