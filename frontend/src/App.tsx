import { ArrowUpRight, HeartPulse, Moon, Footprints } from 'lucide-react';
import { useEffect, useState } from 'react';
import PartnerCard from './components/PartnerCard';
import StatsOverview from './components/StatsOverview';

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';

type Pokemon = {
  id: number;
  name: string;
  types: string[];
  sprite: string | null;
  evolution_chain: string[];
};

const demoStats = {
  sleepHours: 7.5,
  drowsyPower: 82,
  steps: 6420,
  stepMilestone: 7500,
  loggingDays: 4,
};

export default function App() {
  const [pokemon, setPokemon] = useState<Pokemon | null>(null);
  const [pokemonError, setPokemonError] = useState('');
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [connecting, setConnecting] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    fetch(`${API_BASE}/api/pokemon/25`, { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error('Pokémon info is temporarily unavailable.');
        return response.json() as Promise<Pokemon>;
      })
      .then(setPokemon)
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === 'AbortError') return;
        setPokemonError(error instanceof Error ? error.message : 'Pokémon info is unavailable.');
      });
    return () => controller.abort();
  }, []);

  function connectWearable() {
    setConnecting(true);
    // OAuth is provider-dependent. Scopes are placeholders until verified.
    window.location.assign(`${API_BASE}/auth/login`);
  }

  return (
    <main className="mx-auto min-h-screen max-w-5xl px-4 pb-24 pt-6 sm:px-6 sm:pt-10">
      <header className="mb-8 flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-mint">Wellness, at your pace</p>
          <h1 className="mt-2 text-3xl font-black tracking-tight sm:text-4xl">Trainer dashboard</h1>
        </div>
        <button
          type="button"
          onClick={connectWearable}
          disabled={connecting}
          aria-label="Connect Fitbit Air or Google Health account"
          className="min-h-12 rounded-2xl bg-mint px-5 py-3 text-sm font-bold text-ink transition hover:bg-white disabled:opacity-70"
        >
          {connecting ? 'Opening secure connection…' : 'Connect Fitbit Air / Google Health'}
        </button>
      </header>

      <section aria-labelledby="welcome-title" className="mb-7 rounded-3xl border border-white/10 bg-surface p-5 shadow-glow sm:p-7">
        <div className="flex items-start gap-3">
          <HeartPulse aria-hidden="true" className="mt-1 h-5 w-5 shrink-0 text-mint" />
          <div>
            <h2 id="welcome-title" className="text-lg font-bold">Your journey, your rhythm</h2>
            <p className="mt-1 max-w-2xl text-sm leading-6 text-slate-300">
              Small moments can make a lovely adventure. This companion is for motivation and learning—not medical care.
            </p>
          </div>
        </div>
      </section>

      <section aria-labelledby="partner-heading" className="mb-7">
        <div className="mb-3 flex items-center justify-between gap-3">
          <h2 id="partner-heading" className="text-xl font-extrabold">Your partner</h2>
          <button type="button" onClick={() => setDrawerOpen(true)} className="inline-flex min-h-11 items-center gap-1 rounded-xl px-3 text-sm font-semibold text-mint hover:bg-white/5" aria-label="Open encounters and Pokédex">
            Encounters <ArrowUpRight aria-hidden="true" className="h-4 w-4" />
          </button>
        </div>
        {pokemonError && <p role="status" className="mb-3 rounded-xl bg-amber-950/60 p-3 text-sm text-amber-100">{pokemonError} Showing a starter companion instead.</p>}
        <PartnerCard pokemon={pokemon} />
      </section>

      <section aria-labelledby="daily-heading" className="mb-7">
        <div className="mb-3 flex items-center gap-2">
          <h2 id="daily-heading" className="text-xl font-extrabold">Today at a glance</h2>
          <span className="rounded-full border border-white/15 px-2 py-1 text-[11px] font-semibold text-slate-300">SAMPLE DATA</span>
        </div>
        <StatsOverview {...demoStats} />
      </section>

      <section aria-label="Wearable connection status" className="rounded-3xl border border-white/10 bg-surface p-5 sm:p-6">
        <div className="flex items-start gap-3">
          <div className="rounded-xl bg-lilac/10 p-2 text-lilac"><Moon aria-hidden="true" className="h-5 w-5" /></div>
          <div>
            <h2 className="font-bold">Wearable sync is not active</h2>
            <p className="mt-1 text-sm leading-6 text-slate-300">Connect only after your device provider and supported health-data permissions are confirmed. No health readings are sent to PokéAPI.</p>
          </div>
        </div>
      </section>

      {drawerOpen && (
        <div className="fixed inset-0 z-10 flex items-end justify-center bg-black/70 p-0 sm:items-center sm:p-4" onMouseDown={(event) => { if (event.target === event.currentTarget) setDrawerOpen(false); }}>
          <section role="dialog" aria-modal="true" aria-labelledby="drawer-title" className="w-full max-w-lg rounded-t-3xl border border-white/10 bg-surface p-6 shadow-glow sm:rounded-3xl">
            <div className="flex items-start justify-between gap-4">
              <div><p className="text-xs font-bold uppercase tracking-widest text-mint">Your collection</p><h2 id="drawer-title" className="mt-1 text-2xl font-black">Encounters & Pokédex</h2></div>
              <button type="button" autoFocus onClick={() => setDrawerOpen(false)} className="min-h-11 rounded-xl px-3 text-sm font-bold hover:bg-white/10" aria-label="Close encounters drawer">Close</button>
            </div>
            <p className="mt-4 text-sm leading-6 text-slate-300">Your starter companion is ready to explore. Encounter rewards are based on participation and logging consistency—not glucose values.</p>
            {pokemon && <div className="mt-5 flex items-center gap-3 rounded-2xl bg-ink p-3"><img src={pokemon.sprite ?? ''} alt={`${pokemon.name} official game sprite`} className="h-16 w-16 object-contain" /><div><p className="font-bold capitalize">{pokemon.name}</p><p className="text-xs text-slate-400">Starter companion · National Pokédex #{pokemon.id}</p></div></div>}
            <p className="mt-4 text-xs leading-5 text-slate-400">Pokémon names and artwork are presented for this prototype; review applicable rights before public release.</p>
          </section>
        </div>
      )}
      <footer className="mt-8 border-t border-white/10 pt-5 text-center text-xs leading-5 text-slate-400">
        Educational and motivational only. Not a medical device or substitute for professional care. Out-of-range readings are never penalized.
      </footer>
    </main>
  );
}
