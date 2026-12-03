import { useCallback, useEffect, useState } from "react";
import { Calendar, Edit2, PiggyBank, Plus, PlusCircle, Trash2 } from "lucide-react";
import api from "../api/client";
import Layout from "../components/Layout";
import LoadingSpinner from "../components/LoadingSpinner";
import Modal from "../components/Modal";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate, getErrorMessage } from "../utils/format";

export default function SavingsPage() {
  const { user } = useAuth();
  const toast = useToast();
  const currency = user?.currency || "INR";

  const [goals, setGoals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [contribModal, setContribModal] = useState(null);
  const [contribAmount, setContribAmount] = useState("");
  const [contribNotes, setContribNotes] = useState("");
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({
    title: "",
    target_amount: "",
    current_amount: "0",
    target_date: "",
    monthly_contribution: "",
    notes: "",
  });

  const loadGoals = useCallback(async () => {
    try {
      const res = await api.get("/savings");
      setGoals(res.data);
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to load savings goals"));
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    loadGoals();
  }, [loadGoals]);

  const openAddModal = () => {
    setEditing(null);
    setForm({
      title: "",
      target_amount: "",
      current_amount: "0",
      target_date: "",
      monthly_contribution: "",
      notes: "",
    });
    setModalOpen(true);
  };

  const openEditModal = (g) => {
    setEditing(g);
    setForm({
      title: g.title,
      target_amount: String(g.target_amount),
      current_amount: String(g.current_amount),
      target_date: g.target_date || "",
      monthly_contribution: String(g.monthly_contribution || ""),
      notes: g.notes || "",
    });
    setModalOpen(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.title.trim() || !form.target_amount || Number(form.target_amount) <= 0) {
      toast.error("Goal title and positive target amount are required");
      return;
    }
    const payload = {
      title: form.title.trim(),
      target_amount: Number(form.target_amount),
      current_amount: Number(form.current_amount || 0),
      target_date: form.target_date || null,
      monthly_contribution: Number(form.monthly_contribution || 0),
      notes: form.notes || null,
    };
    try {
      if (editing) {
        await api.put(`/savings/${editing.id}`, payload);
        toast.success("Savings goal updated");
      } else {
        await api.post("/savings", payload);
        toast.success("Savings goal created");
      }
      setModalOpen(false);
      loadGoals();
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to save goal"));
    }
  };

  const handleContribute = async (e) => {
    e.preventDefault();
    if (!contribAmount || Number(contribAmount) <= 0) {
      toast.error("Enter a positive contribution amount");
      return;
    }
    try {
      await api.post(`/savings/${contribModal.id}/contribute`, {
        amount: Number(contribAmount),
        notes: contribNotes || null,
      });
      toast.success("Contribution added!");
      setContribModal(null);
      setContribAmount("");
      setContribNotes("");
      loadGoals();
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to add contribution"));
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.delete(`/savings/${id}`);
      toast.success("Savings goal deleted");
      loadGoals();
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to delete goal"));
    }
  };

  return (
    <Layout
      title="Savings Goals"
      subtitle="Plan targets, monitor monthly requirements, and track estimated completion dates"
      actions={
        <button
          onClick={openAddModal}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold transition"
        >
          <Plus className="w-4 h-4" /> New Goal
        </button>
      }
    >
      {loading ? (
        <LoadingSpinner label="Loading savings goals..." />
      ) : goals.length === 0 ? (
        <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-12 text-center">
          <PiggyBank className="w-10 h-10 text-cyan-500 mx-auto mb-3" />
          <p className="text-slate-500 mb-4">
            No savings goals yet. Try creating a goal like ₹50,000 for a Laptop or ₹1,00,000 for an Emergency Fund.
          </p>
          <button
            onClick={openAddModal}
            className="px-4 py-2 rounded-xl bg-cyan-600 text-white text-sm font-semibold"
          >
            Create Savings Goal
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
          {goals.map((g) => (
            <div
              key={g.id}
              className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 flex flex-col justify-between shadow-sm"
            >
              <div>
                <div className="flex items-start justify-between gap-2 mb-3">
                  <div>
                    <span
                      className={`inline-block text-[10px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded-full mb-1 ${
                        g.status === "completed"
                          ? "bg-emerald-500/15 text-emerald-500"
                          : "bg-cyan-500/15 text-cyan-400"
                      }`}
                    >
                      {g.status}
                    </span>
                    <h3 className="text-lg font-bold">{g.title}</h3>
                  </div>
                  <div className="flex items-center gap-1">
                    <button onClick={() => openEditModal(g)} className="p-1.5 rounded-lg text-slate-400 hover:text-indigo-500">
                      <Edit2 className="w-4 h-4" />
                    </button>
                    <button onClick={() => handleDelete(g.id)} className="p-1.5 rounded-lg text-slate-400 hover:text-rose-500">
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                <div className="flex items-baseline justify-between mb-2">
                  <span className="text-xl font-bold text-cyan-500">
                    {formatCurrency(g.current_amount, currency)}
                  </span>
                  <span className="text-xs text-slate-400">
                    Target: {formatCurrency(g.target_amount, currency)}
                  </span>
                </div>

                <div className="w-full h-2.5 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden mb-3">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-cyan-500"
                    style={{ width: `${Math.min(100, g.progress_pct)}%` }}
                  />
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs bg-slate-50 dark:bg-slate-950/60 rounded-xl p-3 mb-4">
                  <div>
                    <p className="text-slate-400">Remaining</p>
                    <p className="font-semibold">{formatCurrency(g.remaining_amount, currency)}</p>
                  </div>
                  <div>
                    <p className="text-slate-400">Progress</p>
                    <p className="font-semibold">{g.progress_pct}%</p>
                  </div>
                  <div>
                    <p className="text-slate-400">Req. Monthly</p>
                    <p className="font-semibold">{formatCurrency(g.required_monthly_savings, currency)}</p>
                  </div>
                  <div>
                    <p className="text-slate-400 flex items-center gap-1">
                      <Calendar className="w-3 h-3" /> Est. Completion
                    </p>
                    <p className="font-semibold">{formatDate(g.estimated_completion_date)}</p>
                  </div>
                </div>
              </div>

              <button
                onClick={() => setContribModal(g)}
                disabled={g.status === "completed"}
                className="w-full py-2 rounded-xl text-xs font-semibold bg-cyan-600/15 text-cyan-500 hover:bg-cyan-600/25 disabled:opacity-40 flex items-center justify-center gap-1.5 transition"
              >
                <PlusCircle className="w-4 h-4" />
                {g.status === "completed" ? "Goal Completed" : "Add Contribution"}
              </button>
            </div>
          ))}
        </div>
      )}

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title={editing ? "Edit Savings Goal" : "Create Savings Goal"}>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium mb-1">Goal Title</label>
            <input
              type="text"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              placeholder="e.g., Emergency Fund"
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
              required
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Target Amount ({currency})</label>
              <input
                type="number"
                step="0.01"
                min="1"
                value={form.target_amount}
                onChange={(e) => setForm({ ...form, target_amount: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Current Saved ({currency})</label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={form.current_amount}
                onChange={(e) => setForm({ ...form, current_amount: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
              />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Target Date (optional)</label>
              <input
                type="date"
                value={form.target_date}
                onChange={(e) => setForm({ ...form, target_date: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Planned Monthly ({currency})</label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={form.monthly_contribution}
                onChange={(e) => setForm({ ...form, monthly_contribution: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Notes</label>
            <input
              type="text"
              value={form.notes}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="px-4 py-2 rounded-xl text-sm bg-slate-100 dark:bg-slate-800">
              Cancel
            </button>
            <button type="submit" className="px-4 py-2 rounded-xl text-sm font-semibold bg-cyan-600 text-white hover:bg-cyan-500">
              {editing ? "Save Goal" : "Create Goal"}
            </button>
          </div>
        </form>
      </Modal>

      <Modal open={!!contribModal} onClose={() => setContribModal(null)} title={`Contribute to ${contribModal?.title || ""}`}>
        <form onSubmit={handleContribute} className="space-y-4">
          <div>
            <label className="block text-xs font-medium mb-1">Contribution Amount ({currency})</label>
            <input
              type="number"
              step="0.01"
              min="1"
              value={contribAmount}
              onChange={(e) => setContribAmount(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
              required
            />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Notes</label>
            <input
              type="text"
              value={contribNotes}
              onChange={(e) => setContribNotes(e.target.value)}
              placeholder="e.g., Monthly savings transfer"
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setContribModal(null)} className="px-4 py-2 rounded-xl text-sm bg-slate-100 dark:bg-slate-800">
              Cancel
            </button>
            <button type="submit" className="px-4 py-2 rounded-xl text-sm font-semibold bg-cyan-600 text-white">
              Add Savings
            </button>
          </div>
        </form>
      </Modal>
    </Layout>
  );
}
