# GitHub 发布指南

## 目标
- 仓库提供源码下载
- Release 提供 Windows 可运行软件包下载

## 已准备好的文件
- `python_app/build_release.py`
  - 一键生成软件包和源码包
- `release/CameraWatermarkStudio-win64.zip`
  - Windows 便携版软件包
- `release/CameraWatermarkStudio-source.zip`
  - 源码打包结果

## 本地打包命令

```powershell
cd t:\tryingsthfun\camerawatermark\watermark\python_app
python build_release.py
```

## GitHub 推荐发布方式

### 1. 源码下载
- 用户可以直接通过 GitHub 仓库页面下载：
  - `Code -> Download ZIP`
- GitHub 也会自动生成源码压缩包：
  - `Source code (zip)`
  - `Source code (tar.gz)`

### 2. 软件包下载
- 在 GitHub Releases 上传：
  - `release/CameraWatermarkStudio-win64.zip`
- 发布后，用户可直接在 Releases 页面下载软件包，无需安装 Python。

## 首次上传仓库

```powershell
cd t:\tryingsthfun\camerawatermark\watermark
git init -b main
git add .
git commit -m "feat: prepare desktop release package"
git remote add origin <你的 GitHub 仓库地址>
git push -u origin main
```

## 发布一个版本

```powershell
cd t:\tryingsthfun\camerawatermark\watermark\python_app
python build_release.py
```

- 然后到 GitHub 仓库页面创建一个 Release
- Tag 例如：`v0.1.0`
- 上传：
  - `release/CameraWatermarkStudio-win64.zip`

## 建议的下载说明文案
- 下载源码：前往仓库主页，点击 `Code -> Download ZIP`
- 下载软件：前往 `Releases` 页面，下载 `CameraWatermarkStudio-win64.zip`
