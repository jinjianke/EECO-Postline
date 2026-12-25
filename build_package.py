"""生成完整 Windows x64 运行文件夹和 ZIP，不覆盖之前的运行包。"""
import shutil
import argparse
import hashlib
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from init_db import initialize_database
from version import VERSION


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--release", action="store_true", help="生成正式版本命名的发布包")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    name = f"EECO-Postline-{VERSION}-windows-x64" if args.release else f"EECO-Postline-{VERSION}-{stamp}"
    output = root / "release" / name
    if output.exists() or output.with_suffix(".zip").exists():
        raise SystemExit(f"输出已存在，请保留原包并使用新版本号：{output}")
    work = root / "build" / stamp
    subprocess.run([
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--onedir", "--console", "--name", "EECO-Postline",
        "--distpath", str(output), "--workpath", str(work / "work"),
        "--specpath", str(work),
        "--add-data", f"{root / 'templates'};templates",
        "--add-data", f"{root / 'static'};static",
        str(root / "launcher.py"),
    ], cwd=root, check=True)
    package = output / "EECO-Postline"
    shutil.copy2(root / "start.bat", package)
    shutil.copy2(root / "DEPLOYMENT.md", package / "使用说明.md")
    shutil.copy2(root / "deepseek.example.json", package)
    for document in ("README.md", "RELEASE_NOTES.md"):
        shutil.copy2(root / document, package / document)
    initialize_database(package / "homework.db")
    archive = shutil.make_archive(str(output), "zip", root_dir=output)
    digest = hashlib.sha256(Path(archive).read_bytes()).hexdigest()
    Path(archive + ".sha256").write_text(f"{digest}  {Path(archive).name}\n", encoding="utf-8")
    print(f"运行目录：{package}")
    print(f"压缩包：{archive}")


if __name__ == "__main__":
    main()
