"""Exercise the built app in a disposable workspace. Requires Playwright and Chromium."""

import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1]
os.chdir(root)


def check(url, folder):
    errors = []
    with sync_playwright() as driver:
        browser = driver.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        page = browser.new_page(viewport=dict(width=1440, height=960))
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url)

        def wait():
            page.wait_for_timeout(150)
            page.locator(".loading").wait_for(state="hidden", timeout=90000)
            if page.locator(".error").count():
                raise RuntimeError(page.locator(".error").inner_text())

        def click(name):
            page.get_by_role("button", name=name, exact=True).first.click()
            wait()

        def see(text):
            expect(page.get_by_text(text, exact=False).first).to_be_visible()

        wait()
        click("Offline test")
        see("Snapshot")
        page.set_viewport_size(dict(width=390, height=844))
        page.wait_for_timeout(350)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.set_viewport_size(dict(width=1440, height=950))
        click("Markets")
        for style in [
            "Candles",
            "Moving averages",
            "Bollinger bands",
            "RSI",
            "MACD",
            "Volume",
        ]:
            page.get_by_label("Chart type").select_option(style)
        for view, button, heading in [
            ("News sentiment", "Analyze news", "Source articles"),
            ("Forecasting", "Evaluate models", "Walk-forward evaluation"),
            ("Backtesting", "Run backtest", "Growth of 100"),
            ("Anomalies", "Detect anomalies", "Review queue"),
            ("Portfolio risk", "Analyze & save", "Effective holdings"),
        ]:
            click(view)
            click(button)
            see(heading)
        click("Documents")
        page.get_by_label("Upload document").set_input_files("samples/Briefing.txt")
        wait()
        click("Re-index")
        click("Ask document")
        page.locator("textarea").fill("What was revenue?")
        click("Ask assistant")
        see("USD 48 million")
        click("Reports")
        for name in ["Portfolio", "Document"]:
            page.get_by_label(name, exact=True).select_option(index=1)
        click("Generate report")
        see("Method and limitations")
        for ext in ["PDF", "CSV"]:
            with page.expect_download() as download:
                page.get_by_role("link", name=ext).click()
            path = Path(folder) / ("report." + ext.lower())
            download.value.save_as(path)
            assert path.stat().st_size > 500
        click("History")
        see("Workspace history")
        click("Settings")
        click("Switch to dark theme")
        click("Overview")
        if "--live" in sys.argv:
            click("Load prices")
            expect(page.locator(".source")).to_contain_text("Yahoo Finance")
            click("News sentiment")
            click("Analyze news")
            see("Source articles")
        page.reload()
        wait()
        see("Snapshot")
        assert not errors, errors
        browser.close()
        print("Browser workflow passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "backend.main:app",
                "--port",
                str(port),
                "--log-level",
                "warning",
            ],
            env={**os.environ, "FINSIGHT_AI_HOME": work},
        )
        try:
            for _ in range(120):
                try:
                    with urlopen(url + "/api/status", timeout=1) as res:
                        if res.status == 200:
                            break
                except OSError:
                    time.sleep(0.25)
            else:
                raise RuntimeError("Server startup timed out.")
            check(url, work)
        finally:
            proc.terminate()
            proc.wait(15)
