"""Tests for Scikit-learn ExpensePredictor and ExpenseAnomalyDetector."""

from app.ml.anomaly_detection import ExpenseAnomalyDetector
from app.ml.expense_prediction import ExpensePredictor


def test_expense_predictor_handles_insufficient_and_sufficient_data():
    predictor = ExpensePredictor()

    empty_res = predictor.predict([])
    assert empty_res["sufficient_data"] is False
    assert empty_res["next_month_estimate"] == 0.0

    one_month = predictor.predict(
        [{"date": "2026-01-10", "amount": 12000, "category_name": "Rent"}]
    )
    assert one_month["sufficient_data"] is False
    assert one_month["next_month_estimate"] == 12000.0

    multi_month = predictor.predict(
        [
            {"date": "2026-01-10", "amount": 20000, "category_name": "Rent"},
            {"date": "2026-02-10", "amount": 22000, "category_name": "Rent"},
            {"date": "2026-03-10", "amount": 24000, "category_name": "Rent"},
            {"date": "2026-04-10", "amount": 26000, "category_name": "Rent"},
        ],
        horizon_months=3,
    )
    assert multi_month["sufficient_data"] is True
    assert multi_month["trend"] == "increasing"
    assert len(multi_month["predictions"]) == 3
    assert multi_month["next_month_estimate"] > 24000


def test_anomaly_detector_flags_outlier():
    detector = ExpenseAnomalyDetector()

    too_few = detector.detect(
        [{"id": 1, "title": "Coffee", "category_name": "Food", "amount": 200, "date": "2026-01-01"}]
    )
    assert too_few["sufficient_data"] is False

    records = [
        {"id": 1, "title": "Lunch", "category_name": "Food", "amount": 350, "date": "2026-01-02"},
        {"id": 2, "title": "Dinner", "category_name": "Food", "amount": 420, "date": "2026-01-03"},
        {"id": 3, "title": "Groceries", "category_name": "Food", "amount": 500, "date": "2026-01-04"},
        {"id": 4, "title": "Snacks", "category_name": "Food", "amount": 300, "date": "2026-01-05"},
        {"id": 5, "title": "Breakfast", "category_name": "Food", "amount": 280, "date": "2026-01-06"},
        {"id": 6, "title": "Luxury Banquet", "category_name": "Food", "amount": 18500, "date": "2026-01-07"},
    ]
    res = detector.detect(records)
    assert res["sufficient_data"] is True
    assert res["anomaly_count"] >= 1
    assert any(a["id"] == 6 for a in res["anomalies"])
