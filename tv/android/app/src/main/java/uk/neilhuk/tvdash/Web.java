package uk.neilhuk.tvdash;

import android.content.Context;
import android.graphics.Color;
import android.os.Handler;
import android.os.Looper;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

/** Shared WebView setup for the app and the screensaver. */
final class Web {
    static final String URL = "https://avp-neilhuk.github.io/kindle-dash/tv.html";

    static WebView make(Context c) {
        final WebView w = new WebView(c);
        w.setBackgroundColor(Color.BLACK);
        WebSettings s = w.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        s.setMediaPlaybackRequiresUserGesture(true);
        s.setCacheMode(WebSettings.LOAD_DEFAULT);
        w.setFocusable(false);
        w.setWebViewClient(new WebViewClient() {
            @Override
            public void onReceivedError(WebView v, WebResourceRequest req, WebResourceError err) {
                // No Wi-Fi yet (e.g. just woke up): try the page again in 30 seconds.
                if (req.isForMainFrame()) {
                    new Handler(Looper.getMainLooper()).postDelayed(() -> v.loadUrl(URL), 30_000);
                }
            }
        });
        return w;
    }

    private Web() {}
}
