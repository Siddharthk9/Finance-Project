"""Expense Analysis Agent."""

from app.agents.llm_factory import invoke_gemini
from app.agents.state import AgentState


class ExpenseAnalysisAgent:
    """Analyzes income, expenses, category distribution, monthly comparisons, and anomalies."""

    @staticmethod
    def run(state: AgentState) -> dict:
        ctx = state.get("financial_context", {})
        currency = state.get("currency", "INR")
        total_inc = ctx.get("total_income", 0.0)
        total_exp = ctx.get("total_expenses", 0.0)
        cur_inc = ctx.get("current_month_income", 0.0)
        cur_exp = ctx.get("current_month_expenses", 0.0)
        top_cats = ctx.get("top_expense_categories", [])
        monthly_series = ctx.get("monthly_income_vs_expense", [])
        anomalies = ctx.get("anomalies", [])
        prediction = ctx.get("expense_prediction", {})

        cat_summary = (
            ", ".join(f"{c['name']}: {currency} {c['value']:,.2f}" for c in top_cats[:5])
            if top_cats
            else "No expense categories recorded yet"
        )
        anomaly_summary = (
            "; ".join(
                f"{a['title']} ({a['category_name']}, {currency} {a['amount']:,.2f} on {a['date']})"
                for a in anomalies[:3]
            )
            if anomalies
            else "None detected"
        )

        prompt_data = (
            f"User: {state.get('user_name', 'User')}\n"
            f"Currency: {currency}\n"
            f"Total Income: {total_inc:,.2f} | Total Expenses: {total_exp:,.2f} | Net Balance: {total_inc - total_exp:,.2f}\n"
            f"Current Month Income: {cur_inc:,.2f} | Current Month Expenses: {cur_exp:,.2f}\n"
            f"Top Categories: {cat_summary}\n"
            f"Monthly Trend: {monthly_series[-4:] if monthly_series else 'No monthly history'}\n"
            f"Unusual/Anomalous Expenses: {anomaly_summary}\n"
            f"ML Next-Month Expense Forecast: {prediction.get('next_month_estimate', 0.0):,.2f} "
            f"(trend: {prediction.get('trend', 'stable')})"
        )

        system_prompt = (
            "You are the Expense Analysis Agent in FinPilot AI. Analyze the user's real financial "
            "records provided below. Highlight spending patterns, top expense categories, monthly "
            "comparisons, and any flagged anomalous expenses. Be accurate and never invent numbers."
        )
        llm_text = invoke_gemini(
            system_prompt,
            f"User query: {state['query']}\n\nFinancial Data:\n{prompt_data}",
        )

        if not llm_text:
            lines = [
                f"**Financial Snapshot ({currency})**",
                f"- **Total Income:** {currency} {total_inc:,.2f} | **Total Expenses:** {currency} {total_exp:,.2f} | **Available Balance:** {currency} {total_inc - total_exp:,.2f}",
                f"- **This Month:** Income {currency} {cur_inc:,.2f} vs Expenses {currency} {cur_exp:,.2f}",
                f"- **Top Expense Categories:** {cat_summary}",
            ]
            if len(monthly_series) >= 2:
                prev_m, curr_m = monthly_series[-2], monthly_series[-1]
                diff = curr_m["expense"] - prev_m["expense"]
                direction = "higher" if diff > 0 else "lower"
                lines.append(
                    f"- **Monthly Comparison:** {curr_m['month']} spending ({currency} {curr_m['expense']:,.2f}) is "
                    f"{currency} {abs(diff):,.2f} {direction} than {prev_m['month']} ({currency} {prev_m['expense']:,.2f})."
                )
            if anomalies:
                lines.append(f"- **Unusual Expenses Flagged:** {anomaly_summary}")
            if prediction.get("next_month_estimate", 0) > 0:
                lines.append(
                    f"- **ML Forecast (Next Month):** Estimated {currency} {prediction['next_month_estimate']:,.2f} "
                    f"(Trend: {prediction.get('trend', 'stable')})."
                )
            llm_text = "\n".join(lines)

        completed = list(state.get("completed_agents") or []) + ["expense_agent"]
        outputs = dict(state.get("agent_outputs") or {})
        outputs["expense_agent"] = llm_text

        return {
            "completed_agents": completed,
            "agent_outputs": outputs,
            "trace": [
                {
                    "agent": "expense_agent",
                    "action": "analyzed_expenses",
                    "detail": f"Analyzed {len(top_cats)} categories and {len(anomalies)} anomalies.",
                }
            ],
        }
