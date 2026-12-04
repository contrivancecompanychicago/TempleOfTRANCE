import { ArrowRight, Sparkles, WandSparkles } from 'lucide-react';
import { useState } from 'react';

type Pokemon = { id: number; name: string; types: string[]; sprite: string | null; evolution_chain: string[] } | null;
type Game = { level: number; xp: number; berries: number; candy: number; pokemon_id: number; evolution_progress: number };
type Props = { pokemon: Pokemon; game: Game; demoMode: boolean; onEvolve: () => Promise<void> };

export default function PartnerCard({ pokemon, game, demoMode, onEvolve }: Props) {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const currentName = pokemon?.name ?? (game.pokemon_id === 26 ? 'Raichu' : 'Pikachu');
  const evolution = pokemon?.evolution_chain ?? ['pichu', 'pikachu', 'raichu'];
  const currentIndex = evolution.findIndex((name) => name === currentName.toLowerCase());
  const nextAvailable = currentIndex >= 0 && currentIndex < evolution.length - 1;
  const canEvolve = demoMode && game.pokemon_id === 25 && game.candy >= 3;
  async function evolve() {
    setBusy(true); setMessage('');
    try { await onEvolve(); setMessage('Your partner evolved! What a lovely milestone.'); }
    catch (error) { setMessage(error instanceof Error ? error.message : 'Could not evolve partner.'); }
    finally { setBusy(false); }
  }

  return (
    <article aria-label={`${currentName} partner Pokémon card`} className="overflow-hidden rounded-3xl border border-white/10 bg-gradient-to-br from-surface via-surface to-violet-950/40 shadow-glow">
      <div className="grid gap-4 p-5 sm:grid-cols-[1fr_auto] sm:items-center sm:p-7"><div>
        <div className="flex flex-wrap items-center gap-2"><span className="rounded-full bg-mint/15 px-3 py-1 text-xs font-bold text-mint">ACTIVE PARTNER</span><span className="rounded-full border border-white/15 px-3 py-1 text-xs font-semibold text-slate-300">Level {game.level}</span></div>
        <h3 className="mt-3 text-3xl font-black capitalize">{currentName}</h3><p className="mt-1 text-sm text-slate-300">A little company for your everyday adventure.</p>
        <div className="mt-4 flex flex-wrap gap-2" aria-label="Pokémon types">{(pokemon?.types ?? ['electric']).map((type) => <span key={type} className="rounded-full bg-white/10 px-3 py-1 text-xs font-semibold capitalize">{type}</span>)}</div>
        <div className="mt-6"><div className="mb-2 flex justify-between text-xs font-semibold"><span>Evolution journey</span><span>{nextAvailable ? `${game.evolution_progress}%` : 'Complete'}</span></div><div role="progressbar" aria-label="Evolution journey progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={nextAvailable ? game.evolution_progress : 100} className="h-3 overflow-hidden rounded-full bg-white/10"><div className="h-full rounded-full bg-mint transition-all" style={{ width: `${nextAvailable ? game.evolution_progress : 100}%` }} /></div></div>
        <div className="mt-5 flex flex-wrap gap-3"><span className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-amber-300/10 px-3 text-sm font-semibold text-amber-100"><Sparkles aria-hidden="true" className="h-4 w-4" /> {game.berries} Berries</span><span className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-violet-300/10 px-3 text-sm font-semibold text-violet-100"><Sparkles aria-hidden="true" className="h-4 w-4" /> {game.candy} Candy</span></div>
        {canEvolve && <button type="button" disabled={busy} onClick={evolve} className="mt-4 inline-flex min-h-12 items-center gap-2 rounded-xl bg-mint px-4 font-bold text-ink hover:bg-white disabled:opacity-60"><WandSparkles aria-hidden="true" className="h-4 w-4" />{busy ? 'Evolving…' : 'Evolve partner'}</button>}
        {message && <p role="status" aria-live="polite" className="mt-3 text-sm text-slate-200">{message}</p>}
      </div><div className="mx-auto flex h-40 w-40 items-center justify-center rounded-full bg-white/5 sm:h-48 sm:w-48">{pokemon?.sprite ? <img src={pokemon.sprite} alt={`Pokémon sprite of ${pokemon.name}`} className="h-36 w-36 object-contain sm:h-44 sm:w-44" /> : <div className="text-center text-sm text-slate-300"><Sparkles aria-hidden="true" className="mx-auto mb-2 h-8 w-8 text-mint" />Loading partner…</div>}</div></div>
      <div className="flex items-center justify-between gap-3 border-t border-white/10 bg-black/10 px-5 py-3 text-xs text-slate-300 sm:px-7"><span>Companion progress is for fun</span><ArrowRight aria-hidden="true" className="h-4 w-4 text-mint" /></div>
    </article>
  );
}
