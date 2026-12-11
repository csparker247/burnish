# Tango comparison (Task 1.2)

## Tango license, from primary sources

Release tarballs from `https://tango.freedesktop.org/releases/`, checked 2026-12-11:

| Release | `COPYING` says | Date (ChangeLog) |
| --- | --- | --- |
| `tango-icon-theme-0.8.1` | Creative Commons Attribution-ShareAlike 2.5 | 2007-08-13 |
| `tango-icon-theme-extras-0.1.0` | Creative Commons Attribution-ShareAlike 2.5 | — |
| `tango-icon-theme-0.8.90` | "The icons in this repository are herefore released into the Public Domain." | 2009-02-26 ("release of Public Domain relicensing") |

So the Tango Icon Library is public domain from 0.8.90. InfraRecorder's icons predate that release, and `readme.txt` licenses Kindahl's Tango-derived graphics under CC BY-SA 2.5, which still applies to his files. Of the Tango icons found unmodified in our toolbars, all except `document-open` are byte-identical in 0.8.90, so clean public-domain copies can be taken from there if needed. `document-open` changed in 0.8.90; ours is the 0.8.1 (CC BY-SA 2.5) version.

## Method

`uv run --project tools asset-compare --reference <dir> --report <md> --sheet <png>` splits every tracked PNG, BMP and ICO into frames (toolbar-strip cells, icon images), computes a 64-bit DCT perceptual hash of each frame composited on white, and lists the three closest icons from the 16, 22 and 32 px PNGs of the three releases above (1,322 files). Distances were bimodal: 0–8 for matches and mostly 14–22 for non-matches. Every frame was then checked by eye on contact sheets, including the borderline 10–12 cases.

## Results

| File | Frames | Finding |
| --- | --- | --- |
| `src/app/resources/toolbar-main_large.bmp`, `toolbar-main_small.bmp` and their 24 bpp `_` variants | 19 | Frames 0–7 and 14–18 are unmodified Tango (document-open, document-save, document-save-as, document-properties, system-log-out, folder-new, preferences-desktop-font, user-trash, applications-development, preferences-system, drive-optical, help-browser, dialog-information). Frames 8–13 (burn compilation, burn image, copy disc, manage tracks, erase, fixate) are disc artwork with no Tango match. **Mixed strip, so restricted.** |
| `src/app/resources/toolbar-mini.bmp`, `toolbar-mini_.bmp` | 7 | go-up, list-add, list-add recolored (frame 2, a Tango derivative), list-remove, folder-new, preferences-desktop-font, document-properties. **Tango-derived.** |
| `src/app/resources/toolbar-track.bmp`, `toolbar-track_.bmp` | 3 | document-save, system-search, edit-delete. **Unmodified Tango.** |
| `src/app/resources/icon-refresh.ico` | 2 | view-refresh (the 8 bpp image is a color reduction of it). **Unmodified Tango.** |
| `src/app/resources/button-close.bmp` | 4 | Red and gray "X" boxes. No match. **Non-Tango.** |
| `src/shell/resources/icon-burn.bmp` | 1 | 13×13 disc resembling a reduced media-optical (distance 8), but the green rim and dark hub differ. **Unclear, so treated as restricted.** |
| `src/app/resources/icon-main.ico` | 6 | InfraRecorder logo. **Logo.** |
| `src/app/resources/background-*.bmp`, `background-welcome_logo.png` | 1 each | InfraRecorder wordmark (the splash also has Kindahl's copyright line). **Logo.** |
| `src/app/resources/icon-project.ico`, `project-{audio,data,mixed,video}.ico` | 4–5 each | Document and disc composites. No match. **Non-Tango.** |
| `src/app/resources/buttons/*.png` | 1 each | Welcome-screen button backgrounds (named in `readme.txt`). **Non-Tango.** |
| `src/app/resources/wizard/*.png` | 1 each | Disc artwork with text labels. No match. **Non-Tango.** |
| `src/tools/{codectester,translationtool}/resources/icon-main.ico` | 8 each | Generic application-window icon, probably a Visual Studio or WTL wizard default. No match. **Non-Tango, origin unknown.** |
| `doc/*/images/button_*.bmp` | 1 each | Screenshots of toolbar buttons (23×22, button border included). Add, add all, add selected, new folder, open, remove, rename, save tracks, verify tracks and (French only) erase tracks show Tango icons. **Burn image, copy, erase and record CD show the non-Tango disc icons.** |
| Other `doc/*/images/*.png` | 1 each | Screenshots of the old UI, menus and space meter; `arrow.png` is a 9×9 arrow glyph. No Tango match. French screenshots are localized; the button images are identical to the English ones. |

## Raw report

| Path | Frame | Best match | Distance | Next matches |
| --- | --- | --- | --- | --- |
| `doc/english/images/arrow.png` | image | 0.8.1/16x16/actions/edit-redo.png | 14 | 0.8.1/22x22/status/dialog-information.png (16), 0.8.1/16x16/actions/edit-select-all.png (20) |
| `doc/english/images/button_add.bmp` | image | 0.8.1/16x16/apps/internet-news-reader.png | 18 | 0.8.1/32x32/status/mail-attachment.png (18), 0.8.1/22x22/actions/system-lock-screen.png (20) |
| `doc/english/images/button_addall.bmp` | image | 0.8.1/32x32/actions/contact-new.png | 18 | 0.8.1/32x32/actions/list-add.png (18), 0.8.1/32x32/actions/media-playback-start.png (18) |
| `doc/english/images/button_addselected.bmp` | image | 0.8.1/16x16/apps/internet-news-reader.png | 18 | 0.8.1/32x32/status/mail-attachment.png (18), 0.8.1/22x22/actions/system-lock-screen.png (20) |
| `doc/english/images/button_burnimage.bmp` | image | 0.8.1/32x32/actions/media-playback-stop.png | 16 | 0.8.1/32x32/apps/preferences-desktop-font.png (18), 0.8.1/32x32/actions/edit-undo.png (20) |
| `doc/english/images/button_copy.bmp` | image | 0.8.1/32x32/actions/media-playback-start.png | 18 | 0.8.1/22x22/actions/edit-delete.png (20), 0.8.1/16x16/actions/format-indent-less.png (20) |
| `doc/english/images/button_erase.bmp` | image | 0.8.1/16x16/emblems/emblem-system.png | 16 | 0.8.1/22x22/status/weather-clear-night.png (16), 0.8.1/16x16/actions/media-playback-stop.png (20) |
| `doc/english/images/button_newfolder.bmp` | image | 0.8.1/22x22/apps/preferences-desktop-screensaver.png | 14 | 0.8.1/22x22/status/audio-volume-muted.png (14), 0.8.1/32x32/actions/contact-new.png (18) |
| `doc/english/images/button_open.bmp` | image | 0.8.1/32x32/actions/folder-new.png | 12 | 0.8.1/22x22/mimetypes/video-x-generic.png (18), 0.8.1/32x32/places/folder.png (18) |
| `doc/english/images/button_recordcd.bmp` | image | 0.8.1/32x32/actions/media-playback-stop.png | 16 | 0.8.1/22x22/status/weather-clear-night.png (18), 0.8.1/22x22/actions/system-shutdown.png (20) |
| `doc/english/images/button_remove.bmp` | image | 0.8.1/16x16/actions/document-properties.png | 20 | 0.8.1/32x32/actions/media-skip-backward.png (20), 0.8.1/32x32/mimetypes/x-office-document-template.png (20) |
| `doc/english/images/button_rename.bmp` | image | 0.8.1/32x32/emotes/face-kiss.png | 14 | 0.8.1/16x16/actions/list-add.png (16), 0.8.1/22x22/actions/mail-reply-sender.png (16) |
| `doc/english/images/button_savetracks.bmp` | image | 0.8.1/32x32/actions/document-save.png | 16 | 0.8.1/32x32/actions/edit-undo.png (18), 0.8.1/32x32/actions/folder-new.png (18) |
| `doc/english/images/button_verifytracks.bmp` | image | 0.8.1/22x22/actions/media-eject.png | 16 | 0.8.1/22x22/status/weather-clear.png (16), 0.8.1/16x16/actions/document-print-preview.png (18) |
| `doc/english/images/menu_edit.png` | image | 0.8.1/32x32/devices/network-wired.png | 16 | 0.8.1/16x16/actions/edit-undo.png (20), 0.8.1/32x32/actions/mail-reply-sender.png (20) |
| `doc/english/images/menu_projectlistview.png` | image | 0.8.1/22x22/actions/edit-select-all.png | 16 | 0.8.1/22x22/status/image-loading.png (16), 0.8.1/32x32/actions/contact-new.png (18) |
| `doc/english/images/screenshot_burn.png` | image | 0.8.1/32x32/status/audio-volume-high.png | 20 | 0.8.1/16x16/apps/office-calendar.png (22), 0.8.1/22x22/devices/drive-harddisk.png (22) |
| `doc/english/images/screenshot_managetracks.png` | image | 0.8.1/16x16/actions/document-save.png | 20 | 0.8.1/16x16/actions/media-seek-forward.png (20), 0.8.1/16x16/actions/document-new.png (22) |
| `doc/english/images/screenshot_read.png` | image | 0.8.1/16x16/apps/preferences-desktop-keyboard-shortcuts.png | 18 | 0.8.90/16x16/emotes/face-devilish.png (20), 0.8.1/22x22/mimetypes/x-office-presentation.png (20) |
| `doc/english/images/screenshot_shellextension.png` | image | 0.8.1/16x16/actions/view-fullscreen.png | 18 | 0.8.1/16x16/actions/bookmark-new.png (20), 0.8.1/32x32/actions/document-save-as.png (20) |
| `doc/english/images/screenshot_trackscanres.png` | image | 0.8.1/16x16/emblems/emblem-photos.png | 22 | 0.8.1/16x16/mimetypes/video-x-generic.png (22), 0.8.1/32x32/status/weather-clear.png (22) |
| `doc/english/images/spacemeter_full.png` | image | 0.8.1/22x22/actions/contact-new.png | 20 | 0.8.1/22x22/actions/format-text-strikethrough.png (20), 0.8.90/22x22/status/folder-drag-accept.png (20) |
| `doc/english/images/spacemeter_warn.png` | image | 0.8.1/22x22/actions/format-text-strikethrough.png | 18 | 0.8.1/22x22/actions/document-print-preview.png (20), 0.8.1/22x22/actions/edit-cut.png (20) |
| `doc/english/images/toolbar_disclayout.png` | image | 0.8.1/16x16/actions/go-jump.png | 14 | 0.8.1/22x22/devices/network-wired.png (18), 0.8.90/32x32/status/folder-drag-accept.png (18) |
| `doc/english/images/toolbar_explorerview.png` | image | 0.8.1/22x22/devices/drive-optical.png | 18 | 0.8.1/32x32/status/network-offline.png (20), 0.8.1/32x32/status/weather-clear-night.png (20) |
| `doc/french/images/arrow.png` | image | 0.8.1/16x16/actions/edit-redo.png | 14 | 0.8.1/22x22/status/dialog-information.png (16), 0.8.1/16x16/actions/edit-select-all.png (20) |
| `doc/french/images/button_add.bmp` | image | 0.8.1/16x16/apps/internet-news-reader.png | 18 | 0.8.1/32x32/status/mail-attachment.png (18), 0.8.1/22x22/actions/system-lock-screen.png (20) |
| `doc/french/images/button_addall.bmp` | image | 0.8.1/32x32/actions/contact-new.png | 18 | 0.8.1/32x32/actions/list-add.png (18), 0.8.1/32x32/actions/media-playback-start.png (18) |
| `doc/french/images/button_addselected.bmp` | image | 0.8.1/16x16/apps/internet-news-reader.png | 18 | 0.8.1/32x32/status/mail-attachment.png (18), 0.8.1/22x22/actions/system-lock-screen.png (20) |
| `doc/french/images/button_burnimage.bmp` | image | 0.8.1/32x32/actions/media-playback-stop.png | 16 | 0.8.1/32x32/apps/preferences-desktop-font.png (18), 0.8.1/32x32/actions/edit-undo.png (20) |
| `doc/french/images/button_copy.bmp` | image | 0.8.1/32x32/actions/media-playback-start.png | 18 | 0.8.1/22x22/actions/edit-delete.png (20), 0.8.1/16x16/actions/format-indent-less.png (20) |
| `doc/french/images/button_erase.bmp` | image | 0.8.1/16x16/emblems/emblem-system.png | 16 | 0.8.1/22x22/status/weather-clear-night.png (16), 0.8.1/16x16/actions/media-playback-stop.png (20) |
| `doc/french/images/button_erasetracks.bmp` | image | 0.8.90/16x16/devices/video-display.png | 18 | 0.8.1/32x32/mimetypes/image-x-generic.png (18), 0.8.1/22x22/status/dialog-error.png (18) |
| `doc/french/images/button_newfolder.bmp` | image | 0.8.1/22x22/apps/preferences-desktop-screensaver.png | 14 | 0.8.1/22x22/status/audio-volume-muted.png (14), 0.8.1/32x32/actions/contact-new.png (18) |
| `doc/french/images/button_open.bmp` | image | 0.8.1/32x32/actions/folder-new.png | 12 | 0.8.1/22x22/mimetypes/video-x-generic.png (18), 0.8.1/32x32/places/folder.png (18) |
| `doc/french/images/button_recordcd.bmp` | image | 0.8.1/32x32/actions/media-playback-stop.png | 16 | 0.8.1/22x22/status/weather-clear-night.png (18), 0.8.1/22x22/actions/system-shutdown.png (20) |
| `doc/french/images/button_remove.bmp` | image | 0.8.1/16x16/actions/document-properties.png | 20 | 0.8.1/32x32/actions/media-skip-backward.png (20), 0.8.1/32x32/mimetypes/x-office-document-template.png (20) |
| `doc/french/images/button_rename.bmp` | image | 0.8.1/32x32/emotes/face-kiss.png | 14 | 0.8.1/16x16/actions/list-add.png (16), 0.8.1/22x22/actions/mail-reply-sender.png (16) |
| `doc/french/images/button_savetracks.bmp` | image | 0.8.1/32x32/actions/document-save.png | 16 | 0.8.1/32x32/actions/edit-undo.png (18), 0.8.1/32x32/actions/folder-new.png (18) |
| `doc/french/images/button_verifytracks.bmp` | image | 0.8.1/22x22/actions/media-eject.png | 16 | 0.8.1/22x22/status/weather-clear.png (16), 0.8.1/16x16/actions/document-print-preview.png (18) |
| `doc/french/images/menu_edit.png` | image | 0.8.1/16x16/actions/document-save.png | 18 | 0.8.1/32x32/actions/media-seek-backward.png (18), 0.8.1/16x16/status/battery-caution.png (20) |
| `doc/french/images/menu_projectlistview.png` | image | 0.8.1/22x22/status/user-trash-full.png | 14 | 0.8.1/22x22/emblems/emblem-important.png (16), 0.8.1/32x32/actions/go-jump.png (18) |
| `doc/french/images/screenshot_burn.png` | image | 0.8.1/16x16/apps/accessories-calculator.png | 20 | 0.8.90/16x16/mimetypes/audio-x-generic.png (20), 0.8.1/16x16/emblems/emblem-photos.png (22) |
| `doc/french/images/screenshot_managetracks.png` | image | 0.8.1/16x16/actions/document-save.png | 20 | 0.8.1/16x16/actions/media-seek-forward.png (20), 0.8.1/16x16/actions/document-new.png (22) |
| `doc/french/images/screenshot_read.png` | image | 0.8.1/22x22/actions/media-playback-start.png | 20 | 0.8.1/16x16/actions/media-seek-forward.png (20), 0.8.1/16x16/actions/media-skip-forward.png (20) |
| `doc/french/images/screenshot_shellextension.png` | image | 0.8.1/16x16/actions/view-fullscreen.png | 18 | 0.8.1/16x16/actions/bookmark-new.png (20), 0.8.1/32x32/actions/document-save-as.png (20) |
| `doc/french/images/screenshot_trackscanres.png` | image | 0.8.1/22x22/actions/format-indent-less.png | 22 | 0.8.1/16x16/apps/system-software-update.png (22), 0.8.1/22x22/mimetypes/font-x-generic.png (22) |
| `doc/french/images/spacemeter_full.png` | image | 0.8.1/22x22/actions/contact-new.png | 20 | 0.8.1/22x22/actions/format-text-strikethrough.png (20), 0.8.90/22x22/status/folder-drag-accept.png (20) |
| `doc/french/images/spacemeter_warn.png` | image | 0.8.1/22x22/actions/format-text-strikethrough.png | 18 | 0.8.1/22x22/actions/document-print-preview.png (20), 0.8.1/22x22/actions/edit-cut.png (20) |
| `doc/french/images/toolbar_disclayout.png` | image | 0.8.1/22x22/actions/document-print-preview.png | 18 | 0.8.1/32x32/actions/edit-undo.png (20), 0.8.1/22x22/actions/folder-new.png (20) |
| `doc/french/images/toolbar_explorerview.png` | image | 0.8.1/22x22/emblems/emblem-system.png | 18 | 0.8.1/32x32/actions/go-first.png (20), 0.8.1/16x16/devices/input-keyboard.png (20) |
| `src/app/resources/background-about.bmp` | image | 0.8.1/16x16/actions/format-justify-fill.png | 22 | 0.8.1/22x22/actions/system-shutdown.png (22), 0.8.1/22x22/apps/internet-mail.png (22) |
| `src/app/resources/background-splash.bmp` | image | 0.8.1/32x32/apps/preferences-desktop-accessibility.png | 16 | 0.8.1/32x32/apps/preferences-desktop-assistive-technology.png (18), 0.8.1/16x16/actions/edit-copy.png (20) |
| `src/app/resources/background-welcome_logo.png` | image | 0.8.1/32x32/actions/bookmark-new.png | 18 | 0.8.1/22x22/actions/list-add.png (18), 0.8.1/16x16/actions/list-remove.png (18) |
| `src/app/resources/button-close.bmp` | frame 0 | 0.8.1/32x32/actions/process-stop.png | 14 | 0.8.1/22x22/categories/applications-internet.png (16), 0.8.90/16x16/emblems/emblem-unreadable.png (16) |
| `src/app/resources/button-close.bmp` | frame 1 | 0.8.1/16x16/actions/format-justify-fill.png | 16 | 0.8.1/16x16/actions/mail-reply-sender.png (16), 0.8.1/16x16/apps/internet-group-chat.png (16) |
| `src/app/resources/button-close.bmp` | frame 2 | 0.8.1/16x16/actions/edit-find-replace.png | 16 | 0.8.1/32x32/apps/internet-group-chat.png (16), 0.8.1/32x32/devices/input-mouse.png (16) |
| `src/app/resources/button-close.bmp` | frame 3 | 0.8.1/32x32/devices/input-mouse.png | 16 | 0.8.1/16x16/status/mail-attachment.png (16), 0.8.1/22x22/apps/internet-group-chat.png (18) |
| `src/app/resources/buttons/button-focus.png` | image | 0.8.1/16x16/actions/edit-paste.png | 20 | 0.8.1/22x22/actions/mail-forward.png (20), 0.8.1/16x16/apps/preferences-desktop-keyboard-shortcuts.png (20) |
| `src/app/resources/buttons/button-hover.png` | image | 0.8.1/16x16/actions/edit-paste.png | 22 | 0.8.1/22x22/apps/system-software-update.png (22), 0.8.1/32x32/places/folder-remote.png (22) |
| `src/app/resources/buttons/button-hover_focus.png` | image | 0.8.1/16x16/actions/edit-paste.png | 22 | 0.8.1/22x22/apps/system-software-update.png (22), 0.8.1/32x32/places/folder-remote.png (22) |
| `src/app/resources/buttons/button-normal.png` | image | 0.8.1/16x16/actions/edit-paste.png | 20 | 0.8.1/22x22/actions/mail-forward.png (20), 0.8.1/16x16/apps/preferences-desktop-keyboard-shortcuts.png (20) |
| `src/app/resources/buttons/multi_button-focus.png` | image | 0.8.1/16x16/actions/edit-paste.png | 20 | 0.8.1/22x22/actions/mail-forward.png (20), 0.8.1/16x16/apps/preferences-desktop-keyboard-shortcuts.png (20) |
| `src/app/resources/buttons/multi_button-hover.png` | image | 0.8.1/16x16/actions/edit-paste.png | 22 | 0.8.1/22x22/apps/system-software-update.png (22), 0.8.1/32x32/places/folder-remote.png (22) |
| `src/app/resources/buttons/multi_button-hover_focus.png` | image | 0.8.1/16x16/actions/edit-paste.png | 22 | 0.8.1/22x22/apps/system-software-update.png (22), 0.8.1/32x32/places/folder-remote.png (22) |
| `src/app/resources/buttons/multi_button-hover_focus_specific1.png` | image | 0.8.1/16x16/actions/edit-paste.png | 22 | 0.8.1/22x22/apps/system-software-update.png (22), 0.8.1/32x32/places/folder-remote.png (22) |
| `src/app/resources/buttons/multi_button-hover_focus_specific2.png` | image | 0.8.1/16x16/actions/edit-paste.png | 22 | 0.8.1/22x22/apps/system-software-update.png (22), 0.8.1/32x32/places/folder-remote.png (22) |
| `src/app/resources/buttons/multi_button-hover_specific1.png` | image | 0.8.1/16x16/actions/edit-paste.png | 22 | 0.8.1/22x22/apps/system-software-update.png (22), 0.8.1/32x32/places/folder-remote.png (22) |
| `src/app/resources/buttons/multi_button-hover_specific2.png` | image | 0.8.1/16x16/actions/edit-paste.png | 22 | 0.8.1/22x22/apps/system-software-update.png (22), 0.8.1/32x32/places/folder-remote.png (22) |
| `src/app/resources/buttons/multi_button-normal.png` | image | 0.8.1/16x16/actions/edit-paste.png | 20 | 0.8.1/22x22/actions/mail-forward.png (20), 0.8.1/16x16/apps/preferences-desktop-keyboard-shortcuts.png (20) |
| `src/app/resources/icon-main.ico` | 32×32/8bpp | 0.8.1/32x32/actions/contact-new.png | 16 | 0.8.1/32x32/devices/input-keyboard.png (16), 0.8.1/32x32/mimetypes/x-office-spreadsheet.png (16) |
| `src/app/resources/icon-main.ico` | 16×16/8bpp | 0.8.1/32x32/actions/contact-new.png | 18 | 0.8.1/32x32/devices/input-keyboard.png (18), 0.8.1/32x32/mimetypes/x-office-spreadsheet.png (18) |
| `src/app/resources/icon-main.ico` | 128×128/32bpp | 0.8.1/32x32/actions/contact-new.png | 18 | 0.8.1/16x16/actions/format-indent-less.png (20), 0.8.1/32x32/actions/list-add.png (20) |
| `src/app/resources/icon-main.ico` | 48×48/32bpp | 0.8.1/32x32/actions/contact-new.png | 16 | 0.8.1/22x22/actions/edit-clear.png (18), 0.8.1/32x32/mimetypes/package-x-generic.png (18) |
| `src/app/resources/icon-main.ico` | 32×32/32bpp | 0.8.1/22x22/actions/document-open.png | 16 | 0.8.1/32x32/categories/preferences-system.png (18), 0.8.1/22x22/emblems/emblem-system.png (18) |
| `src/app/resources/icon-main.ico` | 16×16/32bpp | 0.8.1/22x22/actions/document-open.png | 16 | 0.8.1/32x32/categories/preferences-system.png (18), 0.8.1/22x22/emblems/emblem-system.png (18) |
| `src/app/resources/icon-project.ico` | 32×32/8bpp | 0.8.1/32x32/apps/system-file-manager.png | 16 | 0.8.1/32x32/actions/document-print.png (18), 0.8.1/32x32/actions/format-text-italic.png (18) |
| `src/app/resources/icon-project.ico` | 16×16/8bpp | 0.8.1/32x32/mimetypes/text-html.png | 18 | 0.8.1/16x16/status/weather-showers-scattered.png (18), 0.8.1/32x32/actions/format-text-bold.png (20) |
| `src/app/resources/icon-project.ico` | 48×48/32bpp | 0.8.1/32x32/mimetypes/text-html.png | 12 | 0.8.1/16x16/places/user-trash.png (16), 0.8.1/32x32/actions/edit-find.png (18) |
| `src/app/resources/icon-project.ico` | 32×32/32bpp | 0.8.1/16x16/mimetypes/text-html.png | 16 | 0.8.1/16x16/apps/preferences-system-session.png (20), 0.8.1/16x16/places/start-here.png (20) |
| `src/app/resources/icon-project.ico` | 16×16/32bpp | 0.8.1/16x16/mimetypes/text-html.png | 14 | 0.8.1/32x32/actions/edit-cut.png (20), 0.8.1/16x16/apps/preferences-system-session.png (20) |
| `src/app/resources/icon-refresh.ico` | 16×16/8bpp | 0.8.1/16x16/actions/view-refresh.png | 10 | 0.8.1/22x22/emotes/face-wink.png (18), 0.8.90/16x16/actions/document-open.png (20) |
| `src/app/resources/icon-refresh.ico` | 16×16/32bpp | 0.8.1/16x16/actions/view-refresh.png | 0 | 0.8.90/16x16/emotes/face-devilish.png (16), 0.8.90/16x16/emotes/face-crying.png (18) |
| `src/app/resources/project-audio.ico` | 32×32/8bpp | 0.8.1/16x16/actions/media-playback-stop.png | 14 | 0.8.1/22x22/apps/internet-web-browser.png (16), 0.8.1/22x22/actions/edit-find-replace.png (18) |
| `src/app/resources/project-audio.ico` | 16×16/8bpp | 0.8.1/16x16/actions/media-playback-stop.png | 16 | 0.8.1/22x22/apps/internet-web-browser.png (16), 0.8.1/22x22/actions/document-print-preview.png (18) |
| `src/app/resources/project-audio.ico` | 32×32/32bpp | 0.8.1/22x22/actions/contact-new.png | 18 | 0.8.1/22x22/categories/applications-other.png (18), 0.8.1/32x32/actions/edit-select-all.png (20) |
| `src/app/resources/project-audio.ico` | 16×16/32bpp | 0.8.1/22x22/actions/contact-new.png | 18 | 0.8.1/22x22/categories/applications-other.png (18), 0.8.1/16x16/actions/document-properties.png (20) |
| `src/app/resources/project-data.ico` | 32×32/8bpp | 0.8.1/22x22/actions/edit-find-replace.png | 16 | 0.8.1/22x22/apps/internet-web-browser.png (16), 0.8.1/22x22/actions/edit-undo.png (18) |
| `src/app/resources/project-data.ico` | 16×16/8bpp | 0.8.1/22x22/actions/edit-find-replace.png | 18 | 0.8.1/22x22/actions/edit-undo.png (18), 0.8.1/16x16/status/dialog-error.png (18) |
| `src/app/resources/project-data.ico` | 32×32/32bpp | 0.8.1/16x16/apps/help-browser.png | 18 | 0.8.1/16x16/apps/preferences-desktop-keyboard-shortcuts.png (20), 0.8.1/16x16/devices/media-optical.png (20) |
| `src/app/resources/project-data.ico` | 16×16/32bpp | 0.8.1/32x32/actions/media-skip-backward.png | 20 | 0.8.1/16x16/apps/help-browser.png (20), 0.8.1/16x16/apps/preferences-desktop-keyboard-shortcuts.png (20) |
| `src/app/resources/project-mixed.ico` | 32×32/8bpp | 0.8.1/32x32/status/dialog-information.png | 16 | 0.8.1/22x22/actions/edit-find-replace.png (18), 0.8.1/32x32/actions/media-seek-forward.png (18) |
| `src/app/resources/project-mixed.ico` | 16×16/8bpp | 0.8.1/22x22/actions/document-print.png | 18 | 0.8.1/16x16/actions/edit-find-replace.png (18), 0.8.1/16x16/actions/process-stop.png (18) |
| `src/app/resources/project-mixed.ico` | 32×32/32bpp | 0.8.1/22x22/actions/edit-undo.png | 20 | 0.8.1/22x22/actions/system-shutdown.png (20), 0.8.1/16x16/devices/media-optical.png (20) |
| `src/app/resources/project-mixed.ico` | 16×16/32bpp | 0.8.1/16x16/devices/media-optical.png | 18 | 0.8.1/32x32/actions/bookmark-new.png (20), 0.8.1/22x22/actions/edit-undo.png (20) |
| `src/app/resources/project-video.ico` | 32×32/8bpp | 0.8.1/16x16/actions/edit-clear.png | 16 | 0.8.1/22x22/apps/preferences-system-network-proxy.png (16), 0.8.1/32x32/devices/audio-card.png (18) |
| `src/app/resources/project-video.ico` | 16×16/8bpp | 0.8.1/22x22/apps/preferences-system-network-proxy.png | 16 | 0.8.1/16x16/actions/edit-clear.png (18), 0.8.1/22x22/categories/applications-office.png (18) |
| `src/app/resources/project-video.ico` | 32×32/32bpp | 0.8.1/16x16/actions/edit-clear.png | 14 | 0.8.1/22x22/actions/media-playback-start.png (16), 0.8.1/32x32/devices/audio-card.png (18) |
| `src/app/resources/project-video.ico` | 16×16/32bpp | 0.8.1/16x16/actions/edit-clear.png | 16 | 0.8.1/22x22/apps/preferences-system-network-proxy.png (18), 0.8.1/22x22/categories/applications-office.png (18) |
| `src/app/resources/toolbar-main_large.bmp` | frame 0 | 0.8.1/32x32/actions/document-open.png | 4 | 0.8.1/32x32/status/folder-open.png (8), 0.8.1/32x32/places/folder.png (10) |
| `src/app/resources/toolbar-main_large.bmp` | frame 1 | 0.8.1/32x32/actions/document-save.png | 0 | 0.8.1/32x32/actions/document-save-as.png (10), 0.8.1/22x22/status/folder-open.png (16) |
| `src/app/resources/toolbar-main_large.bmp` | frame 2 | 0.8.1/32x32/actions/document-save-as.png | 0 | 0.8.1/32x32/actions/document-save.png (10), 0.8.1/22x22/actions/document-new.png (20) |
| `src/app/resources/toolbar-main_large.bmp` | frame 3 | 0.8.1/32x32/actions/document-properties.png | 0 | 0.8.1/32x32/mimetypes/font-x-generic.png (14), 0.8.1/32x32/mimetypes/x-office-document.png (14) |
| `src/app/resources/toolbar-main_large.bmp` | frame 4 | 0.8.1/32x32/actions/system-log-out.png | 0 | 0.8.1/16x16/apps/preferences-system-network-proxy.png (20), 0.8.1/16x16/actions/go-previous.png (22) |
| `src/app/resources/toolbar-main_large.bmp` | frame 5 | 0.8.1/32x32/actions/folder-new.png | 0 | 0.8.1/32x32/places/folder.png (10), 0.8.1/32x32/status/folder-drag-accept.png (10) |
| `src/app/resources/toolbar-main_large.bmp` | frame 6 | 0.8.1/32x32/apps/preferences-desktop-font.png | 0 | 0.8.1/32x32/actions/format-justify-right.png (18), 0.8.1/16x16/mimetypes/audio-x-generic.png (18) |
| `src/app/resources/toolbar-main_large.bmp` | frame 7 | 0.8.1/32x32/places/user-trash.png | 0 | 0.8.1/16x16/status/user-trash-full.png (14), 0.8.1/16x16/mimetypes/x-office-calendar.png (18) |
| `src/app/resources/toolbar-main_large.bmp` | frame 8 | 0.8.1/22x22/apps/internet-web-browser.png | 18 | 0.8.1/16x16/apps/preferences-system-network-proxy.png (18), 0.8.1/16x16/emotes/face-devilish.png (18) |
| `src/app/resources/toolbar-main_large.bmp` | frame 9 | 0.8.1/32x32/mimetypes/x-office-spreadsheet.png | 14 | 0.8.1/16x16/actions/mail-message-new.png (16), 0.8.1/22x22/actions/mail-mark-not-junk.png (18) |
| `src/app/resources/toolbar-main_large.bmp` | frame 10 | 0.8.1/32x32/places/folder.png | 14 | 0.8.1/32x32/status/folder-open.png (16), 0.8.1/22x22/status/weather-few-clouds-night.png (16) |
| `src/app/resources/toolbar-main_large.bmp` | frame 11 | 0.8.1/22x22/apps/preferences-system-network-proxy.png | 16 | 0.8.1/16x16/actions/go-jump.png (18), 0.8.1/32x32/actions/media-playback-start.png (18) |
| `src/app/resources/toolbar-main_large.bmp` | frame 12 | 0.8.1/22x22/actions/edit-clear.png | 18 | 0.8.90/32x32/status/folder-drag-accept.png (18), 0.8.1/22x22/actions/contact-new.png (20) |
| `src/app/resources/toolbar-main_large.bmp` | frame 13 | 0.8.1/32x32/actions/format-text-bold.png | 16 | 0.8.1/32x32/emotes/face-plain.png (16), 0.8.1/22x22/actions/document-print.png (18) |
| `src/app/resources/toolbar-main_large.bmp` | frame 14 | 0.8.1/32x32/categories/applications-development.png | 0 | 0.8.1/16x16/devices/battery.png (14), 0.8.1/16x16/apps/preferences-desktop-theme.png (16) |
| `src/app/resources/toolbar-main_large.bmp` | frame 15 | 0.8.1/32x32/categories/preferences-system.png | 0 | 0.8.1/16x16/actions/format-text-italic.png (16), 0.8.90/16x16/emotes/face-wink.png (18) |
| `src/app/resources/toolbar-main_large.bmp` | frame 16 | 0.8.1/32x32/devices/drive-optical.png | 0 | 0.8.1/32x32/apps/preferences-desktop-remote-desktop.png (16), 0.8.1/32x32/devices/drive-harddisk.png (16) |
| `src/app/resources/toolbar-main_large.bmp` | frame 17 | 0.8.1/32x32/apps/help-browser.png | 0 | 0.8.1/16x16/actions/media-playback-stop.png (6), 0.8.1/16x16/actions/media-playback-pause.png (18) |
| `src/app/resources/toolbar-main_large.bmp` | frame 18 | 0.8.1/32x32/status/dialog-information.png | 0 | 0.8.1/16x16/apps/preferences-desktop-screensaver.png (16), 0.8.1/32x32/mimetypes/application-certificate.png (18) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 0 | 0.8.1/32x32/actions/document-open.png | 6 | 0.8.1/32x32/status/folder-drag-accept.png (10), 0.8.1/32x32/status/folder-open.png (10) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 1 | 0.8.1/32x32/actions/document-save.png | 4 | 0.8.1/32x32/actions/document-save-as.png (12), 0.8.1/22x22/places/folder-saved-search.png (18) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 2 | 0.8.1/32x32/actions/document-save-as.png | 6 | 0.8.1/32x32/actions/document-save.png (8), 0.8.1/32x32/actions/window-new.png (18) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 3 | 0.8.1/32x32/actions/document-properties.png | 6 | 0.8.1/32x32/actions/format-text-underline.png (16), 0.8.1/32x32/mimetypes/x-office-document.png (16) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 4 | 0.8.1/32x32/actions/system-log-out.png | 2 | 0.8.1/16x16/apps/preferences-system-network-proxy.png (20), 0.8.1/32x32/actions/edit-clear.png (22) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 5 | 0.8.1/32x32/actions/folder-new.png | 4 | 0.8.1/32x32/places/folder.png (12), 0.8.1/32x32/status/folder-drag-accept.png (12) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 6 | 0.8.1/32x32/apps/preferences-desktop-font.png | 2 | 0.8.1/32x32/devices/battery.png (18), 0.8.1/16x16/mimetypes/audio-x-generic.png (18) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 7 | 0.8.1/32x32/places/user-trash.png | 4 | 0.8.90/32x32/status/folder-visiting.png (16), 0.8.1/16x16/status/user-trash-full.png (16) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 8 | 0.8.1/16x16/apps/preferences-system-network-proxy.png | 14 | 0.8.1/22x22/actions/edit-paste.png (18), 0.8.1/16x16/actions/media-playback-stop.png (18) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 9 | 0.8.1/32x32/mimetypes/x-office-spreadsheet.png | 12 | 0.8.1/22x22/actions/mail-mark-not-junk.png (18), 0.8.1/16x16/actions/mail-message-new.png (18) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 10 | 0.8.90/22x22/emotes/face-grin.png | 16 | 0.8.1/22x22/emotes/face-smile.png (16), 0.8.1/32x32/places/folder.png (16) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 11 | 0.8.1/16x16/actions/go-jump.png | 16 | 0.8.1/22x22/apps/preferences-system-network-proxy.png (16), 0.8.1/16x16/emotes/face-glasses.png (16) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 12 | 0.8.1/16x16/actions/media-playback-stop.png | 16 | 0.8.1/22x22/actions/contact-new.png (18), 0.8.1/22x22/apps/help-browser.png (18) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 13 | 0.8.1/32x32/emblems/emblem-system.png | 10 | 0.8.1/22x22/apps/internet-web-browser.png (14), 0.8.1/16x16/actions/format-text-strikethrough.png (16) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 14 | 0.8.1/32x32/categories/applications-development.png | 6 | 0.8.90/32x32/emotes/face-sad.png (14), 0.8.1/16x16/devices/battery.png (16) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 15 | 0.8.1/32x32/categories/preferences-system.png | 2 | 0.8.1/32x32/actions/format-text-italic.png (16), 0.8.1/32x32/actions/address-book-new.png (20) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 16 | 0.8.1/32x32/devices/drive-optical.png | 6 | 0.8.1/32x32/devices/drive-harddisk.png (14), 0.8.1/32x32/apps/preferences-desktop-remote-desktop.png (16) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 17 | 0.8.1/32x32/apps/help-browser.png | 2 | 0.8.1/16x16/actions/media-playback-stop.png (6), 0.8.1/16x16/actions/media-playback-pause.png (16) |
| `src/app/resources/toolbar-main_large_.bmp` | frame 18 | 0.8.1/32x32/status/dialog-information.png | 4 | 0.8.1/32x32/mimetypes/application-certificate.png (16), 0.8.1/22x22/actions/mail-send-receive.png (18) |
| `src/app/resources/toolbar-main_small.bmp` | frame 0 | 0.8.1/16x16/actions/document-open.png | 0 | 0.8.1/16x16/actions/folder-new.png (16), 0.8.90/16x16/places/folder-remote.png (16) |
| `src/app/resources/toolbar-main_small.bmp` | frame 1 | 0.8.1/16x16/actions/document-save.png | 0 | 0.8.1/16x16/actions/document-save-as.png (12), 0.8.1/16x16/actions/bookmark-new.png (18) |
| `src/app/resources/toolbar-main_small.bmp` | frame 2 | 0.8.1/16x16/actions/document-save-as.png | 0 | 0.8.1/16x16/actions/document-save.png (12), 0.8.1/32x32/actions/format-justify-right.png (20) |
| `src/app/resources/toolbar-main_small.bmp` | frame 3 | 0.8.1/16x16/actions/document-properties.png | 0 | 0.8.1/22x22/actions/bookmark-new.png (16), 0.8.1/16x16/mimetypes/x-office-presentation.png (18) |
| `src/app/resources/toolbar-main_small.bmp` | frame 4 | 0.8.1/16x16/actions/system-log-out.png | 10 | 0.8.1/16x16/apps/preferences-desktop-font.png (18), 0.8.1/22x22/mimetypes/x-office-document-template.png (18) |
| `src/app/resources/toolbar-main_small.bmp` | frame 5 | 0.8.1/16x16/actions/folder-new.png | 0 | 0.8.1/16x16/places/user-home.png (12), 0.8.1/16x16/places/folder.png (14) |
| `src/app/resources/toolbar-main_small.bmp` | frame 6 | 0.8.1/16x16/apps/preferences-desktop-font.png | 0 | 0.8.1/32x32/actions/list-add.png (18), 0.8.1/32x32/devices/camera-video.png (18) |
| `src/app/resources/toolbar-main_small.bmp` | frame 7 | 0.8.1/16x16/places/user-trash.png | 0 | 0.8.1/16x16/status/user-trash-full.png (10), 0.8.1/32x32/actions/edit-find.png (18) |
| `src/app/resources/toolbar-main_small.bmp` | frame 8 | 0.8.1/16x16/devices/media-optical.png | 16 | 0.8.1/16x16/status/weather-clear-night.png (16), 0.8.1/16x16/actions/appointment-new.png (20) |
| `src/app/resources/toolbar-main_small.bmp` | frame 9 | 0.8.1/16x16/devices/media-optical.png | 18 | 0.8.1/32x32/mimetypes/x-office-document-template.png (18), 0.8.1/16x16/status/weather-clear-night.png (18) |
| `src/app/resources/toolbar-main_small.bmp` | frame 10 | 0.8.1/22x22/apps/internet-news-reader.png | 18 | 0.8.1/32x32/actions/edit-cut.png (20), 0.8.1/22x22/actions/mail-mark-not-junk.png (20) |
| `src/app/resources/toolbar-main_small.bmp` | frame 11 | 0.8.1/32x32/actions/address-book-new.png | 16 | 0.8.1/16x16/devices/media-optical.png (16), 0.8.1/16x16/apps/preferences-desktop-multimedia.png (18) |
| `src/app/resources/toolbar-main_small.bmp` | frame 12 | 0.8.1/16x16/apps/help-browser.png | 18 | 0.8.1/16x16/devices/media-optical.png (20), 0.8.1/16x16/actions/appointment-new.png (22) |
| `src/app/resources/toolbar-main_small.bmp` | frame 13 | 0.8.1/16x16/devices/media-optical.png | 12 | 0.8.1/22x22/devices/drive-optical.png (16), 0.8.1/16x16/status/weather-clear-night.png (16) |
| `src/app/resources/toolbar-main_small.bmp` | frame 14 | 0.8.1/16x16/categories/applications-development.png | 0 | 0.8.1/22x22/apps/internet-mail.png (16), 0.8.1/16x16/apps/preferences-desktop-remote-desktop.png (16) |
| `src/app/resources/toolbar-main_small.bmp` | frame 15 | 0.8.1/16x16/categories/preferences-system.png | 0 | 0.8.1/16x16/categories/applications-accessories.png (20), 0.8.1/32x32/emotes/face-angel.png (20) |
| `src/app/resources/toolbar-main_small.bmp` | frame 16 | 0.8.1/16x16/devices/drive-optical.png | 0 | 0.8.1/16x16/devices/media-optical.png (16), 0.8.1/22x22/actions/format-justify-right.png (18) |
| `src/app/resources/toolbar-main_small.bmp` | frame 17 | 0.8.1/16x16/apps/help-browser.png | 0 | 0.8.1/16x16/actions/media-playback-stop.png (16), 0.8.1/22x22/actions/system-log-out.png (18) |
| `src/app/resources/toolbar-main_small.bmp` | frame 18 | 0.8.1/16x16/status/dialog-information.png | 0 | 0.8.1/16x16/categories/applications-development.png (18), 0.8.1/22x22/actions/go-top.png (20) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 0 | 0.8.1/16x16/actions/document-open.png | 2 | 0.8.90/16x16/places/folder-remote.png (14), 0.8.1/16x16/actions/folder-new.png (16) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 1 | 0.8.1/16x16/actions/document-save.png | 2 | 0.8.1/16x16/actions/document-save-as.png (12), 0.8.1/16x16/actions/bookmark-new.png (20) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 2 | 0.8.1/16x16/actions/document-save-as.png | 4 | 0.8.1/16x16/actions/document-save.png (12), 0.8.1/32x32/actions/format-justify-right.png (20) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 3 | 0.8.1/16x16/actions/document-properties.png | 2 | 0.8.1/22x22/actions/bookmark-new.png (16), 0.8.1/16x16/mimetypes/x-office-presentation.png (18) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 4 | 0.8.1/16x16/actions/system-log-out.png | 10 | 0.8.1/16x16/apps/preferences-desktop-font.png (18), 0.8.1/22x22/mimetypes/x-office-document-template.png (18) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 5 | 0.8.1/16x16/actions/folder-new.png | 0 | 0.8.1/16x16/places/user-home.png (12), 0.8.1/16x16/places/folder.png (14) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 6 | 0.8.1/16x16/apps/preferences-desktop-font.png | 0 | 0.8.1/32x32/actions/list-add.png (18), 0.8.1/32x32/devices/camera-video.png (18) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 7 | 0.8.1/16x16/places/user-trash.png | 0 | 0.8.1/16x16/status/user-trash-full.png (10), 0.8.1/32x32/actions/edit-find.png (18) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 8 | 0.8.1/16x16/devices/media-optical.png | 16 | 0.8.1/16x16/status/weather-clear-night.png (16), 0.8.1/16x16/actions/appointment-new.png (20) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 9 | 0.8.1/32x32/mimetypes/x-office-document-template.png | 18 | 0.8.1/32x32/actions/edit-copy.png (20), 0.8.1/16x16/actions/edit-select-all.png (20) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 10 | 0.8.1/32x32/devices/input-gaming.png | 16 | 0.8.1/32x32/emotes/face-monkey.png (16), 0.8.1/22x22/status/weather-few-clouds-night.png (16) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 11 | 0.8.1/32x32/actions/address-book-new.png | 16 | 0.8.1/16x16/devices/media-optical.png (16), 0.8.1/32x32/actions/edit-copy.png (18) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 12 | 0.8.1/16x16/apps/help-browser.png | 18 | 0.8.1/22x22/actions/document-save.png (20), 0.8.1/16x16/actions/media-playback-stop.png (20) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 13 | 0.8.1/16x16/devices/media-optical.png | 12 | 0.8.1/22x22/mimetypes/text-x-script.png (16), 0.8.1/16x16/status/weather-clear-night.png (16) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 14 | 0.8.1/16x16/categories/applications-development.png | 4 | 0.8.1/22x22/apps/internet-mail.png (14), 0.8.90/32x32/emotes/face-surprise.png (16) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 15 | 0.8.1/16x16/categories/preferences-system.png | 2 | 0.8.1/32x32/emotes/face-angel.png (18), 0.8.1/32x32/actions/address-book-new.png (22) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 16 | 0.8.1/16x16/devices/drive-optical.png | 0 | 0.8.1/16x16/devices/media-optical.png (16), 0.8.1/22x22/actions/format-justify-right.png (18) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 17 | 0.8.1/16x16/apps/help-browser.png | 2 | 0.8.1/16x16/actions/media-playback-stop.png (16), 0.8.1/22x22/actions/system-log-out.png (18) |
| `src/app/resources/toolbar-main_small_.bmp` | frame 18 | 0.8.1/16x16/status/dialog-information.png | 4 | 0.8.1/16x16/actions/go-previous.png (20), 0.8.1/22x22/actions/go-top.png (20) |
| `src/app/resources/toolbar-mini.bmp` | frame 0 | 0.8.1/16x16/actions/go-up.png | 0 | 0.8.1/16x16/actions/go-top.png (8), 0.8.1/32x32/actions/go-jump.png (18) |
| `src/app/resources/toolbar-mini.bmp` | frame 1 | 0.8.1/16x16/actions/list-add.png | 0 | 0.8.1/32x32/emotes/face-kiss.png (14), 0.8.1/16x16/actions/go-previous.png (16) |
| `src/app/resources/toolbar-mini.bmp` | frame 2 | 0.8.1/16x16/actions/list-add.png | 16 | 0.8.1/16x16/actions/list-remove.png (16), 0.8.1/22x22/actions/mail-mark-not-junk.png (18) |
| `src/app/resources/toolbar-mini.bmp` | frame 3 | 0.8.1/16x16/actions/list-remove.png | 4 | 0.8.1/32x32/actions/list-add.png (10), 0.8.1/16x16/devices/battery.png (14) |
| `src/app/resources/toolbar-mini.bmp` | frame 4 | 0.8.1/16x16/actions/folder-new.png | 0 | 0.8.1/16x16/places/user-home.png (12), 0.8.1/16x16/places/folder.png (14) |
| `src/app/resources/toolbar-mini.bmp` | frame 5 | 0.8.1/16x16/apps/preferences-desktop-font.png | 0 | 0.8.1/32x32/actions/list-add.png (18), 0.8.1/32x32/devices/camera-video.png (18) |
| `src/app/resources/toolbar-mini.bmp` | frame 6 | 0.8.1/16x16/actions/document-properties.png | 0 | 0.8.1/22x22/actions/bookmark-new.png (16), 0.8.1/16x16/mimetypes/x-office-presentation.png (18) |
| `src/app/resources/toolbar-mini_.bmp` | frame 0 | 0.8.1/16x16/actions/go-up.png | 4 | 0.8.1/16x16/actions/go-top.png (8), 0.8.1/16x16/apps/accessories-character-map.png (18) |
| `src/app/resources/toolbar-mini_.bmp` | frame 1 | 0.8.1/16x16/actions/list-add.png | 2 | 0.8.1/32x32/apps/accessories-character-map.png (14), 0.8.1/32x32/apps/internet-web-browser.png (16) |
| `src/app/resources/toolbar-mini_.bmp` | frame 2 | 0.8.1/16x16/actions/list-add.png | 16 | 0.8.1/16x16/actions/list-remove.png (16), 0.8.1/22x22/actions/mail-mark-not-junk.png (18) |
| `src/app/resources/toolbar-mini_.bmp` | frame 3 | 0.8.1/16x16/actions/list-remove.png | 2 | 0.8.1/32x32/actions/list-add.png (10), 0.8.1/16x16/devices/battery.png (14) |
| `src/app/resources/toolbar-mini_.bmp` | frame 4 | 0.8.1/16x16/actions/folder-new.png | 0 | 0.8.1/16x16/places/user-home.png (12), 0.8.1/16x16/places/folder.png (14) |
| `src/app/resources/toolbar-mini_.bmp` | frame 5 | 0.8.1/16x16/apps/preferences-desktop-font.png | 0 | 0.8.1/32x32/actions/list-add.png (18), 0.8.1/32x32/devices/camera-video.png (18) |
| `src/app/resources/toolbar-mini_.bmp` | frame 6 | 0.8.1/16x16/actions/document-properties.png | 0 | 0.8.1/22x22/actions/bookmark-new.png (16), 0.8.1/16x16/mimetypes/x-office-presentation.png (18) |
| `src/app/resources/toolbar-track.bmp` | frame 0 | 0.8.1/16x16/actions/document-save.png | 0 | 0.8.1/16x16/actions/document-save-as.png (12), 0.8.1/16x16/actions/bookmark-new.png (18) |
| `src/app/resources/toolbar-track.bmp` | frame 1 | 0.8.1/16x16/actions/system-search.png | 0 | 0.8.90/32x32/emotes/face-smile-big.png (14), 0.8.1/32x32/actions/process-stop.png (16) |
| `src/app/resources/toolbar-track.bmp` | frame 2 | 0.8.1/16x16/actions/edit-delete.png | 0 | 0.8.1/16x16/devices/audio-card.png (16), 0.8.1/16x16/status/network-wireless-encrypted.png (18) |
| `src/app/resources/toolbar-track_.bmp` | frame 0 | 0.8.1/16x16/actions/document-save.png | 2 | 0.8.1/16x16/actions/document-save-as.png (12), 0.8.1/16x16/actions/bookmark-new.png (20) |
| `src/app/resources/toolbar-track_.bmp` | frame 1 | 0.8.1/16x16/actions/system-search.png | 6 | 0.8.1/16x16/emblems/emblem-system.png (16), 0.8.1/16x16/emotes/face-monkey.png (16) |
| `src/app/resources/toolbar-track_.bmp` | frame 2 | 0.8.1/16x16/actions/edit-delete.png | 4 | 0.8.1/16x16/status/network-wireless-encrypted.png (16), 0.8.1/16x16/devices/audio-card.png (18) |
| `src/app/resources/wizard/icon-audio_disc.png` | image | 0.8.1/32x32/status/dialog-warning.png | 20 | 0.8.1/22x22/status/weather-few-clouds-night.png (20), 0.8.1/22x22/actions/list-remove.png (22) |
| `src/app/resources/wizard/icon-copy_disc.png` | image | 0.8.1/22x22/actions/process-stop.png | 18 | 0.8.1/32x32/actions/document-print-preview.png (20), 0.8.1/16x16/actions/go-up.png (20) |
| `src/app/resources/wizard/icon-data_disc.png` | image | 0.8.1/22x22/apps/internet-web-browser.png | 14 | 0.8.90/32x32/emotes/face-crying.png (18), 0.8.90/32x32/emotes/face-grin.png (18) |
| `src/app/resources/wizard/icon-read_disc.png` | image | 0.8.1/32x32/status/dialog-warning.png | 18 | 0.8.1/16x16/actions/address-book-new.png (20), 0.8.1/16x16/actions/media-eject.png (20) |
| `src/app/resources/wizard/icon-video_disc.png` | image | 0.8.1/22x22/actions/mail-mark-not-junk.png | 16 | 0.8.1/32x32/status/network-error.png (18), 0.8.1/16x16/actions/address-book-new.png (20) |
| `src/app/resources/wizard/icon-write_image.png` | image | 0.8.90/22x22/emotes/face-crying.png | 16 | 0.8.1/22x22/actions/process-stop.png (18), 0.8.1/16x16/devices/multimedia-player.png (18) |
| `src/shell/resources/icon-burn.bmp` | image | 0.8.1/16x16/devices/media-optical.png | 8 | 0.8.1/32x32/actions/bookmark-new.png (14), 0.8.1/16x16/apps/preferences-desktop-multimedia.png (16) |
| `src/tools/codectester/resources/icon-main.ico` | 32×32/4bpp | 0.8.90/16x16/actions/document-open.png | 20 | 0.8.1/16x16/actions/edit-copy.png (22), 0.8.1/16x16/actions/mail-mark-not-junk.png (22) |
| `src/tools/codectester/resources/icon-main.ico` | 16×16/4bpp | 0.8.90/16x16/actions/document-open.png | 20 | 0.8.1/16x16/actions/edit-copy.png (22), 0.8.1/16x16/actions/mail-mark-not-junk.png (22) |
| `src/tools/codectester/resources/icon-main.ico` | 48×48/8bpp | 0.8.1/32x32/actions/window-new.png | 10 | 0.8.1/16x16/apps/preferences-desktop-keyboard-shortcuts.png (14), 0.8.1/32x32/actions/document-save-as.png (20) |
| `src/tools/codectester/resources/icon-main.ico` | 32×32/8bpp | 0.8.90/16x16/actions/document-open.png | 22 | 0.8.1/16x16/apps/preferences-system-session.png (22), 0.8.1/16x16/places/folder-saved-search.png (22) |
| `src/tools/codectester/resources/icon-main.ico` | 16×16/8bpp | 0.8.1/16x16/places/folder-saved-search.png | 18 | 0.8.1/16x16/devices/input-keyboard.png (20), 0.8.90/16x16/actions/document-open.png (22) |
| `src/tools/codectester/resources/icon-main.ico` | 48×48/32bpp | 0.8.1/16x16/apps/preferences-system-session.png | 20 | 0.8.1/16x16/places/folder.png (20), 0.8.1/16x16/actions/bookmark-new.png (22) |
| `src/tools/codectester/resources/icon-main.ico` | 32×32/32bpp | 0.8.1/16x16/devices/input-keyboard.png | 16 | 0.8.90/16x16/actions/document-open.png (18), 0.8.1/32x32/mimetypes/x-office-spreadsheet-template.png (20) |
| `src/tools/codectester/resources/icon-main.ico` | 16×16/32bpp | 0.8.1/16x16/devices/input-keyboard.png | 20 | 0.8.1/16x16/places/folder-saved-search.png (20), 0.8.1/16x16/places/folder.png (20) |
| `src/tools/translationtool/resources/icon-main.ico` | 32×32/4bpp | 0.8.90/16x16/actions/document-open.png | 20 | 0.8.1/16x16/actions/edit-copy.png (22), 0.8.1/16x16/actions/mail-mark-not-junk.png (22) |
| `src/tools/translationtool/resources/icon-main.ico` | 16×16/4bpp | 0.8.90/16x16/actions/document-open.png | 20 | 0.8.1/16x16/actions/edit-copy.png (22), 0.8.1/16x16/actions/mail-mark-not-junk.png (22) |
| `src/tools/translationtool/resources/icon-main.ico` | 48×48/8bpp | 0.8.1/32x32/actions/window-new.png | 10 | 0.8.1/16x16/apps/preferences-desktop-keyboard-shortcuts.png (14), 0.8.1/32x32/actions/document-save-as.png (20) |
| `src/tools/translationtool/resources/icon-main.ico` | 32×32/8bpp | 0.8.90/16x16/actions/document-open.png | 22 | 0.8.1/16x16/apps/preferences-system-session.png (22), 0.8.1/16x16/places/folder-saved-search.png (22) |
| `src/tools/translationtool/resources/icon-main.ico` | 16×16/8bpp | 0.8.1/16x16/places/folder-saved-search.png | 18 | 0.8.1/16x16/devices/input-keyboard.png (20), 0.8.90/16x16/actions/document-open.png (22) |
| `src/tools/translationtool/resources/icon-main.ico` | 48×48/32bpp | 0.8.1/16x16/apps/preferences-system-session.png | 20 | 0.8.1/16x16/places/folder.png (20), 0.8.1/16x16/actions/bookmark-new.png (22) |
| `src/tools/translationtool/resources/icon-main.ico` | 32×32/32bpp | 0.8.1/16x16/devices/input-keyboard.png | 16 | 0.8.90/16x16/actions/document-open.png (18), 0.8.1/32x32/mimetypes/x-office-spreadsheet-template.png (20) |
| `src/tools/translationtool/resources/icon-main.ico` | 16×16/32bpp | 0.8.1/16x16/devices/input-keyboard.png | 20 | 0.8.1/16x16/places/folder-saved-search.png (20), 0.8.1/16x16/places/folder.png (20) |
