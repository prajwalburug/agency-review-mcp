# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=1.12,<2"]
# ///
import csv
from datetime import date, timedelta
from math import sqrt
from pathlib import Path
from typing import Literal
from mcp.server.fastmcp import FastMCP

app = FastMCP("Agency review")
posts = Path(__file__).with_name("jobs.txt").read_text(encoding="utf-8").strip().split("\n\n---\n\n")

@app.prompt()
def agency_review(job: Literal["audit","research","content","sales","report"]) -> str:
    """Choose one of five jobs. No external account access is included."""
    idx = ["audit","research","content","sales","report"].index(job)
    return "\n\n".join([posts[0].replace("Ask which job I want to try and for", "Job selected. Ask for"), posts[idx+1], posts[6],
        "Examples in the job text are illustrations only. Ask for missing definitions, period and audience as relevant. For reports use compare_weeks on the lead export."])

@app.tool()
def compare_weeks(csv_path: str, week1_start: str, week2_start: str, exported_on: str,
                  id_column: str = "lead_id", lead_date_column: str = "lead_date",
                  booked_date_column: str = "call_booked_on") -> dict:
    """Compare booking rates for two 7-day weeks of leads in a local CSV, giving both weeks the same days to book.
    One row per lead. Dates are YYYY-MM-DD, booked date is when the booking was made, blank if none.
    exported_on is the day the file was exported; that day is treated as incomplete."""
    day = date.fromisoformat
    try:
        w1, w2, end = day(week1_start), day(week2_start), day(exported_on)
        with open(csv_path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
    except (OSError, ValueError) as e:
        return {"hold": f"Could not read the file or dates: {e}"}
    if w2 < w1 + timedelta(7) or end < w2 + timedelta(7):
        return {"hold": "Weeks must not overlap, and the export must come after week 2 ends."}
    leads, duplicates, problems = {}, [], []
    for n, r in enumerate(rows, 2):
        try:
            lead, booked = day(r[lead_date_column].strip()), r[booked_date_column].strip()
            rec = (lead, day(booked) if booked else None)
            key = r[id_column].strip()
        except KeyError as e:
            return {"hold": f"Column {e} not found. Ask the user for the column names."}  # a file with no header row would leak a lead
        except (ValueError, AttributeError):
            problems.append(f"row {n}: missing or invalid date"); continue
        if not key: problems.append(f"row {n}: no lead ID")
        elif rec[1] and rec[1] < lead: problems.append(f"row {n}: booked before the lead arrived")
        elif key not in leads: leads[key] = rec
        elif leads[key] == rec: duplicates.append(n)
        else: problems.append(f"row {n}: same lead ID as an earlier row, different dates")  # no ID: it may be an email
    if problems:
        return {"hold": "Fix these rows first.", "problem_count": len(problems), "problems": problems[:20]}

    def rate(start, days, window):
        # Only weekdays that had `window` full days before the export, matched across both weeks.
        group = [(l, b) for l, b in leads.values() if 0 <= (l - start).days < days]
        booked = sum(b is not None and (window is None or (b - l).days <= window) for l, b in group)
        return len(group), booked
    def row(days, window):
        (n1, b1), (n2, b2) = rate(w1, days, window), rate(w2, days, window)
        if not n1 or not n2: return None
        return {"week1": f"{b1}/{n1} = {100*b1/n1:.1f}%", "week2": f"{b2}/{n2} = {100*b2/n2:.1f}%",
                "change_points": round(100*(b2/n2 - b1/n1), 1)}, (n1, b1, n2, b2)
    raw = row(7, None)
    if not raw: return {"hold": "One of the weeks has no leads. Check the week dates."}
    fair, last = {}, None
    for window in range(8):
        days = min(7, (end - w2).days - window)
        got = row(days, window) if days > 0 else None
        if got:
            fair[f"booked within {window} days, first {days} lead days of each week"], last = got
    changes = [v["change_points"] for v in fair.values()]
    n1, b1, n2, b2 = last
    pooled = (b1 + b2) / (n1 + n2)
    z = (b2/n2 - b1/n1) / sqrt(pooled*(1-pooled)*(1/n1 + 1/n2)) if 0 < pooled < 1 else 0
    if min(changes) < 0 < max(changes): verdict = "No trend: fair comparisons disagree on direction."
    elif abs(z) < 1.96: verdict = "No trend: the change is small enough to be chance."
    else: verdict = f"Booking rate went {'up' if z > 0 else 'down'} on a fair comparison. This does not say why."
    return {"verdict": verdict, "unfair_raw_comparison": raw[0], "fair_comparisons": fair,
            "duplicate_rows_dropped": duplicates}

if __name__=="__main__":
    app.run(transport="stdio")
