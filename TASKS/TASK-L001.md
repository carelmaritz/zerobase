# TASK-L001: Form validation loose ends

**Status**: IN_PROGRESS
**Priority**: L - Low
**Effort**: S - 1-2 days
**Assigned**: Claude
**Created**: 2026-10-21
**Started**: 2026-12-15
**Completed**:
**Branch**: TASK-L001
**Dependencies**: None

---

## Objective

Give the user a clear message wherever a form currently fails silently or returns a bare error page.

---

## Background

Found while reviewing the scaffold:

1. `_validate()` (`routers/transactions.py`, shared by add and edit since TASK-H001) wraps `owned_category(...)` in `try/except ValueError` meant to show "Choose a valid category." But `owned_category` raises `HTTPException(404)`, so a category ID that exists but belongs to someone else (or was just deleted in another tab) returns a bare 404 instead of the form with an error. Only non-numeric input reaches the friendly message.
2. `add_group` and `add_category` (`routers/budget.py`) silently ignore an empty or over-60-character name and redirect back with no message. `add_category` also silently ignores a group ID that isn't the user's.
3. `set_category` returns a bare 400/404 for bad IDs. For an htmx request the user sees nothing happen.
4. `budget.parse_month` catches only `ValueError`, so `/budget?month=99999999999999999999-1` gives a 500 (`OverflowError`). Found in the M003 code review (2026-11-24); the reports page already catches both.

5. **The transfer gap** (from TASK-H002's open decisions): the list's inline picker offered "Uncategorised" on the budget leg of a budget↔tracking transfer, which the edit form refuses. Added at Carel's request (2026-12-15).

None of these lose data; they're confusing.

## Agreed with Carel (2026-12-15)

- (1) The form is shown again with "That category no longer exists. Choose another." (or "Choose a valid category." for nonsense). Covers add, edit and scheduled transactions (shared validator).
- (2) The budget page is shown again with "Give the group (category) a name (up to 60 characters)." or "That group no longer exists."
- (3) The picker is put back to the saved category with a short error beside it.
- (4) A nonsense month shows this month.
- (5) The picker doesn't offer "Uncategorised" on such a leg (unless it has none yet), and the server refuses it with "A transfer into or out of the budget needs a category."
- A deleted *account* in another tab still gives a 404 (rare: accounts with transactions can't be deleted).

---

## Technical Requirements

- (1) Catch the not-found case and show the form error, or check ownership without raising.
- (2) Show an error on the budget page (the `_page` helper already supports `error`).
- (3) For htmx requests return something the page can display, or keep the select's previous value.

### Success Criteria
- [x] Each case above shows a human-readable message and changes nothing
- [x] Tests for each case

### Out of Scope

- Redesigning error display generally.
- Redesigning TASK-H001's shared validation helper beyond fixing (1) in it. The same applies to a foreign account ID (`owned_account` also raises 404).

---

## Freedom

**Free to decide**: Wording, exact mechanism.

**Ask first**: Nothing expected.

---

## Implementation Plan

### Phase 1
- [x] Fix (1)–(5) with tests

---

## Work Completed

2026-12-15 (branch `TASK-L001`):
- `entry.usable_category()` returns the category or a message, never a 404; `validate_transaction` and `set_category` use it. It refuses IDs too long for a database integer.
- `routers/budget.py`: `add_group`/`add_category` show the budget page with an error (400); the group ID is read as text so a nonsense one gets the message too.
- `set_category`: on a refusal, an htmx request gets the picker re-rendered (`_category_picker.html`, macro `category_picker`) with `HX-Retarget`/`HX-Reswap: outerHTML`, status 200 (htmx doesn't swap 4xx by default); without htmx, the list with the error (400). Success is still a silent 204.
- `budget.parse_month` also catches `OverflowError`.
- Independent code review, then fixed: `isdigit()` accepts "²" but `int()` refuses it (a new 500), so every posted or typed ID now goes through `deps.parse_id()` (ASCII digits, at most nine significant), including older spots (transfer account, list filters, import rows, schedule interval, target year); a huge transfer account ID no longer gives a 500. After a refusal, the next successful change redraws the picker without the error (the form sends `refused=1`); the select has a stable id so htmx keeps keyboard focus.
- Tests: `tests/test_form_errors.py`. 425 pass on SQLite (1 skipped), 426 on PostgreSQL.
- Still a 500, left alone (outside this task): a huge number in an `int`-typed path or form parameter, e.g. `/transactions/99999999999999999999/edit` or `account_id` on the add form.

---

## Failed Approaches

None yet.

---

## Testing

### Test Cases
- [ ] Post a transaction with another user's category ID: 400 with message
- [ ] Add a category with a blank name: error shown
- [ ] Add a category to another user's group: error or 404, nothing created

---

## Related Tasks

- **Depends On**: None
- **Blocks**: None
- **Related**: TASK-H001, TASK-H003

---

*Last Updated: 2026-12-15 by Claude*
