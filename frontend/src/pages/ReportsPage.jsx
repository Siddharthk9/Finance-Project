import { useEffect, useState } from "react";
import { AlertTriangle, BrainCircuit, Download, TrendingUp } from "lucide-react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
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

export default function ReportsPage() {
  const { user } = useAuth();
  const toast = useToast();
  const currency = user?.currency || "INR";

  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const res = await api.get("/dashboard/analytics");
        setAnalytics(res.data);
      } catch (err) {
        toast.error(getErrorMessage(err, "Failed to load reports"));
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [toast]);

  const prediction = analytics?.expense_prediction;
  const anomalies = analytics?.anomaly_detection;
  const forecastSeries = [
    ...(prediction?.historical || []),
    ...(prediction?.predictions || []),
  ];

  const exportCsv = () => {
    const rows = [["Month", "Income", "Expense", "Net Cashflow"]];
    (analytics?.income_vs_expense || []).forEach((r) => {
      rows.push([r.month, r.income, r.expense, r.net]);
    });
    const csv = rows.map((r) => r.join(",")).join("\n");
    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "finpilot-financial-report.csv";
    a.click();
    URL.revokeObjectURL(url);
    toast.success("Report exported to CSV");
  };

  return (
    <Layout
      title="Financial Reports & ML Insights"
      subtitle="Scikit-learn expense forecasting, anomaly detection, and monthly cashflow reports"
      actions={
        <button
          onClick={exportCsv}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold"
        >
          <Download className="w-4 h-4" /> Export CSV
        </button>
      }
    >
      {loading ? (
        <LoadingSpinner label="Running ML models..." />
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <StatCard
              title="Next Month ML Forecast"
              value={formatCurrency(prediction?.next_month_estimate || 0, currency)}
              subtitle={`Trend: ${prediction?.trend || "stable"} (${prediction?.model_type || "none"})`}
              icon={BrainCircuit}
              accent="indigo"
            />
            <StatCard
              title="Anomalies Detected"
              value={anomalies?.anomaly_count || 0}
              subtitle={anomalies?.sufficient_data ? "IsolationForest + Z-Score active" : "Needs 5+ expenses"}
              icon={AlertTriangle}
              accent="rose"
            />
            <StatCard
              title="Tracked Months"
              value={analytics?.income_vs_expense?.length || 0}
              subtitle="Historical financial periods"
              icon={TrendingUp}
              accent="emerald"
            />
          </div>

          {/* ML Expense Prediction Chart */}
          <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5">
            <div className="mb-4">
              <h2 className="text-base font-semibold">Expense Prediction (Historical vs. ML Forecast)</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">{prediction?.message}</p>
            </div>
            {forecastSeries.length > 0 ? (
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={forecastSeries}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                    <XAxis dataKey="month" stroke="#94a3b8" fontSize={12} />
                    <YAxis stroke="#94a3b8" fontSize={12} />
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
                    <Line type="monotone" dataKey="actual" name="Actual Spend" stroke="#10b981" strokeWidth={2.5} dot={{ r: 4 }} />
                    <Line
                      type="monotone"
                      dataKey="predicted"
                      name="ML Forecast"
                      stroke="#6366f1"
                      strokeWidth={2.5}
                      strokeDasharray="6 4"
                      dot={{ r: 4 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p className="text-sm text-slate-500 py-10 text-center">
                Add expenses to see ML forecasts.
              </p>
            )}
          </div>

          {/* Anomaly Detection Alerts */}
          <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5">
            <h2 className="text-base font-semibold mb-1">Anomaly Detection Alerts</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400 mb-4">{anomalies?.message}</p>

            {anomalies?.anomalies?.length > 0 ? (
              <div className="space-y-3">
                {anomalies.anomalies.map((a, idx) => (
                  <div
                    key={a.id || idx}
                    className="rounded-xl border border-rose-500/30 bg-rose-500/5 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <AlertTriangle className="w-4 h-4 text-rose-500" />
                        <span className="font-semibold text-sm">{a.title}</span>
                        <span className="text-xs px-2 py-0.5 rounded bg-rose-500/15 text-rose-400 uppercase">
                          {a.severity}
                        </span>
                      </div>
                      <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                        {a.category_name} • {formatDate(a.date)} • {a.reason}
                      </p>
                    </div>
                    <span className="text-base font-bold text-rose-500">
                      {formatCurrency(a.amount, currency)}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-slate-500 py-4">No anomalous transactions flagged.</p>
            )}
          </div>
        </div>
      )}
    </Layout>
  );
}
