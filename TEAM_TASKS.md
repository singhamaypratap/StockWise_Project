# Team tasks (rules: your table, GitHub and viva answers must all agree - marks follow what you can SHOW and EXPLAIN) - what each person does TODAY (deadline 8:00 PM, 29 Nov 2026)

Everyone: be honest in the contribution table. Each person pushes **their own** commits from **their own** GitHub account. Do not backdate or fake commits.

## Before anything (Member 1, 30 min)
1. Get the app running (WINDOWS_SETUP.md). Run RUN_TESTS.bat and CAPTURE_SCREENSHOTS.bat on one laptop.
2. Create the GitHub repo, add the other 4 as collaborators, push this folder (Member 1 commit).
3. Fill `team_info.json` together (names, roll numbers, GitHub usernames, team name from Milestone 1).

## Per member (own files = own explanation = own commit)
| Member | Own files | Do today | Activity |
|---|---|---|---|
| M1 Leader | app.py, ui/dashboard.py, ui/theme.py, ui/page.py | Run app, check navigation, commit; assemble PDF + PPT; submit form | A3 decomposition |
| M2 | database.py, ui/products.py | Read schema; add a product, edit, delete; commit one small improvement (e.g. a comment or a new demo product) | A4 data organisation (run tools/efficiency_demo.py on your laptop) |
| M3 | validation.py, search in inventory.list_products | Try 10 bad inputs; add one test to tests/test_logic.py; commit | A5 decision tree |
| M4 | models.py, inventory.adjust_stock, ui/stock.py | Do stock in/out/adjust; add one test; commit | A6 class design |
| M5 | sales.py, reports.py, exports.py, ui/billing.py, invoices.py, reports.py | Make 3 bills, read reports, export CSV; commit | A7 data story |

## Cross-review (makes the "Helped" cells true)
M1 reviews M2's files, M2 reviews M3's, M3 reviews M4's, M4 reviews M5's, M5 reviews M1's. Reviewer reads the code, runs the feature, and leaves one comment or fix. Only mark "Helped" for what was really done.

## Real evidence only you can produce
- **3 prototype users** (family / shop owner / friend): ask them to add a product and make a bill; note what confused them; fix one thing; write it in team_info.json (no names/faces without permission).
- **Card sorting session** (Activity 4): write ~15 data items on paper slips, sort them as a team, note groups and time; describe in team_info.json.
- **Your own bugs** found while running on Windows -> team_info.json `extra_bugs`.
- **LinkedIn posts** - each person their own (LINKEDIN_POSTS.md).

## GitHub marks need own commits in 3+ different weeks (official rule)
Ask Dr. Sharma BEFORE 8 PM today if you are short - the guideline says questions are not accepted on evaluation day.
We cannot change history. If your commits are all recent, tell Dr. Sharma honestly and ask what is acceptable. Do not fake dates.

## Build the final files (Member 1)
1. CAPTURE_SCREENSHOTS.bat -> screenshots/ (11 PNGs). 2. Fill team_info.json. 3. BUILD_DOCUMENTS.bat.
4. Open the DOCX in Word, fix every yellow place, set the contribution table to the truth, File -> Save As PDF as `TeamName_ProjectFile.pdf` (8-12 pages).
