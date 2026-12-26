"""Optional Playwright smoke test. Run against a fresh, isolated local demo database."""
import os
from playwright.sync_api import sync_playwright, expect

BASE = os.environ.get("FIDERVUE_URL", "http://127.0.0.1:8000")
CHROME = os.environ.get("FIDERVUE_BROWSER")
pages = [
    ("Overview", "Risk overview"),
    ("Transaction Monitor", "Transaction monitor"),
    ("Fraud Alerts", "Fraud alerts"),
    ("Entity Intelligence", "Customer profiles"),
    ("Investigations", "Investigations"),
    ("Network Intelligence", "Network intelligence"),
    ("Adaptive Safe Mode", "Adaptive Safe Mode"),
    ("Risk Intelligence", "Risk Intelligence"),
    ("Simulation Lab", "Simulation Lab"),
    ("Administration", "Administration"),
]

def nav(page, label, heading, mobile=False):
    if mobile:
        page.get_by_role("button", name="Open navigation").click()
    page.get_by_role("navigation",name="Main navigation").get_by_role("button", name=label, exact=(label not in ["Fraud Alerts","Verification & alerts"])).click()
    expect(page.get_by_role("heading", level=1)).to_have_text(heading)
    expect(page.get_by_role("button", name="Open FIDERVUE Assistant")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), heading

with sync_playwright() as p:
    options = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu", "--no-proxy-server"]}
    if CHROME: options["executable_path"] = CHROME
    browser = p.chromium.launch(**options)
    page = browser.new_page(viewport={"width": 1440, "height": 1000})
    errors = []
    page.set_default_timeout(8000)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(BASE)
    expect(page.locator("h1")).to_have_text("Connect. Monitor. Protect.")
    expect(page.get_by_text("FIDERVUE",exact=True)).to_be_visible()
    page.get_by_role("button",name="Connect your financial accounts",exact=False).click()
    expect(page.get_by_role("region",name="Account linking information")).to_be_visible()
    expect(page.get_by_text("Live linking is not connected",exact=False)).to_be_visible()
    page.get_by_role("button",name="Back",exact=True).click()
    page.get_by_role("button",name="Explore with sample data",exact=False).click()
    expect(page.locator("h1")).to_have_text("Risk overview")
    expect(page.locator(".sublink .count")).to_have_text("12")
    for label, heading in pages: nav(page,label,heading)
    nav(page,"Entity Intelligence","Customer profiles")
    page.get_by_role("button", name="Recipient Intelligence", exact=True).click()
    page.get_by_role("button", name="External recipient", exact=False).click()
    expect(page.get_by_text("Unrated",exact=True)).to_be_visible()
    nav(page,"Risk Intelligence","Risk Intelligence")
    page.get_by_role("button",name="ML Control Center",exact=True).click()
    expect(page.get_by_role("heading",level=1)).to_have_text("ML Control Center")
    page.get_by_role("button",name="Run model evaluation").click()
    expect(page.get_by_role("heading",name="Confusion matrix")).to_be_visible(timeout=15000)
    expect(page.get_by_text("True positives",exact=True)).to_be_visible()
    nav(page,"Simulation Lab","Simulation Lab")
    page.get_by_role("button",name="Run all scenarios").click()
    expect(page.get_by_text("6 / 6",exact=True)).to_be_visible(timeout=25000)
    expect(page.locator(".sublink .count")).to_have_text("12")
    expect(page.get_by_role("row").filter(has_text="SIM-")).to_have_count(6)
    nav(page,"Administration","Administration")
    upi=page.get_by_role("row").filter(has=page.get_by_text("UPI",exact=True))
    upi.get_by_role("button",name="Check",exact=True).click()
    expect(page.get_by_text("UPI: 4 instruments.",exact=False)).to_be_visible()
    upi.get_by_role("button",name="Pause",exact=True).click()
    expect(upi.get_by_text("Paused",exact=True)).to_be_visible()
    upi.get_by_role("button",name="Resume",exact=True).click()
    expect(upi.get_by_text("Active",exact=True)).to_be_visible()
    with page.expect_download() as download_info:
        page.get_by_role("button",name="Export CSV").click()
    assert download_info.value.suggested_filename=="FIDERVUE-audit.csv"
    nav(page,"Overview","Risk overview")
    page.get_by_role("button",name="Evaluate payment",exact=True).click()
    dialog=page.get_by_role("dialog")
    dialog.get_by_label("Recipient").select_option("R-8821")
    dialog.get_by_label("Amount (₹)").fill("25000")
    dialog.get_by_role("button",name="Evaluate payment",exact=True).click()
    expect(dialog.get_by_text("Under review",exact=True)).to_be_visible(timeout=15000)
    tid=dialog.get_by_role("heading",level=2).inner_text().split(" · ")[-1]
    dialog.get_by_role("button",name="Close",exact=True).click()
    expect(page.locator(".sublink .count")).to_have_text("13")
    page.get_by_role("button",name="Customer",exact=True).click()
    expect(page.locator("h1")).to_have_text("Hello, Aarav")
    nav(page,"My transactions","My transactions")
    page.get_by_role("row").filter(has_text=tid).get_by_role("button",name="Review").click()
    dialog.get_by_label("Simulated identity confirmation").fill("246810")
    dialog.get_by_role("button",name="I recognize this payment").click()
    expect(dialog.get_by_text("Recognized",exact=True)).to_be_visible()
    expect(dialog.get_by_text("Under review",exact=True)).to_be_visible()
    dialog.get_by_role("button",name="Close",exact=True).click()
    page.get_by_role("button",name="Institution",exact=True).click()
    expect(page.locator("h1")).to_have_text("Risk overview")
    nav(page,"Fraud Alerts","Fraud alerts")
    page.get_by_role("row").filter(has_text=tid).get_by_role("button",name="Review").click()
    dialog.locator("select").select_option("Approve")
    dialog.get_by_label("Decision rationale").fill("Customer confirmed payment; demo review complete.")
    dialog.get_by_role("button",name="Record decision").click()
    expect(dialog.get_by_text("Approved",exact=True)).to_be_visible()
    dialog.get_by_role("button",name="Close",exact=True).click()
    expect(page.locator(".sublink .count")).to_have_text("12")
    page.get_by_role("button",name="Customer",exact=True).click()
    expect(page.locator("h1")).to_have_text("Hello, Aarav")
    nav(page,"Security controls","Security controls")
    page.get_by_label("Duration").select_option("hour")
    page.get_by_label("Confirm demo identity").fill("246810")
    page.get_by_role("button",name="Activate Trusted Activity Mode").click()
    expect(page.get_by_role("button",name="Turn off trusted mode")).to_be_visible()
    page.get_by_label("UPI •••• 4831",exact=False).check()
    page.get_by_label("Reason",exact=True).fill("Demo customer requests protection")
    page.get_by_label("Simulated identity confirmation").fill("246810")
    page.get_by_role("button",name="Submit for review").click()
    expect(page.locator(".request-item").get_by_text("Pending",exact=True)).to_be_visible()
    page.get_by_role("button",name="Institution",exact=True).click()
    expect(page.locator("h1")).to_have_text("Risk overview")
    nav(page,"Adaptive Safe Mode","Adaptive Safe Mode")
    page.get_by_label("Analyst decision rationale").fill("Confirmed request in simulated workflow")
    page.get_by_role("button",name="Approve restrict").click()
    expect(page.locator(".request-item").get_by_text("Approved",exact=True)).to_be_visible()
    expect(page.get_by_text("Restricted",exact=True).first).to_be_visible()
    page.get_by_role("button",name="Open FIDERVUE Assistant").click()
    page.get_by_role("button",name="Review transactions",exact=True).click()
    expect(page.locator(".assistant-tx").first).to_be_visible()
    expect(page.get_by_role("button",name="Talk to FIDERVUE")).to_be_visible()
    expect(page.get_by_role("button",name="Read message aloud").first).to_be_visible()
    expect(page.get_by_text("What would you like to do next?",exact=True)).to_be_visible()
    page.get_by_role("button",name="Show alerts",exact=True).click()
    expect(page.locator(".message.bot").last).to_contain_text("outstanding review")
    expect(page.get_by_text("What would you like to do next?",exact=True)).to_be_visible()
    page.get_by_role("button",name="Explain risk score",exact=True).click()
    expect(page.locator(".message.bot").last).to_contain_text("Risk indicator")
    expect(page.get_by_role("button",name="More options")).to_be_visible()
    page.get_by_role("button",name="More options").click()
    expect(page.get_by_role("button",name="Fewer options")).to_be_visible()
    page.get_by_role("button",name="Close assistant",exact=True).click()
    assert not errors, errors
    print("PASS: onboarding, all six fixed simulation scenarios, model evaluation, connector controls, CSV export, multi-turn assistant, desktop pages, recipient coverage, model page, payment review, customer confirmation, analyst approval, trusted mode, channel restriction and assistant response")

    mobile=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1)
    mobile.on("pageerror",lambda e: errors.append(str(e)))
    mobile.goto(BASE)
    expect(mobile.locator("h1")).to_have_text("Connect. Monitor. Protect.")
    assert mobile.evaluate("document.documentElement.scrollWidth <= innerWidth")
    mobile.get_by_role("button",name="Explore with sample data",exact=False).click()
    expect(mobile.locator("h1")).to_have_text("Risk overview")
    for label,heading in pages: nav(mobile,label,heading,mobile=True)
    mobile.get_by_role("button",name="Customer",exact=True).click()
    expect(mobile.locator("h1")).to_have_text("Hello, Aarav")
    for label,heading in [("Overview","Hello, Aarav"),("My transactions","My transactions"),("Verification & alerts","Verification & alerts"),("Security controls","Security controls")]:
        nav(mobile,label,heading,mobile=True)
    mobile.get_by_role("button",name="Open FIDERVUE Assistant").click()
    expect(mobile.get_by_role("region",name="FIDERVUE Assistant")).to_be_visible()
    assert not errors, errors
    print("PASS: all primary pages at 390px, no document overflow or uncaught browser errors; persistent assistant")
    browser.close()
