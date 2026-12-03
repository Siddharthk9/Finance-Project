import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Edit2, Plus, Trash2 } from "lucide-react";
import api from "../api/client";
import Layout from "../components/Layout";
import LoadingSpinner from "../components/LoadingSpinner";
import Modal from "../components/Modal";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, getCurrentMonth, getErrorMessage } from "../utils/format";

const BUDGET_CATEGORIES = [
  "Overall",
  "Food",
  "Transportation",
  "Shopping",
  "Education",
  "Rent",
  "Healthcare",
  "Entertainment",
  "Utilities",
  "Other",
];

export default function BudgetsPage() {
  const { user } = useAuth();
  const toast = useToast();
  const currency = user?.currency || "INR";

  const [budgets, setBudgets] = useState([]);
  const [month, setMonth] = useState(getCurrentMonth());
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({
    category_name: "Food",
    month: getCurrentMonth(),
    amount_limit: "",
    alert_threshold: 0.8,
  });

  const loadBudgets = useCallback(async () => {
    try {
      const res = await api.get("/budgets", { params: month ? { month } : {} });
      setBudgets(res.data);
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to load budgets"));
    } finally {
      setLoading(false);
    }
  }, [month, toast]);

  useEffect(() => {
    loadBudgets();
  }, [loadBudgets]);

  const openAddModal = () => {
    setEditing(null);
    setForm({
      category_name: "Food",
      month: month || getCurrentMonth(),
      amount_limit: "",
      alert_threshold: 0.8,
    });
    setModalOpen(true);
  };

  const openEditModal = (b) => {
    setEditing(b);
    setForm({
      category_name: b.category_name,
      month: b.month,
      amount_limit: String(b.amount_limit),
      alert_threshold: b.alert_threshold,
    });
    setModalOpen(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.amount_limit || Number(form.amount_limit) <= 0) {
      toast.error("Budget limit must be positive");
      return;
    }
    const payload = {
      ...form,
      amount_limit: Number(form.amount_limit),
      alert_threshold: Number(form.alert_threshold),
    };
    try {
      if (editing) {
        await api.put(`/budgets/${editing.id}`, payload);
        toast.success("Budget updated");
      } else {
        await api.post("/budgets", payload);
        toast.success("Budget created");
      }
      setModalOpen(false);
      loadBudgets();
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to save budget"));
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.delete(`/budgets/${id}`);
      toast.success("Budget deleted");
      loadBudgets();
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to delete budget"));
    }
  };

  return (
    <Layout
      title="Budget Management"
      subtitle="Set overall and category-wise monthly limits with automated utilization alerts"
      actions={
        <button
          onClick={openAddModal}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold transition"
        >
          <Plus className="w-4 h-4" /> Set Budget
        </button>
      }
    >
      <div className="mb-6 flex items-center gap-3">
        <label className="text-xs font-medium text-slate-500">Filter Month:</label>
        <input
          type="month"
          value={month}
          onChange={(e) => setMonth(e.target.value)}
          className="px-3 py-2 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-sm"
        />
        <button
          onClick={() => setMonth("")}
          className="px-3 py-2 rounded-xl text-xs bg-slate-200 dark:bg-slate-800"
        >
          Show All Months
        </button>
      </div>

      {loading ? (
        <LoadingSpinner label="Loading budgets..." />
      ) : budgets.length === 0 ? (
        <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-12 text-center">
          <p className="text-slate-500 mb-4">No budgets set for this period yet.</p>
          <button
            onClick={openAddModal}
            className="px-4 py-2 rounded-xl bg-indigo-600 text-white text-sm font-semibold"
          >
            Create Your First Budget
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {budgets.map((b) => {
            const isExceeded = b.status === "exceeded";
            const isWarning = b.status === "warning";
            return (
              <div
                key={b.id}
                className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 shadow-sm"
              >
                <div className="flex items-start justify-between mb-3">
                  <div>
                    <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                      {b.month}
                    </span>
                    <h3 className="text-lg font-bold">{b.category_name}</h3>
                  </div>
                  <div className="flex items-center gap-1">
                    <button
                      onClick={() => openEditModal(b)}
                      className="p-1.5 rounded-lg text-slate-400 hover:text-indigo-500"
                    >
                      <Edit2 className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => handleDelete(b.id)}
                      className="p-1.5 rounded-lg text-slate-400 hover:text-rose-500"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                <div className="flex items-baseline justify-between mb-2">
                  <span className="text-xl font-bold">{formatCurrency(b.spent, currency)}</span>
                  <span className="text-xs text-slate-400">
                    of {formatCurrency(b.amount_limit, currency)}
                  </span>
                </div>

                <div className="w-full h-2.5 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden mb-3">
                  <div
                    className={`h-full rounded-full ${
                      isExceeded ? "bg-rose-500" : isWarning ? "bg-amber-500" : "bg-emerald-500"
                    }`}
                    style={{ width: `${Math.min(100, b.utilization_pct)}%` }}
                  />
                </div>

                <div className="flex items-center justify-between text-xs">
                  <span
                    className={`inline-flex items-center gap-1 font-semibold ${
                      isExceeded
                        ? "text-rose-500"
                        : isWarning
                        ? "text-amber-500"
                        : "text-emerald-500"
                    }`}
                  >
                    {isExceeded || isWarning ? (
                      <AlertTriangle className="w-3.5 h-3.5" />
                    ) : (
                      <CheckCircle2 className="w-3.5 h-3.5" />
                    )}
                    {b.utilization_pct}% used
                  </span>
                  <span className="text-slate-400">
                    {b.remaining >= 0
                      ? `${formatCurrency(b.remaining, currency)} left`
                      : `${formatCurrency(Math.abs(b.remaining), currency)} over`}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      )}

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title={editing ? "Edit Budget" : "Set Monthly Budget"}>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium mb-1">Category</label>
            <select
              value={form.category_name}
              onChange={(e) => setForm({ ...form, category_name: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
            >
              {BUDGET_CATEGORIES.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Month</label>
              <input
                type="month"
                value={form.month}
                onChange={(e) => setForm({ ...form, month: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Limit ({currency})</label>
              <input
                type="number"
                step="0.01"
                min="1"
                value={form.amount_limit}
                onChange={(e) => setForm({ ...form, amount_limit: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
                required
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">
              Warning Threshold ({Math.round(form.alert_threshold * 100)}%)
            </label>
            <input
              type="range"
              min="0.5"
              max="0.95"
              step="0.05"
              value={form.alert_threshold}
              onChange={(e) => setForm({ ...form, alert_threshold: Number(e.target.value) })}
              className="w-full"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="px-4 py-2 rounded-xl text-sm bg-slate-100 dark:bg-slate-800">
              Cancel
            </button>
            <button type="submit" className="px-4 py-2 rounded-xl text-sm font-semibold bg-indigo-600 text-white hover:bg-indigo-500">
              {editing ? "Save Budget" : "Create Budget"}
            </button>
          </div>
        </form>
      </Modal>
    </Layout>
  );
}
