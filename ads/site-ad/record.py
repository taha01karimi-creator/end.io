"""ضبط ویدیوی تبلیغ از صفحهٔ انیمیشن با Chrome (Playwright) — بدون صدا."""

import json
import os
import shutil
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
VIDEO_DIR = os.path.join(BUILD, "video")
URL = "http://127.0.0.1:8125/index.html"


def main() -> int:
    os.makedirs(VIDEO_DIR, exist_ok=True)
    for name in os.listdir(VIDEO_DIR):
        os.remove(os.path.join(VIDEO_DIR, name))

    with open(os.path.join(HERE, "timeline.json"), encoding="utf-8") as fh:
        timeline = json.load(fh)
    total = float(timeline["total"])

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            channel="chrome",
            headless=True,
            args=["--force-device-scale-factor=1", "--hide-scrollbars", "--mute-audio"],
        )
        context = browser.new_context(
            viewport={"width": 1080, "height": 1920},
            device_scale_factor=1,
            record_video_dir=VIDEO_DIR,
            record_video_size={"width": 1080, "height": 1920},
        )
        page = context.new_page()
        page.goto(URL, wait_until="load")
        page.wait_for_function("window.__adReady === true", timeout=20000)
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(700)

        page.evaluate("window.startAd()")
        # یک فریم از میان صحنه‌ها برای بررسی ظاهری
        page.wait_for_timeout(int(1000 * (timeline["scenes"][3]["start"] + 2)))
        page.screenshot(path=os.path.join(BUILD, "check-security.png"))
        page.wait_for_timeout(int(1000 * (total - timeline["scenes"][3]["start"] - 2) + 900))

        video = page.video
        context.close()
        browser.close()

        path = video.path()
        target = os.path.join(BUILD, "raw.webm")
        shutil.move(path, target)
        print("raw:", target, os.path.getsize(target))
    return 0


if __name__ == "__main__":
    sys.exit(main())
