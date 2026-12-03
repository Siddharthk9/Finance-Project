"""Savings Goal Agent."""

from app.agents.llm_factory import invoke_gemini
from app.agents.state import AgentState


class SavingsGoalAgent:
    """Calculates required monthly savings, progress, and estimated completion dates."""

    @staticmethod
    def run(state: AgentState) -> dict:
        ctx = state.get("financial_context", {})
        currency = state.get("currency", "INR")
        goals = ctx.get("savings_goals", [])
        cur_inc = ctx.get("current_month_income", 0.0)
        cur_exp = ctx.get("current_month_expenses", 0.0)
        monthly_surplus = max(0.0, cur_inc - cur_exp)

        goals_text = (
            "\n".join(
                f"- {g['title']}: Saved {currency} {g['current_amount']:,.2f} / {currency} {g['target_amount']:,.2f} "
                f"({g['progress_pct']}%), Remaining {currency} {g['remaining_amount']:,.2f}, "
                f"Required Monthly: {currency} {g['required_monthly_savings']:,.2f}, "
                f"Est. Completion: {g.get('estimated_completion_date') or 'N/A'}"
                for g in goals
            )
            if goals
            else "No savings goals configured yet."
        )

        system_prompt = (
            "You are the Savings Goal Agent in FinPilot AI. Analyze the user's savings goals, "
            "calculate monthly savings requirements and timelines, and suggest realistic plans "
            "using their current monthly cashflow."
        )
        user_prompt = (
            f"User query: {state['query']}\n"
            f"Currency: {currency}\n"
            f"Current Month Cashflow Surplus: {monthly_surplus:,.2f}\n"
            f"Savings Goals:\n{goals_text}"
        )
        llm_text = invoke_gemini(system_prompt, user_prompt)

        if not llm_text:
            total_req = sum(g.get("required_monthly_savings", 0.0) for g in goals)
            lines = [f"**Savings Goals Analysis ({currency})**", goals_text]
            if goals:
                lines.append(
                    f"- **Combined Monthly Savings Needed:** {currency} {total_req:,.2f}/month "
                    f"(Current month surplus: {currency} {monthly_surplus:,.2f})."
                )
                if monthly_surplus < total_req and total_req > 0:
                    gap = total_req - monthly_surplus
                    lines.append(
                        f"- **Actionable Tip:** Trimming {currency} {gap:,.2f}/month in discretionary "
                        "spending will keep all active goals on schedule."
                    )
            else:
                lines.append(
                    "- Create a goal in **Savings Goals** (e.g., Emergency Fund or Laptop) to track "
                    "automatic monthly requirements and completion dates."
                )
            llm_text = "\n".join(lines)

        completed = list(state.get("completed_agents") or []) + ["savings_agent"]
        outputs = dict(state.get("agent_outputs") or {})
        outputs["savings_agent"] = llm_text

        return {
            "completed_agents": completed,
            "agent_outputs": outputs,
            "trace": [
                {
                    "agent": "savings_agent",
                    "action": "analyzed_savings_goals",
                    "detail": f"Evaluated {len(goals)} savings goal(s).",
                }
            ],
        }
