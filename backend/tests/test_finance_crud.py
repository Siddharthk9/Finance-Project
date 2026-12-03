"""Tests for Income, Expenses, Budgets, Savings, Dashboard, and User Isolation."""

from datetime import date
from tests.conftest import register_and_get_headers


def test_full_finance_crud_and_user_isolation(client):
    headers_a = register_and_get_headers(client, "usera@example.com", "User A")
    headers_b = register_and_get_headers(client, "userb@example.com", "User B")

    today = date.today()
    month_str = today.strftime("%Y-%m")

    # Income CRUD
    inc = client.post(
        "/api/income",
        headers=headers_a,
        json={
            "source": "Salary",
            "amount": 90000,
            "description": "Monthly salary",
            "date": today.isoformat(),
            "is_recurring": True,
        },
    )
    assert inc.status_code == 201
    inc_id = inc.json()["id"]

    # User B cannot update or delete User A's income
    assert (
        client.put(f"/api/income/{inc_id}", headers=headers_b, json={"amount": 100}).status_code
        == 404
    )
    assert client.delete(f"/api/income/{inc_id}", headers=headers_b).status_code == 404

    # Expense CRUD
    exp1 = client.post(
        "/api/expenses",
        headers=headers_a,
        json={
            "title": "Groceries",
            "category_name": "Food",
            "amount": 6000,
            "description": "Supermarket",
            "date": today.isoformat(),
            "payment_method": "UPI",
        },
    )
    assert exp1.status_code == 201
    exp_id = exp1.json()["id"]

    exp2 = client.post(
        "/api/expenses",
        headers=headers_a,
        json={
            "title": "Apartment Rent",
            "category_name": "Rent",
            "amount": 25000,
            "date": today.isoformat(),
            "payment_method": "Bank Transfer",
        },
    )
    assert exp2.status_code == 201

    # Search filter
    food_only = client.get("/api/expenses?search=Groceries", headers=headers_a)
    assert food_only.status_code == 200
    assert len(food_only.json()) == 1

    # Budget CRUD & utilization
    bud = client.post(
        "/api/budgets",
        headers=headers_a,
        json={"category_name": "Food", "month": month_str, "amount_limit": 5000},
    )
    assert bud.status_code == 201
    assert bud.json()["spent"] == 6000
    assert bud.json()["status"] == "exceeded"

    # Savings goal CRUD + contribution
    sav = client.post(
        "/api/savings",
        headers=headers_a,
        json={
            "title": "Laptop Fund",
            "target_amount": 50000,
            "current_amount": 10000,
            "monthly_contribution": 10000,
        },
    )
    assert sav.status_code == 201
    sav_id = sav.json()["id"]
    assert sav.json()["remaining_amount"] == 40000

    contrib = client.post(
        f"/api/savings/{sav_id}/contribute",
        headers=headers_a,
        json={"amount": 5000, "notes": "Bonus deposit"},
    )
    assert contrib.status_code == 200
    assert contrib.json()["current_amount"] == 15000
    assert contrib.json()["remaining_amount"] == 35000

    # Dashboard summary & analytics
    summary = client.get("/api/dashboard/summary", headers=headers_a)
    assert summary.status_code == 200
    s_data = summary.json()
    assert s_data["total_income"] == 90000
    assert s_data["total_expenses"] == 31000
    assert s_data["available_balance"] == 59000
    assert s_data["total_savings"] == 15000
    assert len(s_data["budget_alerts"]) == 1

    analytics = client.get("/api/dashboard/analytics", headers=headers_a)
    assert analytics.status_code == 200
    assert len(analytics.json()["expense_by_category"]) == 2

    # User B's dashboard must be completely empty
    b_summary = client.get("/api/dashboard/summary", headers=headers_b).json()
    assert b_summary["total_income"] == 0
    assert b_summary["total_expenses"] == 0

    # Delete expense works
    assert client.delete(f"/api/expenses/{exp_id}", headers=headers_a).status_code == 200
