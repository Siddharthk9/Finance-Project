"""Machine learning anomaly detection for unusual user expenses."""

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


class ExpenseAnomalyDetector:
    """Detects unusually high or out-of-pattern expenses using IsolationForest + Z-score."""

    MIN_HISTORY = 5

    def detect(self, expenses: list[dict]) -> dict:
        if len(expenses) < self.MIN_HISTORY:
            return {
                "sufficient_data": False,
                "message": (
                    f"At least {self.MIN_HISTORY} expense records are needed for ML anomaly "
                    f"detection (currently {len(expenses)})."
                ),
                "anomaly_count": 0,
                "anomalies": [],
            }

        df = pd.DataFrame(expenses)
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)

        global_mean = float(df["amount"].mean())
        global_std = float(df["amount"].std(ddof=0)) or 1.0

        cat_stats = df.groupby("category_name")["amount"].agg(["mean", "std", "count"]).to_dict("index")
        cat_z_scores = []
        for _, row in df.iterrows():
            stats = cat_stats.get(row["category_name"], {})
            if stats.get("count", 0) >= 3 and (stats.get("std") or 0) > 0:
                z = (float(row["amount"]) - float(stats["mean"])) / float(stats["std"])
            else:
                z = (float(row["amount"]) - global_mean) / global_std
            cat_z_scores.append(z)

        df["z_score"] = cat_z_scores
        features = np.column_stack(
            [
                np.log1p(np.maximum(df["amount"].to_numpy(dtype=float), 0.0)),
                df["z_score"].to_numpy(dtype=float),
            ]
        )

        contamination = min(0.2, max(0.08, 1.0 / len(df)))
        iso = IsolationForest(contamination=contamination, random_state=42)
        preds = iso.fit_predict(features)
        scores = -iso.score_samples(features)  # Higher means more anomalous

        anomalies = []
        for idx, row in df.iterrows():
            is_high_outlier = float(row["z_score"]) >= 2.0 and float(row["amount"]) > global_mean
            is_iso_outlier = int(preds[idx]) == -1 and float(row["amount"]) > global_mean * 1.25
            if is_high_outlier or is_iso_outlier:
                severity = "high" if float(row["z_score"]) >= 2.8 else "medium"
                anomalies.append(
                    {
                        "id": int(row["id"]) if "id" in row and pd.notna(row["id"]) else None,
                        "title": str(row.get("title", "Expense")),
                        "category_name": str(row.get("category_name", "Other")),
                        "amount": round(float(row["amount"]), 2),
                        "date": str(row.get("date", "")),
                        "anomaly_score": round(float(scores[idx]), 4),
                        "z_score": round(float(row["z_score"]), 2),
                        "severity": severity,
                        "reason": (
                            f"Amount is {row['z_score']:.1f}σ above typical "
                            f"{row['category_name']} / baseline spending."
                        ),
                    }
                )

        anomalies.sort(key=lambda item: item["anomaly_score"], reverse=True)
        return {
            "sufficient_data": True,
            "message": f"Analyzed {len(df)} transactions; flagged {len(anomalies)} unusual expense(s).",
            "anomaly_count": len(anomalies),
            "anomalies": anomalies,
        }

    def score_single_expense(
        self, amount: float, category_name: str, historical_expenses: list[dict]
    ) -> tuple[bool, float]:
        """Evaluate whether a newly recorded expense is anomalous against historical records."""
        if len(historical_expenses) < self.MIN_HISTORY:
            return False, 0.0

        combined = [
            {
                "id": item.get("id", idx),
                "title": item.get("title", "Expense"),
                "category_name": item.get("category_name", "Other"),
                "amount": float(item.get("amount", 0.0)),
                "date": str(item.get("date", "")),
            }
            for idx, item in enumerate(historical_expenses)
        ]
        probe_id = -999999
        combined.append(
            {
                "id": probe_id,
                "title": "__probe__",
                "category_name": category_name,
                "amount": float(amount),
                "date": "",
            }
        )
        result = self.detect(combined)
        for item in result.get("anomalies", []):
            if item.get("id") == probe_id:
                return True, float(item.get("anomaly_score", 0.5))
        return False, 0.0
