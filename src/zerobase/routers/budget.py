from datetime import date, timedelta

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..budget import CategoryLine, add_months, build_budget, fund, month_start, parse_month
from ..deps import current_user, get_db, owned_category
from ..models import Assignment, Category, CategoryGroup, User
from ..money import parse_money
from ..templating import render
from ..transaction_list import UNCATEGORISED, ListFilters

router = APIRouter()

MAX_NAME_LENGTH = 60
GROUP_NAME_ERROR = f"Give the group a name (up to {MAX_NAME_LENGTH} characters)."
CATEGORY_NAME_ERROR = f"Give the category a name (up to {MAX_NAME_LENGTH} characters)."


def _month_param(value: str | None) -> date:
    return parse_month(value, month_start(date.today()))


def _back(month: date) -> RedirectResponse:
    return RedirectResponse(f"/budget?month={month:%Y-%m}", status_code=303)


@router.get("/")
def home():
    return RedirectResponse("/budget", status_code=303)


def _page(
    request: Request,
    db: Session,
    user: User,
    selected: date,
    error: str | None = None,
    status: int = 200,
):
    context = {
        "user": user,
        "active": "budget",
        "view": build_budget(db, user.id, selected),
        "month_key": f"{selected:%Y-%m}",
        "month_label": f"{selected:%B %Y}",
        "prev_month": f"{add_months(selected, -1):%Y-%m}",
        "next_month": f"{add_months(selected, 1):%Y-%m}",
        # The budget counts uncategorised transactions up to the month's end, so the link does too.
        "uncategorised_url": ListFilters(
            category=UNCATEGORISED, end=add_months(selected, 1) - timedelta(days=1)
        ).url(),
        "error": error,
    }
    return render(request, "budget.html", context, status_code=status)


@router.get("/budget", response_class=HTMLResponse)
def budget_page(
    request: Request,
    month: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return _page(request, db, user, _month_param(month))


@router.post("/budget/assign")
def assign(
    request: Request,
    category_id: int = Form(...),
    month: str = Form(...),
    amount: str = Form(""),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    category = owned_category(db, user, category_id)
    if category.is_inflow:  # Ready to Assign is the source of assignments, not an envelope
        raise HTTPException(status_code=404, detail="Category not found")
    selected = _month_param(month)

    error = None
    try:
        minor = parse_money(amount) if amount.strip() else 0
    except ValueError as exc:
        error, minor = str(exc), None

    if minor is not None:
        existing = db.scalar(
            select(Assignment).where(
                Assignment.category_id == category.id, Assignment.month == selected
            )
        )
        if existing and minor == 0:
            db.delete(existing)
        elif existing:
            existing.amount = minor
        elif minor != 0:
            db.add(
                Assignment(user_id=user.id, category_id=category.id, month=selected, amount=minor)
            )
        db.commit()

    if request.headers.get("hx-request"):
        # Only the numbers change; the inputs stay put so tabbing between rows keeps focus.
        return _oob(request, db, user, selected, error)
    if error:
        return _page(request, db, user, selected, error, 400)
    return _back(selected)


def _oob(request: Request, db: Session, user: User, month: date, error, *, inputs=False):
    context = {
        "view": build_budget(db, user.id, month),
        "month_key": f"{month:%Y-%m}",
        "error": error,
        "inputs": inputs,
    }
    return render(request, "_budget_oob.html", context)


def _fund(request: Request, db: Session, user: User, month: date, lines: list[CategoryLine]):
    """Quick-assign ``lines``' underfunded amounts, within Ready to Assign (TASK-M001)."""
    short = fund(db, user.id, month, lines)
    db.commit()
    error = None
    if short:
        names = ", ".join(line.category.name for line in short)
        error = (
            "Ready to Assign (this month or a later one) ran out before these were fully "
            f"funded: {names}."
        )
    if request.headers.get("hx-request"):
        return _oob(request, db, user, month, error, inputs=True)
    if error:
        return _page(request, db, user, month, error, 400)
    return _back(month)


@router.post("/budget/fund")
def fund_category(
    request: Request,
    category_id: int = Form(...),
    month: str = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    category = owned_category(db, user, category_id)
    if category.kind != "standard":
        raise HTTPException(status_code=404, detail="Category not found")
    selected = _month_param(month)
    view = build_budget(db, user.id, selected)
    lines = [
        line
        for line in [*view.hidden, *(ln for block in view.groups for ln in block.lines)]
        if line.category.id == category.id and line.underfunded
    ]
    return _fund(request, db, user, selected, lines)


@router.post("/budget/fund-all")
def fund_all(
    request: Request,
    month: str = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    selected = _month_param(month)
    return _fund(request, db, user, selected, build_budget(db, user.id, selected).fundable())


def clean_name(name: str) -> str | None:
    name = name.strip()
    return name if 0 < len(name) <= MAX_NAME_LENGTH else None


@router.post("/budget/groups")
def add_group(
    request: Request,
    month: str = Form(""),
    name: str = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    selected = _month_param(month)
    cleaned = clean_name(name)
    if cleaned is None:
        return _page(request, db, user, selected, GROUP_NAME_ERROR, 400)
    next_order = db.scalar(
        select(func.coalesce(func.max(CategoryGroup.sort_order), -1) + 1).where(
            CategoryGroup.user_id == user.id
        )
    )
    db.add(CategoryGroup(user_id=user.id, name=cleaned, sort_order=next_order))
    db.commit()
    return _back(selected)


@router.post("/budget/categories")
def add_category(
    request: Request,
    month: str = Form(""),
    group_id: str = Form(""),
    name: str = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    selected = _month_param(month)
    group_id = group_id.strip()
    group = (
        db.get(CategoryGroup, int(group_id)) if group_id.isdigit() and len(group_id) < 10 else None
    )
    # The card payments group only ever holds the cards' own payment categories.
    if group is None or group.user_id != user.id or group.kind != "standard":
        error = "That group no longer exists. Add the category to another group."
        return _page(request, db, user, selected, error, 400)
    cleaned = clean_name(name)
    if cleaned is None:
        return _page(request, db, user, selected, CATEGORY_NAME_ERROR, 400)
    next_order = db.scalar(
        select(func.coalesce(func.max(Category.sort_order), -1) + 1).where(
            Category.user_id == user.id
        )
    )
    db.add(Category(user_id=user.id, group_id=group.id, name=cleaned, sort_order=next_order))
    db.commit()
    return _back(selected)
