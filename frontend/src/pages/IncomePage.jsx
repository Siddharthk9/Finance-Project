import { useCallback, useEffect, useState } from "react";
import { Calendar, Edit2, Plus, Trash2, TrendingUp } from "lucide-react";
import api from "../api/client";
import Layout from "../components/Layout";
import LoadingSpinner from "../components/LoadingSpinner";
import Modal from "../components/Modal";
import StatCard from "../components/StatCard";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate, getErrorMessage } from "../utils/format";

const SOURCES = ["Salary", "Freelancing", "Business", "Investments", "Other Income"];

export default function IncomePage() {
  const { user } = useAuth();
  const toast = useToast();
  const currency = user?.currency || "INR";

  const [incomes, setIncomes] = useState([]);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ start_date: "", end_date: "", source: "" });

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({
    source: "Salary",
    amount: "",
    description: "",
    date: new Date().toISOString().slice(0, 10),
    is_recurring: false,
  });

  const loadData = useCallback(async () => {
    try {
      const params = {};
      if (filters.start_date) params.start_date = filters.start_date;
      if (filters.end_date) params.end_date = filters.end_date;
      if (filters.source) params.source = filters.source;

      const [listRes, sumRes] = await Promise.all([
        api.get("/income", { params }),
        api.get("/income/summary"),
      ]);
      setIncomes(listRes.data);
      setSummary(sumRes.data);
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to load income"));
    } finally {
      setLoading(false);
    }
  }, [filters, toast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const openAddModal = () => {
    setEditing(null);
    setForm({
      source: "Salary",
      amount: "",
      description: "",
      date: new Date().toISOString().slice(0, 10),
      is_recurring: false,
    });
    setModalOpen(true);
  };

  const openEditModal = (item) => {
    setEditing(item);
    setForm({
      source: item.source,
      amount: String(item.amount),
      description: item.description || "",
      date: item.date,
      is_recurring: item.is_recurring,
    });
    setModalOpen(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.amount || Number(form.amount) <= 0) {
      toast.error("Amount must be greater than 0");
      return;
    }
    const payload = { ...form, amount: Number(form.amount) };
    try {
      if (editing) {
        await api.put(`/income/${editing.id}`, payload);
        toast.success("Income updated");
      } else {
        await api.post("/income", payload);
        toast.success("Income added");
      }
      setModalOpen(false);
      loadData();
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to save income"));
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.delete(`/income/${id}`);
      toast.success("Income deleted");
      loadData();
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to delete income"));
    }
  };

  return (
    <Layout
      title="Income Management"
      subtitle="Track salaries, freelancing, business earnings, and monthly income summaries"
      actions={
        <button
          onClick={openAddModal}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold transition"
        >
          <Plus className="w-4 h-4" /> Add Income
        </button>
      }
    >
      {loading ? (
        <LoadingSpinner label="Loading income records..." />
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <StatCard
              title="Total Income"
              value={formatCurrency(summary?.total_income, currency)}
              subtitle={`${summary?.count || 0} recorded entries`}
              icon={TrendingUp}
              accent="emerald"
            />
            <StatCard
              title="Top Income Source"
              value={summary?.by_source?.[0]?.source || "—"}
              subtitle={
                summary?.by_source?.[0]
                  ? formatCurrency(summary.by_source[0].total, currency)
                  : "No entries yet"
              }
              icon={TrendingUp}
              accent="indigo"
            />
            <StatCard
              title="Active Months"
              value={summary?.monthly_totals?.length || 0}
              subtitle="Months with recorded earnings"
              icon={Calendar}
              accent="cyan"
            />
          </div>

          {/* Filters */}
          <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-4 flex flex-wrap gap-3 items-end">
            <div>
              <label className="block text-xs text-slate-500 mb-1">From Date</label>
              <input
                type="date"
                value={filters.start_date}
                onChange={(e) => setFilters({ ...filters, start_date: e.target.value })}
                className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-500 mb-1">To Date</label>
              <input
                type="date"
                value={filters.end_date}
                onChange={(e) => setFilters({ ...filters, end_date: e.target.value })}
                className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-500 mb-1">Source</label>
              <select
                value={filters.source}
                onChange={(e) => setFilters({ ...filters, source: e.target.value })}
                className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
              >
                <option value="">All Sources</option>
                {SOURCES.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </div>
            <button
              onClick={() => setFilters({ start_date: "", end_date: "", source: "" })}
              className="px-3.5 py-2 rounded-xl text-xs font-medium bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700"
            >
              Reset
            </button>
          </div>

          {/* Table */}
          <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-slate-50 dark:bg-slate-800/50 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="px-5 py-3 text-left">Source</th>
                    <th className="px-5 py-3 text-left">Description</th>
                    <th className="px-5 py-3 text-left">Date</th>
                    <th className="px-5 py-3 text-left">Recurring</th>
                    <th className="px-5 py-3 text-right">Amount</th>
                    <th className="px-5 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {incomes.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="px-5 py-10 text-center text-slate-500">
                        No income records found. Click &quot;Add Income&quot; to log your earnings.
                      </td>
                    </tr>
                  ) : (
                    incomes.map((item) => (
                      <tr key={item.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/30">
                        <td className="px-5 py-3.5 font-semibold">{item.source}</td>
                        <td className="px-5 py-3.5 text-slate-500 dark:text-slate-400">
                          {item.description || "—"}
                        </td>
                        <td className="px-5 py-3.5">{formatDate(item.date)}</td>
                        <td className="px-5 py-3.5">
                          <span
                            className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                              item.is_recurring
                                ? "bg-indigo-500/15 text-indigo-400"
                                : "bg-slate-500/15 text-slate-400"
                            }`}
                          >
                            {item.is_recurring ? "Recurring" : "One-time"}
                          </span>
                        </td>
                        <td className="px-5 py-3.5 text-right font-semibold text-emerald-500">
                          +{formatCurrency(item.amount, currency)}
                        </td>
                        <td className="px-5 py-3.5 text-right space-x-2">
                          <button
                            onClick={() => openEditModal(item)}
                            className="p-1.5 rounded-lg text-slate-400 hover:text-indigo-500 hover:bg-indigo-500/10"
                          >
                            <Edit2 className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => handleDelete(item.id)}
                            className="p-1.5 rounded-lg text-slate-400 hover:text-rose-500 hover:bg-rose-500/10"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title={editing ? "Edit Income" : "Add Income"}>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium mb-1">Source</label>
            <select
              value={form.source}
              onChange={(e) => setForm({ ...form, source: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
            >
              {SOURCES.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Amount ({currency})</label>
              <input
                type="number"
                step="0.01"
                min="1"
                value={form.amount}
                onChange={(e) => setForm({ ...form, amount: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Date</label>
              <input
                type="date"
                value={form.date}
                onChange={(e) => setForm({ ...form, date: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
                required
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Description</label>
            <input
              type="text"
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="Optional note"
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
            />
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={form.is_recurring}
              onChange={(e) => setForm({ ...form, is_recurring: e.target.checked })}
              className="rounded"
            />
            Recurring monthly income
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="px-4 py-2 rounded-xl text-sm bg-slate-100 dark:bg-slate-800">
              Cancel
            </button>
            <button type="submit" className="px-4 py-2 rounded-xl text-sm font-semibold bg-emerald-600 text-white hover:bg-emerald-500">
              {editing ? "Save Changes" : "Add Income"}
            </button>
          </div>
        </form>
      </Modal>
    </Layout>
  );
}
