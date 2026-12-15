import { useEffect, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import {
  BarChart3,
  BookOpen,
  Camera,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Compass,
  Feather,
  FileDown,
  Globe2,
  History,
  Upload,
} from 'lucide-react';
import {
  AnimatedCounter,
  HeroBirdIllustration,
  LoadingPulseCard,
  parsePercentValue,
  ScrollReveal,
} from '../components/MotionPrimitives';
import { api } from '../services/api';
import type { DashboardResponse } from '../types/api';

interface Props {
  refreshKey: number;
  onNavigate: (page: string, continent?: string, query?: string) => void;
}

export default function DashboardPage({ refreshKey, onNavigate }: Props) {
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [factIdx, setFactIdx] = useState(0);

  useEffect(() => {
    api.dashboard().then(setData).catch(() => setData(null));
  }, [refreshKey]);

  if (!data) {
    return <LoadingPulseCard label="Loading BIRD VISION AI dashboard..." />;
  }

  const {
    summary,
    biodiversity,
    species_distribution,
    recent_history,
    supported_indian_species_count = 33,
    did_you_know = [],
  } = data;

  const activeFact = did_you_know.length > 0 ? did_you_know[factIdx % did_you_know.length] : null;
  const avgConfidenceNum = parsePercentValue(summary.average_confidence_percent);

  return (
    <div className="space-y-6">
      {/* 1. Welcome Hero Banner */}
      <motion.section
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
        className="relative overflow-hidden rounded-3xl border border-[#CBE0D2] bg-gradient-to-br from-[#133E2B] via-[#1B4332] to-[#2D6A4F] p-6 text-white shadow-md sm:p-8"
      >
        {/* Subtle breathing light glow */}
        <motion.div
          aria-hidden="true"
          animate={{ scale: [1, 1.1, 1], opacity: [0.22, 0.38, 0.22] }}
          transition={{ duration: 8, repeat: Infinity, ease: 'easeInOut' }}
          className="pointer-events-none absolute -right-16 -top-20 h-72 w-72 rounded-full bg-[#74C69D]/25 blur-3xl"
        />

        <div className="relative z-10 grid gap-6 lg:grid-cols-12 lg:items-center">
          <div className="space-y-4 lg:col-span-7">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold text-[#D8F3DC]">
                <Globe2 className="h-3.5 w-3.5" />
                BIRD VISION AI &bull; Review 2 Release
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[#95D5B2]/30 bg-[#133E2B]/50 px-3 py-1 text-[11px] font-medium text-[#B7E4C7]">
                <CheckCircle2 className="h-3.5 w-3.5 text-[#74C69D]" />
                COCO Detector + EfficientNet-B2 + BioCLIP Ready
              </span>
            </div>

            <h1 className="font-display text-2xl font-bold leading-tight tracking-tight sm:text-4xl">
              Global Bird Species Identification &amp; Biodiversity Platform
            </h1>
            <p className="max-w-2xl text-sm leading-relaxed text-[#E9F5EE]">
              Identify resident Indian and worldwide birds with calibrated confidence scores, non-bird rejection, verified
              ecological profiles, live biodiversity indices, and downloadable PDF dossiers.
            </p>

            <div className="flex flex-wrap gap-2.5 pt-1">
              <motion.button
                whileHover={{ y: -2, scale: 1.02 }}
                whileTap={{ scale: 0.97 }}
                onClick={() => onNavigate('identify')}
                className="bv-btn-interactive inline-flex items-center gap-2 rounded-xl bg-[#FAF7F0] px-4 py-2.5 text-sm font-bold text-[#133E2B] shadow-sm hover:bg-white"
              >
                <Camera className="h-4 w-4" />
                Identify a Bird
              </motion.button>
              <motion.button
                whileHover={{ y: -2 }}
                whileTap={{ scale: 0.97 }}
                onClick={() => onNavigate('explorer', 'All', '')}
                className="bv-btn-interactive inline-flex items-center gap-2 rounded-xl border border-white/30 bg-white/10 px-4 py-2.5 text-sm font-semibold text-white hover:bg-white/20"
              >
                <BookOpen className="h-4 w-4" />
                Explore Bird Species
              </motion.button>
              <motion.button
                whileHover={{ y: -2 }}
                whileTap={{ scale: 0.97 }}
                onClick={() => onNavigate('biodiversity')}
                className="bv-btn-interactive inline-flex items-center gap-2 rounded-xl border border-white/30 bg-white/10 px-4 py-2.5 text-sm font-semibold text-white hover:bg-white/20"
              >
                <BarChart3 className="h-4 w-4" />
                Biodiversity Analytics
              </motion.button>
              <motion.button
                whileHover={{ y: -2 }}
                whileTap={{ scale: 0.97 }}
                onClick={() => onNavigate('history')}
                className="bv-btn-interactive inline-flex items-center gap-2 rounded-xl border border-white/30 bg-white/10 px-4 py-2.5 text-sm font-semibold text-white hover:bg-white/20"
              >
                <History className="h-4 w-4" />
                History &amp; PDFs
              </motion.button>
            </div>
          </div>

          <div className="space-y-3 lg:col-span-5">
            <div className="flex items-center gap-3 rounded-2xl border border-white/15 bg-white/10 px-4 py-2.5 backdrop-blur-md">
              <HeroBirdIllustration compact />
              <div>
                <div className="text-[11px] font-bold uppercase tracking-wider text-[#95D5B2]">
                  Avian Recognition Telemetry
                </div>
                <div className="text-sm font-bold text-white">Real-Time Species &amp; Diversity Engine</div>
                <p className="mt-0.5 text-[11px] text-[#D8F3DC]">
                  Animated ecological counters synced live with your uploaded SQLite history.
                </p>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <motion.div
                whileHover={{ y: -2 }}
                className="rounded-2xl border border-white/10 bg-white/10 p-3.5 backdrop-blur-sm transition hover:bg-white/15"
              >
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[#B7E4C7]">Species Coverage</div>
                <div className="font-mono-num mt-1 text-lg font-bold">Global + Indian</div>
                <div className="mt-0.5 text-[11px] text-[#D8F3DC]">Worldwide catalog</div>
              </motion.div>
              <motion.div
                whileHover={{ y: -2 }}
                className="rounded-2xl border border-white/10 bg-white/10 p-3.5 backdrop-blur-sm transition hover:bg-white/15"
              >
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[#B7E4C7]">Indian Specialist</div>
                <div className="font-mono-num mt-1 text-2xl font-bold">
                  <AnimatedCounter value={supported_indian_species_count} />
                </div>
                <div className="mt-0.5 text-[11px] text-[#D8F3DC]">Fine-tuned B2</div>
              </motion.div>
              <motion.div
                whileHover={{ y: -2 }}
                className="rounded-2xl border border-white/10 bg-white/10 p-3.5 backdrop-blur-sm transition hover:bg-white/15"
              >
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[#B7E4C7]">Images Analyzed</div>
                <div className="font-mono-num mt-1 text-2xl font-bold">
                  <AnimatedCounter value={summary.total_images_analyzed} />
                </div>
                <div className="mt-0.5 text-[11px] text-[#D8F3DC]">Real SQLite records</div>
              </motion.div>
              <motion.div
                whileHover={{ y: -2 }}
                className="rounded-2xl border border-white/10 bg-white/10 p-3.5 backdrop-blur-sm transition hover:bg-white/15"
              >
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[#B7E4C7]">Avg Confidence</div>
                <div className="font-mono-num mt-1 text-2xl font-bold">
                  {avgConfidenceNum !== null ? (
                    <AnimatedCounter value={avgConfidenceNum} decimals={1} suffix="%" />
                  ) : (
                    summary.average_confidence_percent
                  )}
                </div>
                <div className="mt-0.5 text-[11px] text-[#D8F3DC]">Calibrated certainty</div>
              </motion.div>
            </div>
          </div>
        </div>
      </motion.section>

      {/* 2. Live Identification Statistics */}
      <section className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <ScrollReveal delay={0.02}>
            <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] border-t-4 border-t-[#133E2B] bg-white p-4 shadow-sm">
              <div className="text-xs font-bold uppercase text-[#4B5E54]">Images Analyzed</div>
              <div className="font-mono-num mt-1 text-2xl font-bold text-[#133E2B]">
                <AnimatedCounter value={summary.total_images_analyzed} />
              </div>
            </div>
          </ScrollReveal>
          <ScrollReveal delay={0.06}>
            <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] border-t-4 border-t-[#2D6A4F] bg-white p-4 shadow-sm">
              <div className="text-xs font-bold uppercase text-[#4B5E54]">Bird Detections</div>
              <div className="font-mono-num mt-1 text-2xl font-bold text-[#133E2B]">
                <AnimatedCounter value={summary.total_bird_detections} />
              </div>
            </div>
          </ScrollReveal>
          <ScrollReveal delay={0.1}>
            <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] border-t-4 border-t-[#40916C] bg-white p-4 shadow-sm">
              <div className="text-xs font-bold uppercase text-[#4B5E54]">Unique Species</div>
              <div className="font-mono-num mt-1 text-2xl font-bold text-[#133E2B]">
                <AnimatedCounter value={summary.unique_species_identified} />
              </div>
            </div>
          </ScrollReveal>
          <ScrollReveal delay={0.14}>
            <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] border-t-4 border-t-[#52B788] bg-white p-4 shadow-sm">
              <div className="text-xs font-bold uppercase text-[#4B5E54]">Avg Confidence</div>
              <div className="font-mono-num mt-1 text-2xl font-bold text-[#133E2B]">
                {avgConfidenceNum !== null ? (
                  <AnimatedCounter value={avgConfidenceNum} decimals={1} suffix="%" />
                ) : (
                  summary.average_confidence_percent
                )}
              </div>
            </div>
          </ScrollReveal>
          <ScrollReveal delay={0.18}>
            <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] border-t-4 border-t-amber-600 bg-white p-4 shadow-sm">
              <div className="text-xs font-bold uppercase text-[#4B5E54]">Top Species</div>
              <div className="mt-1 truncate text-base font-bold text-[#133E2B]">{summary.most_frequent_species}</div>
              <div className="text-xs text-[#4B5E54]">
                <AnimatedCounter value={summary.most_frequent_count} /> verified
              </div>
            </div>
          </ScrollReveal>
        </div>

        {/* Did You Know + Live Workflow or Charts */}
        {summary.total_images_analyzed === 0 ? (
          <div className="grid gap-6 lg:grid-cols-12">
            <ScrollReveal className="lg:col-span-7" delay={0.06}>
              <div className="bv-glass-hover h-full rounded-2xl border border-[#CBE0D2] bg-white p-6 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div>
                    <h3 className="text-base font-bold text-[#133E2B]">How Identification Works</h3>
                    <p className="mt-0.5 text-xs text-[#4B5E54]">
                      All dashboard metrics come strictly from real analyzed photos — never hardcoded.
                    </p>
                  </div>
                  <motion.button
                    whileHover={{ y: -1, scale: 1.02 }}
                    whileTap={{ scale: 0.97 }}
                    onClick={() => onNavigate('identify')}
                    className="bv-btn-interactive inline-flex items-center gap-2 rounded-xl bg-[#133E2B] px-4 py-2.5 text-xs font-bold text-white hover:bg-[#1B4332]"
                  >
                    <Upload className="h-3.5 w-3.5" />
                    Upload &amp; Crop Bird
                  </motion.button>
                </div>
                <div className="mt-4 grid gap-3 sm:grid-cols-3">
                  <div className="rounded-xl bg-[#FAF7F0] p-3.5 transition hover:bg-[#EAF4EE]/60">
                    <div className="flex items-center gap-2 text-xs font-bold text-[#133E2B]">
                      <Upload className="h-3.5 w-3.5 text-[#40916C]" />
                      1. Upload &amp; Crop
                    </div>
                    <p className="mt-1 text-[11px] text-[#4B5E54]">
                      Upload JPG/PNG photos and optionally crop to focus directly on the bird.
                    </p>
                  </div>
                  <div className="rounded-xl bg-[#FAF7F0] p-3.5 transition hover:bg-[#EAF4EE]/60">
                    <div className="flex items-center gap-2 text-xs font-bold text-[#133E2B]">
                      <Feather className="h-3.5 w-3.5 text-[#40916C]" />
                      2. Detect &amp; Classify
                    </div>
                    <p className="mt-1 text-[11px] text-[#4B5E54]">
                      Filters non-birds and identifies species with calibrated Top-3 probabilities.
                    </p>
                  </div>
                  <div className="rounded-xl bg-[#FAF7F0] p-3.5 transition hover:bg-[#EAF4EE]/60">
                    <div className="flex items-center gap-2 text-xs font-bold text-[#133E2B]">
                      <FileDown className="h-3.5 w-3.5 text-[#40916C]" />
                      3. Diversity &amp; PDF
                    </div>
                    <p className="mt-1 text-[11px] text-[#4B5E54]">
                      Updates Shannon/Simpson analytics and exports an illustrated PDF report.
                    </p>
                  </div>
                </div>
              </div>
            </ScrollReveal>

            {activeFact && (
              <ScrollReveal className="lg:col-span-5" delay={0.12}>
                <div className="bv-glass-hover flex h-full flex-col justify-between rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
                  <div>
                    <div className="flex items-center justify-between">
                      <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#40916C]">
                        <Compass className="h-4 w-4" />
                        Did You Know?
                      </span>
                      <div className="flex items-center gap-1.5">
                        <button
                          onClick={() => setFactIdx((i) => (i - 1 + did_you_know.length) % did_you_know.length)}
                          aria-label="Previous Fact"
                          className="bv-btn-interactive rounded-lg border border-[#DCE6DF] bg-[#FAF7F0] p-1 text-[#133E2B] hover:bg-[#EAF4EE]"
                        >
                          <ChevronLeft className="h-3.5 w-3.5" />
                        </button>
                        <button
                          onClick={() => setFactIdx((i) => (i + 1) % did_you_know.length)}
                          aria-label="Next Fact"
                          className="bv-btn-interactive rounded-lg border border-[#DCE6DF] bg-[#FAF7F0] px-2.5 py-1 text-[11px] font-semibold text-[#133E2B] hover:bg-[#EAF4EE]"
                        >
                          Next Fact
                        </button>
                      </div>
                    </div>
                    <AnimatePresence mode="wait">
                      <motion.p
                        key={factIdx}
                        initial={{ opacity: 0, y: 6 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: -6 }}
                        transition={{ duration: 0.2 }}
                        className="mt-3 text-sm leading-relaxed text-[#1F2924]"
                      >
                        {activeFact.fact}
                      </motion.p>
                    </AnimatePresence>
                  </div>
                  <div className="mt-4 flex items-center justify-between border-t border-[#EAF0EC] pt-3">
                    <button
                      onClick={() => onNavigate('explorer', 'All', activeFact.species)}
                      className="text-xs font-bold text-[#2D6A4F] hover:underline"
                    >
                      Explore {activeFact.species} &rarr;
                    </button>
                    <div className="flex gap-1">
                      {did_you_know.map((_, idx) => (
                        <span
                          key={idx}
                          className={`h-1.5 rounded-full transition-all duration-300 ${
                            idx === factIdx % did_you_know.length ? 'w-4 bg-[#133E2B]' : 'w-1.5 bg-[#DCE6DF]'
                          }`}
                        />
                      ))}
                    </div>
                  </div>
                </div>
              </ScrollReveal>
            )}
          </div>
        ) : (
          <>
            <div className="grid gap-6 lg:grid-cols-12">
              <ScrollReveal className="lg:col-span-7" delay={0.05}>
                <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
                  <h3 className="mb-4 text-lg font-bold text-[#133E2B]">Species Distribution (Real Identifications)</h3>
                  {species_distribution.length === 0 ? (
                    <p className="text-sm text-[#4B5E54]">No verified bird species logged yet.</p>
                  ) : (
                    <div className="h-64 w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={species_distribution} layout="vertical" margin={{ left: 20, right: 20 }}>
                          <XAxis type="number" allowDecimals={false} />
                          <YAxis type="category" dataKey="Species" width={140} tick={{ fontSize: 12 }} />
                          <Tooltip />
                          <Bar dataKey="Count" fill="#2D6A4F" radius={[0, 6, 6, 0]} isAnimationActive />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  )}
                </div>
              </ScrollReveal>

              <ScrollReveal className="lg:col-span-5" delay={0.1}>
                <div className="bv-glass-hover flex h-full flex-col justify-between gap-4 rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
                  <div>
                    <h3 className="mb-4 text-lg font-bold text-[#133E2B]">Biodiversity Snapshot</h3>
                    <div className="grid grid-cols-2 gap-3">
                      <div className="rounded-xl bg-[#FAF7F0] p-3">
                        <div className="text-xs text-[#4B5E54]">Richness (S)</div>
                        <div className="font-mono-num text-xl font-bold text-[#133E2B]">
                          <AnimatedCounter value={biodiversity.species_richness} />
                        </div>
                      </div>
                      <div className="rounded-xl bg-[#FAF7F0] p-3">
                        <div className="text-xs text-[#4B5E54]">Shannon (H&apos;)</div>
                        <div className="font-mono-num text-xl font-bold text-[#133E2B]">
                          <AnimatedCounter value={biodiversity.shannon_index} decimals={4} />
                        </div>
                      </div>
                      <div className="rounded-xl bg-[#FAF7F0] p-3">
                        <div className="text-xs text-[#4B5E54]">Evenness (J&apos;)</div>
                        <div className="font-mono-num text-xl font-bold text-[#133E2B]">
                          <AnimatedCounter value={biodiversity.evenness} decimals={4} />
                        </div>
                      </div>
                      <div className="rounded-xl bg-[#FAF7F0] p-3">
                        <div className="text-xs text-[#4B5E54]">Simpson (1 - D)</div>
                        <div className="font-mono-num text-xl font-bold text-[#133E2B]">
                          <AnimatedCounter value={biodiversity.simpson_diversity} decimals={4} />
                        </div>
                      </div>
                    </div>
                  </div>
                  <p className="text-xs text-[#4B5E54]">
                    Computed exclusively from verified bird identifications in your uploaded image dataset.
                  </p>
                </div>
              </ScrollReveal>
            </div>

            {activeFact && (
              <ScrollReveal delay={0.08}>
                <div className="bv-glass-hover flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#DCE6DF] bg-white p-5 shadow-sm">
                  <div className="max-w-3xl">
                    <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#40916C]">
                      <Compass className="h-4 w-4" />
                      Did You Know? &bull; {activeFact.species}
                    </span>
                    <AnimatePresence mode="wait">
                      <motion.p
                        key={factIdx}
                        initial={{ opacity: 0, y: 4 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: -4 }}
                        transition={{ duration: 0.2 }}
                        className="mt-1.5 text-sm text-[#1F2924]"
                      >
                        {activeFact.fact}
                      </motion.p>
                    </AnimatePresence>
                  </div>
                  <button
                    onClick={() => setFactIdx((i) => (i + 1) % did_you_know.length)}
                    className="bv-btn-interactive rounded-xl border border-[#DCE6DF] bg-[#FAF7F0] px-3 py-1.5 text-xs font-semibold text-[#133E2B] hover:bg-[#EAF4EE]"
                  >
                    Next Fact
                  </button>
                </div>
              </ScrollReveal>
            )}

            <ScrollReveal delay={0.12}>
              <div className="rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
                <div className="mb-3 flex items-center justify-between">
                  <h3 className="text-lg font-bold text-[#133E2B]">Recent Bird Identification History</h3>
                  <button
                    onClick={() => onNavigate('history')}
                    className="text-xs font-bold text-[#2D6A4F] hover:underline"
                  >
                    Full History &rarr;
                  </button>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-[#DCE6DF] text-[#4B5E54]">
                        <th className="py-2 pr-4">Date &amp; Time</th>
                        <th className="py-2 pr-4">Filename</th>
                        <th className="py-2 pr-4">Predicted Species</th>
                        <th className="py-2 pr-4">Confidence</th>
                        <th className="py-2 pr-4">Status</th>
                        <th className="py-2 text-right">PDF</th>
                      </tr>
                    </thead>
                    <tbody>
                      {recent_history.map((r) => (
                        <tr key={r.analysis_id} className="border-b border-[#F0F4F1] transition hover:bg-[#EAF4EE]/40">
                          <td className="font-mono-num py-2 pr-4">{r.analyzed_at}</td>
                          <td className="py-2 pr-4 font-medium">{r.filename}</td>
                          <td className="py-2 pr-4 font-bold text-[#133E2B]">{r.predicted_species}</td>
                          <td className="font-mono-num py-2 pr-4">{r.confidence_percent}</td>
                          <td className="py-2 pr-4">{r.confidence_status}</td>
                          <td className="py-2 text-right">
                            <a
                              href={api.singlePdfUrl(r.analysis_id)}
                              download={`bird_vision_ai_report_${r.analysis_id}.pdf`}
                              className="bv-btn-interactive inline-flex items-center gap-1 rounded-lg border border-[#CBE0D2] bg-[#F2FBF5] px-2 py-1 font-semibold text-[#133E2B] hover:bg-[#DCFCE7]"
                            >
                              <FileDown className="h-3 w-3" />
                              PDF
                            </a>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </ScrollReveal>
          </>
        )}
      </section>
    </div>
  );
}
