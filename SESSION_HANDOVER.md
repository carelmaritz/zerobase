# Session Handover — 2026-12-15 — M008 (property) and M003 (reports) done, merged and deployed; CT 161 on main; next: Carel's pick

## Current state

All verified on 2026-12-15.

- **`main` at `42b78a4`** ("Merge TASK-M003 and TASK-M008"), plus the commit that updated this handover. Pushed. At `42b78a4`: 389 tests pass on SQLite (1 PostgreSQL-only test skipped); 390 passed on PostgreSQL 16 at `8f4ffc3` (only task files changed since). Ruff is clean.
- **Branches:** `TASK-H003` to `TASK-H006`, `TASK-M001`, `TASK-M002`, `TASK-M005` to `TASK-M008` and `TASK-M003` are all fully merged and pushed. Delete them only if Carel asks.
- **Task status:**
  - Done: H000, C001, H007, H001–H006, M001, M002, M005, M006, M007, **M008** (property accounts), **M003** (reports).
  - **Next:** not chosen. TODO: M004 (trusted proxy), L001 (form validation; now includes the `/budget?month=` 500 found in the M003 review), L002 (export). Carel likes to discuss a task before code. HTTPS is on hold.
  - **After the back end is done: a UI pass over the whole app, including the Reports page layout** (Carel, 2026-12-15; memory `backend-first-priority.md`).
- **Database schema head: revision `0012`** (`transactions.is_starting`, the starting balance marker).
- **GitHub CI:** status never checked (**unverified**).
- **Test deployment, CT 161** (details in `deploy/lxc/README.md` and memory `test-deployment.md`):
  - Runs **`main` (`42b78a4`)**. The app container was last rebuilt at `8f4ffc3` (same code). App and database are healthy; the database is at `0012`.
  - **Login:** `demo@zerobase.local` (the password was given to Carel in chat; it isn't stored anywhere).
  - **Data after Carel's testing** (all deliberate):
    - Categories: Rent / Mortgage was merged into Holidays, Insurance renamed "Rainy Day", and the Needs group deleted (its categories moved to Bills). Groceries is visible again (Carel unhid it before M001 testing). **Dining out (category 9) was merged into Groceries** in M001 testing: its assignments were added into Groceries' (September is now £540, October £520) and its transactions moved there.
    - Accounts: Savings changed to type Other, and **Savings is closed**. A £1,800 transfer Savings → Current (transactions 46/47) emptied it first. Savings' starting balance (transaction 3) has the payee "Starting odd" from an edit test; Claude set its `is_starting` by hand on 2026-12-14 (Carel's OK), since migration `0012` matches by payee.
    - **Card `Visa_Starling`** (account 5, payment category 15), test transactions 48–53: -£500 starting debt, £30 on Dining out, £200 on Transport, £30 payment from Current (edited to £35 in M006), £10 refund to Dining out. Since the M001 merge, both Dining out rows are in Groceries.
    - **H006 test import into Current account (account 1):** 18 rows with `import_id`, net +£2,280.88. 10 were added (transactions 54–63, uncategorised). 8 existing ones were stamped: 35–39 and the transfer legs 44, 47 and 51.
    - **Paging Test (account 6):** a checking account created as a **budget** account by mistake. Carel chose to keep it as test data. It holds a 150-row made-up CSV import (1 Sep–20 Oct, memos "Paging test 001"–"150", netting to £0). From M005 testing: row 90 (−£33.26) was deleted, so 149 rows and a balance of +£33.26 remain, and row 151 (Greggs −£73.50, 30 Sep) was categorised as Utilities. `import_mappings` has rows for accounts 1 and 6.
    - **M006 testing:** on Current account, rows 24, 51 and 54 are **reconciled**, and `reconciled_on` is 2026-11-09. Row 51 (the card payment) was edited from −£30 to **−£35**, and its other side, row 52 on Visa_Starling, followed. Mortgage also has `reconciled_on` 2026-11-09 but no reconciled rows. Every adjustment Carel made (rows 214–217) was deleted again. Every other row is uncleared.
    - **M001 testing:**
      - Targets: Groceries is monthly £400 (category 6), Emergency fund a £4,500 balance (12), and Holidays £1,200 by July 2027 (13). Transport's target was removed.
      - New November assignments: Groceries £400 (row 27), Holidays £133.34 (28), Transport £180.90 (29), Emergency fund £54.06 (30).
    - **Ready to Assign (checked 2026-12-14):** September £3,295.00, October £1,313.30, November £5.00, **December £5.00**. The three M002 Phone Bill rows (218–220, −£20 in Phone & Internet) overspent that category; at Carel's request (2026-12-14) £20 a month (Sep–Nov) was moved from Holidays to Phone & Internet (assignments now: Phone & Internet £75/£75/£20, Holidays £1,380/£1,380/£113.34). Holidays was already overspent £500 in October from the Rent merge; it's now £540. Covering from Ready to Assign alone wouldn't have helped: overspending is already taken from the next month.
    - **M002 testing (2026-11-13):**
      - Schedules: **Coffee** (id 2, weekly, Entertainment cat 10, −£3, next 4 Dec 2026) and **Dropbox** (id 3, yearly, new category **Dropbox** id 16 in Bills, −£119.88, next 3 Mar 2027, save up on). Phone Bill (id 1) was deleted.
      - Target 6: Dropbox, `by_date` £119.88, Mar 2027, `repeats`.
      - Rows: Phone Bill 218–220 (1 Sep/Oct/Nov, −£20, Phone & Internet cat 3, now unlinked), Coffee 221–223 (all dated 13 Nov, `scheduled_for` 13/20/27 Nov). A stray Dropbox row (224) was deleted by Carel. 216 transactions in total.
      - Carel briefly added and deleted an empty group (6) while adding Dropbox.
    - **M007 testing (2026-11-17/18):** Coinbase BTC (account 7, Crypto, BTC, 0.3; starting balance 225 £15,000, value change 226 +£1,000), Solana (8, Crypto, SOL, 100, no starting balance row), HL (9, Pension; starting balance 227 £50,000, value change 228 −£1,000). All tracking only.
    - **Since:** the Coffee schedule entered rows 229 and 230 (4 and 11 Dec); next due 18 Dec. 222 transactions in total. No Property account yet (M008 was tested by Carel only via the reports).
    - Don't wipe, reseed or restore without asking.
  - **Firewall:** the app can be reached from 192.168.1.0/24 and 192.168.2.0/24 (the WiFiman VPN). SSH is 192.168.1.0/24 only.
  - **Backups** in `/opt/zerobase/backups/`:
    - The latest is `zerobase-20261214-105443.sql.gz`, before deploying `8f4ffc3`, marking row 3 and moving the £20s.
    - `zerobase-20261124-094942.sql.gz` is from before M003 was deployed (schema `0011`).
    - `zerobase-20261118-223117.sql.gz` is from after M007 testing.
    - `zerobase-20261113-152945.sql.gz` is from before M007 was deployed (schema `0010`).
    - `zerobase-20261113-084038.sql.gz` is from after M002 testing.
    - `zerobase-20261111-185029.sql.gz` is from before M002 was deployed (schema `0009`).
    - `zerobase-20261109-192409.sql.gz` is from just before M001 was deployed (schema `0008`, before any targets).
    - `zerobase-20261109-155529.sql.gz` is from after M006 testing.
    - `zerobase-20261108-194449.sql.gz` is from before M006 (schema `0007`), and `zerobase-20261108-192406.sql.gz` from before M005.
    - `zerobase-20261108-120033.sql.gz` is from before the Paging Test import, and `zerobase-20261107-155225.sql.gz` from before H006 (schema `0006`).

## Completed this session

1. **TASK-M008 (Property accounts), DONE.** Added at Carel's request while planning M003. `property` is always tracking (`TRACKING_KINDS`), valued with Update value; no migration. `TASKS/TASK-M008.md`.
2. **TASK-M003 (reports), DONE**, merged as `42b78a4` on 2026-12-15 after Carel checked the figures were accurate. Decisions A–D and the rules are in `TASKS/TASK-M003.md`. `/reports`: income and spending, spending by category, net worth split into cash and other / investments / property / debt.
3. An independent code review of M003 found two bugs (fixed in `8f4ffc3`); the rest are listed in the task file.
4. CT 161 data changes with Carel's OK: row 3 marked as a starting balance; £20 a month moved from Holidays to Phone & Internet.

## Next steps

1. **Ask Carel which task is next** (M004 trusted proxy, L001 form validation, L002 export, or a follow-up below). Discuss before code; agree a plan (`task-planning` skill), then branch `TASK-XNNN`.
2. **When the back end is done:** plan the UI pass with Carel, including the Reports page layout.
3. Optional: Carel checks on the iPad that a Crypto account's coin and amount now save (open since M007).
4. **When Carel imports a real bank download:** if it doesn't parse or the guessed mapping is off, add an anonymised copy as a fixture in `tests/test_importer.py`, then fix `importer.py`. The real file also decides whether QIF is needed (H006 decision 7).

## Open decisions

- **QIF import:** only if Carel's bank offers QIF rather than OFX (H006 decision 7).
- **Inline category picker on transfer legs:** the budget leg of a budget↔tracking transfer still offers "Uncategorised" in the list's inline picker. If chosen, the leg is just flagged as uncategorised. It's recorded in the task file; fix it only if Carel wants it.
- **HTTPS.** The deployment is plain HTTP. Options are Home_Web_Games' proxy01 or the bundled Caddy. Not started; do it before real use, especially now that it's reachable over the VPN.
- **HTTPS is on hold** at Carel's request (2026-11-09).
- **Targets on hidden categories:** they're kept, but the budget's hidden table shows no target or button. Unhide the category to fund it. Change this only if Carel asks.
- **New-schedule date defaults to today:** today counts as due, so saving enters the first row at once (Carel hit this with Dropbox). Works as agreed; a possible small follow-up (e.g. default to tomorrow, or warn). Only if Carel wants it.
- **Coffee test schedule on CT 161:** it keeps adding −£3 a week to Entertainment. Ask before deleting it.
- **Reports, left from the code review:** migration `0012` would also mark an imported row whose payee is exactly "Starting balance"; the net worth chart looks sparse with a tiny debt beside large assets; light-theme yellow (Property) and aqua (Investments) are under 3:1 contrast. All for the UI pass or only if Carel asks.
- **UI polish is deferred.** Carel wants the back end first (memory `backend-first-priority.md`).

## Failed approaches

- **Rendering pages in a headless Chromium container (`zenika/alpine-chrome`, root, `--no-sandbox`):** blocked by the auto-mode classifier. Not worked around; Carel checks pages in their own browser. The image was pulled on lnx02 (`podman rmi zenika/alpine-chrome` to remove).

- **Claude changing CT 161's firewall:** blocked by the auto-mode classifier ("Security Weaken"), even with Carel's OK in chat. Give Carel the command to run instead. Pasted one-liners can lose characters (the space in `ip saddr` vanished once), so keep `sed` patterns short.
- **Claude deleting merged branches:** blocked by the classifier ("Git Destructive") when bundled into a wrap-up. It worked when Carel asked for it directly and the merge was checked first.
- **Creating PRs from here:** `gh` isn't installed and there's no token. Merge locally with `git merge --no-ff` and push after asking, or Carel merges on GitHub (they did for M007 as PR #4, without saying so; `git pull --ff-only` first shows it).
- **Showing or hiding form parts by a `<select>`'s option (`:has(option:checked)`):** broke saving on Carel's iPad (M007). Radio-driven `:has()` works there (target form). Prefer always-visible fields or radios.
- **Migration tests with explicit primary keys on PostgreSQL:** fixed IDs don't advance the sequence, so a later insert collides. Let the database assign IDs when anything inserts afterwards.
- **Worry that RESTRICT breaks deleting a user (checked 2026-11-02, it doesn't):** on PostgreSQL 16, deleting a user still cascades through categories, accounts and transactions with RESTRICT foreign keys between them, and RESTRICT still blocks deleting a category directly. No need for NO ACTION instead, and no route deletes users anyway.
- **`<input type="month">`:** Carel's browser couldn't type into it or open a picker. Use month and year `<select>`s (see `templates/target.html`).
- **Several `docker compose exec -T` commands in one `ssh '…'` with a heredoc:** the first command reads the heredoc, so the Python one gets nothing and prints nothing. Add `</dev/null` to the psql command, or run them separately. Quotes inside `psql -c` within `sh -c` are fragile (`\x27` fails); `docker compose exec -T db psql -U zerobase -d zerobase -c "…'…'…"` works.
- **Waiting on a background pytest run by grepping its output for "passed":** ruff's "All checks passed!" matches too. Wait for the PostgreSQL container to stop instead.
- **Pushing to `main` without fetching:** rejected once. Always `git pull --ff-only` first.
- **Tests: checking for `value="<id>"` across a whole page** gives false matches, because account and category IDs overlap. Slice out the specific `<select>` first, as `account_pickers()` in `tests/test_accounts.py` does.
- **Tests:** reading `.id` on an ORM object whose row a request deleted raises `ObjectDeletedError` after `expire_all()`. Capture IDs before the request.

## Landmines

- **Reports (M003):**
  - Starting balances are recognised by `transactions.is_starting`, never by payee. Only `add_account` sets it. `save_transaction` clears it when a row moves account or becomes a transfer; a new path that creates starting balances must set it.
  - `cash_flow()` holds a **third** copy of the uncategorised rule (with `build_budget()` and `transaction_list.filtered()`). A test compares it with the list; change all three together.
  - A starting balance is left out only when it's in the inflow category; in a spending category it counts as spending (matches the budget's activity, which a test checks).
  - Budget↔tracking transfers with a category are "moved to tracking accounts", not spending. Net worth: below zero is debt, else by kind (`INVESTMENT_KINDS`, `PROPERTY`, everything else is cash and other).
  - Charts are server-drawn SVG (`charts.py` + `reports.html`); the CSP forbids inline styles, so colours are CSS classes (`.s-income` etc.). Hover text is SVG `<title>`, which doesn't work by touch; the tables carry the figures.
  - `test_five_years_load_quickly` times the page (under 0.5 s); it could flake on a slow CI runner.

- **Task bookkeeping:** the task file is the source of truth. Any status change updates the task file **and** the `TASKS/TASKS.md` row in the same commit. One branch per task, named `TASK-XNNN`.
- **Schema changes need a migration.** Add a new revision in `src/zerobase/migrations/versions/`; `test_upgrade_reaches_head_and_matches_the_models` catches drift.
- **Targets (M001):**
  - Only standard categories take targets: `build_budget` ignores any other, and the routes return 404.
  - `assign_cap()` calls `build_budget` once per month, from the month shown to the latest assignment or transaction plus one, up to 24 months ahead. Schedules aren't rows until entered, so they don't extend it.
  - The by-month share uses `V − A` (the balance before this month's assigning), so assigning part of it doesn't shrink the share.
  - The assigned inputs are swapped by htmx only after a quick-assign (`inputs=True`), never after typing, so focus isn't lost.
  - A new path that deletes categories must delete its `Target`, because SQLite doesn't enforce the CASCADE.
  - The target form's month and year fields are shown or hidden with CSS `:has()`.
- **Investment accounts (M007):**
  - `TRACKING_KINDS` (the three investments plus `property`, M008) are forced off budget on add, whatever the form sends; a budget account can't be switched to one (refused, and not offered).
  - `accounts.quantity` is `ExactDecimal` (decimal text, `String(48)`), not `NUMERIC`, so SQLite never rounds it through a float.
  - The coin fields are saved only for Crypto and cleared when the type changes away from it; other types ignore what's sent.
  - Update value works from the balance **on the chosen date**, locks the account row, and is 404 on budget and closed accounts. Posting the same value twice adds one row.
- **Schedules (M002):**
  - `enter_due()` runs inside `deps.current_user`, so **any authenticated request can enter rows**, including the POST under test. In tests, set up state (e.g. close the account) before creating the schedule.
  - `deps.py` imports `schedules` inside the function: `schedules → entry → deps` would be circular.
  - The "N entered" notice is a session counter, popped only by full pages (`templating.render`, names not starting with `_`).
  - Each schedule enters in its own savepoint with a `FOR UPDATE` lock. Dates already entered are passed over, so editing the next date backwards doesn't wedge the schedule.
  - "Enter now" dates the row **today**, with `scheduled_for` the due date.
  - A new path that deletes accounts or categories must handle schedules: accounts go through `schedules.delete_schedule()`; `category_in_use()` counts schedules and `merge_category()` moves them.
  - A repeating by-date target's December "needs" goes *up* when November wasn't funded (spread over fewer months). That's the design; Claude predicted it wrongly once in testing.
  - "Today" is the server's local date.
- **Transaction list (M005):**
  - The `category=none` filter in `transaction_list.filtered()` copies `build_budget()`'s uncategorised rule. Change both together; a test compares them.
  - Redirects after a POST go through `ListFilters.from_back(back).url()`. Never redirect to a raw `back` value: that would be an open redirect.
  - `/transactions` reads its query string by hand (`from` is a Python keyword), and bad values are dropped, not refused.
  - The add-account form ticks "Budget account" by default, and it can't be changed later. Tell Carel to untick it for a test account.
- **Reconciliation (M006):**
  - The cleared balance counts `cleared` and `reconciled`. On an existing account whose rows are all uncleared, including the starting balance, it's £0. So a reconcile there turns the whole bank balance into the adjustment. Clear the rows first.
  - The reconcile difference is worked out again on every POST, so posting twice can't add two adjustments.
  - `_locked()` checks **both** sides of a transfer. Each side has its own status.
  - The CSP allows no inline JavaScript, so confirmations are server-side ticks (`confirm_reconciled=1`), not `confirm()` dialogs.
  - On a reconciled row, the inline category picker needs no tick. That's deliberate.
  - `parse_money("-114,34")` reads the comma as a thousands separator (−£11,434.00). That's fine for UK users, but worth knowing for European formats.
- **Imports (H006):**
  - **Mapping guess:** an out/in pair of columns is looked for before a single amount column. Keep it that way: bank headers like "Debit Amount" contain the word "amount".
  - **File text between steps:** it travels in a hidden form field. The routes read their own form through `import_form`, with a 4 MB field limit; Starlette's default is 1 MB, and decoded Windows-1252 text can be longer than the upload. Uploads are capped at 1 MB (`importer.MAX_BYTES`).
  - **Import IDs:** `ofx:<FITID>` for OFX, `<date>:<amount>:<n>` for CSV. The likely-match rule also covers transactions imported in the other format.
  - **Saved settings:** `import_mappings.settings` is JSON: `{"csv": {"mapping", "header"}, "ofx": {"account_number"}}`.
  - **Deleting accounts:** a new path that deletes accounts must also delete its `ImportMapping`, because SQLite doesn't enforce the CASCADE.
  - **Tests:** Jinja escapes `'` in *variables* as `&#39;`, but not in the template's own text. Assertions must match that.
  - **`Row` and `Existing` have a field named `date`.** `importer.py` needs `from __future__ import annotations`, or the `date | None` annotation fails.
- **Credit cards (H005):**
  - `build_budget()` must keep payment categories out of `category_ids`. They come from `ledger.payment_categories`, and a category passed both ways would be rolled twice.
  - Starting debt is a card transaction in the card's own payment category. It's debt, not activity.
  - A refund lowers the debt and the payment category's Available by the same amount, so the amount needed doesn't change.
  - A card's edit page only offers the "Credit card" type. That's deliberate: the type is fixed.
  - **Known edges, left alone:** editing the starting debt to a positive amount doesn't reach Ready to Assign, and a transfer from a card to a budget account (a cash advance) counts as reversing a payment.
  - **SQLite with foreign keys switched on refuses to delete a user** because of the RESTRICT keys. This predates H005. The app never switches them on in SQLite, and PostgreSQL cascades cleanly, so that test runs on PostgreSQL only.
- **Transfers:**
  - Both legs point at each other through `transfer_id`. `Transaction.transfer` is **viewonly**, so set the IDs directly (`_save()` flushes, then links them).
  - **SQLite doesn't enforce FKs here**, so the app deletes the other leg. Any new delete path (e.g. H006 import) must delete or unlink the other leg itself. H004 sidesteps this: it only deletes accounts with no transactions.
  - The category lives on the budget leg only.
  - `takes_category` needs `transfer.account` loaded.
- **Categories (H003):**
  - Deleting a category goes through `merge_category()`, or `db.delete` only when `category_in_use()` is false. PostgreSQL refuses anything else (RESTRICT); SQLite doesn't enforce foreign keys.
  - `build_budget()` returns hidden categories in `view.hidden`, not in the groups. Any new total must include both.
  - On the original demo data, November's Ready to Assign was £1,000 below October's because of an October overspend. That's the overspending rule, not a bug.
- **Accounts (H004):**
  - `transactions.account_id` is RESTRICT, so a new path that deletes accounts must check for transactions first.
  - Closed accounts are still returned by `account_balances()` and `_pickers()`. Filtering happens in the templates (`_macros.html`, `transactions.html`, `accounts.html`), so a new picker must do the same.
- **Read-only budget checks on CT 161:** run `build_budget` in `docker compose exec -T app python -` with `make_session_factory(make_engine(get_settings().database_url))`, then `db.rollback()`.
- **Testing with Carel on CT 161:** check the database after each step. The UI can look right while saving the wrong thing; an earlier bug in saving plain transactions was only caught that way. Read-only query: `docker compose exec -T db sh -c "psql -U \$POSTGRES_USER -d \$POSTGRES_DB -c '...'"` in `/opt/zerobase`. App request logs: `docker compose logs app`.
- **Inflow category:**
  - Stored as `categories.kind = 'inflow'`, `group_id` NULL, one per user.
  - Deleting it would uncategorise all income, so the H003 routes refuse it (404).
  - `/budget/assign` returns 404 for it.
- **`inflow_category()`** only `flush()`es, so callers must commit. `_pickers()` commits on purpose, even on GET.
- **Redeploying CT 161:** `ssh root@192.168.1.50 'cd /opt/zerobase && git fetch -q origin && git checkout -q <branch> && git reset -q --hard origin/<branch> && docker compose up -d --build'`. Run `./scripts/backup.sh` first if the deploy includes a migration or data changes. Never touch other guests (VMIDs 100–160).
- **PostgreSQL tests locally:** `podman run -d --rm --name zb-pg -e POSTGRES_PASSWORD=t -e POSTGRES_DB=zb -p 55432:5432 docker.io/library/postgres:16`, then `ZEROBASE_TEST_DATABASE_URL=postgresql+psycopg://postgres:t@127.0.0.1:55432/zb .venv/bin/python -m pytest -q`.
- **Demo seed script:** don't rerun `deploy/lxc/seed_demo.py` on CT 161.
- **Known gap, not fixed:** `HEAD /` returns 405.
- **App port on CT 161:** the app is published on port 80, so checks from the CT against `127.0.0.1:8000` get connection refused.
- **`TASKS/TASKS.md`:** its Quick Reference says to move finished tasks to the archive table, but H002–H005 are still marked DONE in the High Priority table. Tidy them together if Carel wants it.
- **Commit attribution:** commits end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`, plus the `Claude-Session:` line when the session gives one.
- **Pronouns:** Carel's pronouns haven't been stated, so use "they" or the name in docs. A slip in the H006 plan was corrected.
