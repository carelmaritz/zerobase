"""Friendly errors where forms used to fail silently or with a bare error page (TASK-L001)."""

from datetime import date

import pytest
from sqlalchemy import func, select
from test_web import HX, PASSWORD, _add_transfer, _transfer_setup

from zerobase.models import Category, CategoryGroup, Transaction, User
from zerobase.security import hash_password

TODAY = date.today().isoformat()


@pytest.fixture
def s(client, db):
    setup = _transfer_setup(client, db)
    client.post(
        "/transactions",
        data={"account_id": setup["current"], "when": TODAY, "payee": "Tesco", "outflow": "12"},
    )
    setup["tesco"] = db.scalar(select(Transaction).where(Transaction.payee == "Tesco"))
    other = User(email="other@example.com", password_hash=hash_password(PASSWORD))
    db.add(other)
    db.flush()
    group = CategoryGroup(user_id=other.id, name="Theirs")
    db.add(group)
    db.flush()
    theirs = Category(user_id=other.id, group_id=group.id, name="Theirs")
    db.add(theirs)
    db.commit()
    setup["their_category"], setup["their_group"] = theirs.id, group.id
    return setup


def gone_category(db) -> int:
    """An ID no category has: as if it was deleted or merged in another tab."""
    return db.scalar(select(func.max(Category.id))) + 100


def count(db) -> int:
    db.expire_all()
    return db.scalar(select(func.count(Transaction.id)))


# --- 1: the transaction form -------------------------------------------------------------


@pytest.mark.parametrize("which", ["gone", "theirs"])
def test_adding_with_a_missing_category_shows_the_form_again(client, db, s, which):
    bad = gone_category(db) if which == "gone" else s["their_category"]
    before = count(db)
    data = {"account_id": s["current"], "when": TODAY, "payee": "Shop", "outflow": "5"}
    response = client.post("/transactions", data={**data, "category_id": bad})
    assert response.status_code == 400
    assert "That category no longer exists. Choose another." in response.text
    assert 'value="Shop"' in response.text  # what was typed is kept
    assert count(db) == before


def test_editing_with_a_missing_category_shows_the_form_again(client, db, s):
    tesco = s["tesco"]
    data = {"account_id": s["current"], "when": TODAY, "payee": "Tesco", "outflow": "99"}
    response = client.post(
        f"/transactions/{tesco.id}/edit", data={**data, "category_id": gone_category(db)}
    )
    assert response.status_code == 400 and "no longer exists" in response.text
    db.refresh(tesco)
    assert tesco.amount == -1200


@pytest.mark.parametrize("bad", ["abc", "9" * 30, "-1", "²", "①", "1000000000"])
def test_nonsense_category_ids_are_refused_politely(client, db, s, bad):
    data = {"account_id": s["current"], "when": TODAY, "outflow": "5", "category_id": bad}
    response = client.post("/transactions", data=data)
    assert response.status_code == 400 and "Choose a valid category." in response.text


def test_a_schedule_with_a_missing_category_shows_the_form_again(client, db, s):
    data = {
        "account_id": s["current"],
        "when": "2099-01-01",
        "payee": "Gym",
        "outflow": "30",
        "category_id": gone_category(db),
        "unit": "month",
        "interval": "1",
    }
    response = client.post("/scheduled", data=data)
    assert response.status_code == 400 and "no longer exists" in response.text


# --- 2: adding groups and categories on the budget page ----------------------------------


def test_a_blank_group_name_is_explained(client, db, s):
    before = db.scalar(select(func.count(CategoryGroup.id)))
    response = client.post("/budget/groups", data={"name": "   ", "month": "2026-03"})
    assert response.status_code == 400
    assert "Give the group a name (up to 60 characters)." in response.text
    assert "March 2026" in response.text  # the month the form was on
    assert db.scalar(select(func.count(CategoryGroup.id))) == before


@pytest.mark.parametrize("name", ["   ", "x" * 61])
def test_a_bad_category_name_is_explained(client, db, s, name):
    group = db.scalar(select(Category.group_id).where(Category.id == s["groceries"]))
    response = client.post("/budget/categories", data={"name": name, "group_id": group})
    assert response.status_code == 400
    assert "Give the category a name (up to 60 characters)." in response.text


@pytest.mark.parametrize("which", ["theirs", "gone", "nonsense", "card payments"])
def test_adding_to_a_missing_group_is_explained(client, db, s, which):
    groups = {
        "theirs": s["their_group"],
        "gone": db.scalar(select(func.max(CategoryGroup.id))) + 100,
        "nonsense": "9" * 30,
    }
    if which == "card payments":
        me = db.scalar(select(User.id).where(User.email == "me@example.com"))
        db.add(CategoryGroup(user_id=me, name="Credit Card Payments", kind="card_payments"))
        db.commit()
        groups[which] = db.scalar(select(func.max(CategoryGroup.id)))
    before = db.scalar(select(func.count(Category.id)))
    response = client.post("/budget/categories", data={"name": "New", "group_id": groups[which]})
    assert response.status_code == 400
    assert "That group no longer exists." in response.text
    assert db.scalar(select(func.count(Category.id))) == before


# --- 3: the list's inline category picker ------------------------------------------------


def picker(client, txn, category, hx=True):
    return client.post(
        f"/transactions/{txn.id}/category",
        data={"category_id": category, "back": "q=Tesco"},
        headers=HX if hx else {},
    )


def test_picker_with_a_missing_category_says_so_and_puts_the_old_one_back(client, db, s):
    tesco = s["tesco"]
    picker(client, tesco, s["groceries"])
    response = picker(client, tesco, gone_category(db))
    assert response.status_code == 200
    assert response.headers["hx-retarget"] == f"#category-{tesco.id}"
    assert response.headers["hx-reswap"] == "outerHTML"
    assert 'role="alert">That category no longer exists. Choose another.</small>' in response.text
    assert f'<option value="{s["groceries"]}" selected>Groceries</option>' in response.text
    assert 'name="back" value="q=Tesco"' in response.text
    db.refresh(tesco)
    assert tesco.category_id == s["groceries"]


def test_picker_refusal_without_htmx_shows_the_list_with_the_error(client, db, s):
    response = picker(client, s["tesco"], s["their_category"], hx=False)
    assert response.status_code == 400
    assert "That category no longer exists." in response.text
    assert 'name="q" value="Tesco"' in response.text


def test_picker_refuses_a_card_payment_category_with_a_message(client, db, s):
    client.post(
        "/accounts",
        data={"name": "Visa", "kind": "credit_card", "opening_balance": "-50"},
    )
    payment = db.scalar(select(Category).where(Category.kind == "card_payment"))
    response = picker(client, s["tesco"], payment.id)
    assert "record a transfer to it" in response.text and "hx-retarget" in response.headers


def test_picker_still_saves_quietly(client, db, s):
    response = picker(client, s["tesco"], s["groceries"])
    assert response.status_code == 204
    assert picker(client, s["tesco"], "").status_code == 204  # a plain row can be cleared
    db.refresh(s["tesco"])
    assert s["tesco"].category_id is None


# --- the transfer gap --------------------------------------------------------------------


def test_a_transfer_out_of_the_budget_cant_be_uncategorised_in_the_list(client, db, s):
    _add_transfer(client, s["current"], s["mortgage"], category_id=s["groceries"])
    leg = db.scalar(
        select(Transaction).where(
            Transaction.account_id == s["current"], Transaction.transfer_id.is_not(None)
        )
    )
    page = client.get("/transactions").text
    form = page[page.index(f'id="category-{leg.id}"') :]
    form = form[: form.index("</form>")]
    assert "Uncategorised" not in form  # not offered
    response = picker(client, leg, "")
    assert "A transfer into or out of the budget needs a category." in response.text
    db.refresh(leg)
    assert leg.category_id == s["groceries"]


def test_an_uncategorised_plain_row_still_offers_uncategorised(client, db, s):
    page = client.get("/transactions").text
    form = page[page.index(f'id="category-{s["tesco"].id}"') :]
    assert '<option value="">Uncategorised</option>' in form[: form.index("</form>")]


def test_a_transfer_inside_the_budget_has_no_picker(client, db, s):
    _add_transfer(client, s["current"], s["savings"])
    leg = db.scalar(
        select(Transaction).where(
            Transaction.account_id == s["current"], Transaction.transfer_id.is_not(None)
        )
    )
    assert f'id="category-{leg.id}"' not in client.get("/transactions").text
    assert picker(client, leg, s["groceries"]).status_code == 204  # ignored, as before
    db.refresh(leg)
    assert leg.category_id is None


# --- 4: an absurd month ------------------------------------------------------------------


@pytest.mark.parametrize("month", ["99999999999999999999-1", "2026-99999999999999999999", "x"])
def test_an_absurd_month_shows_this_month(client, s, month):
    response = client.get(f"/budget?month={month}")
    assert response.status_code == 200
    assert f"{date.today():%B %Y}" in response.text


def test_a_unicode_digit_group_is_explained(client, db, s):
    response = client.post("/budget/categories", data={"name": "New", "group_id": "²"})
    assert response.status_code == 400 and "That group no longer exists." in response.text


@pytest.mark.parametrize("bad", ["²", "9" * 30])
def test_a_nonsense_transfer_account_is_refused_politely(client, db, s, bad):
    data = {"account_id": s["current"], "when": TODAY, "outflow": "5", "transfer_account_id": bad}
    response = client.post("/transactions", data=data)
    assert response.status_code == 400
    assert "Choose a valid account to transfer to or from." in response.text


@pytest.mark.parametrize("bad", ["²", "9" * 30])
def test_nonsense_ids_in_the_list_address_are_dropped(client, s, bad):
    assert client.get(f"/transactions?account_id={bad}&category={bad}").status_code == 200


def test_ids_with_leading_zeros_still_work(client, db, s):
    response = picker(client, s["tesco"], f"0000000{s['groceries']}")
    assert response.status_code == 204
    db.refresh(s["tesco"])
    assert s["tesco"].category_id == s["groceries"]


def test_the_redrawn_picker_works_and_clears_its_error_after_a_save(client, db, s):
    tesco = s["tesco"]
    refused = picker(client, tesco, gone_category(db)).text
    # A working form: htmx posts it again on the next change, and focus can return to it.
    assert f'id="category-{tesco.id}"' in refused and 'hx-trigger="change"' in refused
    assert f'id="category-select-{tesco.id}"' in refused
    assert 'aria-describedby="category-error-' in refused
    assert '<input type="hidden" name="refused" value="1">' in refused
    saved = client.post(
        f"/transactions/{tesco.id}/category",
        data={"category_id": s["groceries"], "back": "", "refused": "1"},
        headers=HX,
    )
    assert saved.status_code == 200 and saved.headers["hx-reswap"] == "outerHTML"
    assert "field-error" not in saved.text and "aria-describedby" not in saved.text
    assert 'name="refused"' not in saved.text
    assert f'<option value="{s["groceries"]}" selected>Groceries</option>' in saved.text


def _out_of_budget_leg(client, db, s):
    _add_transfer(client, s["current"], s["mortgage"], category_id=s["groceries"])
    return db.scalar(
        select(Transaction).where(
            Transaction.account_id == s["current"], Transaction.transfer_id.is_not(None)
        )
    )


def test_an_uncategorised_transfer_leg_is_still_offered_uncategorised(client, db, s):
    leg = _out_of_budget_leg(client, db, s)
    leg.category_id = None  # e.g. from before this check existed
    db.commit()
    page = client.get("/transactions").text
    form = page[page.index(f'id="category-{leg.id}"') :]
    assert '<option value="">Uncategorised</option>' in form[: form.index("</form>")]


def test_needs_a_category_without_htmx_shows_the_list(client, db, s):
    response = picker(client, _out_of_budget_leg(client, db, s), "", hx=False)
    assert response.status_code == 400
    assert "A transfer into or out of the budget needs a category." in response.text
