#!/usr/bin/env python3
"""Applies T Mirror / Mimi ARM64 Lite changes to a fresh Telegram-Android checkout.
Usage: python3 apply_mimi.py <path-to-Telegram-Android>
Idempotent: safe to run twice."""
import sys, os

root = sys.argv[1]
def P(*a): return os.path.join(root, *a)
def read(p): return open(p, encoding='utf-8').read()
def write(p, s): open(p, 'w', encoding='utf-8').write(s)

# ---------- 1) themes ----------
def argb(h):
    v = int('FF' + h, 16)
    return v - (1 << 32) if v >= (1 << 31) else v

def build_theme(src, dst, ov):
    seen, out = set(), []
    for line in open(src, encoding='utf-8').read().splitlines():
        if '=' in line:
            k = line.split('=', 1)[0]
            if k in ov:
                line = f"{k}={argb(ov[k])}"; seen.add(k)
        out.append(line)
    out += [f"{k}={argb(v)}" for k, v in ov.items() if k not in seen]
    write(dst, '\n'.join(out) + '\n')

B = '0A84FF'; PK = 'EC4899'; VI = '8B5CF6'
boys = {'windowBackgroundWhite':'000000','windowBackgroundGray':'000000','actionBarDefault':'000000',
 'actionBarDefaultIcon':'FFFFFF','actionBarDefaultTitle':'FFFFFF','divider':'262626',
 'chats_actionBackground':B,'chats_unreadCounter':B,'chats_sentCheck':B,'chats_verifiedBackground':B,
 'windowBackgroundWhiteBlueText':B,'windowBackgroundWhiteBlueHeader':B,'windowBackgroundWhiteLinkText':'4DA3FF',
 'windowBackgroundWhiteInputFieldActivated':B,'chat_wallpaper':'000000','chat_inBubble':'1C1C1E',
 'chat_outBubble':'0A6CD6','chat_outBubbleGradient':'0A84FF','chat_outBubbleSelected':'0A5CB5',
 'chat_messagePanelSend':B,'chat_messagePanelBackground':'0D0D0D','dialogBackground':'121212',
 'chat_emojiPanelBackground':'0D0D0D','chats_menuBackground':'0D0D0D','avatar_backgroundActionBarBlue':'000000',
 'glass_tabSelected':'FFFFFF','glass_tabSelectedText':'FFFFFF','glass_tabUnselected':'A8A8A8'}
girls = {'windowBackgroundWhite':'FFFFFF','windowBackgroundGray':'FFF5FA','actionBarDefault':'FFFFFF',
 'actionBarDefaultIcon':'6D28D9','actionBarDefaultTitle':'3B0764','divider':'F5D0E6',
 'chats_actionBackground':PK,'chats_unreadCounter':PK,'chats_sentCheck':VI,'chats_verifiedBackground':VI,
 'windowBackgroundWhiteBlueText':VI,'windowBackgroundWhiteBlueHeader':PK,'windowBackgroundWhiteLinkText':'7C3AED',
 'windowBackgroundWhiteInputFieldActivated':PK,'chat_wallpaper':'FFF1F8','chat_inBubble':'FFFFFF',
 'chat_outBubble':'F9A8D4','chat_outBubbleGradient':'C4B5FD','chat_outBubbleSelected':'F472B6',
 'chat_messagePanelSend':PK,'chat_messagePanelBackground':'FFFFFF','dialogBackground':'FFFFFF',
 'chat_emojiPanelBackground':'FFF5FA','chats_menuBackground':'FFFFFF','avatar_backgroundActionBarBlue':'FFFFFF',
 'glass_tabSelected':'3B0764','glass_tabSelectedText':'3B0764','glass_tabUnselected':'9D7BB5'}
assets = P('TMessagesProj','src','main','assets')
build_theme(os.path.join(assets,'night.attheme'), os.path.join(assets,'mimi_boys.attheme'), boys)
build_theme(os.path.join(assets,'day.attheme'),   os.path.join(assets,'mimi_girls.attheme'), girls)

# ---------- 2) register themes in Theme.java ----------
tj = P('TMessagesProj','src','main','java','org','telegram','ui','ActionBar','Theme.java')
s = read(tj)
anchor = '        String themesString = themeConfig.getString("themes2", null);\n'
assert s.count(anchor) == 1, "Theme.java anchor not found (upstream changed?)"
if 'Mimi Boys' not in s:
    add = '''        // Mimi themes
        themeInfo = new ThemeInfo();
        themeInfo.name = "Mimi Boys";
        themeInfo.assetName = "mimi_boys.attheme";
        themeInfo.previewBackgroundColor = 0xff000000;
        themeInfo.previewInColor = 0xff1c1c1e;
        themeInfo.previewOutColor = 0xff0a84ff;
        themeInfo.sortIndex = 6;
        themes.add(themeInfo);
        themesDict.put("Mimi Boys", themeInfo);

        themeInfo = new ThemeInfo();
        themeInfo.name = "Mimi Girls";
        themeInfo.assetName = "mimi_girls.attheme";
        themeInfo.previewBackgroundColor = 0xffFFF1F8;
        themeInfo.previewInColor = 0xffffffff;
        themeInfo.previewOutColor = 0xffF9A8D4;
        themeInfo.sortIndex = 7;
        themes.add(themeInfo);
        themesDict.put("Mimi Girls", themeInfo);

'''
    write(tj, s.replace(anchor, add + anchor))

# ---------- 3) arm64Lite flavor ----------
bg = P('TMessagesProj_App','build.gradle')
s = read(bg)
if 'arm64Lite' not in s:
    a = '        afat {\n'
    assert s.count(a) == 1, "build.gradle anchor not found"
    lite = '''        arm64Lite {
            ndk {
                abiFilters "arm64-v8a"
            }
            sourceSets.debug {
                manifest.srcFile '../TMessagesProj/config/debug/AndroidManifest_SDK23.xml'
            }
            sourceSets.release {
                manifest.srcFile '../TMessagesProj/config/release/AndroidManifest_SDK23.xml'
            }
            sourceSets.standalone {
                manifest.srcFile '../TMessagesProj/config/release/AndroidManifest_standalone.xml'
            }
            buildConfigField "boolean", "BUNDLE", "false"
        }
'''
    write(bg, s.replace(a, lite + a))

kt = P('buildSrc','src','main','kotlin','org','telegram','plugin','TelegramBuildAppPlugin.kt')
s = read(kt)
if 'arm64Lite' not in s:
    o1 = 'mapOf("bundleAfat" to 1, "afat" to 9)'
    o2 = 'if (variant.buildType != "release" && "afat" !in flavors)'
    assert o1 in s and o2 in s, "plugin anchors not found"
    s = s.replace(o1, 'mapOf("bundleAfat" to 1, "afat" to 9, "arm64Lite" to 8)')
    s = s.replace(o2, 'if (variant.buildType != "release" && "afat" !in flavors && "arm64Lite" !in flavors)')
    write(kt, s)
print("Mimi ARM64 Lite patch applied OK")

# ---------- 4) Mirror Camera (preview + receiver) ----------
voip = P('TMessagesProj','src','main','java','org','telegram','messenger','voip')
write(os.path.join(voip, 'MimiMirror.java'), '''package org.telegram.messenger.voip;

import android.content.SharedPreferences;
import android.graphics.Matrix;

import org.telegram.messenger.MessagesController;
import org.webrtc.TextureBufferImpl;
import org.webrtc.VideoFrame;

/** Mirror Camera settings: "Mirror preview" (what I see) and "Mirror for receiver" (what the other side gets). */
public final class MimiMirror {

    private static final String KEY_PREVIEW = "mimi_mirror_preview";
    private static final String KEY_RECEIVER = "mimi_mirror_receiver";

    private static volatile boolean loaded;
    private static volatile boolean preview = true;   // Telegram's default: front camera preview is mirrored
    private static volatile boolean receiver = false;

    private MimiMirror() {}

    private static void load() {
        if (loaded) return;
        synchronized (MimiMirror.class) {
            if (loaded) return;
            SharedPreferences p = MessagesController.getGlobalMainSettings();
            preview = p.getBoolean(KEY_PREVIEW, true);
            receiver = p.getBoolean(KEY_RECEIVER, false);
            loaded = true;
        }
    }

    public static boolean isPreviewEnabled() { load(); return preview; }

    public static boolean isReceiverEnabled() { load(); return receiver; }

    public static void setPreviewEnabled(boolean value) {
        load();
        preview = value;
        MessagesController.getGlobalMainSettings().edit().putBoolean(KEY_PREVIEW, value).apply();
    }

    public static void setReceiverEnabled(boolean value) {
        load();
        receiver = value;
        MessagesController.getGlobalMainSettings().edit().putBoolean(KEY_RECEIVER, value).apply();
    }

    /**
     * Whether the local preview renderer must mirror. The local preview is fed with the frames that are sent,
     * so when "mirror for receiver" already flipped them, the renderer flips again to cancel it out.
     */
    public static boolean rendererMirror(boolean frontFacing) {
        load();
        if (!frontFacing) return false;
        return preview ^ receiver;
    }

    /** Returns a horizontally mirrored copy (owned by the caller, release() it) or null if the buffer can't be flipped. */
    static VideoFrame mirror(VideoFrame frame) {
        VideoFrame.Buffer buffer = frame.getBuffer();
        if (!(buffer instanceof TextureBufferImpl)) {
            return null;
        }
        TextureBufferImpl texture = (TextureBufferImpl) buffer;
        Matrix matrix = new Matrix();
        // after the frame rotation is applied, "horizontal" is the buffer's X axis for 0/180 and its Y axis for 90/270
        if (frame.getRotation() % 180 == 0) {
            matrix.setScale(-1f, 1f, 0.5f, 0.5f);
        } else {
            matrix.setScale(1f, -1f, 0.5f, 0.5f);
        }
        TextureBufferImpl flipped = texture.applyTransformMatrix(matrix, texture.getWidth(), texture.getHeight());
        return new VideoFrame(flipped, frame.getRotation(), frame.getTimestampNs());
    }
}
''')

cro = os.path.join(voip, 'CameraRotationObserver.java')
s = read(cro)
if 'MimiMirror' not in s:
    old = '''        if (rotation == frame.getRotation()) {
            target.onFrameCaptured(frame);
        } else {
            // the same buffer: the session releases its frame (and the buffer) after this call
            target.onFrameCaptured(new VideoFrame(frame.getBuffer(), rotation, frame.getTimestampNs()));
        }
'''
    new = '''        // the same buffer: the session releases its frame (and the buffer) after this call
        final VideoFrame out = rotation == frame.getRotation() ? frame : new VideoFrame(frame.getBuffer(), rotation, frame.getTimestampNs());
        final VideoFrame mirrored = front && MimiMirror.isReceiverEnabled() ? MimiMirror.mirror(out) : null;
        target.onFrameCaptured(mirrored != null ? mirrored : out);
        if (mirrored != null) {
            mirrored.release();
        }
'''
    assert old in s, "CameraRotationObserver anchor not found"
    write(cro, s.replace(old, new))

vf = P('TMessagesProj','src','main','java','org','telegram','ui','VoIPFragment.java')
s = read(vf)
if 'MimiMirror' not in s:
    a1 = '        currentUserTextureView.renderer.setMirror(true);\n'
    a2 = 'currentUserTextureView.renderer.setMirror(service.isFrontFaceCamera());'
    a3 = '    private void updateViewState() {\n'
    assert s.count(a1) == 1 and s.count(a2) == 1 and s.count(a3) == 1, "VoIPFragment anchors not found"
    s = s.replace(a1, '''        currentUserTextureView.renderer.setMirror(org.telegram.messenger.voip.MimiMirror.rendererMirror(true));
        currentUserCameraFloatingLayout.setOnLongClickListener(v -> {
            showMimiMirrorDialog();
            return true;
        });
''')
    s = s.replace(a2, 'currentUserTextureView.renderer.setMirror(org.telegram.messenger.voip.MimiMirror.rendererMirror(service.isFrontFaceCamera()));')
    s = s.replace(a3, '''    private void showMimiMirrorDialog() {
        if (activity == null) {
            return;
        }
        final boolean[] checked = {
                org.telegram.messenger.voip.MimiMirror.isPreviewEnabled(),
                org.telegram.messenger.voip.MimiMirror.isReceiverEnabled()
        };
        new android.app.AlertDialog.Builder(activity)
                .setTitle("Mirror camera")
                .setMultiChoiceItems(new CharSequence[]{"Mirror preview", "Mirror for receiver"}, checked, (dialog, which, isChecked) -> {
                    if (which == 0) {
                        org.telegram.messenger.voip.MimiMirror.setPreviewEnabled(isChecked);
                    } else {
                        org.telegram.messenger.voip.MimiMirror.setReceiverEnabled(isChecked);
                    }
                    VoIPService svc = VoIPService.getSharedInstance();
                    boolean front = svc == null || svc.isFrontFaceCamera();
                    currentUserTextureView.renderer.setMirror(org.telegram.messenger.voip.MimiMirror.rendererMirror(front));
                })
                .setPositiveButton("OK", null)
                .show();
    }

''' + a3)
    write(vf, s)
print("Mirror Camera patch applied OK")


# ---------- 5) Instagram-style bottom bar ----------
def patch(path, pairs, marker):
    t = read(path)
    if marker in t:
        return
    for old, new in pairs:
        assert t.count(old) == 1, f"anchor not found/unique in {os.path.basename(path)}: {old[:60]!r}"
        t = t.replace(old, new)
    write(path, t)

INSTAGRAM_TABBAR = False  # True = flat icon-only bar, False = Telegram glass bar with labels
ui = P('TMessagesProj','src','main','java','org','telegram','ui')
if INSTAGRAM_TABBAR:
    ui = P('TMessagesProj','src','main','java','org','telegram','ui')

    def patch(path, pairs, marker):
        t = read(path)
        if marker in t:
            return
        for old, new in pairs:
            assert t.count(old) == 1, f"anchor not found/unique in {os.path.basename(path)}: {old[:60]!r}"
            t = t.replace(old, new)
        write(path, t)

    write(os.path.join(ui, 'MimiTabBarBackground.java'), """package org.telegram.ui;

    import android.graphics.Canvas;
    import android.graphics.ColorFilter;
    import android.graphics.Paint;
    import android.graphics.PixelFormat;
    import android.graphics.Rect;
    import android.graphics.drawable.Drawable;

    import androidx.annotation.NonNull;
    import androidx.annotation.Nullable;

    import org.telegram.messenger.AndroidUtilities;
    import org.telegram.ui.ActionBar.Theme;

    /** Flat, full-width bottom bar background with a thin top divider (Instagram style). */
    public class MimiTabBarBackground extends Drawable {

        private final Theme.ResourcesProvider resourcesProvider;
        private final Paint fill = new Paint();
        private final Paint line = new Paint();

        public MimiTabBarBackground(Theme.ResourcesProvider resourcesProvider) {
            this.resourcesProvider = resourcesProvider;
        }

        @Override
        public void draw(@NonNull Canvas canvas) {
            final Rect b = getBounds();
            fill.setColor(Theme.getColor(Theme.key_windowBackgroundWhite, resourcesProvider));
            canvas.drawRect(b, fill);
            line.setColor(Theme.getColor(Theme.key_divider, resourcesProvider));
            canvas.drawRect(b.left, b.top, b.right, b.top + Math.max(1, AndroidUtilities.dp(0.5f)), line);
        }

        @Override public void setAlpha(int alpha) {}
        @Override public void setColorFilter(@Nullable ColorFilter colorFilter) {}
        @Override public int getOpacity() { return PixelFormat.OPAQUE; }
    }
    """)

    patch(os.path.join(ui,'Components','glass','GlassTabView.java'), [
     ("    private boolean hasVisualWidth;\n",
      """    private boolean iconOnly;

        /** Instagram style: icon only, centered, no label and no pill highlight. */
        public void setIconOnly(boolean value) {
            if (iconOnly == value) {
                return;
            }
            iconOnly = value;
            textView.setVisibility(value ? GONE : VISIBLE);
            if (value) {
                if (imageView.getLayoutParams() instanceof FrameLayout.LayoutParams) {
                    FrameLayout.LayoutParams lp = (FrameLayout.LayoutParams) imageView.getLayoutParams();
                    lp.gravity = Gravity.CENTER;
                    lp.topMargin = 0;
                    imageView.setLayoutParams(lp);
                }
                if (backupImageView != null && backupImageView.getLayoutParams() instanceof FrameLayout.LayoutParams) {
                    FrameLayout.LayoutParams lp = (FrameLayout.LayoutParams) backupImageView.getLayoutParams();
                    lp.gravity = Gravity.CENTER;
                    lp.topMargin = 0;
                    backupImageView.setLayoutParams(lp);
                }
            }
            requestLayout();
            invalidate();
        }

        private boolean hasVisualWidth;
    """),
     ("if (selectedFactor > 0 && !skipDrawSelector) {", "if (selectedFactor > 0 && !skipDrawSelector && !iconOnly) {"),
     ("    public float measureTextWidth(float textSizeDp) {\n", "    public float measureTextWidth(float textSizeDp) {\n        if (iconOnly) {\n            return dp(24);\n        }\n"),
    ], 'setIconOnly')

    patch(os.path.join(ui,'MainTabsLayout.java'), [
     ("    private int maxWidthPx;\n", "    private int maxWidthPx;\n    private boolean fullWidth;\n\n    public void setFullWidth(boolean fullWidth) {\n        if (this.fullWidth != fullWidth) {\n            this.fullWidth = fullWidth;\n            requestLayout();\n        }\n    }\n"),
     ("final int minTotalWidthForTabs = Math.min(dp(320), maxTotalWidthForTabs);", "final int minTotalWidthForTabs = fullWidth ? maxTotalWidthForTabs : Math.min(dp(320), maxTotalWidthForTabs);"),
    ], 'setFullWidth')

    patch(os.path.join(ui,'DialogsActivity.java'), [
     ("public static final int MAIN_TABS_MARGIN = 8;", "public static final int MAIN_TABS_MARGIN = 0;"),
    ], 'MAIN_TABS_MARGIN = 0;')

    patch(os.path.join(ui,'MainTabsActivity.java'), [
     ("        tabsView.setMaxWidth(dp(328 + DialogsActivity.MAIN_TABS_MARGIN * 2));\n",
      "        tabsView.setMaxWidth(dp(800));\n        tabsView.setFullWidth(true);\n"),
     ("        BlurredBackgroundDrawableViewFactory iBlur3FactoryGlass = new BlurredBackgroundDrawableViewFactory(\n",
      "        for (GlassTabView mimiTab : tabs) {\n            if (mimiTab != null) {\n                mimiTab.setIconOnly(true);\n            }\n        }\n\n        BlurredBackgroundDrawableViewFactory iBlur3FactoryGlass = new BlurredBackgroundDrawableViewFactory(\n"),
     ("        tabsView.setBackground(tabsViewBackground);\n", "        tabsView.setBackground(null);\n"),
     ("        tabsViewWrapper.setClipToPadding(false);\n", "        tabsViewWrapper.setClipToPadding(false);\n        tabsViewWrapper.setBackground(new MimiTabBarBackground(resourceProvider));\n"),
     ("fadeView.setVisibility(alpha > 0 ? View.VISIBLE : View.GONE);", "fadeView.setVisibility(View.GONE);"),
    ], 'MimiTabBarBackground')
    print("Instagram bottom bar patch applied OK")


# ---------- 6) Chat tabs: All / Friends / Groups / Pages (as Telegram folders) ----------
write(os.path.join(ui, 'MimiFolders.java'), """package org.telegram.ui;

import android.content.SharedPreferences;

import org.telegram.messenger.LocaleController;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.UserConfig;
import org.telegram.messenger.support.LongSparseIntArray;
import org.telegram.tgnet.TLRPC;
import org.telegram.ui.ActionBar.BaseFragment;

import java.util.ArrayList;

/**
 * Creates the default chat tabs once per account: Friends (contacts), Groups, Pages (channels).
 * "All" is Telegram's built-in first tab. Skipped if the user already has folders.
 * Folders are normal Telegram folders: editable, and synced with the account.
 */
public final class MimiFolders {

    private MimiFolders() {}

    public static void ensureDefaults(BaseFragment fragment, int account) {
        if (fragment == null || fragment.getParentActivity() == null) {
            return;
        }
        final UserConfig userConfig = UserConfig.getInstance(account);
        final MessagesController controller = MessagesController.getInstance(account);
        if (!userConfig.isClientActivated() || !controller.dialogFiltersLoaded) {
            return;
        }
        final SharedPreferences prefs = MessagesController.getGlobalMainSettings();
        final String key = "mimi_folders_done_" + account + "_" + userConfig.getClientUserId();
        if (prefs.getBoolean(key, false)) {
            return;
        }
        prefs.edit().putBoolean(key, true).apply();

        for (MessagesController.DialogFilter filter : controller.dialogFilters) {
            if (!filter.isDefault()) {
                return; // the user already organized chats in folders
            }
        }

        final boolean arabic = "ar".equals(LocaleController.getInstance().getCurrentLocale().getLanguage());
        create(fragment, controller, arabic ? "\\u0627\\u0644\\u0623\\u0635\\u062f\\u0642\\u0627\\u0621" : "Friends", MessagesController.DIALOG_FILTER_FLAG_CONTACTS);
        create(fragment, controller, arabic ? "\\u0627\\u0644\\u0645\\u062c\\u0645\\u0648\\u0639\\u0627\\u062a" : "Groups", MessagesController.DIALOG_FILTER_FLAG_GROUPS);
        create(fragment, controller, arabic ? "\\u0627\\u0644\\u0635\\u0641\\u062d\\u0627\\u062a" : "Pages", MessagesController.DIALOG_FILTER_FLAG_CHANNELS);
    }

    private static void create(BaseFragment fragment, MessagesController controller, String name, int flags) {
        MessagesController.DialogFilter filter = new MessagesController.DialogFilter();
        filter.id = 2;
        while (controller.dialogFiltersById.get(filter.id) != null) {
            filter.id++;
        }
        filter.name = name;
        FilterCreateActivity.saveFilterToServer(filter, flags, name, new ArrayList<TLRPC.MessageEntity>(), false, -1,
                new ArrayList<Long>(), new ArrayList<Long>(), new LongSparseIntArray(),
                true, false, false, false, false, fragment, null);
    }
}
""")

patch(os.path.join(ui,'DialogsActivity.java'), [
 ("    public void onResume() {\n        super.onResume();\n",
  "    public void onResume() {\n        super.onResume();\n        if (!onlySelect && folderId == 0) {\n            MimiFolders.ensureDefaults(this, currentAccount);\n        }\n"),
], 'MimiFolders.ensureDefaults')
print("Chat folders patch applied OK")


# ---------- 7) Mimi Violet theme (dark violet, like the reference screenshot) ----------
VB = '7C5CFF'
violet = {'windowBackgroundWhite':'0E0B1C','windowBackgroundGray':'0A0814','actionBarDefault':'0E0B1C',
 'actionBarDefaultIcon':'FFFFFF','actionBarDefaultTitle':'FFFFFF','divider':'1F1838',
 'chats_actionBackground':VB,'chats_unreadCounter':VB,'chats_unreadCounterMuted':'3A3158','chats_sentCheck':'A78BFA',
 'chats_verifiedBackground':VB,'chats_name':'FFFFFF','chats_message':'8F88B8','chats_date':'8F88B8',
 'windowBackgroundWhiteBlueText':'A78BFA','windowBackgroundWhiteBlueHeader':'A78BFA','windowBackgroundWhiteLinkText':'B7A1FF',
 'windowBackgroundWhiteInputFieldActivated':VB,'chat_wallpaper':'0A0814','chat_inBubble':'1B1633',
 'chat_outBubble':'5B3FE0','chat_outBubbleGradient':'7C5CFF','chat_outBubbleSelected':'4A31C4',
 'chat_messagePanelSend':VB,'chat_messagePanelBackground':'120E24','dialogBackground':'15112A',
 'chat_emojiPanelBackground':'120E24','chats_menuBackground':'120E24','avatar_backgroundActionBarBlue':'0E0B1C',
 'glass_tabSelected':'A78BFA','glass_tabSelectedText':'A78BFA','glass_tabUnselected':'8F88B8'}
build_theme(os.path.join(assets,'night.attheme'), os.path.join(assets,'mimi_violet.attheme'), violet)
s2 = read(tj)
if 'Mimi Violet' not in s2:
    anchor2 = '        String themesString = themeConfig.getString("themes2", null);\n'
    assert s2.count(anchor2) == 1
    add2 = '''        themeInfo = new ThemeInfo();
        themeInfo.name = "Mimi Violet";
        themeInfo.assetName = "mimi_violet.attheme";
        themeInfo.previewBackgroundColor = 0xff0e0b1c;
        themeInfo.previewInColor = 0xff1b1633;
        themeInfo.previewOutColor = 0xff7c5cff;
        themeInfo.sortIndex = 8;
        themes.add(themeInfo);
        themesDict.put("Mimi Violet", themeInfo);

'''
    write(tj, s2.replace(anchor2, add2 + anchor2))
print("Mimi Violet theme applied OK")

# ---------- 8) Card rows + side rail ----------
write(os.path.join(ui, 'MimiUi.java'), """package org.telegram.ui;

import org.telegram.messenger.MessagesController;

/** Switches for the Mimi look (stored in the global settings). */
public final class MimiUi {
    private MimiUi() {}

    public static boolean cardsEnabled() {
        return MessagesController.getGlobalMainSettings().getBoolean("mimi_cards", true);
    }

    public static boolean railEnabled() {
        return MessagesController.getGlobalMainSettings().getBoolean("mimi_side_rail", true);
    }
}
""")

write(os.path.join(ui, 'MimiFolderRail.java'), """package org.telegram.ui;

import static org.telegram.messenger.AndroidUtilities.dp;

import android.content.Context;
import android.graphics.drawable.GradientDrawable;
import android.graphics.PorterDuff;
import android.view.Gravity;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.DialogObject;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.NotificationCenter;
import org.telegram.messenger.R;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Components.AvatarDrawable;
import org.telegram.ui.Components.BackupImageView;
import org.telegram.ui.Components.LayoutHelper;

import java.util.ArrayList;

/** Vertical quick-access rail on the left: home, new chat, pinned chats with unread badges, search. */
public class MimiFolderRail extends ScrollView implements NotificationCenter.NotificationCenterDelegate {

    public static final int WIDTH_DP = 64;

    public interface IntSource { int get(); }
    public interface DialogAction { void run(long dialogId); }

    private final int account;
    private final IntSource topPadding;
    private final Runnable onHome;
    private final Runnable onPlus;
    private final Runnable onSearch;
    private final DialogAction onDialog;
    private final LinearLayout column;
    private final Runnable rebuildRunnable = this::rebuild;
    private boolean rebuildScheduled;
    private int lastTop = -1;

    public MimiFolderRail(Context context, int account, IntSource topPadding, Runnable onPlus, Runnable onSearch, Runnable onHome, DialogAction onDialog) {
        super(context);
        this.account = account;
        this.topPadding = topPadding;
        this.onPlus = onPlus;
        this.onSearch = onSearch;
        this.onHome = onHome;
        this.onDialog = onDialog;
        setVerticalScrollBarEnabled(false);
        setClipToPadding(false);
        setOverScrollMode(OVER_SCROLL_NEVER);
        column = new LinearLayout(context);
        column.setOrientation(LinearLayout.VERTICAL);
        column.setGravity(Gravity.CENTER_HORIZONTAL);
        addView(column, new FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.WRAP_CONTENT));
        rebuild();
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        NotificationCenter.getInstance(account).addObserver(this, NotificationCenter.dialogsNeedReload);
        NotificationCenter.getInstance(account).addObserver(this, NotificationCenter.updateInterfaces);
        rebuild();
    }

    @Override
    protected void onDetachedFromWindow() {
        super.onDetachedFromWindow();
        NotificationCenter.getInstance(account).removeObserver(this, NotificationCenter.dialogsNeedReload);
        NotificationCenter.getInstance(account).removeObserver(this, NotificationCenter.updateInterfaces);
        AndroidUtilities.cancelRunOnUIThread(rebuildRunnable);
        rebuildScheduled = false;
    }

    @Override
    public void didReceivedNotification(int id, int account, Object... args) {
        if (!rebuildScheduled) {
            rebuildScheduled = true;
            AndroidUtilities.runOnUIThread(rebuildRunnable, 400);
        }
    }

    @Override
    protected void onLayout(boolean changed, int l, int t, int r, int b) {
        super.onLayout(changed, l, t, r, b);
        final int top = topPadding.get();
        if (top != lastTop) {
            lastTop = top;
            setPadding(0, top, 0, dp(110));
        }
    }

    private LinearLayout.LayoutParams itemParams() {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(dp(52), dp(52));
        lp.topMargin = dp(8);
        return lp;
    }

    private View tile(int iconRes, boolean accent, Runnable action) {
        ImageView icon = new ImageView(getContext());
        icon.setScaleType(ImageView.ScaleType.CENTER);
        icon.setImageResource(iconRes);
        icon.setColorFilter(accent ? 0xffffffff : Theme.getColor(Theme.key_windowBackgroundWhiteBlueText), PorterDuff.Mode.SRC_IN);
        GradientDrawable bg = new GradientDrawable();
        bg.setCornerRadius(dp(16));
        bg.setColor(accent ? Theme.getColor(Theme.key_chats_actionBackground) : Theme.getColor(Theme.key_windowBackgroundGray));
        icon.setBackground(bg);
        icon.setOnClickListener(v -> {
            if (action != null) {
                action.run();
            }
        });
        return icon;
    }

    private View avatarTile(TLRPC.Dialog dialog) {
        final MessagesController controller = MessagesController.getInstance(account);
        final long id = dialog.id;
        TLObject object;
        if (DialogObject.isUserDialog(id)) {
            object = controller.getUser(id);
        } else if (DialogObject.isChatDialog(id)) {
            object = controller.getChat(-id);
        } else {
            return null;
        }
        if (object == null) {
            return null;
        }
        FrameLayout cell = new FrameLayout(getContext());
        BackupImageView image = new BackupImageView(getContext());
        image.setRoundRadius(dp(16));
        AvatarDrawable avatarDrawable = new AvatarDrawable();
        avatarDrawable.setInfo(account, object);
        image.setForUserOrChat(object, avatarDrawable);
        cell.addView(image, LayoutHelper.createFrame(52, 52));
        if (dialog.unread_count > 0) {
            final boolean muted = controller.isDialogMuted(id, 0);
            TextView badge = new TextView(getContext());
            badge.setText(dialog.unread_count > 99 ? "99+" : String.valueOf(dialog.unread_count));
            badge.setTextSize(11);
            badge.setTextColor(0xffffffff);
            badge.setGravity(Gravity.CENTER);
            badge.setMinWidth(dp(20));
            badge.setPadding(dp(5), 0, dp(5), 0);
            GradientDrawable bg = new GradientDrawable();
            bg.setCornerRadius(dp(10));
            bg.setColor(Theme.getColor(muted ? Theme.key_chats_unreadCounterMuted : Theme.key_chats_unreadCounter));
            badge.setBackground(bg);
            cell.addView(badge, LayoutHelper.createFrame(LayoutHelper.WRAP_CONTENT, 20, Gravity.TOP | Gravity.RIGHT));
        }
        cell.setOnClickListener(v -> onDialog.run(id));
        return cell;
    }

    private void rebuild() {
        rebuildScheduled = false;
        column.removeAllViews();
        column.addView(tile(R.drawable.mimi_ic_plane, true, onHome), itemParams());
        column.addView(tile(R.drawable.mimi_ic_plus, false, onPlus), itemParams());
        final ArrayList<TLRPC.Dialog> dialogs = MessagesController.getInstance(account).getDialogs(0);
        if (dialogs != null) {
            final ArrayList<TLRPC.Dialog> picked = new ArrayList<>();
            for (int i = 0; i < dialogs.size() && picked.size() < 10; i++) {
                TLRPC.Dialog d = dialogs.get(i);
                if (d != null && d.pinned && !(d instanceof TLRPC.TL_dialogFolder)) {
                    picked.add(d);
                }
            }
            if (picked.isEmpty()) {
                for (int i = 0; i < dialogs.size() && picked.size() < 8; i++) {
                    TLRPC.Dialog d = dialogs.get(i);
                    if (d != null && !(d instanceof TLRPC.TL_dialogFolder)) {
                        picked.add(d);
                    }
                }
            }
            for (TLRPC.Dialog d : picked) {
                View v = avatarTile(d);
                if (v != null) {
                    column.addView(v, itemParams());
                }
            }
        }
        column.addView(tile(R.drawable.mimi_ic_compass, false, onSearch), itemParams());
    }
}
""")

# card rows
patch(os.path.join(ui,'Cells','DialogCell.java'), [
 ("    public boolean useSeparator;\n",
  "    public boolean useSeparator;\n    public boolean mimiCard;\n    private final android.graphics.Paint mimiCardPaint = new android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG);\n    private final android.graphics.RectF mimiCardRect = new android.graphics.RectF();\n"),
 ("        boolean needInvalidate = false;\n\n        if (drawArchive && (currentDialogFolderId != 0",
  "        boolean needInvalidate = false;\n\n        if (mimiCard && currentDialogFolderId == 0) {\n            mimiCardPaint.setColor(Theme.getColor(Theme.key_windowBackgroundGray, resourcesProvider));\n            mimiCardRect.set(dp(6), dp(2), getMeasuredWidth() - dp(6), getMeasuredHeight() - dp(2) - (useSeparator ? 1 : 0));\n            canvas.drawRoundRect(mimiCardRect, dp(18), dp(18), mimiCardPaint);\n        }\n\n        if (drawArchive && (currentDialogFolderId != 0"),
 ("        if (useSeparator) {\n            int left;\n            if (fullSeparator",
  "        if (useSeparator && !mimiCard) {\n            int left;\n            if (fullSeparator"),
], 'mimiCardPaint')

patch(os.path.join(ui,'Adapters','DialogsAdapter.java'), [
 ("                    DialogCell dialogCell = new DialogCell(parentFragment, mContext, true, false, currentAccount, null);\n",
  "                    DialogCell dialogCell = new DialogCell(parentFragment, mContext, true, false, currentAccount, null);\n                    dialogCell.mimiCard = org.telegram.ui.MimiUi.cardsEnabled() && dialogsType == DialogsActivity.DIALOGS_TYPE_DEFAULT;\n"),
], 'dialogCell.mimiCard')

patch(os.path.join(ui,'DialogsActivity.java'), [
 ("            viewPage.addView(viewPage.listView, LayoutHelper.createFrame(LayoutHelper.MATCH_PARENT, LayoutHelper.MATCH_PARENT));\n",
  """            viewPage.addView(viewPage.listView, LayoutHelper.createFrame(LayoutHelper.MATCH_PARENT, LayoutHelper.MATCH_PARENT));
            if (MimiUi.railEnabled() && !onlySelect && folderId == 0 && viewPage.dialogsType == DIALOGS_TYPE_DEFAULT) {
                final ViewPage railPage = viewPage;
                MimiFolderRail mimiRail = new MimiFolderRail(context, currentAccount,
                        () -> railPage.listView.topPadding,
                        this::openWriteContacts,
                        () -> {
                            if (fragmentSearchFieldWatcher != null) {
                                fragmentSearchFieldWatcher.toggleSearch(true);
                            }
                        },
                        () -> railPage.listView.smoothScrollToPosition(0),
                        this::mimiOpenDialog);
                viewPage.addView(mimiRail, LayoutHelper.createFrame(MimiFolderRail.WIDTH_DP, LayoutHelper.MATCH_PARENT, Gravity.LEFT | Gravity.TOP));
                viewPage.listView.setPadding(dp(MimiFolderRail.WIDTH_DP), 0, 0, 0);
            }
"""),
 ("viewPages[i].listView.setPadding(0, viewPages[i].listView.topPadding, 0, listPaddingBottom);",
  "viewPages[i].listView.setPadding(viewPages[i].listView.getPaddingLeft(), viewPages[i].listView.topPadding, 0, listPaddingBottom);"),
 ("    private void openWriteContacts() {\n",
  """    private void mimiOpenDialog(long dialogId) {
        Bundle args = new Bundle();
        if (DialogObject.isUserDialog(dialogId)) {
            args.putLong("user_id", dialogId);
        } else if (DialogObject.isChatDialog(dialogId)) {
            args.putLong("chat_id", -dialogId);
        } else {
            return;
        }
        if (getMessagesController().checkCanOpenChat(args, DialogsActivity.this)) {
            presentFragment(new ChatActivity(args));
        }
    }

    private void openWriteContacts() {
"""),
], 'MimiFolderRail')

# card colour = windowBackgroundGray: make it lighter than the list background in the dark themes
import re as _re
def _bump(path, color):
    t = read(path)
    t = _re.sub(r'(?m)^windowBackgroundGray=.*$', 'windowBackgroundGray=' + str(argb(color)), t)
    write(path, t)
_bump(os.path.join(assets, 'mimi_boys.attheme'), '151515')
_bump(os.path.join(assets, 'mimi_violet.attheme'), '171230')
print("Cards + side rail patch applied OK")


# ---------- 9) Drawn icons for the rail (vector drawables, no emoji / text glyphs) ----------
drawable_dir = P('TMessagesProj','src','main','res','drawable')
os.makedirs(drawable_dir, exist_ok=True)
def vec(name, body):
    write(os.path.join(drawable_dir, name + '.xml'),
          '<?xml version="1.0" encoding="utf-8"?>\n'
          '<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
          '    android:width="24dp" android:height="24dp" android:viewportWidth="24" android:viewportHeight="24">\n'
          + body + '</vector>\n')
vec('mimi_ic_plane',
    '    <path android:fillColor="#FFFFFFFF" android:pathData="M20.7,3.3 L3.2,10.4 c-0.7,0.3 -0.6,1.3 0.1,1.5 l4.6,1.4 l1.8,5.3 c0.25,0.7 1.1,0.8 1.55,0.25 l2.4,-2.9 l4.2,3.1 c0.6,0.45 1.45,0.1 1.6,-0.65 L22.2,4.7 c0.2,-0.95 -0.7,-1.7 -1.5,-1.4 z"/>\n')
vec('mimi_ic_plus',
    '    <path android:fillColor="#FFFFFFFF" android:pathData="M11,5h2v6h6v2h-6v6h-2v-6H5v-2h6z"/>\n')
vec('mimi_ic_compass',
    '    <path android:fillColor="#FFFFFFFF" android:fillType="evenOdd" android:pathData="M12,2.5a9.5,9.5 0 1,0 0,19a9.5,9.5 0 1,0 0,-19zM12,4.5a7.5,7.5 0 1,1 0,15a7.5,7.5 0 1,1 0,-15z"/>\n'
    '    <path android:fillColor="#FFFFFFFF" android:pathData="M16.4,7.6 L13.7,13.7 L7.6,16.4 L10.3,10.3 z"/>\n')
print("Rail icons applied OK")
