"""Capture live UI screenshots for the demo video; requires Playwright + Chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
out=Path("evidence/screens");out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN","/usr/bin/chromium"),headless=True,args=["--no-sandbox","--no-zygote","--single-process","--disable-dev-shm-usage","--disable-gpu","--disable-features=AudioServiceOutOfProcess"])
    page=browser.new_page(viewport={"width":1440,"height":900},device_scale_factor=1)
    errors=[]
    page.on("pageerror",lambda exc: errors.append(str(exc)))
    page.goto("http://127.0.0.1:8765/",wait_until="networkidle")
    page.locator('[data-case="case-01"]').wait_for()
    def shot(name): page.screenshot(path=str(out/(name+".png")),animations="disabled")
    shot("01_ready")
    page.locator("#runAll").click()
    page.get_by_text("Completed 10 visit(s)",exact=False).wait_for(timeout=120000)
    assert page.locator("#testBadge").inner_text()=="8/8 required cases passed"
    shot("02_schedule")
    for i,name in [(1,"03_invalid"),(2,"04_no_answer"),(3,"05_unavailable"),(4,"06_vague"),(5,"07_full"),(6,"08_urgent"),(7,"09_unknown"),(8,"10_optout"),(10,"11_hindi")]:
        page.locator(f'[data-case="case-{i:02d}"]').click()
        page.locator(".workbench").scroll_into_view_if_needed()
        page.evaluate("window.scrollTo(0, document.querySelector('.workbench').offsetTop-100)")
        page.wait_for_timeout(150)
        shot(name)
    page.get_by_text("Extracted JSON",exact=True).click();shot("12_json")
    page.locator('[data-panel="evidence"]').click();page.evaluate("window.scrollTo(0,0)");shot("13_database")
    page.locator('[data-panel="flow"]').click();page.evaluate("window.scrollTo(0,0)");shot("14_flow")
    assert not errors, errors
    print("UI verified: 8/8 required cases, schedule, selectable transcripts, JSON, evidence, flow.",len(list(out.glob("*.png"))),"screenshots")
    browser.close()
