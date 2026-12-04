import { ArrowRight, Sparkles } from 'lucide-react';

type Pokemon = {
  id: number;
  name: string;
  types: string[];
  sprite: string | null;
  evolution_chain: string[];
} | null;

type Props = { pokemon: Pokemon };

export default function PartnerCard({ pokemon }: Props) {
  const currentName = pokemon?.name ?? 'Pikachu';
  const evolution = pokemon?.evolution_chain ?? ['pichu', 'pikachu', 'raichu'];
  const activeStage = Math.max(0, evolution.findIndex((name) => name === currentName));
  const progress = evolution.length > 1 ? Math.round((activeStage / (evolution.length - 1)) * 100) : 0;

  return (
    <article aria-label={`${currentName} partner Pokémon card`} className="overflow-hidden rounded-3xl border border-white/10 bg-gradient-to-br from-surface via-surface to-violet-950/40 shadow-glow">
      <div className="grid gap-4 p-5 sm:grid-cols-[1fr_auto] sm:items-center sm:p-7">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-mint/15 px-3 py-1 text-xs font-bold text-mint">ACTIVE PARTNER</span>
            <span className="rounded-full border border-white/15 px-3 py-1 text-xs font-semibold text-slate-300">Level 5</span>
          </div>
          <h3 className="mt-3 text-3xl font-black capitalize">{currentName}</h3>
          <p className="mt-1 text-sm text-slate-300">A little company for your everyday adventure.</p>
          <div className="mt-4 flex flex-wrap gap-2" aria-label="Pokémon types">
            {(pokemon?.types ?? ['electric']).map((type) => <span key={type} className="rounded-full bg-white/10 px-3 py-1 text-xs font-semibold capitalize">{type}</span>)}
          </div>
          <div className="mt-6">
            <div className="mb-2 flex justify-between text-xs font-semibold"><span>Evolution journey</span><span>{progress}%</span></div>
            <div role="progressbar" aria-label="Evolution journey progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={progress} className="h-3 overflow-hidden rounded-full bg-white/10">
              <div className="h-full rounded-full bg-mint transition-all" style={{ width: `${progress}%` }} />
            </div>
          </div>
          <div className="mt-5 flex flex-wrap gap-3">
            <span className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-amber-300/10 px-3 text-sm font-semibold text-amber-100"><Sparkles aria-hidden="true" className="h-4 w-4" /> 3 Berries</span>
            <span className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-violet-300/10 px-3 text-sm font-semibold text-violet-100"><Sparkles aria-hidden="true" className="h-4 w-4" /> 2 Candy</span>
          </div>
        </div>
        <div className="mx-auto flex h-40 w-40 items-center justify-center rounded-full bg-white/5 sm:h-48 sm:w-48">
          {pokemon?.sprite ? <img src={pokemon.sprite} alt={`Official sprite of ${pokemon.name}`} className="h-36 w-36 object-contain sm:h-44 sm:w-44" /> : <div className="text-center text-sm text-slate-300"><Sparkles aria-hidden="true" className="mx-auto mb-2 h-8 w-8 text-mint" />Loading partner…</div>}
        </div>
      </div>
      <div className="flex items-center justify-between gap-3 border-t border-white/10 bg-black/10 px-5 py-3 text-xs text-slate-300 sm:px-7">
        <span>Companion progress is for fun</span><ArrowRight aria-hidden="true" className="h-4 w-4 text-mint" />
      </div>
    </article>
  );
}
