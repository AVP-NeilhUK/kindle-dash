package uk.neilhuk.tvdash;

import android.service.dreams.DreamService;
import android.webkit.WebView;

/** The screensaver: shows the dashboard while the Streamer is idle. Any button press ends it. */
public class DashDream extends DreamService {
    private WebView web;

    @Override
    public void onAttachedToWindow() {
        super.onAttachedToWindow();
        setInteractive(false);
        setFullscreen(true);
        setScreenBright(true);
        web = Web.make(this);
        setContentView(web);
    }

    @Override
    public void onDreamingStarted() {
        super.onDreamingStarted();
        web.loadUrl(Web.URL);
    }

    @Override
    public void onDetachedFromWindow() {
        if (web != null) {
            web.destroy();
            web = null;
        }
        super.onDetachedFromWindow();
    }
}
