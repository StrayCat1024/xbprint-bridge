package com.xbprint.bridge;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.NetworkRequest;
import android.net.Uri;
import android.net.wifi.WifiNetworkSpecifier;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.util.ArrayList;

/**
 * 首页：只负责「打印什么」。三个入口，点哪个直接进对应流程。
 * 连接状态一行字 + 两个救急按钮；板子地址、压缩、诊断都在右上角齿轮里。
 */
public class MainActivity extends Activity {

    private static final String DEFAULT_HOST = "192.168.4.1";
    private static final String HOTSPOT_SSID = "PCLBRIDGE";
    private static final String HOTSPOT_PASS = "12345678";
    private static final int REQ_IMG = 11, REQ_PDF = 12, REQ_LOC = 13;

    private TextView netText;
    private Button settingsBtn, refreshBtn, connectBtn, findBtn;
    private final ArrayList<Uri> pickedUris = new ArrayList<Uri>();
    private SharedPreferences prefs;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private volatile boolean busy;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        prefs = getSharedPreferences("xb", MODE_PRIVATE);
        Net.bindWifi(this);
        setContentView(buildUi());
        probe(false);
    }

    private View buildUi() {
        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(0xFFF2F3F5);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(Ui.dp(this, 16), Ui.dp(this, 22), Ui.dp(this, 16), Ui.dp(this, 30));
        scroll.addView(root);

        LinearLayout head = Ui.row(this);
        head.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout titles = new LinearLayout(this);
        titles.setOrientation(LinearLayout.VERTICAL);
        titles.addView(Ui.title(this, "净印打印桥", 24));
        netText = Ui.body(this, "正在检查打印桥…");
        netText.setMaxLines(1);
        netText.setEllipsize(android.text.TextUtils.TruncateAt.END);
        titles.addView(netText);
        head.addView(titles, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        settingsBtn = Ui.ghost(this, "设置");
        head.addView(settingsBtn, new LinearLayout.LayoutParams(Ui.dp(this, 76), Ui.dp(this, 40)));
        LinearLayout.LayoutParams rh = new LinearLayout.LayoutParams(Ui.dp(this, 68), Ui.dp(this, 40));
        rh.leftMargin = Ui.dp(this, 8);
        refreshBtn = Ui.ghost(this, "刷新");
        head.addView(refreshBtn, rh);
        root.addView(head);
        root.addView(Ui.spacer(this, 18));

        root.addView(action("打印照片 / 图片",
                "选一张或多张，下个页面里调颜色、铺满、份数",
                new View.OnClickListener() {
                    public void onClick(View v) { pickFor(101); }
                }, true));
        root.addView(Ui.spacer(this, 10));
        root.addView(action("打印 PDF / 文档",
                "整份打印，或者在下一页里挑哪几页",
                new View.OnClickListener() {
                    public void onClick(View v) { pickFor(102); }
                }, false));
        root.addView(Ui.spacer(this, 10));
        root.addView(action("打印文字",
                "随手记点东西，黑白最快、最省墨",
                new View.OnClickListener() {
                    public void onClick(View v) { askText(); }
                }, false));

        root.addView(Ui.spacer(this, 18));
        root.addView(Ui.body(this, "打印桥连不上？"));
        LinearLayout netRow = Ui.row(this);
        connectBtn = Ui.ghost(this, "连板子热点");
        findBtn = Ui.ghost(this, "自动查找");
        netRow.addView(connectBtn, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        netRow.addView(Ui.spacer(this, 1));
        netRow.addView(findBtn, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        LinearLayout.LayoutParams np = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        np.topMargin = Ui.dp(this, 8);
        root.addView(netRow, np);

        settingsBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) {
                startActivity(new Intent(MainActivity.this, SettingsActivity.class));
            }
        });
        refreshBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { probe(true); }
        });
        connectBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { connectHotspot(); }
        });
        findBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { autoFind(); }
        });
        return scroll;
    }

    private View action(String title, String desc, final View.OnClickListener onClick, final boolean accent) {
        LinearLayout card = Ui.card(this);
        card.setOrientation(LinearLayout.HORIZONTAL);
        card.setGravity(Gravity.CENTER_VERTICAL);
        card.setPadding(Ui.dp(this, 16), Ui.dp(this, 16), Ui.dp(this, 16), Ui.dp(this, 16));
        if (accent) card.setBackground(Ui.outline(0xFFF1F6FF, 0x332F6FED, 16, 1, this));
        LinearLayout texts = new LinearLayout(this);
        texts.setOrientation(LinearLayout.VERTICAL);
        TextView t = Ui.title(this, title, 17);
        if (accent) t.setTextColor(Ui.ACCENT);
        texts.addView(t);
        TextView d = Ui.body(this, desc);
        d.setPadding(0, Ui.dp(this, 4), 0, 0);
        texts.addView(d);
        card.addView(texts, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        TextView chev = Ui.title(this, "›", 26);
        chev.setTextColor(accent ? Ui.ACCENT : 0xFFB0B0B8);
        card.addView(chev);
        card.setOnClickListener(onClick);
        card.setClickable(true);
        return card;
    }

    // -------------------------------------------------------------- 选内容
    private void pickFor(int kind) {
        if (busy) return;
        pickedUris.clear();
        pick(kind == 101 ? "image/*" : "application/pdf", kind == 101 ? REQ_IMG : REQ_PDF);
    }

    private void pick(String mime, int req) {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType(mime);
        if (req == REQ_IMG) i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
        try {
            startActivityForResult(i, req);
        } catch (Exception e) {
            toast("没有可用的文件选择器");
        }
    }

    private void askText() {
        if (busy) return;
        final EditText e = Ui.edit(this, "要打印的文字…", prefs.getString("text", ""),
                InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_MULTI_LINE);
        e.setMinLines(6);
        e.setGravity(Gravity.TOP);
        LinearLayout wrap = new LinearLayout(this);
        wrap.setOrientation(LinearLayout.VERTICAL);
        wrap.setPadding(Ui.dp(this, 18), Ui.dp(this, 12), Ui.dp(this, 18), 0);
        wrap.addView(e, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, Ui.dp(this, 180)));
        new AlertDialog.Builder(this)
                .setTitle("打印文字")
                .setView(wrap)
                .setPositiveButton("下一步", new android.content.DialogInterface.OnClickListener() {
                    public void onClick(android.content.DialogInterface d, int w) {
                        String s = e.getText().toString();
                        if (s.trim().isEmpty()) { toast("还没写内容"); return; }
                        prefs.edit().putString("text", s).apply();
                        startPreview(100, s);
                    }
                })
                .setNegativeButton("取消", null)
                .show();
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (res != RESULT_OK || data == null) return;
        pickedUris.clear();
        if (data.getClipData() != null && req == REQ_IMG) {
            int n = data.getClipData().getItemCount();
            for (int i = 0; i < n; i++) {
                Uri u = data.getClipData().getItemAt(i).getUri();
                if (!pickedUris.contains(u)) pickedUris.add(u);   // 同一张被选两次只留一份
            }
        } else if (data.getData() != null) {
            Uri u = data.getData();
            if (!pickedUris.contains(u)) pickedUris.add(u);
        }
        if (pickedUris.isEmpty()) return;
        if (req == REQ_IMG) {
            startPreview(101, prefs.getString("text", ""));
            return;
        }
        final Uri pu = pickedUris.get(0);
        new Thread(new Runnable() {
            public void run() {
                int n = 0;
                try { n = Render.pdfPageCount(getContentResolver(), pu); } catch (Exception ignore) { }
                ui.post(new Runnable() {
                    public void run() { startPreview(102, prefs.getString("text", "")); }
                });
            }
        }).start();
    }

    private void startPreview(int kind, String text) {
        Intent i = new Intent(this, PreviewActivity.class);
        i.putExtra(PreviewActivity.EXTRA_KIND, kind);
        i.putExtra(PreviewActivity.EXTRA_TEXT, text);
        ArrayList<String> us = new ArrayList<String>();
        for (Uri u : pickedUris) us.add(u.toString());
        i.putStringArrayListExtra(PreviewActivity.EXTRA_URIS, us);
        i.putExtra(PreviewActivity.EXTRA_HOST, host());
        i.putExtra(PreviewActivity.EXTRA_MODE, new int[]{2, 0, 9}[prefs.getInt("mode_idx", 0)]);
        i.putExtra(PreviewActivity.EXTRA_CRD, new int[]{2, 6}[prefs.getInt("crd_idx", 0)]);
        i.putExtra(PreviewActivity.EXTRA_FRAME, prefs.getBoolean("frame", false));
        startActivity(i);
    }

    @Override
    protected void onResume() {
        super.onResume();
        refreshNet();
        probe(false);
    }

    // -------------------------------------------------------------- 连通性
    private String host() {
        return prefs.getString("host", DEFAULT_HOST);
    }

    private void refreshNet() {
        if (netText == null) return;
        final String h = host();
        String ssid = Net.ssid(this);
        boolean ok = Net.SSID.equals(ssid) || Net.sameSubnet(Net.localIpFor(h), h);
        if (ok) {
            netText.setText((ssid == null || ssid.isEmpty() ? "同网段" : ssid) + " · " + h);
        } else {
            netText.setText("没连上打印桥 · 用下面两个按钮");
        }
        netText.setTextColor(ok ? Ui.OK : Ui.WARN);
    }

    private void autoFind() {
        String self = Net.localIpFor(host());
        if (self == null) {
            java.util.List<String> ips = Net.localIps();
            if (ips.isEmpty()) { toast("手机没连 WiFi"); return; }
            self = ips.get(0);
        }
        final String me = self;
        final String[] found = {null};
        setBusy(true);
        netText.setTextColor(Ui.SUB);
        netText.setText("正在扫 " + me.substring(0, me.lastIndexOf('.') + 1) + "x …");
        new Thread(new Runnable() {
            public void run() {
                Finder.scan(me, new Finder.Sink() {
                    public void onFound(final String host) {
                        if (found[0] == null) found[0] = host;
                    }

                    public void onProgress(final int done) {
                        ui.post(new Runnable() {
                            public void run() {
                                netText.setText("正在扫 … 已查 " + done + " / 254");
                            }
                        });
                    }

                    public void onDone(final int n) {
                        ui.post(new Runnable() {
                            public void run() {
                                setBusy(false);
                                if (found[0] == null) {
                                    netText.setTextColor(Ui.WARN);
                                    netText.setText("这一段网里没找到板子");
                                    return;
                                }
                                prefs.edit().putString("host", found[0]).apply();
                                probe(false);
                            }
                        });
                    }
                });
            }
        }).start();
    }

    private void probe(final boolean manual) {
        final String h = host();
        new Thread(new Runnable() {
            public void run() {
                final Board.Status s = Board.probe(h, 5000);
                ui.post(new Runnable() {
                    public void run() {
                        if (!s.reachable) {
                            netText.setTextColor(Ui.WARN);
                            netText.setText("连不上 " + h + " · 用下面两个按钮");
                        } else if (s.ready) {
                            netText.setTextColor(Ui.OK);
                            netText.setText(h + " · 打印机就绪");
                        } else {
                            netText.setTextColor(Ui.WARN);
                            netText.setText(h + " · 打印机没就绪");
                        }
                        refreshNet();
                        if (s.reachable) {
                            netText.setTextColor(s.ready ? Ui.OK : Ui.WARN);
                            netText.setText(h + (s.ready ? " · 打印机就绪" : " · 打印机没就绪"));
                        }
                        if (manual) toast(s.reachable ? (s.ready ? "打印桥在线" : "板子在线，打印机没就绪") : "连不上板子");
                    }
                });
            }
        }).start();
    }

    private void connectHotspot() {
        if (Build.VERSION.SDK_INT < 29) {
            toast("系统版本较低，请手动在「设置 → WLAN」里连接 " + HOTSPOT_SSID);
            return;
        }
        if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION}, REQ_LOC);
        }
        final ConnectivityManager cm = (ConnectivityManager) getSystemService(Context.CONNECTIVITY_SERVICE);
        WifiNetworkSpecifier spec = new WifiNetworkSpecifier.Builder()
                .setSsid(HOTSPOT_SSID)
                .setWpa2Passphrase(HOTSPOT_PASS)
                .build();
        NetworkRequest req = new NetworkRequest.Builder()
                .addTransportType(NetworkCapabilities.TRANSPORT_WIFI)
                .removeCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
                .setNetworkSpecifier(spec)
                .build();
        toast("系统弹窗里点「连接」");
        cm.requestNetwork(req, new ConnectivityManager.NetworkCallback() {
            @Override
            public void onAvailable(Network network) {
                cm.bindProcessToNetwork(network);
                ui.post(new Runnable() {
                    public void run() { probe(false); }
                });
            }

            @Override
            public void onUnavailable() {
                ui.post(new Runnable() {
                    public void run() {
                        toast("没连上热点，确认板子已上电、离得近一点");
                    }
                });
            }
        });
    }

    private void setBusy(boolean b) {
        busy = b;
        if (refreshBtn != null) refreshBtn.setEnabled(!b);
        if (connectBtn != null) connectBtn.setEnabled(!b);
        if (findBtn != null) findBtn.setEnabled(!b);
        if (settingsBtn != null) settingsBtn.setEnabled(!b);
    }

    private void toast(String s) {
        Toast.makeText(this, s, Toast.LENGTH_SHORT).show();
    }
}