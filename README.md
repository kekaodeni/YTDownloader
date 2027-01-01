# YTDownloader

<img src="assets/app-icon.png" alt="YTDownloader" align="right" width="72">

**Download videos, audio, covers and subtitles on Windows 11.**

**[Download for Windows x64 · v0.9.0](https://github.com/kekaodeni/YTDownloader/releases/download/v0.9.0/YTDownloader-0.9.0-win64.zip)** · [简体中文](README.zh-CN.md) · [Release notes and checksums](https://github.com/kekaodeni/YTDownloader/releases/tag/v0.9.0) · [All releases](https://github.com/kekaodeni/YTDownloader/releases)

Preview the available formats, pick individual episodes or save a clip. YTDownloader brings [yt-dlp](https://github.com/yt-dlp/yt-dlp) and FFmpeg together in a desktop app with light and dark themes and ten interface languages.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/v0.9.0-en-US-dark.png">
  <img src="docs/images/v0.9.0-en-US-light.png" alt="YTDownloader showing a sample video, format choices and the download queue" width="1000">
</picture>

**New in v0.9.0** · Check sign-in status beside the link, edit the file name directly and see combined download speed above the queue. Playlists now queue in the background. You can also save Douyin photo posts and switch themes from the sidebar.

## Get started

1. Extract the **entire** Windows x64 ZIP into a writable folder. Launch `YTDownloader.exe`. Python, yt-dlp, Deno, FFmpeg and ffprobe are included.
2. Press **Ctrl+L**, paste a video, playlist or collection URL and click **Parse**. Select the items, format, quality and available subtitles.
3. Choose the destination. For a single download, press **F2** to edit the file name. Use **Advanced options** for clips and post-processing, then click **Start download**.
4. Right-click a task for available actions. Use the checklist above the queue for batch actions and **Esc** to leave selection mode. Press **Ctrl+F** in History to find a previous download.

The portable app stores settings and history in your Windows account’s local app data. When upgrading manually, close the app and extract the new version into a separate folder. The executables do not carry a Windows Authenticode signature, so Windows may show an unknown publisher prompt.

## What you can do

| Task | Options |
| --- | --- |
| Save media | Video with audio, video only, or audio in its original format, M4A, MP3, Opus or FLAC. Save frequently used settings as presets. |
| Pick episodes | Preview up to 1,000 entries, select individual items, filter by download status and set batch quality preferences. |
| Save extras | Choose the cover, subtitles or both in **Toolbox → Covers & subtitles**. No video download is required. Subtitle options include manual or automatic tracks, SRT, VTT and embedding when available. |
| Manage the queue | Pause, resume, retry or cancel downloads. Newest tasks stay first. Remove finished cards without deleting files or history. Windows notifications are optional. |
| Avoid duplicates | The download archive checks whether the recorded file still exists. Moving, renaming or deleting the file lets you download again. Clearing history keeps both files and the archive. |
| Finish a file | Embed artwork, metadata and chapters, remux to a different container or mark segments using SponsorBlock. Stream-copy cuts can land near keyframes. Availability depends on the source and output format. |

### App and engine updates

Check for app updates in **Settings → About & updates**. YTDownloader checks the Ed25519 signature on the update manifest and verifies the ZIP before installation. It can roll back if the new app fails its startup check.

In **Settings → Tools and diagnostics**, manage yt-dlp independently. Choose Stable or Nightly, select and lock a version, or return to the bundled engine. Changes take effect on the next launch. The app checks the paired yt-dlp and EJS packages before activation.

### MKV covers in File Explorer

After you choose a video frame in History, the app checks whether File Explorer shows it. If Windows cannot display the embedded MKV cover, you can postpone setup and keep using the file. Open **Settings → Tools and diagnostics → File Explorer cover support** later.

- **Check status** tests a local sample without editing your videos.
- **Install and enable** downloads the optional third-party [Icaros 3.3.6](https://github.com/Xanashi/Icaros/releases/tag/v3.3.6) package after confirmation. Review its [license](licenses/Icaros-3.3.6.txt). Installation verifies the files, requires Windows administrator approval and registers the thumbnail provider in Program Files.
- **Repair setup** reuses an existing installation. The app saves your previous settings before enabling embedded artwork for MKV files in your account. If verification fails, it reverts those changes. Your default player, property handler and Windows block list stay unchanged.
- **Restore previous settings** reverses the user preferences managed by YTDownloader and keeps the installed component and embedded artwork. Restore before removing the portable folder if you no longer want the integration.

### Send a link from your browser

Keep `YTDownloaderBridge.exe` and `BrowserExtensions` alongside the app. Under **Toolbox → Browser extension**, choose a browser and follow the installation guide.

- **Chrome and Edge** — Enable developer mode at `chrome://extensions` or `edge://extensions`. Load the matching unpacked folder under `BrowserExtensions`.
- **Firefox** — Open `about:debugging` → **This Firefox** and temporarily load `BrowserExtensions/Firefox/manifest.json`. Reload it after restarting Firefox. The extension is not distributed through a browser store.

The extension sends only the HTTP(S) URL you select through local Native Messaging. The app parses it and waits for your download choices. After moving the portable folder, repair the connection and reload the extension from the new path. [Browser setup details](browser-extension/README.md)

### Accounts and privacy

If a site requires sign-in, use the gear beside **Use cookies** to choose a browser or `cookies.txt` source. Enable cookies before parsing. Only a confirmed sign-in gets a check mark. If Bilibili falls back to guest access, a warning explains that some qualities may be unavailable.

Settings store source references and site matching rules. Keep your cookies, browser profile and sensitive logs private. The extension does not read cookies or send browsing history. [Third-party notices](THIRD_PARTY_NOTICES.md)

## Site support

YTDownloader includes additional support for YouTube videos and playlists, Bilibili episodes and collections, X videos, Douyin links, Huya VOD and SOOP / AfreecaTV. Other sites depend on the installed yt-dlp extractor. Access can vary with account permissions, region, DRM, network conditions and site changes.

### Douyin videos and photos

- **Copy a link to one post.** Use **Share → Copy link**. Short links, `/video/`, `/note/` and pages with a single `modal_id` on supported routes can identify a post. The recommendation feed alone cannot.
- **Video quality** depends on what Douyin returns. The app may query the player in a temporary Edge or Chrome session. With cookies enabled, it can use matching Douyin cookies from your selected source, including Firefox. A share-only version may carry a watermark. If the selected player quality becomes unavailable, parse again to choose another.
- **Photo posts** save as a single image or a ZIP containing the photos in post order. Background music is excluded.

Save only content you have permission to use. This project is independent of the supported sites.

**Interface languages** · English, 简体中文, 繁體中文, 日本語, 한국어, Русский, Español, Português, Tiếng Việt, ไทย

## Development

Use Windows 11 x64 and Python 3.12 or later.

```powershell
git clone https://github.com/kekaodeni/YTDownloader.git
cd YTDownloader
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install -e .
.\scripts\prepare_tools.ps1
.\.venv\Scripts\python.exe -m yt_downloader
```

Run the tests and make a local validation build with the following commands.

```powershell
.\.venv\Scripts\python.exe -m pytest
.\scripts\build.ps1 -ValidationOnly
```

The preparation script checks the pinned [tool hashes](tools.lock.json). Production updates use a separate acceptance and signing process. Keep personal data and credentials out of the repository.

## License

[MIT](LICENSE) · [Third-party components](THIRD_PARTY_NOTICES.md) · [FFmpeg source and license](licenses/FFMPEG-SOURCE.txt)
