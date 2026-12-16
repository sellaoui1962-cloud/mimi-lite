# Mimigram — Telegram Android customization patch

This repository is a patch/build wrapper, not a complete Android source checkout.
It clones the official Telegram Android source during GitHub Actions, applies
`apply_mimi.py`, and attempts to build an ARM64-only release APK.

## Visual target

The home screen follows the supplied Mimigram reference, NOT Instagram:
- Telegram-style top bar with Mimigram identity and search/menu actions.
- Narrow left vertical rail with home, add, pinned/recent chat avatars and unread badges.
- Chat category tabs remain Telegram's tab component.
- Conversation rows use rounded cards and preserve Telegram message previews/status.
- Bottom navigation keeps icon + text labels (Chats, Contacts, Explore, Settings).
- Violet/dark appearance plus Boys and Girls theme choices.

## Included patch intentions

- Add Mimi Boys, Mimi Girls and Mimi Violet theme assets.
- Add rounded conversation cards and a left quick-access rail.
- Add default Telegram chat folders for Friends, Groups and Pages only when the
  account has no custom folders.
- Add an ARM64-only Gradle product flavor.
- Add separate Mirror Preview and Mirror for Receiver preferences and attempt
  to transform outgoing front-camera frames.

## Build on GitHub

1. Create a GitHub repository and upload the CONTENTS of this folder to its root.
   The root must contain `apply_mimi.py` and `.github/workflows/build.yml`.
2. Add repository Actions secrets `TG_API_ID` and `TG_API_HASH` using your own
   Telegram API credentials. Do not publish these values.
3. Open Actions → Build Mimigram ARM64 Lite → Run workflow.
4. If the workflow succeeds, download the `Mimigram-ARM64-APK` artifact.

## Important limitations

- This patch has only passed Python syntax compilation here. It has NOT been
  applied to a live Telegram checkout, Gradle-built, installed, or device-tested.
- Telegram's upstream source changes. The patch uses source-code anchors and may
  stop with an explicit error if upstream files have changed.
- The mirror implementation is experimental. The receiver-side video transform
  must be verified in a real two-device call; do not assume that a successful APK
  build proves the remote user sees a mirrored stream.
- ARM64-only packaging removes x86 and 32-bit ARM native libraries; it does not
  by itself guarantee lower RAM use or faster runtime.
- The original Telegram APK is not used as a source project. A source checkout
  is required to compile a modified client.
