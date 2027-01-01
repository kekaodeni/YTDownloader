# Qt Quick 桌面界面与批量下载

本项目使用 Python、PySide6 和 Qt Quick。QML 管理显示与交互，Python 展示层负责状态，下载队列拥有任务生命周期，yt-dlp 和 FFmpeg 继续执行媒体处理。窗口保留 Windows 原生标题栏、缩放和贴靠。

## 修改界面时从哪里入手

| 要改的部分 | 入口 | 需要保持的行为 |
| --- | --- | --- |
| 色彩和排版 | `ui/quick_theme.py`、`UiColors.qml`、`UiMetrics.qml`、`UiText.qml` | 颜色按用途集中定义。系统主题、高对比度及多语言字体共享一套规则。 |
| 导航和切页 | `Main.qml`、`PageHost.qml`、`UiCategoryHost.qml` | 保留页面实例、滚动位置和选择。当前页可交互，退出页仅参与过渡。宽侧栏的设置和主题共用一行，各自响应点击和键盘焦点。 |
| 解析与编辑 | `MediaInputBar.qml`、`MediaResultHeader.qml`、`DownloadPanel.qml` | 链接和解析按钮共用同一操作区。下方固定一行，左侧是 Cookie 开关、设置和站点状态，右侧是解析进度。`cookieSummary` 只供展示，保留完整提示，只有确认登录才显示对勾。登录失效时，游客画质说明和状态使用同一警示色，空间不足时在框内换行。开关旁的齿轮是此处唯一的 Cookie 管理入口。长链接仅在失焦时省略显示。单条结果直接显示文件名和保存位置，F2 选中文件名，批量结果共用保存目录。 |
| 任务与历史 | `TaskQueueBar.qml`、`TaskCard.qml`、`HistoryView.qml`、`UiListRow.qml` | 历史记录单选和多选共用内缩圆角底色，多选时显示勾选框。行复用期间用任务 ID 核对身份，列表顺序变化时重新定位。 |
| 设置、工具箱与弹窗 | `SettingsView.qml`、`ToolboxView.qml`、共用的 `Ui*` 控件 | 沿用主窗口的间距、焦点、按钮、键盘和无障碍行为。 |

表中 Python 路径相对 `src/yt_downloader/`，QML 文件在其 `ui/qml/` 目录中。

### 控件与动效

- 下载按钮的位置由可用宽高和内容类型决定。宽窗单条视频和音频使用画质旁的按钮，底栏模式只跟随基础表单和可见视口。高级选项向下展开，滚动定位按实际新增高度补偿。
- 新的高频绑定使用 `ViewState.fields`。更新时向 `QQmlPropertyMap` 写入变化的字段，Python 调用方仍可用 `state` 读取快照。列表的单行变化走 `RowModel` 的增量信号。
- 切页使用 `OpacityAnimator`。只在动画期间打开页面层，收到反向导航先停止旧动画。隐藏的页面和设置分类保留上次的尺寸，重新显示时跟随当前视口。给这些容器加 `anchors.fill` 会让隐藏内容重新参与每一次窗口缩放。
- `MotionTokens.qml` 集中定义节奏和减少动效时的替代值。手动切换主题时，`UiThemeTransition` 用短暂的 GPU 图层保留旧画面，窗口不可见、软件渲染、高对比度或减少动效时直接应用。调色板按组切换，避免按色值反复刷新场景。
- `Thumbnail.qml` 将同一轮多次封面请求合并到下一次事件处理，再交给异步图像提供器。Qt 会对逻辑尺寸应用显示缩放。固定分配的封面用稳定的解码尺寸，避免在断点来回切换时重复解码。
- 图标的可编辑源文件在 `assets/icons/`。修改 SVG 后在仓库根目录运行 `.venv\Scripts\python.exe scripts\build_qt_icons.py` 并同时提交 `assets/ui-icons.rcc`。应用启动时只加载现成的资源包，无法注册时直接读取 SVG。

### 应用图标

- 侧栏、设置和通知读取 `assets/app-icon.png`。窗口、Windows 快捷方式及 PyInstaller 生成的主程序和更新助手使用 `assets/app.ico`。它们均来自同一张透明母版 `assets/app-icon-master.png`。
- 更新母版后，在根目录运行 `.venv\Scripts\python.exe scripts\generate_assets.py`。它生成 1024 像素 PNG 与包含 18 个尺寸的 ICO，并将对应的 16、32、48、128 像素图像同步到 `browser-extension/shared/icons`。只改图标时无需重建扩展清单或身份信息。
- `tests/test_app_icon.py` 在临时目录重新打包并比对像素。更换图标后还要重新生成 EXE，检查浅色、深色和实际 Windows 小图标。应用运行中不生成图标。

## 从选中列表到下载

1. `DownloadPresenter.requestDownload` 在表单有效时发出下载请求。`AppController.enqueue_collection` 记录解析结果的版本，并把条目、画质选择、字幕、目录等选项复制到 `CollectionPlan`。
2. 多条目使用 SQLite 仓库时，`DownloadQueueController.prepare_batch` 在工作线程准备请求，由 `HistoryRepository.upsert_many` 在一个事务内写入。写入失败会回滚。工作线程不访问窗口和 QML。
3. 准备阶段计入队列忙碌状态。取消发生在提交前时丢弃准备结果，提交后则校正本批仍为待处理的记录。只有准备成功的条目会进入队列。
4. Qt 主线程在 `group_insertions` 中一次插入任务行。队列按用户的原始顺序执行，并沿用单任务的并发上限、暂停、重试和终态逻辑。旧批次返回时先核对解析版本，避免误关新结果。
5. `ProgressEventCoalescer` 对每项任务只保留同阶段的最新值，重复通知约每 16 毫秒合并一次。阶段变化即时交付，暂停或结束时丢弃过时进度。这个窗口只控制进度消息，不限制动画刷新率。

## 回归入口

在新的 PowerShell 会话中，从仓库根目录运行以下离屏检查。测试包含临时数据库事务失败、晚到的取消、快速反向切页、输入法和快捷键、图标完整性以及列表复用。

```powershell
$env:PYTHONPATH = "src;.;tests"
$env:QT_QPA_PLATFORM = "offscreen"
$env:QT_QUICK_BACKEND = "software"
$env:QT_QPA_FONTDIR = Join-Path $env:WINDIR "Fonts"
.\.venv\Scripts\python.exe -m pytest tests/test_app_icon.py tests/test_collection_admission.py tests/test_qt_refresh.py tests/test_ui_motion.py tests/test_media_input_layout.py
.\.venv\Scripts\python.exe scripts/verify_desktop_matrix.py artifacts/desktop-check
```

布局验收要结合缩放、语言和明暗模式。测量动画时分开记录触发操作到首次提交的等待时间、后续帧间隔中位数和 P95。批量入队也要分别记录界面重新处理事件、列表插入与所有记录就绪的时间，避免将其中之一当成完整操作耗时。
