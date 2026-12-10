#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ساخت بستهٔ پرتیبل ویندوز (بدون نیاز به پایتون/پای‌چارم روی سیستم مقصد).

ساختار بسته:
  LabelVoice-Samane-Portable/
    START-SAMANE.bat            ← فقط همین اجرا می‌شود
    README-PORTABLE-fa.txt
    runtime/python/             ← پایتون embeddable رسمی 3.11 + ویل‌های win_amd64
    server/app/                 ← کد FastAPI
    server/static/              ← فرانت React بیلدشده (شامل موتور OCR مرورگر)
    data/                       ← دیتابیس SQLite و تصاویر (در اولین اجرا ساخته می‌شود)

خروجی: release-assets/LabelVoice-Samane-Portable-v4.0.0-win64.zip
"""
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

VERSION = "4.0.0"
PY_EMBED_URL = "https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip"
SAMANE = Path("/home/z/my-project/LabelVoice/samane")
WORK = Path("/home/z/my-project/release-assets/build_samane")
OUT_DIR = Path("/home/z/my-project/release-assets")
DOWNLOAD_DIR = Path("/home/z/my-project/download")
PKG_NAME = "LabelVoice-Samane-Portable"
PKG = WORK / PKG_NAME

BAT = r"""@echo off
chcp 65001 >nul
title LabelVoice Samane v{ver}
cd /d "%~dp0"
set "PY=%~dp0runtime\python\python.exe"
set PYTHONIOENCODING=utf-8
if not exist "%PY%" (
  echo [KHATA] Runtime najas yaft nashod - paket raa kamel extract konid.
  echo [خطا] پوشه runtime پیدا نشد - بسته را کامل استخراج کنید و دوباره اجرا کنید.
  pause
  exit /b 1
)
echo Samane LabelVoice dar hale rah-andazi... (panjere browser khodkar baz mishavad)
echo در حال راه‌اندازی سامانه... مرورگر به‌صورت خودکار باز می‌شود.
"%PY%" "%~dp0server\run.py"
echo.
echo Server stopped. / سرور متوقف شد.
pause
"""

RUN_PY = '''"""اجرای سرور نسخهٔ پرتیبل — همه مسیرها نسبی به پوشه بسته."""
import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVER = Path(__file__).resolve().parent
os.environ["SAMANE_DATA"] = str(ROOT / "data")
os.environ["SAMANE_DB"] = str(ROOT / "data" / "samane.db")
os.environ["SAMANE_UPLOAD"] = str(ROOT / "data" / "uploads")
os.environ["SAMANE_STATIC"] = str(SERVER / "static")
sys.path.insert(0, str(SERVER))


def _free_port(start=8800):
    for port in range(start, start + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return start


PORT = _free_port()
URL = f"http://127.0.0.1:{PORT}"


def _open_browser():
    time.sleep(2.0)
    try:
        webbrowser.open(URL)
    except Exception:
        pass


threading.Thread(target=_open_browser, daemon=True).start()

print("=" * 62)
print("LabelVoice — Samane Modiriat Daroo va Nose v{ver} (Portable)")
print("سامانه مدیریت دارو و نسخه — نسخه پرتیبل v{ver}")
print("Address / آدرس:", URL)
print("Login / ورود اولیه: admin / admin123")
print("  (پزشک: doctor/doctor123 — داروخانه: pharmacy/pharmacy123 — بیمار: patient/patient123)")
print("Data / دیتابیس:", os.environ["SAMANE_DB"])
print("Exit / خروج: این پنجره را ببندید")
print("=" * 62)

import uvicorn  # noqa: E402
from app.main import app  # noqa: E402

uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
'''

PORTABLE_README = """LabelVoice — سامانه مدیریت دارو و نسخه (نسخه پرتیبل ویندوز v{ver})
====================================================================

اجرای سامانه (بدون نیاز به نصب پایتون، پای‌چارم یا هر چیز دیگری):
  1) کل پوشه را از حالت فشرده خارج کنید (Extract) — مثلا در D:\\LabelVoice
     (روی مسیر فارسی/فاصله‌دار هم کار می‌کند، اما مسیر ساده بهتر است)
  2) فایل START-SAMANE.bat را دوبار کلیک کنید.
  3) مرورگر خودکار باز می‌شود (یا آدرس نمایش‌داده‌شده را در مرورگر باز کنید).
  4) ورود اولیه:  admin / admin123
     پزشک: doctor / doctor123 — داروخانه: pharmacy / pharmacy123 — بیمار: patient / patient123
     (برای امنیت، گذرواژه‌ها را از منوی کاربران تغییر دهید)

بستن سامانه: پنجره سیاه برنامه را ببندید.

دیتابیس و داده‌ها: پوشه data کنار برنامه (فایل samane.db) — پشتیبان‌گیری = کپی همین پوشه.
حذف داده‌ها و شروع از نو: پوشه data را حذف کنید؛ در اجرای بعدی دوباره ساخته می‌شود.

OCR (خواندن متن نسخه و جعبه دارو): کاملاً آفلاین و داخل مرورگر انجام می‌شود
(موتور tesseract.js با زبان فارسی+انگلیسی داخل بسته هست). برای نتیجه بهتر:
عکس واضح، صاف و بدون سایه با متن بزرگ بگیرید؛ متن خوانده‌شده قبل از ثبت قابل ویرایش است.

پورت: پیش‌فرض 8800؛ اگر اشغال باشد به‌طور خودکار پورت بعدی انتخاب و نمایش داده می‌شود.

⚠ این سامانه ابزار مدیریت و اطلاع‌رسانی است؛ تشخیص پزشکی، تجویز یا توصیه درمانی نیست.
"""

PTH = "python311.zip\n.\nLib\\site-packages\nimport site\n"


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"download: {url}")
    urllib.request.urlretrieve(url, dest)


def download_wheels(dest: Path) -> None:
    """ویل‌های win_amd64 برای cp311 — شامل وابستگی‌ها."""
    dest.mkdir(parents=True, exist_ok=True)
    req = dest / "requirements-win.txt"
    base = (SAMANE / "backend" / "requirements.txt").read_text()
    # markerهایی که با سیستم لینوکس ارزیابی می‌شوند را صریح اضافه کن (مثل colorama در ویندوز)
    req.write_text(base + "colorama>=0.4.6\n")
    cmd = [
        sys.executable, "-m", "pip", "download",
        "-r", str(req),
        "--platform", "win_amd64",
        "--python-version", "3.11",
        "--implementation", "cp",
        "--abi", "cp311",
        "--only-binary=:all:",
        "-d", str(dest),
    ]
    print("pip download:", " ".join(cmd))
    subprocess.run(cmd, check=True)


def extract_wheels(wheels_dir: Path, site_packages: Path) -> int:
    site_packages.mkdir(parents=True, exist_ok=True)
    count = 0
    for whl in sorted(wheels_dir.glob("*.whl")):
        with zipfile.ZipFile(whl) as z:
            z.extractall(site_packages)
        count += 1
        # پوشه‌های .data را به ریشه برگردان
        for data_dir in site_packages.glob("*.data"):
            for sub in data_dir.iterdir():
                if sub.name in ("purelib", "platlib"):
                    for item in sub.iterdir():
                        target = site_packages / item.name
                        if target.exists():
                            continue
                        shutil.move(str(item), str(target))
            shutil.rmtree(data_dir)
    return count


def build_frontend() -> None:
    """اگر dist فرانت نبود، با npm بساز (روی سیستم سازنده؛ نه سیستم مقصد)."""
    dist = SAMANE / "frontend" / "dist"
    if (dist / "index.html").exists():
        return
    fe = SAMANE / "frontend"
    if not (fe / "node_modules").exists():
        subprocess.run(["npm", "install", "--no-audit", "--no-fund"], cwd=fe, check=True)
    subprocess.run(["npm", "run", "build"], cwd=fe, check=True)


def main() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    if PKG.exists():
        shutil.rmtree(PKG)
    build_frontend()

    # 1) پایتون embeddable
    py_zip = WORK / "python-embed.zip"
    if not py_zip.exists():
        download(PY_EMBED_URL, py_zip)
    py_dir = PKG / "runtime" / "python"
    py_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(py_zip) as z:
        z.extractall(py_dir)
        names = z.namelist()
    sqlite_ok = any("_sqlite3" in n for n in names)
    print(f"python embedded extracted → {py_dir} (sqlite3 pyd: {sqlite_ok})")
    (py_dir / "python311._pth").write_text(PTH, encoding="ascii")

    # 2) ویل‌های ویندوز → site-packages
    wheels = WORK / "wheels_win"
    if not any(wheels.glob("*.whl")):
        download_wheels(wheels)
    n = extract_wheels(wheels, py_dir / "Lib" / "site-packages")
    print(f"wheels installed: {n}")

    # 3) کد سرور و فرانت بیلدشده
    shutil.copytree(SAMANE / "backend" / "app", PKG / "server" / "app")
    shutil.copytree(SAMANE / "frontend" / "dist", PKG / "server" / "static")
    (PKG / "server" / "run.py").write_text(RUN_PY.replace("{ver}", VERSION), encoding="utf-8")

    # 4) لانچر و راهنما
    (PKG / "START-SAMANE.bat").write_text(BAT.replace("{ver}", VERSION), encoding="utf-8", newline="\r\n")
    (PKG / "README-PORTABLE-fa.txt").write_text(
        PORTABLE_README.replace("{ver}", VERSION), encoding="utf-8", newline="\r\n")

    # 5) بررسی ساختار
    must = [
        py_dir / "python.exe", py_dir / "python311.zip",
        py_dir / "Lib" / "site-packages" / "fastapi",
        py_dir / "Lib" / "site-packages" / "uvicorn",
        py_dir / "Lib" / "site-packages" / "sqlalchemy",
        py_dir / "Lib" / "site-packages" / "pydantic",
        PKG / "server" / "app" / "main.py",
        PKG / "server" / "static" / "index.html",
        PKG / "server" / "static" / "tess" / "tesseract.min.js",
        PKG / "server" / "static" / "tess" / "fas.traineddata",
        PKG / "START-SAMANE.bat",
    ]
    missing = [str(m) for m in must if not m.exists()]
    if missing:
        raise SystemExit(f"MISSING in package: {missing}")

    # 6) زیپ نهایی
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = OUT_DIR / f"LabelVoice-Samane-Portable-v{VERSION}-win64.zip"
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in sorted(PKG.rglob("*")):
            z.write(path, f"{PKG_NAME}/{path.relative_to(PKG)}")
    size_mb = zip_path.stat().st_size / 1e6
    print(f"ZIP → {zip_path} ({size_mb:.1f} MB)")

    # 7) کپی برای دانلود کاربر
    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(zip_path, DOWNLOAD_DIR / zip_path.name)
    print(f"copy → {DOWNLOAD_DIR / zip_path.name}")

    meta = {"zip": str(zip_path), "size_mb": round(size_mb, 1),
            "sqlite_pyd_in_embed": sqlite_ok, "wheels": n}
    (WORK / "build_meta.json").write_text(json.dumps(meta, indent=2))
    print("DONE ✅")


if __name__ == "__main__":
    main()
