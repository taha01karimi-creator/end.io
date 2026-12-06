"""سبک‌سازی تصاویر فروشگاه کدلاین بدون تغییر نام‌ها یا چیدمان.

- تصاویر JPEG دوباره با کیفیت ۸۰ و بدون بزرگ‌تر شدن ابعاد ذخیره می‌شوند.
- دو PNG سنگین و کاملاً مات به JPEG تبدیل می‌شوند و ارجاعشان در data.js عوض می‌شود.
- نسخهٔ اصلی هر تصویر در backups/kodline-store-originals/ نگه داشته می‌شود.
"""
from pathlib import Path
import shutil

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "demos" / "kodline-store"
BACKUP = ROOT / "backups" / "kodline-store-originals"

PNG_TO_JPG = {
    "assets/products/thumb_66A3FF62-EAF8-4176-A6BF-5EB9803F6A85_1791965265.png",
    "assets/img/cat-slipper.png",
}

MAX_WIDTH = 720
BANNER_MAX_WIDTH = 900
QUALITY = 78
SKIP_WIDTH = 200


def backup(path: Path) -> None:
    rel = path.relative_to(STORE)
    dest = BACKUP / rel
    if dest.exists():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, dest)


def encode_jpg(src: Path, dest: Path, max_width: int = MAX_WIDTH) -> tuple[int, int]:
    before = src.stat().st_size
    with Image.open(src) as im:
        im = im.convert("RGB")
        if im.width > max_width:
            height = round(im.height * max_width / im.width)
            im = im.resize((max_width, height), Image.LANCZOS)
        im.save(dest, "JPEG", quality=QUALITY, optimize=True, progressive=True)
    return before, dest.stat().st_size


def main() -> None:
    total_before = total_after = 0
    renamed = []

    for path in sorted(STORE.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(STORE).as_posix()
        suffix = path.suffix.lower()
        if suffix in {".jpg", ".jpeg"}:
            with Image.open(path) as probe:
                if probe.width <= SKIP_WIDTH:
                    continue
            backup(path)
            limit = BANNER_MAX_WIDTH if path.parent.name == "img" else MAX_WIDTH
            before, after = encode_jpg(path, path, limit)
            total_before += before
            total_after += after
        elif rel in PNG_TO_JPG:
            backup(path)
            dest = path.with_suffix(".jpg")
            before, after = encode_jpg(path, dest)
            total_before += before
            total_after += after
            renamed.append((rel, dest.relative_to(STORE).as_posix()))
            path.unlink()

    if renamed:
        data_js = STORE / "assets" / "js" / "data.js"
        text = data_js.read_text(encoding="utf-8")
        for old, new in renamed:
            text = text.replace(old.rsplit("/", 1)[-1], new.rsplit("/", 1)[-1])
        data_js.write_text(text, encoding="utf-8")
        print("پوشه‌های تغییرکرده:", renamed)

    print(f"قبل: {total_before / 1024 / 1024:.2f} مگابایت")
    print(f"بعد: {total_after / 1024 / 1024:.2f} مگابایت")


if __name__ == "__main__":
    main()
