package com.xbprint.bridge;

import android.app.Activity;
import android.content.Intent;
import android.app.AlertDialog;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.InputType;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Spinner;
import android.widget.ArrayAdapter;
import android.widget.TextView;
import android.widget.Toast;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.util.ArrayList;

/**
 * 设置（从首页右上角的齿轮进来）。
 *
 * 这里只放「不常改、改一次管很久」的东西：板子地址、编码方式、诊断工具。
 * 打印时用的选项（颜色、铺满、份数、选页）一律不在这里，在打印设置页上。
 */
public class SettingsActivity extends Activity {

    private EditText hostEdit;
    private Spinner modeSpin, crdSpin;
    private CheckBox frameBox;
    private TextView logText;
    private Button probeBtn, modesBtn, rawBtn, diagBtn, fileBtn, landBtn;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final StringBuilder log = new StringBuilder();

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        setContentView(buildUi());
        probe(false);
    }

    private View buildUi() {
        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(0xFFF2F3F5);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(Ui.dp(this, 16), Ui.dp(this, 20), Ui.dp(this, 16), Ui.dp(this, 28));
        scroll.addView(root);

        LinearLayout head = Ui.row(this);
        Button back = Ui.ghost(this, "‹ 返回");
        head.addView(back, new LinearLayout.LayoutParams(Ui.dp(this, 88), Ui.dp(this, 42)));
        TextView t = Ui.title(this, "设置", 22);
        t.setPadding(Ui.dp(this, 12), 0, 0, 0);
        head.addView(t, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        root.addView(head);
        root.addView(Ui.spacer(this, 16));

        LinearLayout card = Ui.card(this);
        card.addView(Ui.title(this, "打印桥地址", 14));
        hostEdit = Ui.edit(this, "192.168.4.1", prefs().getString("host", "192.168.4.1"), InputType.TYPE_CLASS_TEXT);
        LinearLayout.LayoutParams hp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        hp.topMargin = Ui.dp(this, 8);
        card.addView(hostEdit, hp);
        card.addView(Ui.body(this, "板子开热点时是 192.168.4.1；板子连你家 WiFi 时是路由器分的地址。"));

        LinearLayout mrow = Ui.row(this);
        modeSpin = spinner(new String[]{"Mode 2（推荐）", "Mode 0 不压缩", "Mode 9 差量"},
                prefs().getInt("mode_idx", 0));
        crdSpin = spinner(new String[]{"CRD 2", "CRD 6"}, prefs().getInt("crd_idx", 0));
        LinearLayout.LayoutParams sp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        sp.topMargin = Ui.dp(this, 10);
        mrow.addView(modeSpin, sp);
        mrow.addView(Ui.spacer(this, 1));
        LinearLayout.LayoutParams sp2 = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        sp2.topMargin = Ui.dp(this, 10);
        mrow.addView(crdSpin, sp2);
        card.addView(mrow);
        card.addView(Ui.body(this, "黑白页的压缩/CRD。出不了纸时才需要动，平时别管。"));

        frameBox = new CheckBox(this);
        frameBox.setText("帧协议（老固件不支持，失败自动回退）");
        frameBox.setTextSize(13);
        frameBox.setTextColor(Ui.SUB);
        frameBox.setChecked(prefs().getBoolean("frame", false));
        card.addView(frameBox);
        root.addView(card);
        root.addView(Ui.spacer(this, 12));

        LinearLayout diag = Ui.card(this);
        diag.addView(Ui.title(this, "诊断", 14));
        probeBtn = Ui.ghost(this, "检查连接和打印机");
        modesBtn = Ui.ghost(this, "编码探测（连续打 4 张小白页）");
        rawBtn = Ui.ghost(this, "看板子状态原文");
        diagBtn = Ui.ghost(this, "色彩诊断页（灰阶 + 同一张照片 100%/60% 墨量）");
        landBtn = Ui.ghost(this, "横版测试页（外框 + 标尺，检查自动横竖）");
        fileBtn = Ui.ghost(this, "打印测试文件（.prn，从文件里选）");
        LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        bp.topMargin = Ui.dp(this, 10);
        diag.addView(probeBtn, bp);
        LinearLayout.LayoutParams bp2 = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        bp2.topMargin = Ui.dp(this, 8);
        diag.addView(modesBtn, bp2);
        LinearLayout.LayoutParams bp3 = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        bp3.topMargin = Ui.dp(this, 8);
        diag.addView(rawBtn, bp3);
        LinearLayout.LayoutParams bp4 = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        bp4.topMargin = Ui.dp(this, 8);
        diag.addView(diagBtn, bp4);
        LinearLayout.LayoutParams bp5 = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        bp5.topMargin = Ui.dp(this, 8);
        diag.addView(fileBtn, bp5);
        LinearLayout.LayoutParams bp6 = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        bp6.topMargin = Ui.dp(this, 8);
        diag.addView(landBtn, bp6);
        logText = Ui.body(this, "");
        logText.setPadding(0, Ui.dp(this, 10), 0, 0);
        diag.addView(logText);
        root.addView(diag);

        back.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { finish(); }
        });
        probeBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { probe(true); }
        });
        rawBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { showRaw(); }
        });
        fileBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { pickTestFile(); }
        });
        diagBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) {
                Intent i = new Intent(SettingsActivity.this, PreviewActivity.class);
                i.putExtra(PreviewActivity.EXTRA_KIND, 105);
                i.putExtra(PreviewActivity.EXTRA_HOST, host());
                i.putExtra(PreviewActivity.EXTRA_MODE, 2);
                i.putExtra(PreviewActivity.EXTRA_CRD, 6);
                i.putExtra(PreviewActivity.EXTRA_FRAME, frameBox.isChecked());
                startActivity(i);
            }
        });
        landBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) {
                Intent i = new Intent(SettingsActivity.this, PreviewActivity.class);
                i.putExtra(PreviewActivity.EXTRA_KIND, 106);
                i.putExtra(PreviewActivity.EXTRA_HOST, host());
                i.putExtra(PreviewActivity.EXTRA_MODE, 2);
                i.putExtra(PreviewActivity.EXTRA_CRD, 6);
                i.putExtra(PreviewActivity.EXTRA_FRAME, frameBox.isChecked());
                startActivity(i);
            }
        });
        modesBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) {
                new AlertDialog.Builder(SettingsActivity.this)
                        .setTitle("编码探测")
                        .setMessage("会连续打印 4 页，每页用不同压缩方式 / CRD，页眉印着组合。\n\n只有排故障时用。")
                        .setPositiveButton("开始", new android.content.DialogInterface.OnClickListener() {
                            public void onClick(android.content.DialogInterface d, int w) { runProbeModes(); }
                        })
                        .setNegativeButton("取消", null)
                        .show();
            }
        });
        return scroll;
    }

    private void pickTestFile() {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("*/*");
        try {
            startActivityForResult(i, 51);
        } catch (Exception e) {
            toast("没有可用的文件选择器");
        }
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req != 51 || res != RESULT_OK || data == null || data.getData() == null) return;
        final android.net.Uri u = data.getData();
        new Thread(new Runnable() {
            public void run() {
                byte[] job;
                try (InputStream in = getContentResolver().openInputStream(u)) {
                    ByteArrayOutputStream o = new ByteArrayOutputStream();
                    byte[] buf = new byte[65536];
                    int n;
                    while ((n = in.read(buf)) > 0) o.write(buf, 0, n);
                    job = o.toByteArray();
                } catch (Exception e) {
                    final String m = e.getMessage();
                    ui.post(new Runnable() { public void run() { toast("读文件失败：" + m); } });
                    return;
                }
                final byte[] bytes = job;
                ui.post(new Runnable() {
                    public void run() { log("测试文件 " + (bytes.length / 1024) + " KB，开始发送…"); }
                });
                Net.BridgeHold hold = null;
                try {
                    hold = Net.BridgeHold.start(SettingsActivity.this, host(), 12000);
                    java.util.List<byte[]> one = new ArrayList<byte[]>();
                    one.add(bytes);
                    Board.spoolPrint(host(), one, 1, null, 6000);
                    ui.post(new Runnable() { public void run() { log("测试文件发送完成"); toast("已发送"); } });
                } catch (final Exception e) {
                    ui.post(new Runnable() { public void run() { log("发送失败：" + e.getMessage()); toast("发送失败"); } });
                } finally {
                    if (hold != null) hold.stop();
                }
            }
        }).start();
    }

    private android.content.SharedPreferences prefs() {
        return getSharedPreferences("xb", MODE_PRIVATE);
    }

    private String host() {
        String h = hostEdit.getText().toString().trim();
        if (!h.isEmpty()) return h;
        return prefs().getString("host", "192.168.4.1");
    }

    private Spinner spinner(String[] items, int idx) {
        Spinner s = new Spinner(this);
        ArrayAdapter<String> a = new ArrayAdapter<String>(this, android.R.layout.simple_spinner_item, items);
        a.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        s.setAdapter(a);
        s.setSelection(Math.max(0, Math.min(idx, items.length - 1)));
        return s;
    }

    @Override
    protected void onPause() {
        super.onPause();
        prefs().edit()
                .putString("host", host())
                .putInt("mode_idx", modeSpin.getSelectedItemPosition())
                .putInt("crd_idx", crdSpin.getSelectedItemPosition())
                .putBoolean("frame", frameBox.isChecked())
                .apply();
    }

    private void probe(final boolean manual) {
        final String h = host();
        new Thread(new Runnable() {
            public void run() {
                final Board.Status s = Board.probe(h, 5000);
                ui.post(new Runnable() {
                    public void run() {
                        if (!s.reachable) {
                            log("连不上 " + h + "\n" + Net.describe(SettingsActivity.this, h));
                            if (manual) toast("连不上板子");
                        } else {
                            log(s.summary());
                            if (manual) toast(s.ready ? "打印桥在线，打印机就绪" : "板子在线，打印机没就绪");
                        }
                    }
                });
            }
        }).start();
    }

    private void showRaw() {
        final String h = host();
        new Thread(new Runnable() {
            public void run() {
                final String raw = Board.httpGet(h, "/", 5000);
                ui.post(new Runnable() {
                    public void run() {
                        new AlertDialog.Builder(SettingsActivity.this)
                                .setTitle("GET http://" + h + "/")
                                .setMessage(raw == null ? "没有响应" : raw)
                                .setPositiveButton("好", null)
                                .show();
                    }
                });
            }
        }).start();
    }

    private void runProbeModes() {
        final String h = host();
        new Thread(new Runnable() {
            public void run() {
                int[][] combos = {{2, 2}, {0, 2}, {2, 6}, {0, 6}};
                for (int[] c : combos) {
                    try {
                        String head = "编码探测 mode=" + c[0] + " crd=" + c[1] + "\n这是本页的编码参数。\n净印打印桥";
                        byte[][] rows = Render.text(head, 12f, 12f);
                        java.util.List<byte[]> pages = new ArrayList<byte[]>();
                        pages.add(Pcl.page(rows, Pcl.A4_W, c[0], c[1]));
                        byte[] job = Pcl.job(pages, "probe m" + c[0] + " c" + c[1]);
                        log("→ 打印 mode=" + c[0] + " crd=" + c[1] + " (" + job.length + " 字节)");
                        Board.send(h, job, 5000, null);
                        Thread.sleep(8000);
                    } catch (Exception e) {
                        log("   mode=" + c[0] + " crd=" + c[1] + " 失败: " + e.getMessage());
                    }
                }
                ui.post(new Runnable() {
                    public void run() { log("探测完毕"); }
                });
            }
        }).start();
    }

    private void log(final String s) {
        ui.post(new Runnable() {
            public void run() {
                log.append(s).append('\n');
                if (log.length() > 4000) log.delete(0, log.length() - 4000);
                logText.setText(log.toString());
            }
        });
    }

    private void toast(String s) {
        Toast.makeText(this, s, Toast.LENGTH_SHORT).show();
    }
}