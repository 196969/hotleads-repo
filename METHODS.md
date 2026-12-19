# HOT Leads methods (moved off the market pages, 19 December 2026)

The Chair's brief of 19 December 2026 took every line that explains how HOT Leads is built, counted, sourced, audited or suppressed off the market pages. Nothing was deleted: each market page keeps its own text in its source, the engine keeps running every check, and this file records what the text says and where it lives. The pages now show the market, three plain numbers (prospects, Verified, call-ready), a Refresh control and the tabs.

## What runs behind the page, unchanged

- **Suppression list** (`suppression.json`) and **hashed list** (`suppression-hashed.json`, SHA-256 of addresses and domains): read before any address is actionable. A stopped, bounced or unsubscribed address stays withheld, and if a list cannot be read, every address is held. The Copy email and Copy message buttons check the same marks and never copy a withheld address.
- **Tier and Verified status**: read from the row, never retyped.
- **Company count rule** and **retirement handling**: unchanged (see below and `retire.py`).
- **Filter self-census and option-to-row cross-check** (engine section `instruments`): still run on every page load; their result is no longer printed on the page.
- **The day's queue and the operator panel** (engine section `dr-370`): still compute every row's sequence; the Today and Follow-ups tabs read the same store and the same outreach ledger.

## Text moved off every market page

These blocks were cut from the pages on 19 December 2026 and are kept word for word, page by page, in METHODS-TEXT.md (classes `operating-instruction`, `access-class`, `practice-basis`, the `.meta` line in the header, and the summaries after the table). Florida, as recorded:

- **Header census line:** Florida — working list · 718 rows · Verified 83 · Downgraded 1 · Reclassified 0 · Unverified 634 · Tier A 451 · B 267 · C 0 · measured 2026-11-22
- The phone opens; email follows a connected call.
- Registry access class: Free bulk, no API (SFTP, officers included) . Class taken from DRA_2026-2027_The_Build_Stack_v2.docx (this repository, registry section) on 2026-11-01 — our own document, so this is a recorded class, not a sourced read of the state’s page; the state’s page is the source owed.
- Access class (step zero, read 2026-10-31): FREE BULK FILE. The Division of Corporations publishes the full corporate register free, by browser or secure FTP client, with the public credentials on its own page; the quarterly file (doc › quarterly › cor › cordata.zip) carries officers. Src: dos.fl.gov/sunbiz/other-services/data-downloads/ · read 2026-10-31; Src: dos.fl.gov/sunbiz/other-services/data-downloads/quarterly-data · read 2026-10-31.
- Practice reads from a dated signal line only: the criterion, its source, the date it was published and the date it was read. A row whose note mentions a signal but carries no dated line reads Blind; a row with no signal on it reads None.
- TIER A VERIFICATION PASS — COMPLETE (2026-08-13 → 2026-08-23) Every Tier A lead has now had its decision-maker and phone independently verified against state records (Sunbiz first), company statements, and current news. Starting position: 66 Tier A leads (24 verified, 42 pending). Final position: 54 Tier A leads — 53 Verified, 1 pending (#106 Antillean Marine: phone and family ownership confirmed; president’s name requires one phone call — never guess a name into a call). 12 leads were removed from Tier A under the disposition rule (acquired / PE-controlled / foreign-owned / defunct): 11 downg…
- Pre-Check & Verification Pass Summary — FINAL, 2026-08-24 State of the file: Tier A: 52 Verified, 0 pending — pass complete. Net moves: BlueGrace and Morgan Auto downgraded A→B (undetected PE sponsor stakes: Warburg Pincus $255M/2016; Greenbriar + scale + litigation). #106 Antillean verified (Sara Babun, 2nd gen) with a hard ownership-litigation caution — control itself contested in a multi-year sibling estate war; confirm status before any approach. Pre-check results (five checks, whole file) (1) Row-number uniqueness: CLEAN — 200 rows, 1–200, no duplicates or gaps; Florida escaped the Chicag…

- **Block notes inside the table** (rows that span every column, such as the law-firm and auto-dealer class dispositions in Texas, Ohio, Michigan and Illinois): kept in the page source and hidden; they are not prospects, so the counts leave them out, as `index_measure.py` already does.

## Text the engine used to print on every market page

- **Suppression panel** (`#dr-suppression`): the suppression list's read state, entries and rows suppressed, the sources read and merge rules, the hashed list's state, and the optional file loader (now under Tools).
- **The day's queue and operator panel** (`#dr370q`): calls and emails due, follow-ups overdue, rows missing contact data; and the note that stages, dates, notes and touches are kept in this browser, with the features waiting on dash-api Item 371 (sending from the page; open and click tracking; shared state between two people; inbound form capture) and the "Open in Outlook (rich)" versus "Open in Outlook web" explanation.
- **Retirements** (`#dr-retirements`): rows retired by the console, with reasons (for example, Florida #68 duplicate of #171, #185 duplicate of #173).
- **Instruments** (`#dr-instruments`): the filter self-census and the option-to-row cross-check.

## Text moved off the Market index

- Verified decision-maker lists across 26 markets · Working · Archive (Tier C) · Expansion (net-new) · ranked by BD priority — Florida first, Southeast next, then verified depth
- Every figure on this page is counted from the market files and re-checked on every update; last counted 15 Dec 2026.
- How this compares with the state BD trackers: “Verified” here is a row status. The trackers carry each Tier A and Tier B company once, sorted by tier (A, B and Unverified), and leave Tier C out, so their company totals are lower than the row counts on this page. The emailable addresses match exactly.
- Company count rule: the name is the bold company name in the row (the sector line beneath it is not part of the name); it is lower-cased, “&” is read as “and”, and every character that is not a letter or a digit is dropped. A trailing legal form (Inc., LLC, Ltd., Corp., Co., Company, LP, LLP, PLLC, PA, PLC) is folded only where the name occurs both with and without it inside one market, so “Guittard Chocolate” and “Guittard Chocolate Company” in California count as one company, while the same name in two markets is not merged by its legal form.
- Stated alternative: keeping every legal form as part of the name gives 3,685 Verified companies, 1 more.
- Market rows: Verified = rows reading “Verified” · distinct companies among them; All rows = every row · distinct companies; both across that market’s working and expansion files, companies by the company count rule above. Expansion · N verified = rows reading “Verified” in the expansion file.
- Dialable: 6,291 rows at Tier A or B in the working and expansion files — tier only, not a sourced contact. Do not read dialable as call-ready.

The Market index keeps its counts; `index_measure.py` re-counts every figure from the market files as before, and `gate.py` STOP 7 still runs it.

## Call-ready, as the strip counts it

The same rule as the Market index: a row that carries an address in its Email column, less any row the suppression or hashed list withholds.

