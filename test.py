# Run: uv run --with "mcp>=1.12,<2" python test.py
import asyncio, csv, json, random, sys, tempfile
from datetime import date, timedelta
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

def make(path, n1, n2, p1, p2, lag, dupes=0, seed=7):
    """Made-up leads. Bookings after 20 Dec are missing, as in an export on 21 Dec."""
    rnd, rows = random.Random(seed), []
    for start, n, p in ((date(2026,12,7), n1, p1), (date(2026,12,14), n2, p2)):
        for i in range(n):
            d = start + timedelta(i*7//n)
            b = d + timedelta(rnd.randint(0, lag)) if rnd.random() < p else None
            rows.append([f"L{len(rows)+1:04}", d, "Meta" if rnd.random() < .5 else "Google", b if b and b < date(2026,12,21) else ""])
    rows += rnd.sample(rows, dupes)
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([["lead_id","lead_date","source","call_booked_on"], *rows])

async def main():
    server = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).with_name("agency.py"))])
    async with stdio_client(server) as (r, w), ClientSession(r, w) as c:
        await c.initialize()
        for job in ["audit","research","content","sales","report"]:
            prompt = await c.get_prompt("agency_review", arguments={"job": job})
            text = prompt.messages[0].content.text
            first = {"audit": "1.", "research": "2.", "content": "3.", "sales": "4.", "report": "5."}[job]
            assert "Draft only" in text and f"\n{first} " in text and "reusable checklist" in text, text
        tmp = Path(tempfile.mkdtemp()) / "leads.csv"
        async def run(**kw):
            res = await c.call_tool("compare_weeks", {"csv_path": str(tmp), "week1_start": "2026-12-07", "week2_start": "2026-12-14", "exported_on": "2026-12-21", **kw})
            assert not res.isError, res.content
            return json.loads(res.content[0].text)
        make(tmp, 280, 310, .3, .3, 6, dupes=8)          # same true rate, late bookings missing
        out = await run()
        assert out["unfair_raw_comparison"]["change_points"] < -5 and out["verdict"].startswith("No trend") and len(out["duplicate_rows_dropped"]) == 8, out
        make(tmp, 280, 310, .5, .15, 1)                  # a real fall must still be called
        assert "down" in (await run())["verdict"]
        assert "hold" in await run(week2_start="2026-12-10")
        assert "hold" in await run(id_column="nope")
        assert "hold" in await run(csv_path="missing.csv")
        headerless = tmp.with_name("headerless.csv")
        headerless.write_text("sam@example.com,2026-12-08,\nkim@example.com,2026-12-09,\n")
        out = await run(csv_path=str(headerless))
        assert "hold" in out and "example.com" not in json.dumps(out), out
        with open(tmp, "a") as f: f.write("L0001,2026-12-08,Meta,\n")   # conflicting duplicate
        out = await run()
        assert "hold" in out and "L0001" not in json.dumps(out)   # lead IDs never reach Claude
    print("all checks passed")

if __name__ == "__main__":
    asyncio.run(main())
