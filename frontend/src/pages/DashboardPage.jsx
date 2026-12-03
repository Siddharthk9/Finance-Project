import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  CreditCard,
  PiggyBank,
  Target,
  TrendingUp,
  Wallet,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import api from "../api/client";
import Layout from "../components/Layout";
import LoadingSpinner from "../components/LoadingSpinner";
import StatCard from "../components/StatCard";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate, getErrorMessage } from "../utils/format";

const CHART_COLORS = ["#6366f1", "#10b981", "#f59e0b", "#ec4899", "#06b6d4", "#8b5cf6", "#f97316"];

export default function DashboardPage() {
  const { user } = useAuth();
  const toast = useToast();
  const currency = user?.currency || "INR";

  const [summary, setSummary] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [sumRes, anaRes] = await Promise.all([
          api.get("/dashboard/summary"),
          api.get("/dashboard/analytics"),
        ]);
        if (active) {
          setSummary(sumRes.data);
          setAnalytics(anaRes.data);
        }
      } catch (err) {
        toast.error(getErrorMessage(err, "Failed to load dashboard"));
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [toast]);

  return (
    <Layout
      title="Financial Dashboard"
      subtitle={`Overview of your accounts, cashflow, budgets, and savings goals`}
    >
      {loading ? (
        <LoadingSpinner label="Loading financial dashboard..." />
      ) : (
        <div className="space-y-6">
          {/* Top KPI Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            <StatCard
              title="Total Income"
              value={formatCurrency(summary?.total_income, currency)}
              subtitle={`This month: ${formatCurrency(summary?.current_month_income, currency)}`}
              icon={TrendingUp}
              accent="emerald"
            />
            <StatCard
              title="Total Expenses"
              value={formatCurrency(summary?.total_expenses, currency)}
              subtitle={`This month: ${formatCurrency(summary?.current_month_expenses, currency)}`}
              icon={CreditCard}
              accent="rose"
            />
            <StatCard
              title="Available Balance"
              value={formatCurrency(summary?.available_balance, currency)}
              subtitle="Net cumulative cashflow"
              icon={Wallet}
              accent="indigo"
            />
            <StatCard
              title="Total Savings"
              value={formatCurrency(summary?.total_savings, currency)}
              subtitle={`${summary?.savings_progress_pct || 0}% of ${formatCurrency(
                summary?.total_savings_target,
                currency
              )}`}
              icon={PiggyBank}
              accent="cyan"
            />
          </div>

          {/* Alerts Banner */}
          {(summary?.budget_alerts?.length > 0 || summary?.anomaly_count > 0) && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {summary?.budget_alerts?.length > 0 && (
                <div className="rounded-2xl bg-amber-500/10 border border-amber-500/30 p-4 flex items-start gap-3">
                  <AlertTriangle className="w-5 h-5 text-amber-500 shrink-0 mt-0.5" />
                  <div>
                    <p className="text-sm font-semibold text-amber-600 dark:text-amber-300">
                      Budget Utilization Alerts ({summary.budget_alerts.length})
                    </p>
                    <p className="text-xs text-slate-600 dark:text-slate-300 mt-1">
                      {summary.budget_alerts
                        .map((a) => `${a.category_name} (${a.utilization_pct}%)`)
                        .join(", ")}
                    </p>
                  </div>
                </div>
              )}
              {summary?.anomaly_count > 0 && (
                <div className="rounded-2xl bg-rose-500/10 border border-rose-500/30 p-4 flex items-start gap-3">
                  <AlertTriangle className="w-5 h-5 text-rose-500 shrink-0 mt-0.5" />
                  <div>
                    <p className="text-sm font-semibold text-rose-600 dark:text-rose-300">
                      ML Anomaly Detection Alert
                    </p>
                    <p className="text-xs text-slate-600 dark:text-slate-300 mt-1">
                      {summary.anomaly_count} unusual expense(s) detected. Inspect them in{" "}
                      <Link to="/reports" className="underline font-semibold">
                        Reports & ML
                      </Link>
                      .
                    </p>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Main Charts Row */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="text-base font-semibold">Income vs. Expense</h2>
                  <p className="text-xs text-slate-500 dark:text-slate-400">Monthly cashflow comparison</p>
                </div>
              </div>
              {analytics?.income_vs_expense?.length > 0 ? (
                <div className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={analytics.income_vs_expense}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                      <XAxis dataKey="month" stroke="#94a3b8" fontSize={12} />
                      <YAxis stroke="#94a3b8" fontSize={12} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0f172a",
                          borderColor: "#334155",
                          borderRadius: "12px",
                          color: "#f8fafc",
                        }}
                      />
                      <Legend />
                      <Bar dataKey="income" name="Income" fill="#10b981" radius={[6, 6, 0, 0]} />
                      <Bar dataKey="expense" name="Expenses" fill="#f43f5e" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="h-72 flex items-center justify-center text-sm text-slate-500">
                  Add income and expense entries to visualize monthly trends.
                </div>
              )}
            </div>

            <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5">
              <h2 className="text-base font-semibold mb-1">Expense Distribution</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400 mb-4">Spending breakdown by category</p>
              {analytics?.expense_by_category?.length > 0 ? (
                <div className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={analytics.expense_by_category}
                        dataKey="value"
                        nameKey="name"
                        innerRadius={55}
                        outerRadius={88}
                        paddingAngle={3}
                      >
                        {analytics.expense_by_category.map((entry, idx) => (
                          <Cell key={entry.name} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip
                        formatter={(val) => formatCurrency(val, currency)}
                        contentStyle={{
                          backgroundColor: "#0f172a",
                          borderColor: "#334155",
                          borderRadius: "12px",
                          color: "#f8fafc",
                        }}
                      />
                      <Legend />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="h-72 flex items-center justify-center text-sm text-slate-500">
                  No expenses logged yet.
                </div>
              )}
            </div>
          </div>

          {/* Budget Utilization, Savings Progress & Recent Transactions */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Budget Utilization */}
            <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-base font-semibold flex items-center gap-2">
                  <Target className="w-4 h-4 text-indigo-500" /> Budget Utilization
                </h2>
                <Link to="/budgets" className="text-xs text-indigo-500 font-medium hover:underline">
                  Manage
                </Link>
              </div>
              {analytics?.budget_comparison?.length > 0 ? (
                <div className="space-y-4">
                  {analytics.budget_comparison.slice(0, 5).map((b) => (
                    <div key={b.category}>
                      <div className="flex justify-between text-xs font-medium mb-1">
                        <span>{b.category}</span>
                        <span
                          className={
                            b.status === "exceeded"
                              ? "text-rose-500"
                              : b.status === "warning"
                              ? "text-amber-500"
                              : "text-emerald-500"
                          }
                        >
                          {formatCurrency(b.spent, currency)} / {formatCurrency(b.limit, currency)} ({b.utilization_pct}%)
                        </span>
                      </div>
                      <div className="w-full h-2 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                        <div
                          className={`h-full rounded-full ${
                            b.status === "exceeded"
                              ? "bg-rose-500"
                              : b.status === "warning"
                              ? "bg-amber-500"
                              : "bg-emerald-500"
                          }`}
                          style={{ width: `${Math.min(100, b.utilization_pct)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-slate-500 py-8 text-center">
                  No budgets created yet.
                </p>
              )}
            </div>

            {/* Savings Goals Progress */}
            <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-base font-semibold flex items-center gap-2">
                  <PiggyBank className="w-4 h-4 text-cyan-500" /> Savings Goals
                </h2>
                <Link to="/savings" className="text-xs text-indigo-500 font-medium hover:underline">
                  View all
                </Link>
              </div>
              {analytics?.savings_goals_progress?.length > 0 ? (
                <div className="space-y-4">
                  {analytics.savings_goals_progress.slice(0, 5).map((g) => (
                    <div key={g.id}>
                      <div className="flex justify-between text-xs font-medium mb-1">
                        <span className="truncate">{g.title}</span>
                        <span className="text-cyan-500 font-semibold">{g.progress_pct}%</span>
                      </div>
                      <div className="w-full h-2 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                        <div
                          className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-cyan-500"
                          style={{ width: `${Math.min(100, g.progress_pct)}%` }}
                        />
                      </div>
                      <p className="text-[11px] text-slate-400 mt-1">
                        {formatCurrency(g.current_amount, currency)} of {formatCurrency(g.target_amount, currency)}
                      </p>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-slate-500 py-8 text-center">
                  No savings goals yet.
                </p>
              )}
            </div>

            {/* Recent Transactions */}
            <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5">
              <h2 className="text-base font-semibold mb-4">Recent Transactions</h2>
              {summary?.recent_transactions?.length > 0 ? (
                <div className="space-y-3">
                  {summary.recent_transactions.slice(0, 6).map((tx) => (
                    <div key={tx.id} className="flex items-center justify-between gap-3 text-sm">
                      <div className="flex items-center gap-2.5 min-w-0">
                        <div
                          className={`p-1.5 rounded-lg ${
                            tx.type === "income"
                              ? "bg-emerald-500/10 text-emerald-500"
                              : tx.type === "savings"
                              ? "bg-cyan-500/10 text-cyan-500"
                              : "bg-rose-500/10 text-rose-500"
                          }`}
                        >
                          {tx.type === "income" ? (
                            <ArrowUpRight className="w-4 h-4" />
                          ) : (
                            <ArrowDownRight className="w-4 h-4" />
                          )}
                        </div>
                        <div className="min-w-0">
                          <p className="font-medium truncate">{tx.title}</p>
                          <p className="text-[11px] text-slate-400">
                            {tx.category_name} • {formatDate(tx.date)}
                          </p>
                        </div>
                      </div>
                      <span
                        className={`font-semibold shrink-0 ${
                          tx.type === "income" ? "text-emerald-500" : "text-slate-700 dark:text-slate-200"
                        }`}
                      >
                        {tx.type === "income" ? "+" : "-"}
                        {formatCurrency(tx.amount, currency)}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-slate-500 py-8 text-center">No recent transactions.</p>
              )}
            </div>
          </div>
        </div>
      )}
    </Layout>
  );
}
