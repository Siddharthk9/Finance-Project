export default function StatCard({ title, value, subtitle, icon: Icon, trend, accent = "indigo" }) {
  const accentMap = {
    indigo: "bg-indigo-500/10 text-indigo-500 border-indigo-500/20",
    emerald: "bg-emerald-500/10 text-emerald-500 border-emerald-500/20",
    rose: "bg-rose-500/10 text-rose-500 border-rose-500/20",
    amber: "bg-amber-500/10 text-amber-500 border-amber-500/20",
    cyan: "bg-cyan-500/10 text-cyan-500 border-cyan-500/20",
  };

  return (
    <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 shadow-sm hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
            {title}
          </p>
          <p className="mt-2 text-2xl font-bold text-slate-900 dark:text-white">{value}</p>
          {subtitle && (
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{subtitle}</p>
          )}
        </div>
        {Icon && (
          <div className={`p-2.5 rounded-xl border ${accentMap[accent] || accentMap.indigo}`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>
      {trend && <div className="mt-3 pt-3 border-t border-slate-100 dark:border-slate-800 text-xs">{trend}</div>}
    </div>
  );
}
