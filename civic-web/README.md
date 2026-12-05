# Old Bridge firms and projects

Who Old Bridge Township and its boards hired, what the records show they were paid, what campaign gifts are tied to them, and what came before the Planning Board, the Zoning Board and the Council. Built 4 December 2026 from the township's public records, the state's ELEC campaign filings and the library in `boards/`. Every line links to where it came from.

**Two ways to use it:**
- **Browse the pages** at **https://stevecalogera.github.io/old-bridge-public-meetings/civic-web/site/**. `site/` is a small website: one page per firm and per project (business applications, Council ordinances and resolutions, redevelopment plans, studies and areas), with indexes and a search box. Every line links to its source: a page of a township PDF, an ELEC record, or a moment in a meeting video.
- **Open the tables.** `data/` holds the spreadsheets behind the firm pages (CSV files that open in Excel or Google Sheets).

The land side (lots, permits, applications by block and lot, redevelopment and PILOT records, tax-list history) is in [`land/`](../land/README.md).

## The tables in `data/`

| File | Rows | What it is |
|---|---|---|
| `firms.csv` | 161 | Every firm or business in the research register: professionals hired by the township and its boards, and businesses tied to campaign gifts. Its township roles by year and the process the record states, how many hiring records there are, and the total ELEC gifts tied to it. |
| `appointments.csv` | 737 | Every professional appointment and professional-services contract found, 2016–2026: body, firm, person named, role, process as written (fair and open / qualified pool / not stated), not-to-exceed amount, contract and resolution numbers, action (award, amendment, extension, rescind…), and the document, page and link, with the words in the record. |
| `campaign-gifts-tied-to-firms.csv` | 204 | Gifts to Old Bridge mayor and council candidates, slates and the two municipal party committees (ELEC, 2016–2025) tied to a firm, and how: given by the firm itself, or by an individual whose employer is listed as the firm. **Individuals' names are left off**; each row links to the public ELEC record. |
| `payments-matched-to-firms.csv` | 1,249 | Payment lines from the Council's itemized bill lists (2016–2020) and the Redevelopment Agency's bill lists (2019–2026) whose printed vendor name matches a firm. |
| `mua-vendors-17500-matched-to-firms.csv` | 91 | Years each firm appears on the MUA's yearly list of vendors paid $17,500 or more (fiscal years ending May 31, 2014–2026). The lists give names only, no amounts. |
| `bids.csv` | 1,197 | Every bid on the township's bid portal (bids.oldbridge.com), November 2014 to December 2026, with the "Awarded To" column as the portal shows it. |

The Council's roll calls are in [`boards/council/votes.csv`](../boards/council/votes.csv).

## Read before relying on a line

- **Process as written** is what the resolution or Summary of Action says. "Not stated" doesn't mean the fair and open process was skipped; Planning, Zoning and Redevelopment Agency records often don't say.
- **Amounts in appointments are caps** ("not to exceed"), not what was paid.
- **Payments are matched by the vendor's printed name.** Check the linked page. Council bill lists from 2021 on aren't online. The Redevelopment Agency's lists are scans: about a fifth of the printed dollars couldn't be read, so its sums are lower limits.
- **The bid portal's "Awarded To"** often lists a whole pool of qualified firms in one entry, and names no winners from 2022 on.
- **Gifts by employees are not gifts by the firm** under New Jersey's pay-to-play law; the `how_tied` column says which kind each gift is.
- **Text recognition and speech recognition** can misread names and numbers. Every row links to its page or timestamp so it can be checked.
- Facts only. Nothing here says anyone did anything wrong.

## Coverage and gaps

- Council records from 2020 on (Council minutes for 2016–2019 aren't online; a records request is drafted). Planning, Zoning and Redevelopment Agency records 2016–2026.
- The lists of firms qualified through the "fair and open" process are attachments missing from most minutes (all but the Council's 2021 list).
- ELEC: gifts to Old Bridge candidates and municipal party committees only; county committees, PACs and firms' yearly Business Entity filings weren't checked.
- Big vendors that weren't hired as professionals and didn't give (road and construction contractors, for example) have no firm page yet.
- Planning and Zoning Board members' votes on applications aren't collected yet.

## What this public copy leaves out

Pages about individual people and properties, the names of private individuals (donors, and residents who applied to the boards), and research leads not yet checked. Those stay in the private research files on Steve's computer.

## How it's built

`scripts/build_site.py` builds the site and these tables from the research files (kept off the repository, like the land scripts' raw downloads), so it documents how the files were made rather than running as it is. `scripts/app.html` is the page itself. The website address above is served by GitHub Pages from this folder, so it updates whenever the folder changes on GitHub. To view the site on your own computer instead, download the `civic-web/site/` folder and open it through a local web server (for example, `python3 -m http.server` inside that folder, then visit http://localhost:8000), since browsers won't load its data files from a double-clicked file.
