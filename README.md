# Camera Watermark Studio

一款基于 `PyQt6 + Pillow` 的桌面端相机水印工具，支持 EXIF 自动读取、字段筛选、签名导入、样式预设、自动中国色配色、批量导出与多种边框样式。

- English README: [README.en.md](./README.en.md)

## 功能概览
- 支持读取并筛选输出 `EXIF` 字段
- 支持自定义文字、文字签名与 `PNG` 透明签名
- 支持 `Simple / Polaroid / Film / Blur Fill` 多种边框样式
- 支持亮色 / 暗色主题
- 支持拖拽导入图片、预览区拖拽调整水印位置
- 支持自动匹配中国色背景，并提供 `Top3` 候选切换
- 支持批量导出与高级导出

## 适用场景
- 摄影作品导出时自动添加机身、镜头、参数和作者信息
- 社交媒体发图时统一边框风格和签名样式
- 为横图、竖图分别制作更协调的水印版式
- 批量处理同一组照片，保持视觉风格一致

## 环境要求
- 操作系统：`Windows` 优先，当前打包产物为 Windows 便携版
- Python：推荐 `Python 3.10+`
- 依赖：`PyQt6`、`Pillow`
- 建议显示环境：常规桌面分辨率即可，预览区支持缩放与拖拽定位

## 下载方式
### 下载源码
- 仓库主页点击 `Code -> Download ZIP`
- 或在 GitHub 页面直接克隆仓库

### 下载软件包
- 前往仓库的 `Releases` 页面
- 下载 `CameraWatermarkStudio-win64.zip`
- 解压后直接运行 `CameraWatermarkStudio.exe`

## 快速开始
### 方式 1：直接运行软件包
1. 下载 `CameraWatermarkStudio-win64.zip`
2. 解压到本地文件夹
3. 双击 `CameraWatermarkStudio.exe`

### 方式 2：从源码运行
```powershell
cd t:\tryingsthfun\camerawatermark\watermark\python_app
python -m pip install -r requirements.txt
python main.py
```

## 推荐工作流
1. 导入一张样例照片，先确定基础边框样式
2. 选择是否显示 `EXIF`，并勾选真正需要输出的字段
3. 添加作者名或导入 `PNG` 签名
4. 调整边框颜色、透明度和图文间距
5. 在预览区拖动水印到满意位置
6. 确认单张效果后，再执行批量导出

## 使用教程
### 1. 导入照片
- 点击 `打开照片`
- 或直接把 `JPG / JPEG / PNG / WEBP` 拖进窗口

### 2. 选择画面风格
- 在 `胶片风格` 中选择滤镜
- 在 `边框样式` 中选择 `Simple / Polaroid / Film / Blur Fill`
- 如果开启自动配色，可在 `Top3` 候选中直接点色块切换背景方案

### 3. 选择水印内容
- 勾选是否显示 `EXIF`
- 选择要输出的字段，如机型、镜头、焦距、光圈、快门、ISO
- 在 `自定义文字` 中补充作者名、地点或说明文字

### 4. 添加签名
- 可直接输入文字签名
- 也可导入透明背景 `PNG` 签名
- 本地签名库支持保存、切换和删除已导入签名

### 5. 调整排版
- 在 `边框调整` 中微调边框颜色、透明度、边框大小、比例和图文间距
- 在 `水印排版` 中调整字体、字号、对齐、竖图布局和偏移
- 也可以直接在预览区里鼠标拖拽水印位置

### 6. 导出结果
- 点击 `导出水印图` 输出当前单张图片
- 点击 `批量导出` 可对整个目录应用当前配置
- 使用 `高级导出` 可设置格式、质量、最长边和 EXIF 保留策略

## 样式与功能说明
### 边框样式
- `Simple`：极简干净，适合日常分享和轻量展示
- `Polaroid`：更偏胶片照片边框感，适合生活记录
- `Film`：更强调底片氛围，适合纪实、街拍和夜景
- `Blur Fill`：用原图模糊色块做背景，更适合竖图和社交平台封面感输出

### 自动配色
- 自动配色会根据图片主色和中国色色板推荐背景色
- 提供 `Top3` 候选，可直接点击色块快速切换
- 当背景较浅时，文字颜色会自动偏向深色，以保证可读性

### 签名与字体
- 支持文字签名与 `PNG` 签名同时参与排版
- 导入的 `PNG` 签名会自动裁掉空白边缘，并可保存到本地签名库
- 签名字体与 EXIF 字体可以分别设置，适合中英文混排

## 支持的内容
### 图片格式
- 导入支持：`JPG / JPEG / PNG / WEBP`
- 导出支持：当前配置中的常规图片导出与批量导出流程

### 本地数据
- 应用会在 `python_app/user_data/` 中保存本地签名库和部分界面状态
- 如果你准备重新打包或分享源码，通常不需要提交这个目录

## FAQ
### 为什么 EXIF 没有显示？
- 可能是原图本身没有 EXIF
- 也可能是对应字段没有勾选
- 如果需要，可在手动 EXIF 输入区补充内容覆盖显示

### 为什么 PNG 签名导入后看不到？
- 先确认图片本身不是纯透明
- 再检查签名缩放、透明度和偏移是否被调得过小或移出可视区域
- 可在 `PNG 调整` 中点击重置后重新观察

### 为什么拖动位置和最终导出不完全一致？
- 预览区会按窗口比例缩放显示，因此少量视觉误差是正常的
- 建议在最终导出前用目标图片再做一次微调确认

### 如何得到更协调的配色？
- 先确定边框样式，再使用自动配色
- 如果默认候选不够理想，可直接切换 `Top3` 色块
- 夜景、星空、冷暖混合场景通常更适合优先尝试第 2 或第 3 个候选

## 项目结构
- `python_app/`
  - 桌面端主程序
- `python_app/main.py`
  - 应用入口
- `python_app/gui.py`
  - PyQt6 图形界面
- `python_app/processor.py`
  - 图片渲染与边框排版
- `python_app/utils.py`
  - EXIF、字体、配色与辅助逻辑
- `python_app/fonts/`
  - 项目内置字体资源

## 打包

```powershell
cd t:\tryingsthfun\camerawatermark\watermark\python_app
python build_release.py
```

打包完成后会生成：
- `release/CameraWatermarkStudio-win64.zip`
  - Windows 可运行软件包
- `release/CameraWatermarkStudio-source.zip`
  - 源码压缩包

如果只是想使用软件，优先下载 `win64.zip` 即可；如果你想二次开发，再下载源码。

## 依赖
- `PyQt6`
- `Pillow`
- `PyInstaller`
