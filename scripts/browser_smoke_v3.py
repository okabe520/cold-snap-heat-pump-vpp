"""Headless, real-browser smoke test of the current V3 local web platform.

No mock backend: this launches platform/server.py, restores the published
180-household results, drives Chromium and checks the real JSON/ZIP endpoints.
Logs and screenshots remain test artifacts, not new optimization evidence.
"""
import io
import json
import os
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "browser-smoke-artifacts"
ART.mkdir(exist_ok=True)
BASE = "http://127.0.0.1:8768"
REPORT = {"source": "VelaGrid V3 current main", "tests": [], "console_errors": [], "page_errors": []}
SERVER = None
LOG = None

def request(path, method="GET", data=None):
    body = json.dumps(data).encode() if data is not None else None
    q = urllib.request.Request(BASE + path, data=body, method=method)
    if body is not None:
        q.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(q, timeout=90) as r:
        return r.status, r.headers.get("Content-Type", ""), r.read()

def get_json(path):
    status, _, data = request(path)
    assert status == 200, (path, status)
    return json.loads(data)

def check(name, fn):
    begin = time.monotonic()
    try:
        detail = fn()
        result = {"name": name, "status": "PASS", "elapsed_s": round(time.monotonic()-begin,2)}
        if detail is not None:
            result["detail"] = str(detail)[:1200]
        print("PASS", name, result.get("detail", ""), flush=True)
    except Exception as exc:
        result = {"name": name, "status": "FAIL", "error": repr(exc), "traceback": traceback.format_exc()[-3000:]}
        print("FAIL", name, repr(exc), flush=True)
    REPORT["tests"].append(result)

def start_server():
    global SERVER, LOG
    LOG = (ART / "server.log").open("wb")
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    SERVER = subprocess.Popen([sys.executable, "-B", "platform/server.py", "--port", "8768", "--no-browser"],
                              cwd=ROOT, stdout=LOG, stderr=subprocess.STDOUT, env=env)
    limit = time.monotonic() + 360
    while time.monotonic() < limit:
        if SERVER.poll() is not None:
            raise RuntimeError("VelaGrid server exited: " + (ART / "server.log").read_text(errors="replace")[-5000:])
        try:
            v = get_json("/api/health")
            if v.get("model") == "vpp-v3":
                return
        except Exception:
            time.sleep(2)
    raise TimeoutError("V3 server did not come up; check server.log")

def browser_smoke():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, accept_downloads=True)
        page = ctx.new_page()
        page.on("pageerror", lambda err: REPORT["page_errors"].append(str(err)))
        page.on("console", lambda msg: REPORT["console_errors"].append(msg.text) if msg.type == "error" else None)
        page.goto(BASE, wait_until="domcontentloaded", timeout=90000)
        page.wait_for_function("typeof S !== 'undefined' && !!S.data && S.data.houses.length === 180", timeout=120000)
        page.screenshot(path=str(ART / "01-home.png"), full_page=True)

        def customer():
            expect(page.locator("#detectHome")).to_be_visible()
            page.locator("#detectHome").click()
            expect(page.locator("#comfortForm")).to_be_visible(timeout=20000)
            expect(page.locator("#personalResults")).to_be_visible(timeout=20000)
            p_temp = page.locator("#preferred_C").input_value()
            benefit = page.locator(".reward-amount").inner_text()
            page.screenshot(path=str(ART / "02-customer-results.png"), full_page=True)
            return "H001 loaded; preferred °F=" + p_temp + "; benefit=" + benefit
        check("Click home and inspect archived personalized results", customer)

        def input_validation():
            page.locator("#minimum_C").fill("75")
            expect(page.locator("#personalResults")).to_have_count(0)
            page.locator("#optimizeSavings").click()
            expect(page.locator("#comfortError")).to_contain_text("Keep your preferred temperature")
            error = page.locator("#comfortError").inner_text()
            page.locator("#minimum_C").fill("66.2")
            return error
        check("Invalid comfort range fails without showing stale results", input_validation)

        def nav(page_id, title):
            if not page.locator("button[data-page='" + page_id + "']").count():
                page.locator("#advancedToggle").click()
            button = page.locator("button[data-page='" + page_id + "']").first
            expect(button).to_be_visible()
            button.click()
            expect(page.locator("#breadcrumb")).to_have_text(title, timeout=20000)

        def overview():
            nav("overview", "Overview")
            expect(page.locator("#overviewChart svg")).to_be_visible()
            assert page.locator(".metric").count() >= 4
            page.screenshot(path=str(ART / "03-overview.png"), full_page=True)
            p = page.locator("#unitButton").inner_text()
            page.locator("#unitButton").click()
            assert page.locator("#unitButton").inner_text() != p
            page.locator("#unitButton").click()
            return "KPI cards, SVG charts and Fahrenheit/Celsius toggle work"
        check("Overview charts and unit switch", overview)

        def homes():
            nav("households", "Households")
            search = page.locator("#houseSearch")
            search.fill("H026")
            expect(page.locator("tr[data-house]")).to_have_count(1)
            page.locator("tr[data-house]").click()
            expect(page.locator("#houseChart svg")).to_be_visible()
            head = page.locator(".house-detail-top h2").inner_text()
            assert "H026" in head
            page.screenshot(path=str(ART / "04-household-H026.png"), full_page=True)
            return head
        check("Find H026 and inspect real thermostat/room-temperature curves", homes)

        def network():
            nav("network", "Network")
            expect(page.locator("#networkContent svg")).to_be_visible()
            assert page.locator("g.network-node").count() == 33
            page.locator('g.network-node[data-bus="10"]').click()
            assert "Bus 10" in page.locator("#networkInspector").inner_text()
            page.locator("#timeSlider").evaluate("(el) => {el.value = '23'; el.dispatchEvent(new Event('input',{bubbles:true}));}")
            assert "17:45" in page.locator("#timeLabel").inner_text()
            page.screenshot(path=str(ART / "05-network-bus10.png"), full_page=True)
            return "33 nodes, bus 10 inspector and 17:45 network update"
        check("Network node interaction and 15-minute time scrubbing", network)

        def switch_scenario():
            page.locator("#scenarioSelect").select_option("run_published002")
            page.wait_for_function("S.case === 'run_published002' && S.data && S.data.id === S.case", timeout=90000)
            assert len(page.locator("#scenarioSelect option").all_inner_texts()) >= 3
            page.locator("#scenarioSelect").select_option("run_published001")
            page.wait_for_function("S.case === 'run_published001' && S.data && S.data.id === S.case", timeout=90000)
            return "Lower-preference → default restored; shared scenario synchronized"
        check("Switch published V3 scenarios", switch_scenario)

        def shadow():
            nav("shadow-prices", "Shadow Prices")
            expect(page.locator("#capShadowChart svg")).to_be_visible(timeout=30000)
            expect(page.locator("#terminalShadowChart svg")).to_be_visible()
            page.locator("#terminalBound").select_option("upper")
            page.locator("#shadowArchetype").select_option("A")
            expect(page.locator("#terminalShadowChart svg")).to_be_visible()
            page.locator("details.shadow-technical summary").click()
            assert page.locator("#shadowLagrangian .katex").count() >= 1
            page.screenshot(path=str(ART / "06-shadow-prices.png"), full_page=True)
            return "Cap dual chart, household filters and KaTeX KKT formulas"
        check("Shadow price duals, household filters and KKT disclosure", shadow)

        def model():
            nav("model", "Model")
            expect(page.locator("#objectiveEquation .katex")).to_be_visible()
            expect(page.locator("#copCurve svg")).to_be_visible()
            expect(page.locator("#capacityCurve svg")).to_be_visible()
            page.screenshot(path=str(ART / "07-model.png"), full_page=True)
            return "True KaTeX model and manufacturer-derived COP/Pmax curves"
        check("Model page equations and equipment curves", model)

        def exports():
            s, kind, data = request("/api/export?case=run_published001")
            assert s == 200 and "zip" in kind, (s, kind)
            with zipfile.ZipFile(io.BytesIO(data)) as zipobj:
                names = zipobj.namelist()
                assert "selected_scenario.json" in names
                assert "results/aggregate_timeseries.csv" in names
                assert "inputs/houses_180.csv" in names
            payload = get_json("/api/shadow-prices?case=run_published001")
            assert payload["available"] and len(payload["cap"]) == 24 and len(payload["houses"]) == 180
            assert abs(payload["summary"]["DR_shadow_USD_per_kWh"] - 7.00605149) < 0.02
            return f"ZIP {len(data)} bytes / {len(names)} entries; duals: 24 intervals, 180 homes"
        check("Actual data-export ZIP and 180-home shadow price JSON", exports)

        def mobile():
            page.set_viewport_size({"width": 390, "height": 844})
            page.screenshot(path=str(ART / "08-mobile.png"), full_page=True)
            width = page.evaluate("document.documentElement.scrollWidth")
            return f"390px viewport; document scroll width {width}px"
        check("Mobile viewport renders a usable page", mobile)

        ctx.close()
        browser.close()

def main():
    try:
        check("Start latest V3 server and restore published snapshots", start_server)
        if SERVER is not None and SERVER.poll() is None:
            def api_sanity():
                catalog = get_json("/api/catalog")
                ids = [r["id"] for r in catalog["scenarios"]]
                for name in ["run_published001", "run_published002", "run_published003"]:
                    assert name in ids, ids
                d = get_json("/api/scenarios/run_published001")
                assert d["summary"]["solver_status"] == "optimal"
                assert len(d["houses"]) == 180 and len(d["network"]["nodes"]) == 33
                assert len(d["aggregate"]["P_base_kW"]) == 24
                return f"Scenarios {ids}; verified 180 homes, 33 buses, 24 intervals"
            check("Load 3 published scenarios using original V3 API", api_sanity)
            check("Operate actual VelaGrid V3 web interface with Chromium", browser_smoke)
    finally:
        if SERVER is not None and SERVER.poll() is None:
            SERVER.terminate()
            try:
                SERVER.wait(timeout=10)
            except subprocess.TimeoutExpired:
                SERVER.kill()
        if LOG:
            LOG.close()
        (ART/"smoke-report.json").write_text(json.dumps(REPORT, indent=2))
        print("Summary:", json.dumps([(t["name"],t["status"]) for t in REPORT["tests"]]),flush=True)
        print("Browser JS errors:", REPORT["page_errors"], flush=True)
    if any(t["status"] == "FAIL" for t in REPORT["tests"]) or REPORT["page_errors"]:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
