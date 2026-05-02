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

## 本地运行

```powershell
cd t:\tryingsthfun\camerawatermark\watermark\python_app
python -m pip install -r requirements.txt
python main.py
```

## 打包为可运行软件

```powershell
cd t:\tryingsthfun\camerawatermark\watermark\python_app
python build_release.py
```

打包完成后会生成：
- `release/CameraWatermarkStudio-win64.zip`
  - Windows 可运行软件包
- `release/CameraWatermarkStudio-source.zip`
  - 源码压缩包

## GitHub 下载方式

### 下载源码
- 方式 1：仓库主页点击 `Code -> Download ZIP`
- 方式 2：在 Release 页面使用 GitHub 自动生成的 `Source code (zip)`

### 下载软件包
- 前往 GitHub 的 `Releases` 页面
- 下载 `CameraWatermarkStudio-win64.zip`

## GitHub 发布流程

详细步骤见：
- [RELEASE_GUIDE.md](./RELEASE_GUIDE.md)

最简命令如下：

```powershell
cd t:\tryingsthfun\camerawatermark\watermark
git init -b main
git add .
git commit -m "feat: prepare desktop release package"
git remote add origin <你的 GitHub 仓库地址>
git push -u origin main
```

然后创建 GitHub Release，并上传：
- `release/CameraWatermarkStudio-win64.zip`

## 依赖
- `PyQt6`
- `Pillow`
- `PyInstaller`
