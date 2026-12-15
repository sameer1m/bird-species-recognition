import { motion } from 'framer-motion';
import { ArrowRight, BarChart3, BookOpen, Camera, CheckCircle2, ShieldCheck } from 'lucide-react';
import { AnimatedCounter, HeroBirdIllustration, ScrollReveal } from '../components/MotionPrimitives';
import type { EvaluationResponse, HealthResponse } from '../types/api';

interface Props {
  health: HealthResponse | null;
  evalData: EvaluationResponse | null;
  onNavigate: (page: string) => void;
}

export default function LandingPage({ health, evalData, onNavigate }: Props) {
  const bestTest = evalData?.best_model?.test_metrics;
  const globalTest = evalData?.global_evaluation?.global_test_comparison;
  const indianCount = health?.supported_indian_species_count ?? 33;

  return (
    <div className="space-y-10">
      <motion.section
        initial={{ opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.42, ease: [0.22, 1, 0.36, 1] }}
        className="relative overflow-hidden rounded-3xl border border-[#CBE0D2]/40 bg-gradient-to-br from-[#133E2B] via-[#1B4332] to-[#2D6A4F] p-8 text-white shadow-lg md:p-12"
      >
        {/* Subtle ambient hero canopy glow */}
        <motion.div
          aria-hidden="true"
          animate={{ scale: [1, 1.12, 1], opacity: [0.25, 0.45, 0.25] }}
          transition={{ duration: 9, repeat: Infinity, ease: 'easeInOut' }}
          className="pointer-events-none absolute -right-24 -top-24 h-80 w-80 rounded-full bg-[#74C69D]/25 blur-3xl"
        />
        <motion.div
          aria-hidden="true"
          animate={{ scale: [1.08, 0.96, 1.08], opacity: [0.18, 0.32, 0.18] }}
          transition={{ duration: 11, repeat: Infinity, ease: 'easeInOut' }}
          className="pointer-events-none absolute -bottom-24 left-1/3 h-72 w-72 rounded-full bg-[#95D5B2]/20 blur-3xl"
        />

        <div className="relative z-10 grid items-center gap-8 lg:grid-cols-12">
          <div className="space-y-5 lg:col-span-7">
            <motion.span
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.08, duration: 0.35 }}
              className="inline-flex items-center gap-2 rounded-full border border-[#B7E4C7]/30 bg-white/10 px-3.5 py-1 text-xs font-semibold uppercase tracking-wider text-[#D8F3DC] backdrop-blur-sm"
            >
              <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-[#95D5B2]" />
              UN SDG 15 &bull; Global Avifauna &amp; Biodiversity Platform
            </motion.span>
            <motion.h1
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.14, duration: 0.4 }}
              className="text-3xl font-bold leading-tight tracking-tight text-white md:text-5xl"
            >
              BIRD VISION AI
            </motion.h1>
            <motion.p
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2, duration: 0.4 }}
              className="max-w-2xl text-base leading-relaxed text-[#E3F4E8] md:text-lg"
            >
              Global Bird Recognition &amp; Biodiversity Platform pairing a{' '}
              <span className="font-semibold text-white">two-stage COCO avian detector, calibrated EfficientNet-B2 Indian specialist, and BioCLIP global zero-shot model</span>{' '}
              with verified ornithological records and real-time ecological diversity metrics.
            </motion.p>

            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.26, duration: 0.4 }}
              className="flex flex-wrap gap-3 pt-2"
            >
              <motion.button
                whileHover={{ y: -2, scale: 1.02 }}
                whileTap={{ scale: 0.97 }}
                onClick={() => onNavigate('identify')}
                className="bv-btn-interactive inline-flex items-center gap-2 rounded-xl bg-white px-5 py-3 text-sm font-bold text-[#133E2B] shadow-md hover:bg-[#D8F3DC]"
              >
                <Camera className="h-4 w-4" />
                Identify a Bird
                <ArrowRight className="h-4 w-4" />
              </motion.button>
              <motion.button
                whileHover={{ y: -2 }}
                whileTap={{ scale: 0.97 }}
                onClick={() => onNavigate('explorer')}
                className="bv-btn-interactive inline-flex items-center gap-2 rounded-xl border border-white/30 bg-white/10 px-5 py-3 text-sm font-semibold text-white backdrop-blur-sm hover:bg-white/20"
              >
                <BookOpen className="h-4 w-4" />
                Explore Bird Species
              </motion.button>
              <motion.button
                whileHover={{ y: -2 }}
                whileTap={{ scale: 0.97 }}
                onClick={() => onNavigate('dashboard')}
                className="bv-btn-interactive inline-flex items-center gap-2 rounded-xl border border-white/20 bg-transparent px-4 py-3 text-sm font-semibold text-[#D8F3DC] hover:bg-white/10"
              >
                <BarChart3 className="h-4 w-4" />
                Dashboard
              </motion.button>
            </motion.div>
          </div>

          <div className="space-y-4 lg:col-span-5">
            <div className="flex items-center justify-center rounded-2xl border border-white/15 bg-white/10 p-4 backdrop-blur-md">
              <HeroBirdIllustration />
              <div className="ml-3 hidden space-y-1.5 sm:block">
                <div className="text-[11px] font-bold uppercase tracking-wider text-[#95D5B2]">
                  Live Avian Vision
                </div>
                <div className="font-display text-lg font-bold leading-snug text-white">
                  Calibrated Dual-Stage Recognition
                </div>
                <p className="text-xs leading-relaxed text-[#D8F3DC]">
                  Bounding-box bird detection with real-time uncertainty guard and ecological profiling.
                </p>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <motion.div
                whileHover={{ y: -2 }}
                className="rounded-2xl border border-white/15 bg-white/10 p-4 backdrop-blur-sm transition hover:bg-white/15"
              >
                <div className="text-xs font-semibold uppercase tracking-wider text-[#B7E4C7]">Species Coverage</div>
                <div className="font-mono-num mt-1 text-xl font-bold text-white">Global + Indian</div>
                <div className="mt-1 text-xs text-[#D8F3DC]">
                  <AnimatedCounter value={indianCount} /> Curated Indian &amp; Worldwide
                </div>
              </motion.div>
              <motion.div
                whileHover={{ y: -2 }}
                className="rounded-2xl border border-white/15 bg-white/10 p-4 backdrop-blur-sm transition hover:bg-white/15"
              >
                <div className="text-xs font-semibold uppercase tracking-wider text-[#B7E4C7]">Active Pipeline</div>
                <div className="font-mono-num mt-1 text-base font-bold text-white">
                  {health?.model_name ?? 'efficientnet_b2 + BioCLIP'}
                </div>
                <div className="mt-1 text-xs text-[#D8F3DC]">
                  {health?.is_fine_tuned ? `Calibrated T=${health.temperature.toFixed(2)}` : 'Initializing'}
                </div>
              </motion.div>
              <motion.div
                whileHover={{ y: -2 }}
                className="rounded-2xl border border-white/15 bg-white/10 p-4 backdrop-blur-sm transition hover:bg-white/15"
              >
                <div className="text-xs font-semibold uppercase tracking-wider text-[#B7E4C7]">Global Test Top-1</div>
                <div className="font-mono-num mt-1 text-2xl font-bold text-white">
                  {globalTest ? (
                    <AnimatedCounter value={globalTest.bioclip_2500_way.top1} decimals={1} suffix="%" />
                  ) : bestTest ? (
                    <AnimatedCounter value={bestTest.top1_accuracy} decimals={1} suffix="%" />
                  ) : (
                    'Pending'
                  )}
                </div>
                <div className="mt-1 text-xs text-[#D8F3DC]">
                  {globalTest ? `Top-3: ${globalTest.bioclip_2500_way.top3.toFixed(1)}% (Global Zero-Shot)` : 'Measured on unseen split'}
                </div>
              </motion.div>
              <motion.div
                whileHover={{ y: -2 }}
                className="rounded-2xl border border-white/15 bg-white/10 p-4 backdrop-blur-sm transition hover:bg-white/15"
              >
                <div className="text-xs font-semibold uppercase tracking-wider text-[#B7E4C7]">Indian Test Top-1</div>
                <div className="font-mono-num mt-1 text-2xl font-bold text-white">
                  {bestTest ? (
                    <AnimatedCounter value={bestTest.top1_accuracy} decimals={1} suffix="%" />
                  ) : (
                    'Pending'
                  )}
                </div>
                <div className="mt-1 text-xs text-[#D8F3DC]">
                  {bestTest ? `Top-3: ${bestTest.top3_accuracy.toFixed(1)}% (33-way B2)` : 'Measured on unseen split'}
                </div>
              </motion.div>
            </div>
          </div>
        </div>
      </motion.section>

      <section className="grid gap-5 md:grid-cols-3">
        <ScrollReveal delay={0.04}>
          <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
            <div className="mb-3 inline-flex h-10 w-10 items-center justify-center rounded-xl bg-[#EAF4EE] text-[#1B4332]">
              <Camera className="h-5 w-5" />
            </div>
            <h3 className="text-lg font-bold text-[#133E2B]">Two-Stage Vision Pipeline</h3>
            <p className="mt-2 text-sm leading-relaxed text-[#4B5E54]">
              Stage 1 locates birds via COCO SSDLite320 and rejects human portraits, domestic animals, and non-bird scenes.
              Stage 2 crops the bird region and classifies species with calibrated probabilities.
            </p>
          </div>
        </ScrollReveal>

        <ScrollReveal delay={0.1}>
          <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
            <div className="mb-3 inline-flex h-10 w-10 items-center justify-center rounded-xl bg-[#EAF4EE] text-[#1B4332]">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <h3 className="text-lg font-bold text-[#133E2B]">Calibrated Uncertainty Guard</h3>
            <p className="mt-2 text-sm leading-relaxed text-[#4B5E54]">
              Temperature scaling fitted on validation data and entropy-based abstention prevent overconfident 99% false guesses
              on blurry, occluded, or unsupported bird photographs.
            </p>
          </div>
        </ScrollReveal>

        <ScrollReveal delay={0.16}>
          <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
            <div className="mb-3 inline-flex h-10 w-10 items-center justify-center rounded-xl bg-[#EAF4EE] text-[#1B4332]">
              <CheckCircle2 className="h-5 w-5" />
            </div>
            <h3 className="text-lg font-bold text-[#133E2B]">Scientific Evaluation &amp; Analytics</h3>
            <p className="mt-2 text-sm leading-relaxed text-[#4B5E54]">
              Every metric on the Dashboard, Biodiversity Analytics, and PDF Reports is computed strictly from persisted
              analysis records—never hardcoded or fabricated.
            </p>
          </div>
        </ScrollReveal>
      </section>
    </div>
  );
}
