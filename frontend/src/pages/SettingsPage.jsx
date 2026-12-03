import { useState } from "react";
import { KeyRound, Moon, Save, Sun } from "lucide-react";
import api from "../api/client";
import Layout from "../components/Layout";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { useToast } from "../context/ToastContext";
import { getErrorMessage } from "../utils/format";

export default function SettingsPage() {
  const { user, updateUser } = useAuth();
  const { theme, setTheme } = useTheme();
  const toast = useToast();

  const [monthlyLimit, setMonthlyLimit] = useState(String(user?.monthly_budget_limit || 0));
  const [alertThreshold, setAlertThreshold] = useState(user?.alert_threshold || 0.8);
  const [pwdForm, setPwdForm] = useState({ current_password: "", new_password: "" });

  const savePreferences = async (e) => {
    e.preventDefault();
    try {
      const res = await api.put("/auth/me", {
        monthly_budget_limit: Number(monthlyLimit || 0),
        alert_threshold: Number(alertThreshold),
        theme_preference: theme,
      });
      updateUser(res.data);
      toast.success("Settings saved");
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to update settings"));
    }
  };

  const changePassword = async (e) => {
    e.preventDefault();
    if (pwdForm.new_password.length < 6) {
      toast.error("New password must be at least 6 characters");
      return;
    }
    try {
      await api.put("/auth/password", pwdForm);
      setPwdForm({ current_password: "", new_password: "" });
      toast.success("Password updated successfully");
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to update password"));
    }
  };

  return (
    <Layout title="Settings" subtitle="Configure appearance, budget alert thresholds, and security">
      <div className="max-w-2xl space-y-6">
        <form
          onSubmit={savePreferences}
          className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-6 space-y-4"
        >
          <h2 className="text-base font-semibold">Workspace & Budget Preferences</h2>

          <div>
            <label className="block text-xs font-medium mb-2">Appearance Theme</label>
            <div className="flex gap-3">
              <button
                type="button"
                onClick={() => setTheme("dark")}
                className={`flex-1 py-2.5 px-4 rounded-xl border text-sm font-medium flex items-center justify-center gap-2 ${
                  theme === "dark"
                    ? "border-indigo-500 bg-indigo-500/10 text-indigo-400"
                    : "border-slate-200 dark:border-slate-800"
                }`}
              >
                <Moon className="w-4 h-4" /> Dark Mode
              </button>
              <button
                type="button"
                onClick={() => setTheme("light")}
                className={`flex-1 py-2.5 px-4 rounded-xl border text-sm font-medium flex items-center justify-center gap-2 ${
                  theme === "light"
                    ? "border-indigo-500 bg-indigo-500/10 text-indigo-600"
                    : "border-slate-200 dark:border-slate-800"
                }`}
              >
                <Sun className="w-4 h-4" /> Light Mode
              </button>
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium mb-1">
              Default Monthly Budget Limit ({user?.currency || "INR"})
            </label>
            <input
              type="number"
              min="0"
              value={monthlyLimit}
              onChange={(e) => setMonthlyLimit(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-medium mb-1">
              Default Alert Threshold ({Math.round(alertThreshold * 100)}%)
            </label>
            <input
              type="range"
              min="0.5"
              max="0.95"
              step="0.05"
              value={alertThreshold}
              onChange={(e) => setAlertThreshold(Number(e.target.value))}
              className="w-full"
            />
          </div>

          <button
            type="submit"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold"
          >
            <Save className="w-4 h-4" /> Save Preferences
          </button>
        </form>

        <form
          onSubmit={changePassword}
          className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-6 space-y-4"
        >
          <h2 className="text-base font-semibold flex items-center gap-2">
            <KeyRound className="w-4 h-4 text-indigo-500" /> Change Password
          </h2>
          <div>
            <label className="block text-xs font-medium mb-1">Current Password</label>
            <input
              type="password"
              value={pwdForm.current_password}
              onChange={(e) => setPwdForm({ ...pwdForm, current_password: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
              required
            />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">New Password</label>
            <input
              type="password"
              value={pwdForm.new_password}
              onChange={(e) => setPwdForm({ ...pwdForm, new_password: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm"
              required
            />
          </div>
          <button
            type="submit"
            className="px-4 py-2 rounded-xl bg-slate-800 dark:bg-slate-700 hover:bg-indigo-600 text-white text-sm font-semibold transition"
          >
            Update Password
          </button>
        </form>
      </div>
    </Layout>
  );
}
