import { ArrowUpRight, HeartPulse, Moon } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import PartnerCard from './components/PartnerCard';
import StatsOverview from './components/StatsOverview';
import DemoControls from './components/DemoControls';

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';
type Pokemon = { id: number; name: string; types: string[]; sprite: string | null; evolution_chain: string[] };
type DemoState = { demo: boolean; scenario: string; scenario_label: string; sleep_minutes: number; sleep_hours: number; drowsy_power: number; steps: number; step_milestone: number; logging_days: number; level: number; xp: number; berries: number; candy: number; pokemon_id: number; evolution_progress: number; encounters: string[] };
const initialDemo: DemoState = { demo: true, scenario: 'rested-active', scenario_label: 'Rested & Active Day', sleep_minutes: 465, sleep_hours: 7.8, drowsy_power: 82, steps: 8420, step_milestone: 7500, logging_days: 2, level: 5, xp: 0, berries: 3, candy: 2, pokemon_id: 25, evolution_progress: 0, encounters: ['pikachu'] };

export default function App() {
  const [pokemon, setPokemon] = useState<Pokemon | null>(null);
  const [game, setGame] = useState<DemoState>(initialDemo);
  const [demoMode, setDemoMode] = useState(true);
  const [demoAvailable, setDemoAvailable] = useState(true);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [connectionMessage, setConnectionMessage] = useState('');

  const refreshDemo = useCallback(async () => {
    const response = await fetch(`${API_BASE}/api/demo/state?mock=true`);
    if (!response.ok) throw new Error('Demo API unavailable. Start the backend with USE_MOCK_DATA=true.');
    setGame(await response.json() as DemoState);
  }, []);

  useEffect(() => {
    let active = true;
    fetch(`${API_BASE}/api/config`).then((response) => response.json()).then((config: { use_mock_data: boolean }) => {
      if (active) { setDemoAvailable(config.use_mock_data); setDemoMode(config.use_mock_data); }
    }).catch(() => { if (active) setDemoAvailable(false); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    fetch(`${API_BASE}/api/pokemon/${game.pokemon_id}`, { signal: controller.signal })
      .then(async (response) => { if (!response.ok) throw new Error('Pokémon info is temporarily unavailable.'); return response.json() as Promise<Pokemon>; })
      .then(setPokemon).catch((error: unknown) => { if (!(error instanceof DOMException && error.name === 'AbortError')) setPokemon(null); });
    return () => controller.abort();
  }, [game.pokemon_id]);

  useEffect(() => { if (demoMode) refreshDemo().catch(() => undefined); }, [demoMode, refreshDemo]);

  function connectWearable() {
    if (demoMode) { setConnectionMessage('Running in Demo Mode — wearable OAuth is bypassed.'); return; }
    window.location.assign(`${API_BASE}/auth/login`);
  }

  return (
    <main className="mx-auto min-h-screen max-w-5xl px-4 pb-24 pt-6 sm:px-6 sm:pt-10">
      <header className="mb-8 flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div><p className="text-xs font-bold uppercase tracking-[0.2em] text-mint">Wellness, at your pace</p><h1 className="mt-2 text-3xl font-black tracking-tight sm:text-4xl">Trainer dashboard</h1></div>
          <button type="button" onClick={connectWearable} aria-label="Connect Fitbit Air or Google Health account" className="min-h-12 rounded-2xl bg-mint px-5 py-3 text-sm font-bold text-ink transition hover:bg-white">Connect Fitbit Air / Google Health</button>
        </div>
        <DemoControls enabled={demoMode} onEnabledChange={setDemoMode} onStateChange={() => { refreshDemo().catch(() => undefined); }} />
      </header>
      {(demoMode || !demoAvailable) && <p role="status" className="mb-5 inline-flex rounded-full bg-amber-300/15 px-3 py-2 text-xs font-bold text-amber-100">{demoAvailable ? 'Running in Demo Mode · sample data only' : 'Backend status unavailable · showing sample data'}</p>}
      {connectionMessage && <p role="status" className="mb-4 rounded-xl bg-surface p-3 text-sm text-slate-200">{connectionMessage}</p>}

      <section aria-labelledby="welcome-title" className="mb-7 rounded-3xl border border-white/10 bg-surface p-5 shadow-glow sm:p-7">
        <div className="flex items-start gap-3"><HeartPulse aria-hidden="true" className="mt-1 h-5 w-5 shrink-0 text-mint" /><div><h2 id="welcome-title" className="text-lg font-bold">Your journey, your rhythm</h2><p className="mt-1 max-w-2xl text-sm leading-6 text-slate-300">Small moments can make a lovely adventure. This companion is for motivation and learning—not medical care.</p></div></div>
      </section>

      <section aria-labelledby="partner-heading" className="mb-7">
        <div className="mb-3 flex items-center justify-between gap-3"><h2 id="partner-heading" className="text-xl font-extrabold">Your partner</h2><button type="button" onClick={() => setDrawerOpen(true)} className="inline-flex min-h-11 items-center gap-1 rounded-xl px-3 text-sm font-semibold text-mint hover:bg-white/5" aria-label="Open encounters and Pokédex">Encounters <ArrowUpRight aria-hidden="true" className="h-4 w-4" /></button></div>
        <PartnerCard pokemon={pokemon} game={game} demoMode={demoMode} onEvolve={async () => { const response = await fetch(`${API_BASE}/api/demo/evolve?mock=true`, { method: 'POST' }); const result = await response.json(); if (!response.ok) throw new Error(result.detail ?? 'Evolution is unavailable.'); setGame(result as DemoState); }} />
      </section>

      <section aria-labelledby="daily-heading" className="mb-7"><div className="mb-3 flex items-center gap-2"><h2 id="daily-heading" className="text-xl font-extrabold">Today at a glance</h2><span className="rounded-full border border-white/15 px-2 py-1 text-[11px] font-semibold text-slate-300">{demoMode ? 'SAMPLE DATA' : 'DEMO OFF'}</span></div><StatsOverview sleepHours={game.sleep_hours} drowsyPower={game.drowsy_power} steps={game.steps} stepMilestone={game.step_milestone} loggingDays={game.logging_days} /></section>

      <section aria-label="Wearable connection status" className="rounded-3xl border border-white/10 bg-surface p-5 sm:p-6"><div className="flex items-start gap-3"><div className="rounded-xl bg-lilac/10 p-2 text-lilac"><Moon aria-hidden="true" className="h-5 w-5" /></div><div><h2 className="font-bold">{demoMode ? 'Wearable sync is simulated' : 'Wearable sync is not active'}</h2><p className="mt-1 text-sm leading-6 text-slate-300">{demoMode ? `Scenario: ${game.scenario_label}. No wearable account or real health records are accessed.` : 'Provider API and permissions must be verified before health-data sync is enabled.'} No health readings are sent to PokéAPI.</p></div></div></section>

      {drawerOpen && <div className="fixed inset-0 z-10 flex items-end justify-center bg-black/70 p-0 sm:items-center sm:p-4" onMouseDown={(event) => { if (event.target === event.currentTarget) setDrawerOpen(false); }}><section role="dialog" aria-modal="true" aria-labelledby="drawer-title" className="w-full max-w-lg rounded-t-3xl border border-white/10 bg-surface p-6 shadow-glow sm:rounded-3xl"><div className="flex items-start justify-between gap-4"><div><p className="text-xs font-bold uppercase tracking-widest text-mint">Your collection</p><h2 id="drawer-title" className="mt-1 text-2xl font-black">Encounters & Pokédex</h2></div><button type="button" autoFocus onClick={() => setDrawerOpen(false)} className="min-h-11 rounded-xl px-3 text-sm font-bold hover:bg-white/10" aria-label="Close encounters drawer">Close</button></div><p className="mt-4 text-sm leading-6 text-slate-300">Encounters celebrate participation and logging consistency only. Glucose values and ranges do not influence game rewards.</p><ul className="mt-4 grid grid-cols-2 gap-2" aria-label="Unlocked Pokémon">{game.encounters.map((name) => <li key={name} className="rounded-xl bg-ink p-3 font-semibold capitalize">{name}</li>)}</ul><p className="mt-4 text-xs leading-5 text-slate-400">Pokémon artwork and branding may require separate rights review before release.</p></section></div>}
      <footer className="mt-8 border-t border-white/10 pt-5 text-center text-xs leading-5 text-slate-400">Educational and motivational only. Not a medical device or substitute for professional care. Out-of-range readings are never penalized.</footer>
    </main>
  );
}
