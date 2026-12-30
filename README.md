# agency-review-mcp

Check whether your booking rate really changed before you tell a client it did.

A small free MCP server for marketing agencies. It runs on your computer and works with Claude Code.

## Why

Week 1: 40 leads, 10 calls. Week 2: 50 leads, 8 calls. It looks like the rate fell from 25% to 16%.

But week 1 leads have had longer to book. This tool gives both weeks the same number of days to book, drops duplicate rows, and says "no trend" when the numbers don't support one.

## Install

You need [Claude Code](https://code.claude.com/docs), [uv](https://docs.astral.sh/uv/) and git.

```
git clone https://github.com/prajwalburug/agency-review-mcp
cd agency-review-mcp
claude mcp add --scope user agency-review -- uv run --script "$PWD/agency.py"
```

## Try it on the sample

Start Claude Code in this folder and ask:

> Compare the weeks starting 2026-12-07 and 2026-12-14 in sample-leads.csv, exported 2026-12-21.

The leads in the sample are made up. You should get:

- Raw rates: 10/40 = 25.0% and 8/50 = 16.0%
- Verdict: "No trend: fair comparisons disagree on direction."
- 2 duplicate rows dropped

## Use your own leads

Give Claude the path to a CSV with one row per lead:

| Column | What goes in it |
|---|---|
| `lead_id` | Any unique ID |
| `lead_date` | The day the lead came in, as YYYY-MM-DD |
| `call_booked_on` | The day the booking was made, not the day of the call. Blank if none. |

If your columns have other names, tell Claude. If dates are invalid, or one lead has conflicting rows, the tool stops and lists the row numbers to fix.

## What Claude sees

The tool sends Claude counts, percentages and row numbers. It does not send lead names, emails or IDs.

This only holds if you give Claude the file path. If you paste or attach the file, or ask Claude to open it, Claude sees the rows.

## What it can't do

- It never says why a rate changed.
- It compares two 7-day weeks, nothing else.
- With few leads, it will usually say "no trend", because small changes can be chance.
- Claude can do this comparison without the tool. In our test on 590 made-up leads (3 runs each), both got it right. The tool took 11 to 13 seconds, against 26 to 39 seconds without it.

## Five agency jobs to paste into any agent

[jobs.txt](jobs.txt) has instructions for five jobs: find the bottleneck, check demand, turn a call into a post, check a sales lead, and write the Monday report. Paste it into Claude or another agent and pick one. No install needed.

In Claude Code, with the server installed, you can also type `/mcp__agency-review__agency_review report`. Swap `report` for `audit`, `research`, `content` or `sales`.

We tested the jobs in Claude only, mostly on made-up data. Remove names before you paste, and check the result before you use it.

## Run the tests

```
uv run --with "mcp>=1.12,<2" python test.py
```

## Licence and contact

MIT. Created by Prajwal Burug. Find me on [X](https://x.com/Prajwalburug13).
