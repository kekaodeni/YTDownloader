## What's new in v0.8.0

- **Update yt-dlp separately.** Choose Stable or Nightly, pin a version or switch back to the bundled engine in Settings → Tools and diagnostics. The app verifies the matching EJS package and applies changes on the next launch.
- **Keep downloads in order.** The newest task stays first even when paused. Right-click anywhere on a card for available actions, or remove several finished cards at once while keeping the files and history.
- **Find downloads faster.** Press Ctrl+F in History to search by title, file name, site, playlist, quality or date. Combine terms with spaces. Bulk actions apply to eligible results in the current view.
- **See thumbnails as downloads finish.** History now loads previews for newly completed videos, including posts from X, without an app restart.
- **Save covers and subtitles together.** Select one or both in Toolbox and save them to the same folder without downloading the video.
- **Check MKV covers in File Explorer.** After embedding a frame, YTDownloader checks the thumbnail Windows returns. Optional Icaros 3.3.6 support is downloaded only with your approval. Installation requires administrator permission. You can check, repair or restore your account’s settings without changing the default player.
- **See clearer status messages.** Bilibili login warnings now distinguish guest access from successful parsing. Cookie alerts distinguish expired sessions from read and decryption errors and offer the next step for each. Update checks can use the official release index when GitHub limits API requests.
- **Enjoy a steadier interface.** Settings and Toolbox use tabs. Menus, dropdowns, focus outlines, the first download transition and the exit prompt for unfinished tasks have been refined.

## Install or upgrade

Download [YTDownloader-0.8.0-win64.zip](https://github.com/kekaodeni/YTDownloader/releases/download/v0.8.0/YTDownloader-0.8.0-win64.zip), extract the entire archive into a new folder and run `YTDownloader.exe`. Windows 11 x64 is supported. Existing settings and history stay in your local app data. If you move the app, repair the browser connection and reload the extension.

The ZIP includes yt-dlp, Deno and FFmpeg. Icaros is optional. The app verifies signed update manifests. Windows may show an unknown publisher prompt because the executables do not carry an Authenticode signature.

<details>
<summary><strong>简体中文</strong></summary>

## v0.8.0 更新内容

- **独立更新 yt-dlp。** 在「设置 → 工具与诊断」选择稳定版或每日构建版，锁定指定版本，或恢复内置引擎。软件会校验配套的 EJS 组件，重启后生效。
- **下载任务保持创建时间倒序。** 暂停后最新任务仍在最前面。右键点击任务卡任意位置即可查看可用操作，也可以批量移除已结束的任务卡，保留文件和历史记录。
- **更快找到下载记录。** 在历史记录按 Ctrl+F，可按标题、文件名、站点、播放列表、画质或日期搜索。多个关键词用空格分隔。批量操作只影响当前视图中符合条件的结果。
- **下载完成后自动显示封面。** 修复了 X 等网站的视频下载完成后，历史记录里的封面需要重启软件才会显示的问题。
- **封面与字幕一起保存。** 在工具箱中单选或同时勾选两项，保存到同一目录，无需下载视频。
- **验证资源管理器中的 MKV 封面。** 写入视频帧后，软件会检查 Windows 实际返回的缩略图。可选的 Icaros 3.3.6 仅在你确认后下载，安装需要管理员授权。可检查、修复或恢复当前账户的设置，默认播放器保持不变。
- **登录和更新提示更清楚。** B 站登录失效时会明确提示游客权限，避免将解析成功误认为登录成功。Cookie 提示会区分登录失效、读取失败和解密失败，并给出相应的处理建议。GitHub API 限流时可通过官方发布列表继续检查更新。
- **界面与动效更平稳。** 设置和工具箱改用页签导航，优化菜单、下拉列表、输入框焦点、首次下载时的收起动画，以及有未完成任务时的退出提示。

## 安装或升级

下载 [YTDownloader-0.8.0-win64.zip](https://github.com/kekaodeni/YTDownloader/releases/download/v0.8.0/YTDownloader-0.8.0-win64.zip)，完整解压到新目录，运行 `YTDownloader.exe`。支持 Windows 11 x64。已有设置和历史记录保存在本地应用数据目录。移动程序后，请修复浏览器连接并重新加载扩展。

压缩包内含 yt-dlp、Deno 和 FFmpeg。Icaros 为可选组件。应用会验证更新清单的签名。可执行文件未使用 Authenticode 签名，Windows 可能提示发布者未知。

</details>
