import shutil
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


APP_DIR = Path(__file__).resolve().parent
REPO_ROOT = APP_DIR.parent
RELEASE_DIR = REPO_ROOT / "release"
BUILD_DIR = RELEASE_DIR / "build"
DIST_DIR = RELEASE_DIR / "dist"
PORTABLE_DIR = RELEASE_DIR / "CameraWatermarkStudio-win64"
PORTABLE_ZIP = RELEASE_DIR / "CameraWatermarkStudio-win64.zip"
SOURCE_ZIP = RELEASE_DIR / "CameraWatermarkStudio-source.zip"
APP_NAME = "CameraWatermarkStudio"

SOURCE_EXCLUDE_PARTS = {
    ".git",
    ".idea",
    ".vscode",
    "node_modules",
    "release",
    "__pycache__",
}
SOURCE_EXCLUDE_FILES = {
    ".DS_Store",
}


def run_command(command, cwd):
    print(f"[run] {' '.join(command)}")
    subprocess.run(command, cwd=str(cwd), check=True)


def reset_release_dirs():
    for path in (BUILD_DIR, DIST_DIR, PORTABLE_DIR):
        if path.exists():
            shutil.rmtree(path)
    RELEASE_DIR.mkdir(parents=True, exist_ok=True)
    for archive in (PORTABLE_ZIP, SOURCE_ZIP):
        if archive.exists():
            archive.unlink()


def build_executable():
    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--name",
        APP_NAME,
        "--distpath",
        str(DIST_DIR),
        "--workpath",
        str(BUILD_DIR),
        "--specpath",
        str(RELEASE_DIR),
        "--add-data",
        f"{APP_DIR / 'fonts'};fonts",
        "--add-data",
        f"{APP_DIR / 'zhongguose_colors.json'};.",
        str(APP_DIR / "main.py"),
    ]
    run_command(command, APP_DIR)


def prepare_portable_package():
    built_app_dir = DIST_DIR / APP_NAME
    if not built_app_dir.exists():
        raise FileNotFoundError(f"未找到打包结果：{built_app_dir}")
    shutil.copytree(built_app_dir, PORTABLE_DIR)
    readme_path = PORTABLE_DIR / "README-运行说明.txt"
    readme_path.write_text(
        "\n".join(
            [
                "Camera Watermark Studio 可运行包",
                "",
                "运行方式：",
                f"1. 双击 {APP_NAME}.exe",
                "2. 首次运行会在程序目录下创建 user_data 用于保存签名库和本地状态",
                "",
                "说明：",
                "- 这是便携版，无需安装",
                "- 如被系统拦截，请选择“仍要运行”",
                "- 建议将整个文件夹解压后再运行，不要直接在压缩包内启动",
            ]
        ),
        encoding="utf-8",
    )


def zip_directory(source_dir, archive_path, root_in_zip):
    with ZipFile(archive_path, "w", compression=ZIP_DEFLATED) as archive:
        for file_path in sorted(source_dir.rglob("*")):
            if file_path.is_dir():
                continue
            relative = file_path.relative_to(source_dir)
            archive.write(file_path, Path(root_in_zip) / relative)


def build_portable_zip():
    zip_directory(PORTABLE_DIR, PORTABLE_ZIP, PORTABLE_DIR.name)


def should_include_in_source(path):
    relative = path.relative_to(REPO_ROOT)
    if any(part in SOURCE_EXCLUDE_PARTS for part in relative.parts):
        return False
    if path.name in SOURCE_EXCLUDE_FILES:
        return False
    if path.suffix in {".pyc", ".pyo", ".pyd"}:
        return False
    return True


def build_source_zip():
    with ZipFile(SOURCE_ZIP, "w", compression=ZIP_DEFLATED) as archive:
        for path in sorted(REPO_ROOT.rglob("*")):
            if path.is_dir() or not should_include_in_source(path):
                continue
            archive.write(path, Path(REPO_ROOT.name) / path.relative_to(REPO_ROOT))


def main():
    reset_release_dirs()
    build_executable()
    prepare_portable_package()
    build_portable_zip()
    build_source_zip()
    print("")
    print("发布完成：")
    print(f"- 软件包：{PORTABLE_ZIP}")
    print(f"- 源码包：{SOURCE_ZIP}")


if __name__ == "__main__":
    main()
