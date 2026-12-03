import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, CreditCard, Edit2, Plus, Search, Trash2 } from "lucide-react";
import api from "../api/client";
import Layout from "../components/Layout";
import LoadingSpinner from "../components/LoadingSpinner";
import Modal from "../components/Modal";
import StatCard from "../components/StatCard";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate, getErrorMessage } from "../utils/format";

const CATEGORIES = [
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

const PAYMENT_METHODS = ["UPI", "Credit Card", "Debit Card", "Bank Transfer", "Cash"];

export default function ExpensesPage() {
  const { user } = useAuth();
  const toast = useToast();
  const currency = user?.currency || "INR";

  const [expenses, setExpenses] = useState([]);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    search: "",
    category_name: "",
    start_date: "",
    end_date: "",
  });

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({
    title: "",
    category_name: "Food",
    amount: "",
    description: "",
    date: new Date().toISOString().slice(0, 10),
    payment_method: "UPI",
  });

  const loadData = useCallback(async () => {
    try {
      const params = {};
      if (filters.search) params.search = filters.search;
      if (filters.category_name) params.category_name = filters.category_name;
      if (filters.start_date) params.start_date = filters.start_date;
      if (filters.end_date) params.end_date = filters.end_date;

      const [listRes, sumRes] = await Promise.all([
        api.get("/expenses", { params }),
        api.get("/expenses/summary"),
      ]);
      setExpenses(listRes.data);
      setSummary(sumRes.data);
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to load expenses"));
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
      title: "",
      category_name: "Food",
      amount: "",
      description: "",
      date: new Date().toISOString().slice(0, 10),
      payment_method: "UPI",
    });
    setModalOpen(true);
  };

  const openEditModal = (item) => {
    setEditing(item);
    setForm({
      title: item.title,
      category_name: item.category_name,
      amount: String(item.amount),
      description: item.description || "",
      date: item.date,
      payment_method: item.payment_method,
    });
    setModalOpen(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.title.trim() || !form.amount || Number(form.amount) <= 0) {
      toast.error("Title and valid amount are required");
      return;
    }
    const payload = { ...form, title: form.title.trim(), amount: Number(form.amount) };
    try {
      if (editing) {
        await api.put(`/expenses/${editing.id}`, payload);
        toast.success("Expense updated");
      } else {
        const res = await api.post("/expenses", payload);
        if (res.data.is_anomaly) {
          toast.info("Expense added — flagged as unusually high by ML anomaly detection!");
        } else {
          toast.success("Expense added");
        }
      }
      setModalOpen(false);
      loadData();
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to save expense"));
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.delete(`/expenses/${id}`);
      toast.success("Expense deleted");
      loadData();
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to delete expense"));
    }
  };

  return (
    <Layout
      title="Expense Management"
      subtitle="Track daily, weekly, and monthly spending with ML anomaly flagging"
      actions={
        <button
          onClick={openAddModal}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-white text-xs font-semibold transition"
        >
          <Plus className="w-4 h-4" /> Add Expense
        </button>
      }
    >
      {loading ? (
        <LoadingSpinner label="Loading expenses..." />
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard title="Today" value={formatCurrency(summary?.daily_total, currency)} icon={CreditCard} accent="rose" />
            <StatCard title="Last 7 Days" value={formatCurrency(summary?.weekly_total, currency)} icon={CreditCard} accent="amber" />
            <StatCard title="This Month" value={formatCurrency(summary?.monthly_total, currency)} icon={CreditCard} accent="indigo" />
            <StatCard
              title="All-Time Total"
              value={formatCurrency(summary?.total_expenses, currency)}
              subtitle={`${summary?.count || 0} expenses`}
              icon={CreditCard}
              accent="cyan"
            />
          </div>

          {/* Search and filters */}
          <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 items-end">
            <div className="lg:col-span-2">
              <label className="block text-xs text-slate-500 mb-1">Search</label>
              <div className="relative">
                <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                <input
                  type="text"
                  value={filters.search}
                  onChange={(e) => setFilters({ ...filters, search: e.target.value })}
                  placeholder="Search title, category, notes..."
                  className="w-full pl-9 pr-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
                />
              </div>
            </div>
            <div>
              <label className="block text-xs text-slate-500 mb-1">Category</label>
              <select
                value={filters.category_name}
                onChange={(e) => setFilters({ ...filters, category_name: e.target.value })}
                className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
              >
                <option value="">All Categories</option>
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-500 mb-1">From</label>
              <input
                type="date"
                value={filters.start_date}
                onChange={(e) => setFilters({ ...filters, start_date: e.target.value })}
                className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
              />
            </div>
            <div className="flex gap-2">
              <div className="flex-1">
                <label className="block text-xs text-slate-500 mb-1">To</label>
                <input
                  type="date"
                  value={filters.end_date}
                  onChange={(e) => setFilters({ ...filters, end_date: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
                />
              </div>
              <button
                onClick={() => setFilters({ search: "", category_name: "", start_date: "", end_date: "" })}
                className="self-end px-3 py-2 rounded-xl text-xs font-medium bg-slate-100 dark:bg-slate-800"
              >
                Reset
              </button>
            </div>
          </div>

          <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-slate-50 dark:bg-slate-800/50 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="px-5 py-3 text-left">Title</th>
                    <th className="px-5 py-3 text-left">Category</th>
                    <th className="px-5 py-3 text-left">Method</th>
                    <th className="px-5 py-3 text-left">Date</th>
                    <th className="px-5 py-3 text-right">Amount</th>
                    <th className="px-5 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {expenses.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="px-5 py-10 text-center text-slate-500">
                        No expenses found. Click &quot;Add Expense&quot; to record spending.
                      </td>
                    </tr>
                  ) : (
                    expenses.map((item) => (
                      <tr key={item.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/30">
                        <td className="px-5 py-3.5">
                          <div className="flex items-center gap-2">
                            <span className="font-semibold">{item.title}</span>
                            {item.is_anomaly && (
                              <span
                                title="Flagged by ML anomaly detection"
                                className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold bg-rose-500/15 text-rose-500"
                              >
                                <AlertTriangle className="w-3 h-3" /> Unusual
                              </span>
                            )}
                          </div>
                          {item.description && (
                            <p className="text-xs text-slate-400">{item.description}</p>
                          )}
                        </td>
                        <td className="px-5 py-3.5">
                          <span className="px-2.5 py-1 rounded-lg text-xs font-medium bg-indigo-500/10 text-indigo-400">
                            {item.category_name}
                          </span>
                        </td>
                        <td className="px-5 py-3.5 text-slate-500">{item.payment_method}</td>
                        <td className="px-5 py-3.5">{formatDate(item.date)}</td>
                        <td className="px-5 py-3.5 text-right font-semibold text-rose-500">
                          -{formatCurrency(item.amount, currency)}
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

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title={editing ? "Edit Expense" : "Add Expense"}>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium mb-1">Title</label>
            <input
              type="text"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              placeholder="e.g., Weekly Groceries"
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
              required
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Category</label>
              <select
                value={form.category_name}
                onChange={(e) => setForm({ ...form, category_name: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
              >
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Payment Method</label>
              <select
                value={form.payment_method}
                onChange={(e) => setForm({ ...form, payment_method: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
              >
                {PAYMENT_METHODS.map((m) => (
                  <option key={m} value={m}>{m}</option>
                ))}
              </select>
            </div>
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
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="px-4 py-2 rounded-xl text-sm bg-slate-100 dark:bg-slate-800">
              Cancel
            </button>
            <button type="submit" className="px-4 py-2 rounded-xl text-sm font-semibold bg-rose-600 text-white hover:bg-rose-500">
              {editing ? "Save Changes" : "Add Expense"}
            </button>
          </div>
        </form>
      </Modal>
    </Layout>
  );
}
