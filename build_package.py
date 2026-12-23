"""生成完整 Windows x64 运行文件夹和 ZIP，不覆盖之前的运行包。"""
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from init_db import initialize_database


def main():
    root = Path(__file__).resolve().parent
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    output = root / "release" / f"EECO-Postline-{stamp}"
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
    initialize_database(package / "homework.db")
    archive = shutil.make_archive(str(output), "zip", root_dir=output)
    print(f"运行目录：{package}")
    print(f"压缩包：{archive}")


if __name__ == "__main__":
    main()
