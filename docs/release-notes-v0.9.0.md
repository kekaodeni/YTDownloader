## What's new in v0.9.0

- **Set up a download in one place.** The link, cookie controls and parsing progress now share one panel. Long links shorten on screen when you leave the field. Click back in to edit the full address.
- **Name the file right away.** Single downloads show the file name and destination by default. Press F2 to rename the file. On wider windows, **Start download** stays beside the quality selector as you expand Advanced options.
- **Check sign-in status at a glance.** Only a confirmed session gets a check mark. If Bilibili falls back to guest access, the warning explains that some qualities may be unavailable. Use the gear beside the cookie switch to manage your sources.
- **Choose from available Douyin video qualities.** When needed, the app can query the player in a temporary Edge or Chrome session using matching Douyin cookies if enabled. It flags a share-only version that may carry a watermark. Missing video details no longer trigger a false sign-out warning.
- **Save Douyin photo posts.** Paste a short link, a `/note/` or `/video/` address, or a Douyin share message with a single short link. A single photo saves as an image. Albums save as a ZIP in post order. Photo downloads exclude background music.
- **Manage a busy queue.** See combined download speed in the queue header. Batch actions appear in the same space when you select tasks. Press Esc to leave selection mode. History uses the same highlight for single and multiple selections.
- **Keep working while a playlist is queued.** The app prepares batches in the background, groups database writes and combines frequent progress updates. Long lists reuse rows as you scroll.
- **Switch themes from the sidebar.** The app and browser extension share a new icon. Light and dark themes now use consistent typography, spacing and controls across Downloads, History, Toolbox and Settings.

## Install or upgrade

Download [YTDownloader-0.9.0-win64.zip](https://github.com/kekaodeni/YTDownloader/releases/download/v0.9.0/YTDownloader-0.9.0-win64.zip), extract the entire archive into a new folder and run `YTDownloader.exe`. Windows 11 x64 is supported. Existing settings and history stay in your local app data. If you move the app, repair the browser connection and reload the extension.

The ZIP includes yt-dlp, Deno and FFmpeg. Icaros is optional. The app verifies signed update manifests. Windows may show an unknown publisher prompt because the executables do not carry an Authenticode signature.

<details>
<summary><strong>简体中文</strong></summary>

## v0.9.0 更新内容

- **链接和解析状态集中显示。** Cookie 开关、登录状态和解析进度固定在链接框内。长链接在移开焦点后自动省略，点回输入框即可编辑完整地址。
- **解析后直接修改文件名。** 单条下载默认展开文件名和保存位置，按 F2 即可重命名。窗口较宽时，展开或收起高级选项，「开始下载」始终留在画质选择框旁。
- **登录状态更清楚。** 只有确认登录后才显示对勾。B 站登录失效且已按游客权限解析时，会用红字提示画质可能受限。点击 Cookie 开关旁的齿轮即可管理来源。
- **抖音视频可选更多画质。** 需要时，软件会通过临时 Edge 或 Chrome 会话查询播放器实际提供的档位。开启 Cookie 后，查询可使用所选来源中匹配的抖音 Cookie。仅获取到分享页版本时会提示可能带有水印。缺少视频详情时不再误报登录失效。
- **支持保存抖音图文作品。** 可粘贴短链接、`/note/` 或 `/video/` 地址，也可直接粘贴只含一条短链接的抖音分享文案。单图直接保存为图片，多图按作品顺序打包为 ZIP。图文下载不含背景音乐。
- **多任务管理更简洁。** 下载任务标题栏显示总速度，进入多选时原位显示批量操作，按 Esc 即可退出。历史记录单选和多选使用统一的高亮样式。
- **批量添加时减少界面等待。** 播放列表在后台准备，任务记录批量写入。软件会合并频繁的进度更新，滚动长列表时复用已有行。
- **侧栏可直接切换深浅色。** 桌面应用和浏览器扩展换用新图标。下载、历史记录、工具箱和设置统一了字体、间距与控件样式。

## 安装或升级

下载 [YTDownloader-0.9.0-win64.zip](https://github.com/kekaodeni/YTDownloader/releases/download/v0.9.0/YTDownloader-0.9.0-win64.zip)，完整解压到新目录，运行 `YTDownloader.exe`。支持 Windows 11 x64。已有设置和历史记录保存在本地应用数据目录。移动程序后，请修复浏览器连接并重新加载扩展。

压缩包内含 yt-dlp、Deno 和 FFmpeg。Icaros 为可选组件。应用会验证更新清单的签名。可执行文件未使用 Authenticode 签名，Windows 可能提示发布者未知。

</details>
