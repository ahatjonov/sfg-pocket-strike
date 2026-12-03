import os
import shutil

os.makedirs("android_app/app/src/main/java/com/sfg/pocketstrike", exist_ok=True)
os.makedirs("android_app/app/src/main/assets", exist_ok=True)

shutil.copy("index.html", "android_app/app/src/main/assets/index.html")
shutil.copy("game.js", "android_app/app/src/main/assets/game.js")

files = {
    "android_app/settings.gradle": """pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "SFGPocketStrike"
include ':app'
""",
    "android_app/build.gradle": """plugins {
    id 'com.android.application' version '8.3.2' apply false
}
""",
    "android_app/gradle.properties": """org.gradle.jvmargs=-Xmx2048m
android.useAndroidX=true
""",
    "android_app/app/build.gradle": """plugins {
    id 'com.android.application'
}
android {
    namespace 'com.sfg.pocketstrike'
    compileSdk 34
    defaultConfig {
        applicationId "com.sfg.pocketstrike"
        minSdk 26
        targetSdk 34
        versionCode 1
        versionName "1.0"
    }
    buildTypes {
        debug {
            minifyEnabled false
        }
    }
    compileOptions {
        sourceCompatibility JavaVersion.VERSION_17
        targetCompatibility JavaVersion.VERSION_17
    }
}
""",
    "android_app/app/src/main/AndroidManifest.xml": """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />
    <uses-permission android:name="android.permission.ACCESS_WIFI_STATE" />

    <application
        android:allowBackup="true"
        android:label="SFG: Pocket Strike"
        android:usesCleartextTraffic="true"
        android:theme="@android:style/Theme.NoTitleBar.Fullscreen">
        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:screenOrientation="landscape"
            android:configChanges="orientation|screenSize|keyboardHidden">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
""",
    "android_app/app/src/main/java/com/sfg/pocketstrike/MainActivity.java": """package com.sfg.pocketstrike;

import android.app.Activity;
import android.app.AlertDialog;
import android.graphics.Color;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Base64;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.atomic.AtomicInteger;

public class MainActivity extends Activity {
    private WebView webView;
    private LanServer lanServer;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        getWindow().getDecorView().setSystemUiVisibility(
            View.SYSTEM_UI_FLAG_FULLSCREEN
            | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
            | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
        );

        lanServer = new LanServer();
        lanServer.start();

        FrameLayout root = new FrameLayout(this);
        webView = new WebView(this);
        WebSettings ws = webView.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setMediaPlaybackRequiresUserGesture(false);
        webView.setWebChromeClient(new WebChromeClient());
        webView.setWebViewClient(new WebViewClient());
        root.addView(webView, new FrameLayout.LayoutParams(
            FrameLayout.LayoutParams.MATCH_PARENT,
            FrameLayout.LayoutParams.MATCH_PARENT
        ));

        Button lanBtn = new Button(this);
        lanBtn.setText("LAN IP");
        lanBtn.setTextSize(11f);
        lanBtn.setTextColor(Color.WHITE);
        lanBtn.setBackgroundColor(Color.parseColor("#880F172A"));
        FrameLayout.LayoutParams btnParams = new FrameLayout.LayoutParams(
            FrameLayout.LayoutParams.WRAP_CONTENT,
            FrameLayout.LayoutParams.WRAP_CONTENT
        );
        btnParams.gravity = Gravity.TOP | Gravity.CENTER_HORIZONTAL;
        btnParams.topMargin = 8;
        lanBtn.setOnClickListener(v -> showIpDialog());
        root.addView(lanBtn, btnParams);

        setContentView(root);
        webView.loadUrl("http://127.0.0.1:8080/");
    }

    private void showIpDialog() {
        EditText input = new EditText(this);
        input.setHint("Masalan: 192.168.43.1");
        input.setText("192.168.43.1");
        new AlertDialog.Builder(this)
            .setTitle("Host IP manzilini kiriting")
            .setMessage("Do'stingiz Hotspot yoqqan bo'lsa, uning IP manzilini yozing:")
            .setView(input)
            .setPositiveButton("Ulanish", (d, w) -> {
                String ip = input.getText().toString().trim();
                if (!ip.isEmpty()) {
                    webView.loadUrl("http://" + ip + ":8080/");
                }
            })
            .setNeutralButton("O'zim Hostman", (d, w) -> webView.loadUrl("http://127.0.0.1:8080/"))
            .setNegativeButton("Bekor", null)
            .show();
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        if (lanServer != null) lanServer.stopServer();
    }

    private class LanServer extends Thread {
        private ServerSocket serverSocket;
        private volatile boolean running = true;
        private final List<ClientSession> sessions = new CopyOnWriteArrayList<>();
        private final AtomicInteger idCounter = new AtomicInteger(1);

        @Override
        public void run() {
            try {
                serverSocket = new ServerSocket(8080);
                while (running) {
                    Socket client = serverSocket.accept();
                    new Thread(() -> handleClient(client)).start();
                }
            } catch (Exception ignored) {}
        }

        public void stopServer() {
            running = false;
            try { if (serverSocket != null) serverSocket.close(); } catch (Exception ignored) {}
        }

        private void handleClient(Socket socket) {
            try {
                InputStream in = socket.getInputStream();
                OutputStream out = socket.getOutputStream();
                ByteArrayOutputStream headerBuf = new ByteArrayOutputStream();
                int curr;
                while ((curr = in.read()) != -1) {
                    headerBuf.write(curr);
                    String s = headerBuf.toString("UTF-8");
                    if (s.endsWith("\\r\\n\\r\\n")) break;
                }
                String raw = headerBuf.toString("UTF-8");
                if (raw.isEmpty()) { socket.close(); return; }

                String[] lines = raw.split("\\r\\n");
                String[] req = lines[0].split(" ");
                String path = req.length > 1 ? req[1].split("\\\\?")[0] : "/";
                String wsKey = null;
                boolean isWs = false;

                for (String line : lines) {
                    int idx = line.indexOf(':');
                    if (idx > 0) {
                        String k = line.substring(0, idx).trim().toLowerCase();
                        String v = line.substring(idx + 1).trim();
                        if (k.equals("upgrade") && v.equalsIgnoreCase("websocket")) isWs = true;
                        if (k.equals("sec-websocket-key")) wsKey = v;
                    }
                }

                if (isWs && wsKey != null) {
                    String accept = Base64.getEncoder().encodeToString(
                        MessageDigest.getInstance("SHA-1").digest(
                            (wsKey + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").getBytes(StandardCharsets.UTF_8)
                        )
                    );
                    String resp = "HTTP/1.1 101 Switching Protocols\\r\\n"
                        + "Upgrade: websocket\\r\\n"
                        + "Connection: Upgrade\\r\\n"
                        + "Sec-WebSocket-Accept: " + accept + "\\r\\n\\r\\n";
                    out.write(resp.getBytes(StandardCharsets.UTF_8));
                    out.flush();
                    handleWebSocket(socket, in, out);
                    return;
                }

                String assetName = null;
                String contentType = "text/plain";
                if (path.equals("/") || path.equals("/index.html")) {
                    assetName = "index.html";
                    contentType = "text/html; charset=utf-8";
                } else if (path.equals("/game.js")) {
                    assetName = "game.js";
                    contentType = "application/javascript; charset=utf-8";
                }

                if (assetName != null) {
                    byte[] body = readAsset(assetName);
                    String hdr = "HTTP/1.1 200 OK\\r\\n"
                        + "Content-Type: " + contentType + "\\r\\n"
                        + "Content-Length: " + body.length + "\\r\\n"
                        + "Cache-Control: no-cache\\r\\n\\r\\n";
                    out.write(hdr.getBytes(StandardCharsets.UTF_8));
                    out.write(body);
                    out.flush();
                } else {
                    out.write("HTTP/1.1 404 Not Found\\r\\nContent-Length: 9\\r\\n\\r\\nNot Found".getBytes(StandardCharsets.UTF_8));
                }
                socket.close();
            } catch (Exception e) {
                try { socket.close(); } catch (Exception ignored) {}
            }
        }

        private byte[] readAsset(String name) throws Exception {
            try (InputStream is = getAssets().open(name);
                 ByteArrayOutputStream bos = new ByteArrayOutputStream()) {
                byte[] buf = new byte[4096];
                int n;
                while ((n = is.read(buf)) != -1) bos.write(buf, 0, n);
                return bos.toByteArray();
            }
        }

        private void handleWebSocket(Socket socket, InputStream in, OutputStream out) {
            String playerId = "p_" + idCounter.getAndIncrement();
            ClientSession session = new ClientSession(playerId, out);
            sessions.add(session);

            try {
                JSONArray existing = new JSONArray();
                for (ClientSession s : sessions) {
                    if (s.lastState != null) existing.put(new JSONObject(s.lastState));
                }
                JSONObject welcome = new JSONObject();
                welcome.put("type", "welcome");
                welcome.put("id", playerId);
                welcome.put("players", existing);
                session.send(welcome.toString());

                DataInputStream dis = new DataInputStream(in);
                while (running) {
                    int b1 = dis.readUnsignedByte();
                    int b2 = dis.readUnsignedByte();
                    int opcode = b1 & 0x0F;
                    boolean masked = (b2 & 0x80) != 0;
                    long len = b2 & 0x7F;
                    if (len == 126) len = dis.readUnsignedShort();
                    else if (len == 127) len = dis.readLong();

                    byte[] mask = new byte[4];
                    if (masked) dis.readFully(mask);
                    byte[] payload = new byte[(int) len];
                    if (len > 0) dis.readFully(payload);
                    if (masked) {
                        for (int i = 0; i < payload.length; i++) {
                            payload[i] = (byte) (payload[i] ^ mask[i % 4]);
                        }
                    }

                    if (opcode == 8) break;
                    if (opcode == 9) {
                        synchronized (out) { out.write(new byte[]{(byte) 0x8A, 0x00}); out.flush(); }
                        continue;
                    }
                    if (opcode == 1) {
                        JSONObject data = new JSONObject(new String(payload, StandardCharsets.UTF_8));
                        data.put("id", playerId);
                        String type = data.optString("type", "");
                        String serialized = data.toString();
                        if ("state".equals(type)) session.lastState = serialized;
                        broadcast(serialized, session);
                    }
                }
            } catch (Exception ignored) {
            } finally {
                sessions.remove(session);
                try { socket.close(); } catch (Exception ignored) {}
                broadcast("{\\"type\\":\\"leave\\",\\"id\\":\\"" + playerId + "\\"}", null);
            }
        }

        private void broadcast(String msg, ClientSession exclude) {
            for (ClientSession s : sessions) {
                if (s != exclude) s.send(msg);
            }
        }
    }

    private static class ClientSession {
        final String id;
        final OutputStream out;
        volatile String lastState;

        ClientSession(String id, OutputStream out) {
            this.id = id;
            this.out = out;
        }

        void send(String msg) {
            try {
                byte[] data = msg.getBytes(StandardCharsets.UTF_8);
                ByteArrayOutputStream frame = new ByteArrayOutputStream();
                frame.write(0x81);
                if (data.length < 126) {
                    frame.write(data.length);
                } else if (data.length < 65536) {
                    frame.write(126);
                    frame.write((data.length >> 8) & 0xFF);
                    frame.write(data.length & 0xFF);
                } else {
                    frame.write(127);
                    for (int i = 7; i >= 0; i--) frame.write((int) ((data.length >> (8 * i)) & 0xFF));
                }
                frame.write(data);
                synchronized (out) {
                    out.write(frame.toByteArray());
                    out.flush();
                }
            } catch (Exception ignored) {}
        }
    }
}
"""
}

for path, content in files.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

print("Android loyiha tayyorlandi!")
"""
