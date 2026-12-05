# Old Bridge land: lots, permits, board applications and redevelopment

Built 4 December 2026 from public sources, listed below. **This public copy leaves out** owners' mailing addresses and the names of private individuals who applied to the Planning or Zoning Board (shown as "(private individual)"); companies, churches, public bodies and developments are named. Owner names are blank in every source used. The raw downloads and the township's PDFs aren't included: the CSVs link to the township's own copies.

Everything here is keyed by **block and lot the way the state writes it**:
`PAMS_PIN = 1215_<block>_<lot>` (Old Bridge's Treasury code is 1215; its DCA code, used by the permit data, is 1209).
Condominium units add a qualifier, for example `1215_21001_7.15_C2158`.

## The files

| File | Rows | What it is |
|---|---|---|
| `parcels.csv` | 21,398 lots | Every Old Bridge lot on the state's parcel map with its tax-list data: location, class, land / improvement / net assessed value, last year's tax, building and land description, acres, year built, last deed (date, book, page), last sale price and code, plus from the 2025 tax list (Rutgers) the zoning district on the tax record, whether the owner is a public body, and whether the lot is on the 2025 list. **Owner names are blank** (neither source has them; see Gaps), and owners' mailing addresses are left out of this public copy. |
| `permits.csv` | 25,374 permits | Every Old Bridge construction permit in the state's open data (data.nj.gov dataset `w9se-dmra`, DCA code 1209): permit number and date, status, type (alteration, new, addition, demolition), use group, declared construction cost, square feet, housing units gained, fees, and the matched lot. |
| `applications-by-lot.csv` | 783 rows, 581 applications | Every Planning Board (157) and Zoning Board (424) application numbered in the board records in `boards/` from 2016 to December 2026, one row per application and lot, with applicant, address as written, the page the block and lot came from, the decision with its date and page link, and whether the application is in the transcript indexes (`applications.md`). All 65 index entries are included. |
| `redevelopment.csv` | 855 rows, 72 instruments, 254 lots | Redevelopment areas, plans, "area in need" studies, PILOT / financial-agreement ordinances, sales of township land to redevelopers and related rezonings, one row per instrument and lot, with the page it came from, the text around the lot number, and the Council roll call where one is in `boards/council/votes.csv`. |
| `lots-with-activity.csv` | 789 lots | One row per lot that came before the Planning or Zoning Board or is named in a redevelopment or PILOT instrument: assessment, net value in 2016 and 2025 and the change, deeds recorded since 2016 with price, changes of class or public owner on the tax list, zoning on the tax record, public-owner type, number of applications, permits and their declared cost, redevelopment areas, PILOT instruments. For 21 lots missing from the state's map layer, address, class, value and acres come from the 2025 tax list instead. Sorted by board activity. |
| `lot-history.csv` | 6,364 rows, 674 lots | The tax-list record of each lot in `lots-with-activity.csv`, year by year for 2016–2025 (Rutgers MOD-IV): location, class, zoning, land / improvement / net value, last year's tax, latest deed (date, book, page, price, non-usable code), public-owner type, exemptions and abatements. 115 of the 789 lots aren't on any year's tax list (the block and lot given in the records match no lot on any year's tax list). |

Supporting material:
- The raw downloads (permit CSV, parcel pages, Rutgers tax lists) and the township PDFs that were read (27 Council ordinances 2020–2026; 11 redevelopment plans and 8 "area in need" studies) are kept off the repository; the CSVs link to the township's copies.
- `scripts/`: the scripts that built the CSVs (`apps.py` reads the board records, `build.py` writes parcels, permits and applications, `redev.py` the redevelopment file, `lots.py` the lot summary). They need the raw downloads, which aren't in the repository, so they document how the files were made rather than run as they are.

## Where the data came from

| Source | Used for | Access |
|---|---|---|
| NJGIN **Parcels and MOD-IV Composite** (NJ Office of GIS), ArcGIS layer `Parcels_Composite_NJ_WM/FeatureServer/0`, filtered `PAMS_PIN like '1215_%'` | `parcels.csv` | Free public ArcGIS service; downloaded 2,000 rows at a time. The layer was last edited in August 2026; the parcel lines themselves were last updated by the county between 2011 and 2023. |
| data.nj.gov **Construction permit data** `w9se-dmra`, filter `comu=1209` | `permits.csv` | Free Socrata API; robots.txt allows it. One request. |
| `boards/planning-board/` and `boards/zoning-board/`: 136 + 185 Summaries of Action, agendas and minutes | `applications-by-lot.csv` | Already in the library. |
| `config/records-inventory.csv` → Council ordinances PDFs on the township's file host | `redevelopment.csv` | Direct downloads (no bot check on the file host). |
| oldbridge.com Planning Department > Redevelopment Planning (two folder pages) | the plan and study list | Read with Firecrawl (the site shows a browser check to plain scripts). |
| `boards/council/votes.csv` | roll calls on redevelopment, PILOTs, financial agreements | Already in the library. |
| Rutgers **N.J. MOD IV Historical Database** (modiv.rutgers.edu), Old Bridge Township: tax year 2025 (21,506 lots, saved as `raw/rutgers/modiv-old-bridge-2025.csv`) and tax years 2016–2024 (one download of about 189,000 rows, of which only the board lots' rows were kept, in `raw/rutgers/history-2016-2025-board-lots.csv`) | `zoning_on_tax_record`, `public_owner_type`, `on_2025_tax_list` in `parcels.csv` and `lots-with-activity.csv` (`scripts/add_rutgers.py`); `lot-history.csv` and the 2016–2025 columns of `lots-with-activity.csv` (`scripts/history.py`) | Free account; both downloaded 4 December 2026 through the site's own Download button (one per request, not lot by lot). Rutgers' terms (shown at sign-up) put no limit on sharing the data, which comes from public files, but warn against downloading several whole towns or counties: don't repeat these downloads. |


## How lots were matched

1. **Exact:** the block and lot as written, joined to the state's `PAMS_PIN`.
2. **Normalized:** spaces around the decimal point removed, leading zeros dropped (`00285.11` → `285.11`, `285 . 11` → `285.11`), `.00` dropped (`12.00` → `12`). Qualifier digits are kept as written, because `12.1` and `12.11` are different lots.
3. **Qualifier:** the lot exists only as condominium units (`_C…` qualifiers); the row keeps the base lot `1215_block_lot` and says how many units.
4. **Several lots in one field** (`1.11 & 3`, `16 and 17`): in `permits.csv` the first lot is the key and the note keeps the rest. In the board records every lot gets its own row.
5. **Space inside a number** (`Lot: 1 1`, a text-recognition habit): tried as `11` and marked "check".
6. **Block exists, lot not on current list:** the block is real but the lot isn't on the state's current parcel map. These are almost all lots that were **split or merged after the map was drawn** (for example Block 9000 lots 42.22–42.25 at the former Glenwood Country Club, Block 7101 lot 1.11 at Regency Village). The row keeps the state-style key so it will join once the map catches up.
7. **Not found:** the block isn't on the map either (239 permits, mostly blocks 5005/5006, new subdivisions; 1 application).

| | exact | normalized | qualifier | several lots | block only | not found |
|---|---|---|---|---|---|---|
| Permits (25,374) | 24,178 | 16 | 245 | 13 | 683 | 239 |
| Application lots (750 with a lot) | 609 | – | 49 | – | 91 | 1 |
| Redevelopment lots (818 with a lot) | 588 | – | 124 | – | 101 | 5 |

**How the board records were read.** Each record page was searched for application numbers at the start of a line in every spelling the township uses (`#01-2024P`, `#42-18Z`, `#45-2021PA`, `#03-2025Z`), normalized to `N-YYYYP/Z`. The lines below the number, up to the next application, were read for the applicant, `Block … Lot(s) …` in all its forms (`Block: 16006 Lot: 11`, `Bl: 15524 Lot: 190`, `Block 9000 Lots 42.22, 42.23`, `Block: 7101 | 7102 | 7103 Lots: 1 | 1 | 1`), the address, and the outcome printed under it (APPROVED, DENIED, WITHDRAWN, DISMISSED, ADJOURNED, MEMORIALIZED…). A block and lot is kept when at least a third as many documents state it as state the most-cited one, so a stray number on one page doesn't attach a wrong lot. `block_lot_doc_count` says how many documents gave each lot.

**Decision** is the last APPROVED / DENIED / WITHDRAWN / DISMISSED printed under the application in a Summary of Action or minutes; `latest_status` is the first outcome word in the most recent record that mentions it (often a later amendment or memorialization). Spot-checked against the Summaries of Action for 35-2023P, 3-2025Z, 22-2025P, 29-2025P, 16-2022Z, 45-2021P, 14-2019P and 42-2017Z.

## Gaps

Everything that couldn't be got from free public sources.

**Lots not matched to the state's parcel list**
- Permits: 154 lots (683 permits) whose block exists but whose lot isn't on the current parcel map, and 109 lots (239 permits) whose block isn't on it either (mostly blocks 5005 and 5006, new subdivisions). Almost all are lots split or merged after the county last updated the map (2011–2023).
- Applications: 76 lots (91 rows) with the block on the map but not the lot, and 1 lot not found at all (Block 1011).
- Redevelopment: 44 lots whose lot isn't on the current map, and 5 rows not found (Block 11252, and the text-recognition misreads "800" and "80001" for Block 8001).
- Fix: the township's current tax maps, or a newer parcel layer when the state publishes one.

**Applications with no block or lot (33)**
- 0-2026P, 1-2015Z, 1-2020Z, 10-2015P, 13-2020Z, 15-2009Z, 15-2015P, 19-2015P, 20-2001P, 20-2017Z, 21-2001P, 23-2014Z, 25-2015P, 25-2017Z, 25-2025P, 27-2010P, 27-2016Z, 30-2015P, 31-2020Z, 32-2013Z, 32-2015Z, 33-2019Z, 35-2025Z, 36-2017PA, 37-2004P, 40-2012P, 5-2020P, 51-2016Z, 52-2013PA, 55-2019P, 57-2014P, 6-2025Z, 9-2019P.
- Most appear only in resolution lists or as older applications coming back. Four are transcript mishearings (0-2026P, 25-2025P and 37-2004P are other numbers; see the `note` column), and 31-2020Z was only cited by a planner in 2026.
- **35-2025Z must stay blank:** the township left its block and lot off the agenda, possibly under Daniel's Law.

**Sources that need an account, failed or are blocked**
- **Owner names:** not available from any free source tried. The state's parcel layer blanks them, and the **Rutgers MOD-IV Historical Database** (account created 4 December 2026) doesn't include them either: its 2025 export has no owner-name column and the site offers no such field. Its assessment and sale history (2016–2025) was downloaded for the board lots only.
- The Division of Taxation's live **Tax List Search** (`www13.state.nj.us`) didn't respond.
- The state's county MOD-IV downloads (2011 tax list) return "not found".
- Middlesex County land records (deeds, mortgages) weren't tried: the county site refuses scripts, so it's by hand only.

**Years missing**
- **Permits:** only about the last five years (89% dated 2020 to Sept 2026); nothing systematic before 2020, and no street address or contractor.
- **Board records:** only from 2016 in the library; applications before then appear only when they came back.
- **Council ordinances:** online only from 2020. Earlier redevelopment plans and ordinances, such as 2016-01 for 200 Laurence Parkway and the original Crossroads, Runyon, Mannino and Water Works Road I adoptions, are missing.
- **Assessments and sales:** year by year 2016–2025 only for the 674 board lots on the tax list (`lot-history.csv`); every other lot has one snapshot. Rutgers holds history back to 1989 if earlier years are needed. The tax list keeps only the latest deed each year, so a lot sold twice in one year shows only the second sale.
- **Long plans and studies:** only their first 25 pages were read (Runyon AINS 176 pages, Jake Brown Road AINS 90, Crossroads plan 74, Old Matawan AINS 65, Raceway AINS 57, Jake Brown plan 58).

**Records that need an OPRA request**
- The signed **PILOT / financial agreements** and **yearly PILOT payments and annual reports**:
  - Segme (Ordinance 2022-14, plus the partial assignments approved by Resolution 26-106);
  - AC Power (2022-39);
  - VOB III (2025-24);
  - BH Manzo Boulevard Urban Renewal (2026-15);
  - Old Bridge Preservation, LLC (Resolution 26-188).
- **Redevelopment agreements and designated-redeveloper resolutions** for each area, especially Crossroads, Runyon / Water Works Road, Old Matawan Road, Global Landfill, Raceway Park and Trekton Square.
- **Council ordinances and resolutions before 2020** that adopted or amended redevelopment plans, or designated areas in need.
- **The current township tax map** (or the assessor's list of lot splits and mergers since 2011), to match the unmatched lots above.
- **Planning and Zoning resolutions** (the memorializing resolutions with conditions) for applications whose outcome isn't in a Summary of Action: 71 applications show no outcome at all, and 66 more show only an interim status (memorialized, adjourned, carried).
- **The assessor's current tax list with owner names**: now the only route to owner names, besides looking lots up one at a time. Treat it under Daniel's Law: it is for private matching only.

## Cautions

- **No owner names.** Neither free source has them: the state's public parcel layer leaves `OWNER_NAME` blank for every lot, and the Rutgers MOD-IV export (2025) has no owner-name field at all. The state's old county tax-list downloads (2011) are gone (404), and the Division of Taxation's live Tax List Search (`www13.state.nj.us`) did not respond. What's left: an OPRA request to the assessor, or looking up the ~790 lots in `lots-with-activity.csv` by hand. Owners' mailing addresses are in the source data but left out of this public copy. `public_owner_type` does say when the township, county, state or a church owns a lot.
- **Sale prices on the tax list aren't all market sales.** A `non-usable code` means the state excludes the sale from its market statistics: for example 6 (only part of the assessed lot sold), 15 (to or from a government body), 33 (farmland or exempt property), 24 (price affected by a board approval or zoning change). Two lots sharing one price on one date are usually one deed covering both. Check the deed (book and page are given) before quoting a price.
- **Zoning on the tax record is the assessor's entry, not the official zoning map.** It is blank for 589 lots and has a few typing slips (`0G3` for `OG3`, `4020`, `R6 6`). Check the township's zoning map before relying on it.
- **Tax year.** The parcel layer doesn't state the tax year per row; it reflects the state's latest MOD-IV feed joined in 2026. Sale prices are the last recorded sale only, with no history. `last_deed_date` comes from a 6-digit `YYMMDD` field; years 27–99 were read as 19xx.
- **Permits cover about five years.** 89% of the 25,374 permits are dated 2020–2026 (latest 30 September 2026); older ones are only those still open when the state's system started. The data has no street address and no contractor. Construction cost is what the applicant declared.
- **Board records start in 2016** in the library (some older application numbers appear because they came back for amendments or extensions). 34 applications have no block or lot in any record: mostly resolution-only listings, and four index entries that are mishearings (noted in the `note` column).
- **35-2025Z:** the hearing agenda of 16 April 2026 leaves the block, lot and address blank for this applicant, unlike every other application on that agenda. That may be deliberate (for example a Daniel's Law request). It has been left blank; don't try to fill it in.
- **59-2024P / 59-2023P (Thakkar Properties):** the hearing agenda (24 July 2025) and the resolution list (13 November 2025) give different numbers for what looks like one application. Both rows point to Block 13000 Lot 6.
- **Redevelopment lot lists are "named in", not "inside".** A plan or study names lots near or outside its area as well as inside it (neighbours, earlier designations, project sites within a larger area). The `context` column shows the words around each lot number; check it before saying a lot is in an area. Only the first 25 pages of each plan and study were read, so long studies (Runyon, 176 pages; Jake Brown Road, 90) may name more lots later.
- **Text recognition.** 22 of 27 ordinances and some pages of 12 of the 19 plans and studies were scanned and read by the Mac's text recognition. One visible misread: Ordinance 2025-24 says "Block 80001", which should be Block 8001. Every row links to the PDF page.
- **Ordinances before 2020** aren't in the township's online folders, so earlier redevelopment plans (for example Ordinance 2016-01, 200 Laurence Parkway) appear only where later documents mention them. PILOT agreements themselves and yearly PILOT payments were not found online (OPRA, as Sprint 2 plans).

## Privacy (Daniel's Law)

New Jersey's Daniel's Law bars publishing the home addresses of protected people (judges, prosecutors, police and their families, among others). This copy therefore centres on lots that came before a board or the Council, and leaves out owners' mailing addresses and the names of private individuals who applied to the boards. Property locations are the state's own public tax-list data. If you build on these files, don't join them to owner names to make a list of where named people live, and leave out any address the township itself withheld (as it did for 35-2025Z).

## First findings

These are facts from the files, each with its source. Where it says "worth checking" it is a lead, not a conclusion. Numbers from scanned records and from the permit data should be checked against the linked page before anyone relies on them.

1. **The three largest permits are one project: the warehouse on the former Glenwood Country Club (Block 9000, lots 42.23, 42.24, 42.25).** Declared costs $48,856,500 (permit 22-2717+I, 4 Aug 2023, [record](https://data.nj.gov/resource/w9se-dmra.json?pk=120910007516)), $23,682,571 (23-1956, 4 Aug 2023, [record](https://data.nj.gov/resource/w9se-dmra.json?pk=120910007529)) and $23,058,927 (22-2716+A, 24 May 2023, [record](https://data.nj.gov/resource/w9se-dmra.json?pk=120910005929)), together about $95.6 million, roughly 15% of the $642 million declared on all 25,374 Old Bridge permits. The Planning Board approved application **42-2021PA, Segme LLC Glenwood Country Club** (Block 9000 lots 42.22–42.25, "Warehouse Development") on 25 April 2024 ([Summary of Action](https://files-backend.assets.thrillshare.com/documents/asset/uploaded_file/1690/Old_Bridge_Township/713c7466-c232-4de8-8dfd-8b3874bd4d18/2024-04-25_Planning_Board_Summary_of_Action.pdf?disposition=inline#page=1)). The Council's **financial agreement (PILOT) with Segme, Ordinance 2022-14**, covers Block 9000 lots 9, 12.22, 29, 30, 41.12, 41.13 and 42.11–42.14 among others ([ordinance, page 1](https://files-backend.assets.thrillshare.com/documents/asset/uploaded_file/1690/Old_Bridge_Township/c01fc85c-39b8-4b33-8c4d-86f16d859fed/Ordinance_2022-14_Approving_Application_And_Fi.pdf?disposition=inline#page=1), a scan read by text recognition). Worth checking: whether the new lots 42.22–42.25 were split from lots covered by that agreement (the tax map or the subdivision approval will say).
2. **The busiest lot before the boards is Block 7000 Lot 4.11** (Jake Brown Road / Route 9), named in 6 Planning Board applications: 3-2020P and 18-2025P/38-2025P (Regency Village), 29-2022P (Segme Old Bridge GC), 37-2020P (Matchaponix Estates) and 44-2021P (Old Bridge Rt 9 BOE Property, approved 14 Dec 2023, [Summary of Action](https://files-backend.assets.thrillshare.com/documents/asset/uploaded_file/1690/Old_Bridge_Township/361dd8ca-0557-4fca-9981-7946210a988e/2023-12-14_Planning_Board_Summary_of_Action.pdf?disposition=inline#page=1)). It is inside the Jake Brown Road / US 9 / White Oak Lane redevelopment area (Ordinance 2021-18, amended 2022-11, 2025-15 and 2025-21) and is named in the Segme PILOT ordinance 2022-14.
3. **Regency Village (Block 7101 Lot 1, Route 9)** has 4 Planning Board applications (3-2020P approved 7 Dec 2021, [Summary of Action](https://files-backend.assets.thrillshare.com/documents/asset/uploaded_file/1690/Old_Bridge_Township/78c86f07-db17-43f0-a989-9e1a1d30cda6/2021-12-07_PB_Summary_of_Action.pdf?disposition=inline#page=1); 35-2024P; 18-2025P and 38-2025P approved 15 Sep 2025, [Summary of Action](https://files-backend.assets.thrillshare.com/documents/asset/uploaded_file/1690/Old_Bridge_Township/265621b8-fdfb-4670-8008-50f69f4eba61/2025-09-15_Planning_Board_Summary_of_Action.pdf?disposition=inline#page=1)) and 245 permits with $40.8 million declared, the highest declared cost of any lot on the state's current parcel list. Its two largest permits: $9,906,819 ([record](https://data.nj.gov/resource/w9se-dmra.json?pk=120910008373)) and $9,093,900 ([record](https://data.nj.gov/resource/w9se-dmra.json?pk=120910005990)), both 2023.
4. **Brixmor's shopping centre at 1030 Route 9 (Block 5000 Lot 3)** has been before the Zoning Board 5 times since 2016 (38-2016Z, 46-2020Z, 53-2022Z, 8-2024Z, and 29-2026Z, "major preliminary and final site plan with D variance", on the agenda of 3 Dec 2026, [agenda](https://files-backend.assets.thrillshare.com/documents/asset/uploaded_file/1690/Old_Bridge_Township/cfad5d6c-a60a-4596-ac81-6c90d88a51b9/2026-12-03-Zoning-Board-Meeting-Agenda-REVISED.pdf?disposition=inline#page=2)), with 99 permits and $8.8 million declared.
5. **Four Council financial-agreement (PILOT) ordinances are in the township's online folders, 2020–2026:** 2022-14 Segme (Jake Brown Road / US 9 area, adopted 14 Jun 2022), 2022-39 AC Power (Global Landfill solar, Block 4185, adopted 27 Dec 2022), 2025-24 VOB III (Old Matawan Road area, Block 8000–8002, adopted 16 Sep 2025) and 2026-15 BH Manzo Boulevard Urban Renewal (project site Block 5001 Lot 13.24 in the Runyon area, roll call 9 Jun 2026). Two related resolutions: **26-106** (3 Mar 2026) approved "partial assignments and assumptions" of the Segme financial agreement, and **26-188** (9 Jun 2026) authorized a PILOT agreement with Old Bridge Preservation, LLC for the Old Bridge Rotary senior housing development. Roll calls and page links are in `redevelopment.csv`.
6. **Housing:** the permits record 1,219 housing units gained and 878 new-construction permits; 2023 was the peak year for declared cost ($208.6 million, driven by the Glenwood warehouse).
7. **Worth checking: Block 13264.11 Lot 61.11 (Route 9).** The Zoning Board **denied** 15-2019Z, Metro Storage LLC, on 5 Mar 2020 ([Summary of Action](https://files-backend.assets.thrillshare.com/documents/asset/uploaded_file/1690/Old_Bridge_Township/002853a2-11bc-4e48-90ef-e917eb8b5a60/03_05_2020__zoning_board_Summary_of_Action_.pdf?disposition=inline#page=1)); a new-construction permit for "Business Uses" with $5,487,000 declared was issued on the lot on 14 Jul 2026 ([record](https://data.nj.gov/resource/w9se-dmra.json?pk=120910020907)). There may be a later approval or a court decision not in these records.
8. **Worth checking: Block 10254 Lot 9.11 (Jake Brown Road).** The Planning Board approved 29-2025P, SEGME JBN Property, on 29 Jul 2025 for a "Quick Check Food Store with fuel sales, a quick service drive-thru restaurant, car wash and car dealership" on lots 7.11, 9.11 and 16.11 ([Summary of Action](https://files-backend.assets.thrillshare.com/documents/asset/uploaded_file/1690/Old_Bridge_Township/ebb76ba2-7682-44d3-8ce3-2abcf76954ef/2025-07-29_Planning_Board_Summary_of_Action.pdf?disposition=inline#page=1)); a $17,749,500 permit for a "Storage building, moderate hazard" was issued on lot 9.11 on 10 Jul 2026 ([record](https://data.nj.gov/resource/w9se-dmra.json?pk=120910020849)). The use group on the permit and the approved uses don't obviously match.
9. **99 Old Amboy Road (Block 16000 Lot 1) went from vacant land to apartments on the tax list.** Net value $373,100 every year 2016–2022 (class 1, vacant land), then $13,723,100 from 2023 (class 4C, apartment; "150 UNITS" in 2025). Its board application is 10-2017P, Foxborough Village Associates (Planning Board agenda, 4 Apr 2017). Source: `lot-history.csv` (Rutgers MOD-IV, tax years 2016–2025).
10. **2022 was the year of big land deals on board lots.** Of 19 deeds of $5 million or more recorded since 2016 on lots that came before a board or the Council, 12 were recorded in 2022: among them 3837 Route 9 (Block 21003 Lot 1, $16,750,000, 11 Mar 2022), Block 7101 Lot 1 on Route 9 ($11,000,000, 25 Feb 2022, non-usable code 6) and Block 7000 Lot 4.11 ($10,000,000, 31 May 2022, non-usable code 15). Source: `sales_2016_2025` in `lots-with-activity.csv`, from the Rutgers tax lists. Prices come from the tax list: check the deeds before quoting them.

## Coverage

- Parcels: all 21,398 Old Bridge lots on the state's parcel layer (`PAMS_PIN` 1215_…), downloaded 4 December 2026.
- Permits: all 25,374 rows for DCA code 1209, permit dates 1980–30 Sep 2026 (89% from 2020 on).
- Applications: Planning and Zoning Board Summaries of Action, agendas and minutes in `boards/`, 2016-01-05 to 2026-12-10; 581 applications, 548 with a block and lot; all 65 entries of the two transcript indexes, 60 with a block and lot.
- Rutgers tax lists: 2016–2025 for the board lots (674 lots, 6,364 lot-years; 597 lots have both 2016 and 2025); 2025 for every lot: 21,506 lots; 21,295 match `parcels.csv` exactly. 211 are on the tax list but not the state's map layer (lot numbers the state's map layer doesn't have).
- Redevelopment: 27 Council ordinances (2020–2026), 11 plans and 8 studies from oldbridge.com, and 40 Council roll-call items (2020–2026) whose title names redevelopment, a PILOT, a financial agreement or an area in need.
