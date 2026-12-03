"""Machine learning expense forecasting using Pandas, NumPy, and Scikit-learn."""

from datetime import date
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge


def _add_months(year: int, month: int, offset: int) -> str:
    total = (year * 12 + (month - 1)) + offset
    new_year = total // 12
    new_month = (total % 12) + 1
    return f"{new_year:04d}-{new_month:02d}"


class ExpensePredictor:
    """Predicts future monthly expenses from historical spending using Ridge regression."""

    def predict(self, expenses: list[dict], horizon_months: int = 3) -> dict:
        if not expenses:
            return {
                "sufficient_data": False,
                "model_type": "none",
                "message": "No expense data available yet. Add expenses to enable ML forecasting.",
                "historical": [],
                "predictions": [],
                "category_forecasts": [],
                "trend": "stable",
                "next_month_estimate": 0.0,
            }

        df = pd.DataFrame(expenses)
        df["date"] = pd.to_datetime(df["date"])
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)
        df["month"] = df["date"].dt.strftime("%Y-%m")

        monthly = (
            df.groupby("month", as_index=False)["amount"]
            .sum()
            .sort_values("month")
            .reset_index(drop=True)
        )

        historical = [
            {"month": row["month"], "actual": round(float(row["amount"]), 2), "predicted": None}
            for _, row in monthly.iterrows()
        ]

        # Category averages for breakdown
        cat_monthly = df.groupby(["month", "category_name"], as_index=False)["amount"].sum()
        cat_avg = (
            cat_monthly.groupby("category_name")["amount"]
            .mean()
            .sort_values(ascending=False)
        )
        category_forecasts = [
            {"category": str(cat), "estimated_monthly": round(float(val), 2)}
            for cat, val in cat_avg.items()
        ]

        last_month_str = str(monthly.iloc[-1]["month"])
        last_year, last_month = map(int, last_month_str.split("-"))

        if len(monthly) < 2:
            baseline = float(monthly["amount"].iloc[0])
            preds = []
            for step in range(1, horizon_months + 1):
                m_str = _add_months(last_year, last_month, step)
                preds.append({"month": m_str, "actual": None, "predicted": round(baseline, 2)})
            return {
                "sufficient_data": False,
                "model_type": "baseline",
                "message": (
                    "Only 1 month of expense history found. Showing baseline run-rate; "
                    "add expenses across 2+ months for Scikit-learn trend forecasting."
                ),
                "historical": historical,
                "predictions": preds,
                "category_forecasts": category_forecasts,
                "trend": "stable",
                "next_month_estimate": round(baseline, 2),
            }

        # Train Ridge regression over monthly time index
        x = np.arange(len(monthly)).reshape(-1, 1)
        y = monthly["amount"].to_numpy(dtype=float)

        model = Ridge(alpha=1.0)
        model.fit(x, y)

        future_x = np.arange(len(monthly), len(monthly) + horizon_months).reshape(-1, 1)
        raw_preds = model.predict(future_x)

        # Blend slightly with recent rolling mean to keep predictions grounded on small N
        recent_mean = float(np.mean(y[-min(3, len(y)) :]))
        preds = []
        for idx, raw_val in enumerate(raw_preds, start=1):
            blended = max(0.0, 0.7 * float(raw_val) + 0.3 * recent_mean)
            m_str = _add_months(last_year, last_month, idx)
            preds.append({"month": m_str, "actual": None, "predicted": round(blended, 2)})

        slope = float(model.coef_[0])
        mean_y = float(np.mean(y)) or 1.0
        rel_slope = slope / mean_y
        if rel_slope > 0.04:
            trend = "increasing"
        elif rel_slope < -0.04:
            trend = "decreasing"
        else:
            trend = "stable"

        confidence = "high" if len(monthly) >= 6 else ("medium" if len(monthly) >= 3 else "low")

        return {
            "sufficient_data": True,
            "model_type": "ridge_regression",
            "confidence": confidence,
            "message": f"Forecast generated from {len(monthly)} months of historical expenses.",
            "historical": historical,
            "predictions": preds,
            "category_forecasts": category_forecasts,
            "trend": trend,
            "next_month_estimate": preds[0]["predicted"] if preds else round(recent_mean, 2),
        }

    def default_today_month(self) -> str:
        today = date.today()
        return f"{today.year:04d}-{today.month:02d}"
