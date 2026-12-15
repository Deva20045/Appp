package com.deva20045.pulsembbs;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.Vibrator;
import android.util.Base64;
import android.view.View;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import com.google.android.gms.auth.api.signin.GoogleSignIn;
import com.google.android.gms.auth.api.signin.GoogleSignInAccount;
import com.google.android.gms.auth.api.signin.GoogleSignInClient;
import com.google.android.gms.auth.api.signin.GoogleSignInOptions;
import com.google.android.gms.common.api.ApiException;
import com.google.android.gms.tasks.Task;
import com.google.firebase.FirebaseApp;
import com.google.firebase.auth.AuthCredential;
import com.google.firebase.auth.FirebaseAuth;
import com.google.firebase.auth.FirebaseUser;
import com.google.firebase.auth.GoogleAuthProvider;
import com.google.firebase.firestore.DocumentReference;
import com.google.firebase.firestore.DocumentSnapshot;
import com.google.firebase.firestore.FieldValue;
import com.google.firebase.firestore.FirebaseFirestore;
import com.google.firebase.firestore.FirebaseFirestoreException;
import com.google.firebase.firestore.ListenerRegistration;
import com.google.firebase.firestore.Source;

import org.json.JSONObject;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Collections;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.zip.GZIPInputStream;
import java.util.zip.GZIPOutputStream;

/** Offline-first WebView app with opt-in, account-private Firebase progress sync. */
public final class MainActivity extends Activity {
    private static final String ORIGIN = "https://appassets.androidplatform.net";
    private static final String HOME = ORIGIN + "/assets/index.html";
    private static final String GOOGLE_WEB_CLIENT_ID = "949699552843-2pcnf6onl64kt65u4jv9hsj3u4oghpkc.apps.googleusercontent.com";
    private static final int OPEN_BACKUP = 41;
    private static final int SAVE_BACKUP = 42;
    private static final int GOOGLE_SIGN_IN = 43;
    private static final int MAX_BACKUP_BYTES = 32 * 1024 * 1024;
    // Firestore documents are limited to 1 MiB. Leave room for fields and encoding overhead.
    private static final int MAX_CLOUD_PAYLOAD_CHARS = 850 * 1024;
    private static final int MAX_CLOUD_JSON_BYTES = 32 * 1024 * 1024;

    private WebView web;
    private volatile boolean webReady;
    private volatile String pendingImportedJson;
    private String pendingExportJson;
    private FirebaseAuth auth;
    private FirebaseFirestore firestore;
    private GoogleSignInClient googleSignInClient;
    private FirebaseAuth.AuthStateListener authStateListener;
    private ListenerRegistration cloudListener;
    private String watchedUid;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private final ExecutorService cloudExecutor = Executors.newSingleThreadExecutor();

    private WebResourceResponse error(int status, String reason) {
        return new WebResourceResponse("text/plain", "UTF-8", status, reason,
            Collections.<String,String>emptyMap(), new ByteArrayInputStream(new byte[0]));
    }

    @SuppressLint("SetJavaScriptEnabled")
    @Override public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().setStatusBarColor(Color.rgb(250,249,247));
        getWindow().setNavigationBarColor(Color.rgb(250,249,247));
        try {
            FirebaseApp.initializeApp(this);
            auth = FirebaseAuth.getInstance();
            firestore = FirebaseFirestore.getInstance();
            GoogleSignInOptions options = new GoogleSignInOptions.Builder(GoogleSignInOptions.DEFAULT_SIGN_IN)
                .requestIdToken(GOOGLE_WEB_CLIENT_ID)
                .requestEmail()
                .build();
            googleSignInClient = GoogleSignIn.getClient(this, options);
            authStateListener = firebaseAuth -> notifyAuthState();
        } catch (Exception ignored) {
            // Keep the local app usable even if Firebase is not configured on this build.
        }

        web = new WebView(this);
        web.setBackgroundColor(Color.rgb(250,249,247));
        setContentView(web);
        WebSettings cfg = web.getSettings();
        cfg.setJavaScriptEnabled(true);
        cfg.setDomStorageEnabled(true); // App-private progress persists across launches.
        cfg.setAllowFileAccess(false);
        cfg.setAllowContentAccess(false);
        cfg.setAllowFileAccessFromFileURLs(false);
        cfg.setAllowUniversalAccessFromFileURLs(false);
        cfg.setJavaScriptCanOpenWindowsAutomatically(false);
        cfg.setSupportMultipleWindows(false);
        cfg.setDefaultTextEncodingName("UTF-8");
        cfg.setCacheMode(WebSettings.LOAD_NO_CACHE);
        web.setWebViewClient(new WebViewClient() {
            @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                if (ORIGIN.equals(uri.getScheme() + "://" + uri.getAuthority())
                    && "/assets/index.html".equals(uri.getPath())) {
                    try {
                        return new WebResourceResponse("text/html", "UTF-8", getAssets().open("index.html"));
                    } catch (Exception e) {
                        return error(404, "Asset missing");
                    }
                }
                // The WebView never fetches the network. Auth and sync use native Firebase SDK calls only.
                return error(403, "Offline content only");
            }
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return !HOME.equals(request.getUrl().toString());
            }
            @Override public boolean shouldOverrideUrlLoading(WebView view, String url) {
                return !HOME.equals(url);
            }
            @Override public void onPageStarted(WebView view, String url, android.graphics.Bitmap favicon) {
                webReady = false;
            }
            @Override public void onPageFinished(WebView view, String url) {
                if (HOME.equals(url)) {
                    webReady = true;
                    notifyAuthState();
                }
            }
        });
        web.setWebChromeClient(new WebChromeClient()); // JS confirm/reset dialogs
        web.addJavascriptInterface(new AndroidBridge(), "PulseAndroid");
        web.loadUrl(HOME);
    }

    @Override protected void onStart() {
        super.onStart();
        if (auth != null && authStateListener != null) auth.addAuthStateListener(authStateListener);
    }
    @Override protected void onResume() {
        super.onResume();
        if (web != null) web.onResume();
        syncCloudWatch();
        callJs("PulseNativeAppResumed");
    }
    @Override protected void onPause() {
        callJs("PulseNativeAppPaused");
        if (web != null) web.onPause();
        super.onPause();
    }
    @Override protected void onStop() {
        if (auth != null && authStateListener != null) auth.removeAuthStateListener(authStateListener);
        stopCloudWatch();
        super.onStop();
    }

    public final class AndroidBridge {
        @JavascriptInterface public void pickProgressFile() {
            runOnUiThread(() -> {
                try {
                    Intent pick = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                    pick.addCategory(Intent.CATEGORY_OPENABLE);
                    pick.setType("*/*"); // Some file providers mislabel JSON as text/plain.
                    startActivityForResult(pick, OPEN_BACKUP);
                } catch (Exception e) { message("Could not open file picker"); }
            });
        }

        @JavascriptInterface public void exportProgress(String json, String filename) {
            runOnUiThread(() -> {
                pendingExportJson = json;
                try {
                    Intent create = new Intent(Intent.ACTION_CREATE_DOCUMENT);
                    create.addCategory(Intent.CATEGORY_OPENABLE);
                    create.setType("application/json");
                    create.putExtra(Intent.EXTRA_TITLE, filename);
                    startActivityForResult(create, SAVE_BACKUP);
                } catch (Exception e) {
                    pendingExportJson = null;
                    message("Could not open save dialog");
                }
            });
        }

        @JavascriptInterface public String takeImportedJson() {
            String text = pendingImportedJson;
            pendingImportedJson = null;
            return text;
        }

        @JavascriptInterface public String getAuthStateJson() {
            return authStateJson();
        }

        @JavascriptInterface public void signInGoogle() {
            runOnUiThread(() -> {
                if (auth == null || googleSignInClient == null) {
                    notifyJsError("auth");
                    return;
                }
                try { startActivityForResult(googleSignInClient.getSignInIntent(), GOOGLE_SIGN_IN); }
                catch (Exception e) { notifyJsError("auth"); }
            });
        }

        @JavascriptInterface public void signOutGoogle() {
            runOnUiThread(() -> {
                if (auth == null) { notifyJsError("auth"); return; }
                auth.signOut();
                if (googleSignInClient != null) googleSignInClient.signOut();
            });
        }

        @JavascriptInterface public String progressFingerprint(String json) {
            try { return sha256(json == null ? "" : json); }
            catch (Exception e) { return ""; }
        }

        @JavascriptInterface public void loadCloudProgress() {
            FirebaseUser user = auth == null ? null : auth.getCurrentUser();
            if (user == null || firestore == null) { notifyJsError("auth"); return; }
            final String uid = user.getUid();
            progressDocument(uid).get(Source.SERVER)
                .addOnSuccessListener(snapshot -> {
                    if (snapshot == null || !snapshot.exists()) { notifyJsCloudLoaded(uid, "", ""); return; }
                    String payload = snapshot.getString("payload");
                    String fingerprint = snapshot.getString("fingerprint");
                    if (payload == null || fingerprint == null) { notifyJsCloudError(uid, "corrupt"); return; }
                    cloudExecutor.execute(() -> {
                        try { notifyJsCloudLoaded(uid, decompress(payload), fingerprint); }
                        catch (Exception e) { notifyJsCloudError(uid, "corrupt"); }
                    });
                })
                .addOnFailureListener(e -> notifyJsCloudError(uid, cloudErrorCode(e)));
        }

        @JavascriptInterface public void saveCloudProgress(String json, String fingerprint,
                                                           String expectedFingerprint, boolean force) {
            if (auth == null || firestore == null || json == null) { notifyJsError("auth"); return; }
            FirebaseUser user = auth.getCurrentUser();
            if (user == null) { notifyJsError("auth"); return; }
            final String uid = user.getUid();
            if (json.getBytes(StandardCharsets.UTF_8).length > MAX_CLOUD_JSON_BYTES) {
                notifyJsCloudError(uid, "too-large"); return;
            }
            final String expected = expectedFingerprint == null ? "" : expectedFingerprint;
            cloudExecutor.execute(() -> saveCloudProgressNow(uid, json, fingerprint, expected, force));
        }

        @JavascriptInterface public void setTheme(String theme) {
            runOnUiThread(() -> {
                boolean dark = "dark".equals(theme);
                int bg = dark ? Color.rgb(20,17,15) : Color.rgb(250,249,247);
                getWindow().setStatusBarColor(bg);
                getWindow().setNavigationBarColor(bg);
                if (Build.VERSION.SDK_INT >= 23) {
                    int flags = dark ? 0 : View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;
                    if (!dark && Build.VERSION.SDK_INT >= 26)
                        flags |= View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
                    getWindow().getDecorView().setSystemUiVisibility(flags);
                }
                if (web != null) web.setBackgroundColor(bg);
            });
        }

        @JavascriptInterface public void vibrate() {
            runOnUiThread(() -> {
                try {
                    Vibrator v = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
                    if (v != null && v.hasVibrator()) v.vibrate(15);
                } catch (Exception ignored) { }
            });
        }
    }

    private DocumentReference progressDocument(String uid) {
        return firestore.collection("users").document(uid).collection("progress").document("current");
    }

    private void stopCloudWatch() {
        if (cloudListener != null) cloudListener.remove();
        cloudListener = null;
        watchedUid = null;
    }

    private void syncCloudWatch() {
        if (!webReady || auth == null || firestore == null) return;
        FirebaseUser user = auth.getCurrentUser();
        if (user == null) { stopCloudWatch(); return; }
        final String uid = user.getUid();
        if (uid.equals(watchedUid) && cloudListener != null) return;
        stopCloudWatch();
        watchedUid = uid;
        cloudListener = progressDocument(uid).addSnapshotListener((snapshot, error) -> {
            if (!uid.equals(watchedUid)) return;
            if (error != null) { notifyJsCloudError(uid, cloudErrorCode(error)); return; }
            if (snapshot == null || snapshot.getMetadata().isFromCache() || snapshot.getMetadata().hasPendingWrites()) return;
            if (!snapshot.exists()) { notifyJsCloudLoaded(uid, "", ""); return; }
            String payload = snapshot.getString("payload"), fingerprint = snapshot.getString("fingerprint");
            if (payload == null || fingerprint == null) { notifyJsCloudError(uid, "corrupt"); return; }
            cloudExecutor.execute(() -> {
                try { notifyJsCloudLoaded(uid, decompress(payload), fingerprint); }
                catch (Exception e) { notifyJsCloudError(uid, "corrupt"); }
            });
        });
    }

    private void saveCloudProgressNow(String uid, String json, String fingerprint, String expected, boolean force) {
        try {
            if (!sha256(json).equals(fingerprint)) { notifyJsCloudError(uid, "corrupt"); return; }
            String payload = compress(json);
            if (payload.length() > MAX_CLOUD_PAYLOAD_CHARS) { notifyJsCloudError(uid, "too-large"); return; }
            DocumentReference ref = progressDocument(uid);
            firestore.runTransaction(transaction -> {
                DocumentSnapshot snapshot = transaction.get(ref);
                if (!force && snapshot.exists()) {
                    String remoteFingerprint = snapshot.getString("fingerprint");
                    if (expected.isEmpty() || !expected.equals(remoteFingerprint)) {
                        return new CloudWriteResult(false, snapshot.getString("payload"), remoteFingerprint);
                    }
                }
                Map<String,Object> data = new HashMap<>();
                data.put("schemaVersion", 1);
                data.put("payload", payload);
                data.put("fingerprint", fingerprint);
                data.put("updatedAt", FieldValue.serverTimestamp());
                transaction.set(ref, data);
                return new CloudWriteResult(true, null, fingerprint);
            }).addOnSuccessListener(result -> {
                if (result == null) { notifyJsCloudError(uid, "network"); return; }
                if (result.saved) notifyJsSyncComplete(uid, fingerprint);
                else if (result.payload != null && result.fingerprint != null) {
                    cloudExecutor.execute(() -> {
                        try { notifyJsConflict(uid, decompress(result.payload), result.fingerprint); }
                        catch (Exception e) { notifyJsCloudError(uid, "corrupt"); }
                    });
                } else notifyJsCloudError(uid, "corrupt");
            }).addOnFailureListener(e -> notifyJsCloudError(uid, cloudErrorCode(e)));
        } catch (Exception e) { notifyJsCloudError(uid, "corrupt"); }
    }

    private static final class CloudWriteResult {
        final boolean saved;
        final String payload;
        final String fingerprint;
        CloudWriteResult(boolean saved, String payload, String fingerprint) {
            this.saved=saved; this.payload=payload; this.fingerprint=fingerprint;
        }
    }

    private static String compress(String text) throws Exception {
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        try (GZIPOutputStream gzip = new GZIPOutputStream(bytes)) {
            gzip.write(text.getBytes(StandardCharsets.UTF_8));
        }
        return Base64.encodeToString(bytes.toByteArray(), Base64.NO_WRAP);
    }

    private static String decompress(String payload) throws Exception {
        byte[] compressed = Base64.decode(payload, Base64.NO_WRAP);
        try (GZIPInputStream gzip = new GZIPInputStream(new ByteArrayInputStream(compressed));
             ByteArrayOutputStream output = new ByteArrayOutputStream()) {
            byte[] buffer = new byte[16384];
            int n;
            while ((n = gzip.read(buffer)) != -1) {
                if (output.size() + n > MAX_CLOUD_JSON_BYTES) throw new Exception("Cloud state too large");
                output.write(buffer, 0, n);
            }
            return new String(output.toByteArray(), StandardCharsets.UTF_8);
        }
    }

    private static String sha256(String value) throws Exception {
        byte[] digest = MessageDigest.getInstance("SHA-256").digest(value.getBytes(StandardCharsets.UTF_8));
        StringBuilder out = new StringBuilder(digest.length * 2);
        for (byte b : digest) out.append(String.format(java.util.Locale.US, "%02x", b & 0xff));
        return out.toString();
    }

    private static String cloudErrorCode(Exception error) {
        if (error instanceof FirebaseFirestoreException) {
            FirebaseFirestoreException.Code code = ((FirebaseFirestoreException)error).getCode();
            if (code == FirebaseFirestoreException.Code.PERMISSION_DENIED) return "permission-denied";
            if (code == FirebaseFirestoreException.Code.UNAVAILABLE || code == FirebaseFirestoreException.Code.DEADLINE_EXCEEDED)
                return "network";
            if (code == FirebaseFirestoreException.Code.RESOURCE_EXHAUSTED) return "quota";
        }
        return "network";
    }

    private String authStateJson() {
        FirebaseUser user = auth == null ? null : auth.getCurrentUser();
        if (user == null) return "null";
        try {
            JSONObject json = new JSONObject();
            json.put("uid", user.getUid());
            json.put("email", user.getEmail() == null ? "" : user.getEmail());
            json.put("displayName", user.getDisplayName() == null ? "" : user.getDisplayName());
            return json.toString();
        } catch (Exception e) { return "null"; }
    }

    private void notifyAuthState() {
        if (!webReady || web == null) return;
        syncCloudWatch();
        final String json = authStateJson();
        runOnUiThread(() -> {
            if (web == null || !webReady) return;
            web.evaluateJavascript("window.PulseNativeAuthChanged && window.PulseNativeAuthChanged("+
                JSONObject.quote(json)+")", null);
        });
    }

    private void notifyJsCloudLoaded(String uid, String json, String fingerprint) {
        callJs("PulseNativeCloudLoaded", json == null ? "" : json, fingerprint == null ? "" : fingerprint, uid);
    }
    private void notifyJsConflict(String uid, String json, String fingerprint) {
        callJs("PulseNativeCloudConflict", json == null ? "" : json, fingerprint == null ? "" : fingerprint, uid);
    }
    private void notifyJsSyncComplete(String uid, String fingerprint) {
        callJs("PulseNativeCloudSyncComplete", fingerprint, uid);
    }
    private void notifyJsError(String code) { callJs("PulseNativeCloudError", code); }
    private void notifyJsCloudError(String uid, String code) { callJs("PulseNativeCloudError", code, uid); }

    private void callJs(String function, String... args) {
        if (!webReady || web == null) return;
        StringBuilder script = new StringBuilder("window.").append(function).append(" && window.").append(function).append('(');
        for (int i=0;i<args.length;i++) {
            if (i>0) script.append(',');
            script.append(JSONObject.quote(args[i] == null ? "" : args[i]));
        }
        script.append(')');
        runOnUiThread(() -> { if (web != null && webReady) web.evaluateJavascript(script.toString(), null); });
    }

    private void message(String text) {
        runOnUiThread(() -> Toast.makeText(this, text, Toast.LENGTH_SHORT).show());
    }

    @Override protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == GOOGLE_SIGN_IN) {
            if (resultCode != RESULT_OK || data == null) { notifyJsError("auth"); return; }
            Task<GoogleSignInAccount> task = GoogleSignIn.getSignedInAccountFromIntent(data);
            try {
                GoogleSignInAccount account = task.getResult(ApiException.class);
                if (account == null || account.getIdToken() == null) { notifyJsError("auth"); return; }
                AuthCredential credential = GoogleAuthProvider.getCredential(account.getIdToken(), null);
                if (auth == null) { notifyJsError("auth"); return; }
                auth.signInWithCredential(credential).addOnCompleteListener(this, result -> {
                    if (result.isSuccessful()) {
                        notifyAuthState();
                        message("Signed in. Loading your progress…");
                    } else notifyJsError("auth");
                });
            } catch (ApiException e) { notifyJsError("auth"); }
            return;
        }
        if (requestCode == SAVE_BACKUP && (resultCode != RESULT_OK || data == null)) {
            pendingExportJson = null;
            return;
        }
        if (resultCode != RESULT_OK || data == null || data.getData() == null) return;
        Uri uri = data.getData();
        if (requestCode == OPEN_BACKUP) {
            new Thread(() -> {
                try (InputStream in = getContentResolver().openInputStream(uri);
                     ByteArrayOutputStream output = new ByteArrayOutputStream()) {
                    if (in == null) throw new Exception("No file content");
                    byte[] buffer = new byte[16384];
                    int n;
                    while ((n = in.read(buffer)) != -1) {
                        if (output.size() + n > MAX_BACKUP_BYTES) throw new Exception("Backup is too large");
                        output.write(buffer, 0, n);
                    }
                    pendingImportedJson = new String(output.toByteArray(), StandardCharsets.UTF_8);
                    runOnUiThread(() -> web.evaluateJavascript(
                        "if(window.PulseNativeImport){window.PulseNativeImport(window.PulseAndroid.takeImportedJson())}", null));
                } catch (Exception e) { message("Unable to open that backup file"); }
            }, "pulse-import").start();
        } else if (requestCode == SAVE_BACKUP) {
            final String json = pendingExportJson;
            pendingExportJson = null;
            if (json == null) return;
            new Thread(() -> {
                try (OutputStream out = getContentResolver().openOutputStream(uri)) {
                    if (out == null) throw new Exception("No output stream");
                    out.write(json.getBytes(StandardCharsets.UTF_8));
                    out.flush();
                    message("Progress backup saved");
                } catch (Exception e) { message("Could not save progress backup"); }
            }, "pulse-export").start();
        }
    }

    @Override public void onBackPressed() {
        if (web == null) { super.onBackPressed(); return; }
        web.evaluateJavascript("window.PulseNativeBack ? window.PulseNativeBack() : false", response -> {
            if (!"true".equals(response)) MainActivity.super.onBackPressed();
        });
    }
    @Override protected void onDestroy() {
        if (auth != null && authStateListener != null) auth.removeAuthStateListener(authStateListener);
        stopCloudWatch();
        cloudExecutor.shutdown();
        if (web != null) { web.destroy(); web = null; }
        super.onDestroy();
    }
}
