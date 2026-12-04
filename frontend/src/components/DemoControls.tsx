import { Moon, Footprints, NotebookPen, Sparkles, RotateCcw } from 'lucide-react';
import { useState } from 'react';

type Scenario = 'rested-active' | 'logging-streak' | 'recovery-day';
type Action = 'sync-sleep' | 'add-steps' | 'log-glucose';
type Props = {
  enabled: boolean;
  onEnabledChange: (enabled: boolean) => void;
  onStateChange: () => void;
};

const scenarios: { id: Scenario; title: string; caption: string }[] = [
  { id: 'rested-active', title: 'Rested & Active Day', caption: 'A lively sample day' },
  { id: 'logging-streak', title: 'Consistent Logging Week', caption: 'Logging cadence only earns encounters' },
  { id: 'recovery-day', title: 'Low Activity / Recovery Day', caption: 'A gentler sample day; no lost rewards' },
];

export default function DemoControls({ enabled, onEnabledChange, onStateChange }: Props) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');

  async function post(path: string, body?: object) {
    setBusy(true);
    setMessage('');
    try {
      const response = await fetch(`${import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'}${path}?mock=true`, {
        method: body ? 'POST' : 'GET',
        headers: { 'Content-Type': 'application/json' },
        ...(body ? { body: JSON.stringify(body) } : {}),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail ?? 'Could not update demo.');
      onStateChange();
      setMessage('Demo updated. Your companion progress is refreshed.');
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Demo update failed.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      <label className="inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-xl border border-white/15 px-3 text-sm font-semibold">
        <input type="checkbox" checked={enabled} onChange={(event) => onEnabledChange(event.target.checked)} className="h-4 w-4 accent-emerald-300" aria-label="Enable demo mode" />
        Demo Mode
      </label>
      {enabled && <span className="rounded-full bg-amber-300/15 px-3 py-2 text-xs font-bold text-amber-100" role="status">Running in Demo Mode</span>}
      <button type="button" onClick={() => setOpen(true)} disabled={!enabled} className="min-h-11 rounded-xl border border-white/15 px-3 text-sm font-semibold hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-50" aria-label="Open scenario and metric simulator">
        Scenario simulator
      </button>
      {open && enabled && (
        <div className="fixed inset-0 z-20 flex items-end justify-center bg-black/75 p-0 sm:items-center sm:p-4" onMouseDown={(event) => { if (event.target === event.currentTarget) setOpen(false); }}>
          <section role="dialog" aria-modal="true" aria-labelledby="demo-title" className="max-h-[90vh] w-full max-w-xl overflow-y-auto rounded-t-3xl border border-white/10 bg-surface p-5 shadow-glow sm:rounded-3xl sm:p-7">
            <div className="flex items-start justify-between gap-4">
              <div><p className="text-xs font-bold uppercase tracking-widest text-mint">Developer sandbox</p><h2 id="demo-title" className="mt-1 text-2xl font-black">Scenario simulator</h2></div>
              <button type="button" autoFocus onClick={() => setOpen(false)} className="min-h-11 rounded-xl px-3 font-semibold hover:bg-white/10" aria-label="Close simulator">Close</button>
            </div>
            <p className="mt-3 text-sm leading-6 text-slate-300">Fictional data stays local to this demo session. Glucose ranges never affect rewards; out-of-range values are never penalized.</p>
            <h3 className="mt-6 text-sm font-bold">Load a sample scenario</h3>
            <div className="mt-2 grid gap-2">
              {scenarios.map((scenario) => <button key={scenario.id} type="button" disabled={busy} onClick={() => post('/api/demo/scenario', { scenario: scenario.id })} className="min-h-14 rounded-2xl border border-white/10 p-3 text-left hover:border-mint/60 disabled:opacity-60"><span className="block font-semibold">{scenario.title}</span><span className="text-xs text-slate-400">{scenario.caption}</span></button>)}
            </div>
            <h3 className="mt-6 text-sm font-bold">Simulate an event</h3>
            <div className="mt-2 grid gap-2 sm:grid-cols-3">
              <button type="button" disabled={busy} onClick={() => post('/api/demo/simulate', { action: 'sync-sleep', amount: 480 })} className="min-h-14 rounded-2xl bg-white/5 p-3 text-sm font-semibold hover:bg-white/10"><Moon aria-hidden="true" className="mx-auto mb-1 h-5 w-5 text-lilac" />Sync sleep</button>
              <button type="button" disabled={busy} onClick={() => post('/api/demo/simulate', { action: 'add-steps', amount: 2000 })} className="min-h-14 rounded-2xl bg-white/5 p-3 text-sm font-semibold hover:bg-white/10"><Footprints aria-hidden="true" className="mx-auto mb-1 h-5 w-5 text-mint" />Add 2,000 steps</button>
              <button type="button" disabled={busy} onClick={() => post('/api/demo/simulate', { action: 'log-glucose' })} className="min-h-14 rounded-2xl bg-white/5 p-3 text-sm font-semibold hover:bg-white/10"><NotebookPen aria-hidden="true" className="mx-auto mb-1 h-5 w-5 text-amber-200" />Log sample</button>
            </div>
            <button type="button" disabled={busy} onClick={() => post('/api/demo/state')} className="mt-4 inline-flex min-h-11 items-center gap-2 rounded-xl px-3 text-sm text-slate-300 hover:bg-white/5"><RotateCcw aria-hidden="true" className="h-4 w-4" />Refresh demo state</button>
            {message && <p role="status" aria-live="polite" className="mt-3 rounded-xl bg-ink p-3 text-sm text-slate-200">{message}</p>}
            <div className="sr-only" aria-live="polite">{busy ? 'Updating demo data' : ''}</div>
            <Sparkles aria-hidden="true" className="sr-only" />
          </section>
        </div>
      )}
    </div>
  );
}
