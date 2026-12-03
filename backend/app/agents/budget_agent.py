"""Budget Planning Agent."""

from app.agents.llm_factory import invoke_gemini
from app.agents.state import AgentState


class BudgetPlanningAgent:
    """Evaluates budget utilization, overruns, and recommends monthly category limits."""

    @staticmethod
    def run(state: AgentState) -> dict:
        ctx = state.get("financial_context", {})
        currency = state.get("currency", "INR")
        cur_inc = ctx.get("current_month_income", 0.0) or ctx.get("avg_monthly_income", 0.0)
        cur_exp = ctx.get("current_month_expenses", 0.0)
        budgets = ctx.get("budgets", [])

        overruns = [b for b in budgets if b["status"] == "exceeded"]
        warnings = [b for b in budgets if b["status"] == "warning"]

        needs_rec = round(cur_inc * 0.50, 2)
        wants_rec = round(cur_inc * 0.30, 2)
        savings_rec = round(cur_inc * 0.20, 2)

        budget_lines = (
            "\n".join(
                f"- {b['category_name']} ({b['month']}): Spent {currency} {b['spent']:,.2f} / "
                f"Limit {currency} {b['amount_limit']:,.2f} ({b['utilization_pct']}% - {b['status'].upper()})"
                for b in budgets
            )
            if budgets
            else "No monthly budgets configured yet."
        )

        system_prompt = (
            "You are the Budget Planning Agent in FinPilot AI. Analyze the user's monthly income, "
            "expenses, and configured budgets. Identify overruns or near-limit categories and "
            "recommend practical monthly spending limits."
        )
        user_prompt = (
            f"User query: {state['query']}\n"
            f"Currency: {currency}\n"
            f"Monthly Income Reference: {cur_inc:,.2f}\n"
            f"Current Month Expenses: {cur_exp:,.2f}\n"
            f"Configured Budgets:\n{budget_lines}\n"
            f"50/30/20 Benchmark -> Needs: {needs_rec:,.2f}, Wants: {wants_rec:,.2f}, Savings: {savings_rec:,.2f}"
        )
        llm_text = invoke_gemini(system_prompt, user_prompt)

        if not llm_text:
            parts = [f"**Budget Overview ({currency})**", budget_lines]
            if overruns:
                names = ", ".join(b["category_name"] for b in overruns)
                parts.append(f"- **Budget Overruns:** Exceeded limit in **{names}**.")
            if warnings:
                names = ", ".join(b["category_name"] for b in warnings)
                parts.append(f"- **Approaching Limit:** Watch spending in **{names}**.")
            if cur_inc > 0:
                parts.append(
                    f"- **Recommended 50/30/20 Allocation** (on {currency} {cur_inc:,.2f} income): "
                    f"Needs {currency} {needs_rec:,.2f} | Wants {currency} {wants_rec:,.2f} | "
                    f"Savings {currency} {savings_rec:,.2f}."
                )
            llm_text = "\n".join(parts)

        completed = list(state.get("completed_agents") or []) + ["budget_agent"]
        outputs = dict(state.get("agent_outputs") or {})
        outputs["budget_agent"] = llm_text

        return {
            "completed_agents": completed,
            "agent_outputs": outputs,
            "trace": [
                {
                    "agent": "budget_agent",
                    "action": "evaluated_budgets",
                    "detail": f"Reviewed {len(budgets)} budget(s); {len(overruns)} exceeded, {len(warnings)} warning(s).",
                }
            ],
        }
