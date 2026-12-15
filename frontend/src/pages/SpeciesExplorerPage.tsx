import { useEffect, useState } from 'react';
import { ArrowUpRight, BookOpen, Feather, Globe2, MapPin, Search, ShieldCheck, Utensils, X } from 'lucide-react';
import { LoadingPulseCard } from '../components/MotionPrimitives';
import { api } from '../services/api';
import type { SpeciesInfo } from '../types/api';

const CONTINENTS = ['All', 'Asia', 'Africa', 'Europe', 'North America', 'South America', 'Australia', 'Antarctica'];

interface Props {
  initialContinent?: string;
  initialQuery?: string;
  onContinentChange?: (continent: string) => void;
  onQueryChange?: (q: string) => void;
}

function getIucnBadgeClass(status: string): string {
  const s = (status || '').toLowerCase();
  if (s.includes('critically')) return 'bg-red-100 text-red-900 border-red-200';
  if (s.includes('endangered')) return 'bg-orange-100 text-orange-900 border-orange-200';
  if (s.includes('vulnerable') || s.includes('near threatened')) return 'bg-amber-100 text-amber-900 border-amber-200';
  if (s.includes('least concern')) return 'bg-[#DCFCE7] text-[#166534] border-[#BBF7D0]';
  return 'bg-[#F1F5F9] text-[#475569] border-[#E2E8F0]';
}

export default function SpeciesExplorerPage({
  initialContinent = 'All',
  initialQuery = '',
  onContinentChange,
  onQueryChange,
}: Props) {
  const [species, setSpecies] = useState<SpeciesInfo[]>([]);
  const [query, setQuery] = useState(initialQuery);
  const [iucn, setIucn] = useState('All');
  const [scope, setScope] = useState('All');
  const [continent, setContinent] = useState(initialContinent);
  const [featuredOnly, setFeaturedOnly] = useState(true);
  const [loading, setLoading] = useState(true);
  const [selectedSpecies, setSelectedSpecies] = useState<SpeciesInfo | null>(null);

  useEffect(() => {
    setContinent(initialContinent);
  }, [initialContinent]);

  useEffect(() => {
    setQuery(initialQuery);
  }, [initialQuery]);

  // If user searches with text, automatically allow full global catalog matches
  const effectiveFeaturedOnly = query.trim().length > 0 || iucn !== 'All' ? false : featuredOnly;

  useEffect(() => {
    let cancelled = false;
    const timer = setTimeout(() => {
      setLoading(true);
      api
        .species(query, 'All', scope, iucn, continent, effectiveFeaturedOnly)
        .then((res) => {
          if (cancelled) return;
          setSpecies(res.species);
        })
        .catch(() => {
          if (!cancelled) setSpecies([]);
        })
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
    }, query ? 180 : 0);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [query, scope, iucn, continent, effectiveFeaturedOnly]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setSelectedSpecies(null);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

  const selectContinent = (c: string) => {
    setContinent(c);
    onContinentChange?.(c);
  };

  const updateQuery = (val: string) => {
    setQuery(val);
    onQueryChange?.(val);
  };

  return (
    <div className="space-y-6">
      {/* Header & Interactive Filters */}
      <div className="rounded-3xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#40916C]">
              <Globe2 className="h-3.5 w-3.5" />
              Visual Avian Field Guide
            </span>
            <h2 className="font-display mt-1 text-2xl font-bold text-[#133E2B]">Explore Bird Species</h2>
            <p className="mt-1 max-w-2xl text-sm text-[#4B5E54]">
              Browse illustrated bird species across all continents or search the worldwide avian catalog. Click any bird card to open its full field dossier.
            </p>
          </div>

          {/* Showcase vs Full Catalog Switch */}
          <div className="inline-flex rounded-xl border border-[#DCE6DF] bg-[#FAF7F0] p-1">
            <button
              onClick={() => setFeaturedOnly(true)}
              className={`rounded-lg px-3 py-1.5 text-xs font-bold ${
                featuredOnly ? 'bg-[#133E2B] !text-white shadow-sm' : 'text-[#384940] hover:text-[#133E2B]'
              }`}
            >
              Illustrated Showcase
            </button>
            <button
              onClick={() => setFeaturedOnly(false)}
              className={`rounded-lg px-3 py-1.5 text-xs font-bold ${
                !featuredOnly ? 'bg-[#133E2B] !text-white shadow-sm' : 'text-[#384940] hover:text-[#133E2B]'
              }`}
            >
              All Bird Species
            </button>
          </div>
        </div>

        {/* 7-Continent Quick Filter Chips */}
        <div className="mt-5 flex flex-wrap gap-2">
          {CONTINENTS.map((cont) => {
            const active = continent === cont;
            return (
              <button
                key={cont}
                onClick={() => selectContinent(cont)}
                className={`rounded-xl px-3.5 py-1.5 text-xs font-bold ${
                  active
                    ? 'bg-[#133E2B] !text-white shadow-sm'
                    : 'border border-[#DCE6DF] bg-[#FAF7F0] text-[#133E2B] hover:bg-[#EAF4EE]'
                }`}
              >
                {cont === 'All' ? 'All Continents' : cont}
              </button>
            );
          })}
        </div>

        <div className="mt-4 grid gap-3 md:grid-cols-12">
          <div className="relative md:col-span-6">
            <Search className="absolute left-3.5 top-2.5 h-4 w-4 text-[#4B5E54]" />
            <input
              type="text"
              value={query}
              onChange={(e) => updateQuery(e.target.value)}
              placeholder="Search name, scientific name, family, order, or habitat..."
              className="w-full rounded-xl border border-[#DCE6DF] bg-[#FAF7F0] py-2 pl-10 pr-8 text-sm text-[#1F2924] outline-none focus:border-[#2D6A4F]"
            />
            {query && (
              <button
                onClick={() => updateQuery('')}
                aria-label="Clear search"
                className="absolute right-2.5 top-2.5 text-[#4B5E54] hover:text-[#133E2B]"
              >
                <X className="h-4 w-4" />
              </button>
            )}
          </div>
          <select
            value={scope}
            onChange={(e) => setScope(e.target.value)}
            className="rounded-xl border border-[#DCE6DF] bg-[#FAF7F0] px-3.5 py-2 text-sm font-medium text-[#133E2B] outline-none md:col-span-3"
          >
            <option value="All">All Regions</option>
            <option value="Indian Curated">Indian Specialist (33)</option>
            <option value="Global Taxa">International Taxa</option>
          </select>
          <select
            value={iucn}
            onChange={(e) => setIucn(e.target.value)}
            className="rounded-xl border border-[#DCE6DF] bg-[#FAF7F0] px-3.5 py-2 text-sm font-medium text-[#133E2B] outline-none md:col-span-3"
          >
            <option value="All">All IUCN Statuses</option>
            <option value="Least Concern">Least Concern (LC)</option>
            <option value="Near Threatened">Near Threatened (NT)</option>
            <option value="Vulnerable">Vulnerable (VU)</option>
            <option value="Endangered">Endangered (EN)</option>
            <option value="Critically Endangered">Critically Endangered (CR)</option>
          </select>
        </div>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-[#4B5E54]">
          <span>
            Showing <b>{species.length}</b> matching species
            {continent !== 'All' ? ` in ${continent}` : ''}.
          </span>
          {(query || continent !== 'All' || scope !== 'All' || iucn !== 'All') && (
            <button
              onClick={() => {
                updateQuery('');
                selectContinent('All');
                setScope('All');
                setIucn('All');
              }}
              className="font-bold text-[#2D6A4F] hover:underline"
            >
              Reset Filters
            </button>
          )}
        </div>
      </div>

      {/* 3-Column Visual Field-Guide Grid */}
      {loading ? (
        <LoadingPulseCard label="Loading global bird species field guide..." />
      ) : species.length === 0 ? (
        <div className="bv-glass-hover rounded-2xl border border-[#DCE6DF] bg-white p-10 text-center text-sm text-[#4B5E54]">
          No species match your current continent, conservation status, or search filter.
        </div>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {species.map((sp) => {
            const conservation = sp.conservation_status || sp.iucn_status;
            return (
              <button
                key={sp.common_name}
                onClick={() => setSelectedSpecies(sp)}
                className="bv-glass-hover group flex flex-col overflow-hidden rounded-2xl border border-[#DCE6DF] bg-white/75 text-left shadow-sm backdrop-blur-md"
              >
                {sp.image_url ? (
                  <div className="relative h-52 w-full overflow-hidden bg-[#EAF4EE]">
                    <img
                      src={sp.image_url}
                      alt={sp.common_name}
                      className="h-full w-full object-cover transition-transform duration-500 ease-out group-hover:scale-105"
                      loading="lazy"
                    />
                    <span
                      className={`absolute left-3 top-3 rounded-full border px-2.5 py-0.5 text-[10px] font-bold shadow-sm ${getIucnBadgeClass(
                        conservation,
                      )}`}
                    >
                      {conservation}
                    </span>
                    {sp.image_attribution && (
                      <span className="absolute bottom-2 right-2 max-w-[85%] truncate rounded-md bg-black/60 px-2 py-0.5 text-[10px] text-white">
                        {sp.image_attribution}
                      </span>
                    )}
                  </div>
                ) : (
                  <div className="relative flex h-52 w-full flex-col items-center justify-center bg-gradient-to-br from-[#EAF4EE] via-[#F4F9F5] to-[#FAF7F0] p-5 text-center">
                    <span
                      className={`absolute left-3 top-3 rounded-full border px-2.5 py-0.5 text-[10px] font-bold ${getIucnBadgeClass(
                        conservation,
                      )}`}
                    >
                      {conservation}
                    </span>
                    <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-white/80 text-[#2D6A4F] shadow-sm">
                      <Feather className="h-6 w-6" />
                    </div>
                    <div className="mt-3 text-xs font-bold uppercase tracking-wider text-[#40916C]">
                      {sp.order || 'Aves'} {sp.family ? `• ${sp.family}` : ''}
                    </div>
                    <div className="mt-1 text-sm italic text-[#133E2B]">{sp.scientific_name}</div>
                  </div>
                )}

                <div className="flex flex-1 flex-col justify-between p-4">
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <h3 className="font-display text-lg font-bold leading-snug text-[#133E2B] group-hover:text-[#2D6A4F]">
                          {sp.common_name}
                        </h3>
                        <p className="text-xs italic text-[#40916C]">{sp.scientific_name}</p>
                      </div>
                      <ArrowUpRight className="mt-1 h-4 w-4 shrink-0 text-[#4B5E54] group-hover:text-[#133E2B]" />
                    </div>

                    <div className="mt-2.5 flex flex-wrap gap-1.5">
                      {sp.family && (
                        <span className="rounded-md bg-[#F1F5F9] px-2 py-0.5 text-[10px] font-semibold text-[#334155]">
                          {sp.family}
                        </span>
                      )}
                      {(sp.continents ?? []).slice(0, 3).map((cont) => (
                        <span
                          key={cont}
                          className="rounded-md bg-[#EAF4EE] px-2 py-0.5 text-[10px] font-bold text-[#133E2B]"
                        >
                          {cont}
                        </span>
                      ))}
                    </div>

                    <p className="mt-2.5 line-clamp-2 text-xs leading-relaxed text-[#4B5E54]">
                      {sp.description || sp.habitat}
                    </p>
                  </div>

                  <div className="mt-3 flex items-center justify-between border-t border-[#EAF0EC] pt-2.5 text-[11px] font-bold text-[#2D6A4F]">
                    <span>{sp.is_featured ? 'Verified Dossier' : 'Global Catalog Taxon'}</span>
                    <span>View Field Profile &rarr;</span>
                  </div>
                </div>
              </button>
            );
          })}
        </div>
      )}

      {/* Interactive Species Detail Modal */}
      {selectedSpecies && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs"
          onClick={() => setSelectedSpecies(null)}
        >
          <div
            className="max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-3xl border border-[#DCE6DF] bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            {selectedSpecies.image_url && (
              <div className="relative h-72 w-full bg-[#133E2B]">
                <img
                  src={selectedSpecies.image_url}
                  alt={selectedSpecies.common_name}
                  className="h-full w-full object-cover"
                />
                <button
                  onClick={() => setSelectedSpecies(null)}
                  aria-label="Close details"
                  className="absolute right-4 top-4 rounded-full bg-black/60 p-2 text-white hover:bg-black/80"
                >
                  <X className="h-4 w-4" />
                </button>
                {selectedSpecies.image_attribution && (
                  <span className="absolute bottom-3 right-3 rounded-lg bg-black/65 px-2.5 py-1 text-[11px] text-white">
                    {selectedSpecies.image_attribution}
                  </span>
                )}
              </div>
            )}

            <div className="space-y-4 p-6">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h3 className="font-display text-2xl font-bold text-[#133E2B]">{selectedSpecies.common_name}</h3>
                  <p className="text-base italic text-[#2D6A4F]">{selectedSpecies.scientific_name}</p>
                  <p className="mt-1 text-xs font-semibold text-[#52606D]">
                    Order {selectedSpecies.order || 'Aves'} &bull; Family {selectedSpecies.family || 'Aves Catalog'}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <span
                    className={`rounded-full border px-3 py-1 text-xs font-bold ${getIucnBadgeClass(
                      selectedSpecies.conservation_status || selectedSpecies.iucn_status,
                    )}`}
                  >
                    {selectedSpecies.conservation_status || selectedSpecies.iucn_status}
                  </span>
                  {!selectedSpecies.image_url && (
                    <button
                      onClick={() => setSelectedSpecies(null)}
                      aria-label="Close details"
                      className="rounded-full border border-[#DCE6DF] p-2 text-[#133E2B] hover:bg-[#FAF7F0]"
                    >
                      <X className="h-4 w-4" />
                    </button>
                  )}
                </div>
              </div>

              {(selectedSpecies.continents ?? []).length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {selectedSpecies.continents?.map((cont) => (
                    <span
                      key={cont}
                      className="rounded-lg bg-[#EAF4EE] px-2.5 py-1 text-xs font-bold text-[#133E2B]"
                    >
                      {cont}
                    </span>
                  ))}
                </div>
              )}

              <div className="grid gap-3 rounded-2xl bg-[#FAF7F0] p-4 text-xs leading-relaxed text-[#384940] sm:grid-cols-2">
                <div>
                  <div className="flex items-center gap-1.5 font-bold text-[#133E2B]">
                    <MapPin className="h-3.5 w-3.5 text-[#40916C]" />
                    Geographic Region
                  </div>
                  <p className="mt-1">{selectedSpecies.region || selectedSpecies.distribution}</p>
                </div>
                <div>
                  <div className="flex items-center gap-1.5 font-bold text-[#133E2B]">
                    <Utensils className="h-3.5 w-3.5 text-[#40916C]" />
                    Food Habits &amp; Diet
                  </div>
                  <p className="mt-1">{selectedSpecies.diet}</p>
                </div>
                <div className="sm:col-span-2">
                  <div className="flex items-center gap-1.5 font-bold text-[#133E2B]">
                    <Globe2 className="h-3.5 w-3.5 text-[#40916C]" />
                    Habitat
                  </div>
                  <p className="mt-1">{selectedSpecies.habitat}</p>
                </div>
                <div className="sm:col-span-2">
                  <div className="flex items-center gap-1.5 font-bold text-[#133E2B]">
                    <BookOpen className="h-3.5 w-3.5 text-[#40916C]" />
                    Description &amp; Ecology
                  </div>
                  <p className="mt-1">{selectedSpecies.description || selectedSpecies.behaviour}</p>
                </div>
                {selectedSpecies.interesting_facts && (
                  <div className="rounded-xl border border-[#CBE0D2] bg-[#F2FBF5] p-3 sm:col-span-2">
                    <div className="flex items-center gap-1.5 font-bold text-[#166534]">
                      <ShieldCheck className="h-3.5 w-3.5" />
                      Interesting Facts &amp; Field Notes
                    </div>
                    <p className="mt-1 text-[#1F2924]">{selectedSpecies.interesting_facts}</p>
                  </div>
                )}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#EAF0EC] pt-3 text-[11px] text-[#52606D]">
                <span>Source: {selectedSpecies.reference_source}</span>
                <button
                  onClick={() => setSelectedSpecies(null)}
                  className="rounded-lg bg-[#133E2B] px-3 py-1.5 font-bold text-white hover:bg-[#1B4332]"
                >
                  Close Profile
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
