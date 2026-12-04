import { Footprints, Moon, NotebookPen } from 'lucide-react';

type Props = {
  sleepHours: number;
  drowsyPower: number;
  steps: number;
  stepMilestone: number;
  loggingDays: number;
};

function StatCard({ icon: Icon, label, value, detail, progress, color }: {
  icon: typeof Moon;
  label: string;
  value: string;
  detail: string;
  progress?: number;
  color: string;
}) {
  return (
    <article className="rounded-2xl border border-white/10 bg-surface p-4 shadow-glow sm:p-5">
      <div className="flex items-center gap-3">
        <span className={`rounded-xl bg-white/5 p-2.5 ${color}`}><Icon aria-hidden="true" className="h-5 w-5" /></span>
        <h3 className="text-sm font-bold text-slate-200">{label}</h3>
      </div>
      <p className="mt-5 text-3xl font-black tracking-tight">{value}</p>
      <p className="mt-1 min-h-10 text-xs leading-5 text-slate-400">{detail}</p>
      {progress !== undefined && (
        <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/10" role="progressbar" aria-label={`${label} progress`} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.min(progress, 100)}>
          <div className="h-full rounded-full bg-mint" style={{ width: `${Math.min(progress, 100)}%` }} />
        </div>
      )}
    </article>
  );
}

export default function StatsOverview({ sleepHours, drowsyPower, steps, stepMilestone, loggingDays }: Props) {
  const stepProgress = stepMilestone > 0 ? (steps / stepMilestone) * 100 : 0;
  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      <StatCard icon={Moon} label="Sleep · Drowsy Power" value={`${drowsyPower}`} detail={`${sleepHours} hours synced · game score only`} color="text-lilac" />
      <StatCard icon={Footprints} label="Daily steps" value={steps.toLocaleString()} detail={`${Math.max(0, stepMilestone - steps).toLocaleString()} to next sample milestone`} progress={stepProgress} color="text-mint" />
      <StatCard icon={NotebookPen} label="Logging streak" value={`${loggingDays} days`} detail="Consistency reward; readings do not affect rewards" color="text-amber-200" />
    </div>
  );
}
