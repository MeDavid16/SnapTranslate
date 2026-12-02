# Publishing SnapTranslate on the Microsoft Store

You already have a Partner Center account from LAHotkey, so you don't need to sign up again.

## Step 1 – Reserve the name

Partner Center → **Apps and games** → **New product** → **MSIX or PWA app** → enter **SnapTranslate** → **Reserve product name**.

> Choose **MSIX or PWA app**, not "EXE or MSI app". The Store signs MSIX packages for free, and that removes the Windows security warnings.

If the name is taken, reserve something close, such as **SnapTranslate – Screen Translator**.

## Step 2 – Get the identity values and build the package

Open the app → **Product management** → **Product identity**. Copy these three values:

- `Package/Identity/Name`
- `Package/Identity/Publisher` (starts with `CN=`, the same as LAHotkey's)
- `Package/Properties/PublisherDisplayName`

Send them to Claude, or build the package yourself from this folder:

```
python build_msix.py --name "<Name>" --publisher "<Publisher>" --publisher-display-name "<PublisherDisplayName>" --exe ..\SnapTranslate.exe
```

The package appears in `out\SnapTranslate_2.2.0.0_x64.msix`.

## Step 3 – Start a submission

In the app's page, click **Start submission** and fill in each section.

### Pricing and availability
- **Markets:** all markets (or only the ones you want)
- **Visibility:** Public audience, discoverable
- **Pricing:** Free

### Properties
- **Category:** Productivity (subcategory, if asked: none). *Utilities & tools* also fits.
- **Privacy policy URL:** https://github.com/MeDavid16/SnapTranslate/blob/main/PRIVACY.md
- **Website:** https://github.com/MeDavid16/SnapTranslate
- **Support contact:** medavid16@hotmail.com
- **Product declarations:** leave the defaults.
- **System requirements:** Keyboard → *Required*; Mouse → *Required*; Internet → *Required* (for translation).

### Age ratings
Answer the questionnaire: it's a utility, with no violence, no purchases inside the app, and no location. When asked whether users can share content or communicate, answer **No**. It should come out **3+ / Everyone**.

### Packages
Drag in `out\SnapTranslate_2.2.0.0_x64.msix`. Device family: **Desktop** only.

### Store listings

The package lists six interface languages, so Partner Center may show six listing languages. Ready-to-paste text for each one is in **listing/LISTING-TEXT.md**. For each language, fill in:

- **Description:** the full description
- **What's new in this version:** the release note
- **Product features:** the feature lines, one per box
- **Screenshots:** at least 1, up to 10, PNG, 1366×768 or larger. You can reuse the same images for every language. Take them on your PC with **Win+Shift+S → Window** or **Full screen** mode, then paste into Paint and save as PNG. Good shots:
  1. A Japanese, Korean or Chinese web page with the English translation overlaid on part of it.
  2. The same idea the other way: an English page translated into Spanish or Chinese.
  3. The magnifier open over small translated text.
  4. The main SnapTranslate window with the File menu or 🌐 Language menu open.

  Close other windows and pick a clean page first; on your wide monitor, use Window mode so the image isn't extremely wide.
- **Store logos:** `listing/StoreLogo-300x300.png` for the 1:1 app tile icon
- **Short description** and **Search terms:** from the same file

If you'd rather publish in English only, remove the other languages under **Manage additional languages**. Store users will then see the English listing.

### Submission options → Notes for certification
Paste this:

```
SnapTranslate is a classic Win32 desktop app (Python, packaged with the Desktop Bridge).

How to test:
1. Launch SnapTranslate. Leave "From" on English and set "To" to Spanish.
2. Open any web page or Notepad with English text.
3. Press Ctrl+Alt+T (or click "Translate an area"), then drag a box around some text.
4. The Spanish translation appears on top of the original text. Press Esc to close it.

Translation needs an internet connection. Text recognition runs locally.
The global hotkeys are registered with RegisterHotKey. The app does not log keystrokes.
"Donate to author" opens a PayPal page in the browser; there are no purchases inside the app.
```

### If Microsoft asks why the app needs runFullTrust
Paste this answer:

```
SnapTranslate is a classic Win32 desktop application (Python/Tkinter, packaged with the Desktop Bridge), so it requires runFullTrust to run at all. It is not a UWP app.

It also needs full trust for its core function, which UWP APIs cannot provide:
1. Global hotkeys: it registers system-wide hotkeys (RegisterHotKey, default Ctrl+Alt+T) so the user can start a translation while any other app is in focus. Esc is registered only while a translation is on screen. It never records keystrokes.
2. Screen capture of a user-selected area: after the hotkey, the user drags a box and only that area is captured (GDI BitBlt). The image is processed in memory and discarded.
3. Local text recognition: it runs the bundled Tesseract OCR engine as a child process on the captured image.
4. Overlay windows: it draws the translation in borderless topmost windows exactly over the original text.

Only the recognized text is sent over HTTPS to a translation service (Google Translate, or MyMemory as a fallback). No screenshots, accounts, analytics or tracking.
Privacy policy: https://github.com/MeDavid16/SnapTranslate/blob/main/PRIVACY.md
```

Then click **Submit to the Store**. Microsoft's review usually takes 1 to 3 business days.

## Good to know

- **Start with Windows:** in the Store version, this menu item opens Windows' *Startup apps* page, where you switch SnapTranslate on. Store apps can't turn it on by themselves.
- **Settings:** the Store version keeps its own settings, so choose your languages and hotkeys again after installing it.
- **Updates:** to publish a new version, raise the version number (for example `--version 2.3.0.0`), rebuild the package and start a new submission.
- **If the package is rejected as invalid:** run `build_msix_official.ps1` on your PC. It builds the same package with Microsoft's own MakeAppx tool (it needs the Windows SDK).
