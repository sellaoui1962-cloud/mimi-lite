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
