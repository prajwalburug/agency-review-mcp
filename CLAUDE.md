# agency-review-mcp

Small local MCP server: one tool (compare_weeks in agency.py) and one prompt (agency_review, text in jobs.txt).

- jobs.txt order matters: instructions, jobs 1 to 5, outputs, split by `---` lines.
- Never return lead names, emails, IDs or the file's column names to the model.
- After any change run: `uv run --with "mcp>=1.12,<2" python test.py`
- Never commit real lead data. sample-leads.csv is made up.
