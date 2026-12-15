import { useEffect, useState, type ReactNode } from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import { Feather } from 'lucide-react';

interface CounterProps {
  value: number;
  decimals?: number;
  prefix?: string;
  suffix?: string;
  durationMs?: number;
}

/**
 * Animates a real numeric metric smoothly from 0 to target value on mount or update.
 * Immediately snaps to final value when user prefers reduced motion.
 */
export function AnimatedCounter({
  value,
  decimals = 0,
  prefix = '',
  suffix = '',
  durationMs = 850,
}: CounterProps) {
  const prefersReduced = useReducedMotion();
  const safeTarget = Number.isFinite(value) ? value : 0;
  const [display, setDisplay] = useState(prefersReduced ? safeTarget : 0);

  useEffect(() => {
    if (prefersReduced) {
      setDisplay(safeTarget);
      return;
    }

    let rafId = 0;
    const startVal = 0;
    const startTime = performance.now();

    const step = (now: number) => {
      const elapsed = now - startTime;
      const t = Math.min(1, elapsed / Math.max(120, durationMs));
      const eased = 1 - Math.pow(1 - t, 3);
      setDisplay(startVal + (safeTarget - startVal) * eased);
      if (t < 1) {
        rafId = window.requestAnimationFrame(step);
      } else {
        setDisplay(safeTarget);
      }
    };

    rafId = window.requestAnimationFrame(step);
    return () => {
      if (rafId) window.cancelAnimationFrame(rafId);
    };
  }, [safeTarget, durationMs, prefersReduced]);

  const formatted =
    decimals > 0
      ? display.toFixed(decimals)
      : Math.round(display).toLocaleString();

  return (
    <span>
      {prefix}
      {formatted}
      {suffix}
    </span>
  );
}

/**
 * Safely parses numeric percentages like "94.3%" or "Pending" for AnimatedCounter.
 */
export function parsePercentValue(raw?: string | number | null): number | null {
  if (typeof raw === 'number') return Number.isFinite(raw) ? raw : null;
  if (!raw) return null;
  const cleaned = String(raw).replace('%', '').trim();
  const parsed = Number.parseFloat(cleaned);
  return Number.isFinite(parsed) ? parsed : null;
}

interface ScrollRevealProps {
  children: ReactNode;
  className?: string;
  delay?: number;
}

/**
 * Smooth scroll-triggered reveal animation for glass cards and analytics sections.
 */
export function ScrollReveal({ children, className = '', delay = 0 }: ScrollRevealProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 18 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.08 }}
      transition={{ duration: 0.38, delay, ease: [0.22, 1, 0.36, 1] }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

/**
 * Elegant botanical glass loading placeholder card.
 */
export function LoadingPulseCard({ label = 'Loading BIRD VISION AI data...' }: { label?: string }) {
  return (
    <div className="flex flex-col items-center justify-center gap-4 rounded-3xl border border-[#DCE6DF] bg-white p-12 text-center shadow-sm">
      <div className="relative flex h-14 w-14 items-center justify-center">
        <span className="absolute inset-0 animate-ping rounded-full bg-[#74C69D]/30" />
        <div className="relative flex h-12 w-12 items-center justify-center rounded-2xl border border-[#CBE0D2] bg-[#EAF4EE] text-[#133E2B] shadow-sm">
          <Feather className="h-6 w-6 animate-pulse" />
        </div>
      </div>
      <div className="space-y-1.5">
        <p className="text-sm font-semibold text-[#133E2B]">{label}</p>
        <div className="mx-auto h-1.5 w-44 overflow-hidden rounded-full bg-[#EAF4EE]">
          <div className="bv-shimmer-bar h-full w-1/2 rounded-full bg-gradient-to-r from-[#2D6A4F] via-[#74C69D] to-[#2D6A4F]" />
        </div>
      </div>
    </div>
  );
}

/**
 * Bespoke animated vector bird wildlife illustration for hero banners.
 */
export function HeroBirdIllustration({ compact = false }: { compact?: boolean }) {
  return (
    <div
      aria-hidden="true"
      className={`relative flex items-center justify-center select-none ${
        compact ? 'h-24 w-24 shrink-0' : 'h-32 w-32 shrink-0 sm:h-40 sm:w-40'
      }`}
    >
      {/* Breathing concentric telemetry / habitat halo rings */}
      <motion.div
        animate={{ scale: [1, 1.08, 1], opacity: [0.35, 0.65, 0.35] }}
        transition={{ duration: 4.5, repeat: Infinity, ease: 'easeInOut' }}
        className="absolute inset-1 rounded-full border border-[#95D5B2]/35 bg-[#74C69D]/10"
      />
      <motion.div
        animate={{ rotate: 360 }}
        transition={{ duration: 28, repeat: Infinity, ease: 'linear' }}
        className="absolute inset-0 rounded-full border border-dashed border-[#B7E4C7]/35"
      />

      {/* Soft orbiting firefly dewdrop */}
      <motion.span
        animate={{ y: [-4, 4, -4], opacity: [0.55, 1, 0.55] }}
        transition={{ duration: 3.2, repeat: Infinity, ease: 'easeInOut' }}
        className="absolute -top-0.5 right-4 h-2.5 w-2.5 rounded-full bg-[#FFE194] shadow-[0_0_12px_rgba(255,225,148,0.9)]"
      />
      <motion.span
        animate={{ y: [3, -5, 3], opacity: [0.45, 0.9, 0.45] }}
        transition={{ duration: 3.8, repeat: Infinity, ease: 'easeInOut', delay: 0.7 }}
        className="absolute bottom-2 left-2 h-2 w-2 rounded-full bg-[#95D5B2] shadow-[0_0_10px_rgba(149,213,178,0.9)]"
      />

      {/* Stylized Forest Kingfisher perched on sage twig */}
      <motion.svg
        viewBox="0 0 140 140"
        fill="none"
        className="relative z-10 h-full w-full drop-shadow-[0_10px_18px_rgba(0,0,0,0.22)]"
        animate={{ y: [-3, 3, -3] }}
        transition={{ duration: 4.2, repeat: Infinity, ease: 'easeInOut' }}
      >
        {/* Swaying botanical perch branch */}
        <motion.g
          animate={{ rotate: [-1.8, 1.8, -1.8] }}
          transition={{ duration: 5.5, repeat: Infinity, ease: 'easeInOut' }}
          style={{ originX: '70px', originY: '108px' }}
        >
          <path
            d="M18 112 C46 104, 88 102, 122 92"
            stroke="#B7E4C7"
            strokeWidth="3.5"
            strokeLinecap="round"
          />
          <path
            d="M96 100 C104 90, 118 84, 127 89 C120 97, 108 102, 96 100 Z"
            fill="#74C69D"
          />
          <path
            d="M32 108 C24 98, 18 90, 25 84 C34 88, 37 98, 32 108 Z"
            fill="#52B788"
          />
        </motion.g>

        {/* Bird tail feathers */}
        <motion.path
          d="M48 82 L24 114 L38 116 L58 88 Z"
          fill="#1B4332"
          animate={{ rotate: [-2.5, 2.5, -2.5] }}
          transition={{ duration: 4.2, repeat: Infinity, ease: 'easeInOut' }}
          style={{ originX: '50px', originY: '84px' }}
        />

        {/* Warm cream-saffron breast */}
        <path
          d="M52 54 C42 74, 48 94, 68 96 C84 97, 94 84, 90 66 C86 52, 66 44, 52 54 Z"
          fill="#FAF7F0"
        />
        <path
          d="M66 64 C62 76, 65 90, 77 94 C87 92, 92 80, 88 67 C84 58, 72 56, 66 64 Z"
          fill="#F4A261"
          fillOpacity="0.88"
        />

        {/* Iridescent teal-emerald back & gently breathing wing */}
        <motion.path
          d="M46 66 C38 82, 46 95, 64 92 C77 89, 82 74, 74 58 C66 46, 52 52, 46 66 Z"
          fill="#40916C"
          animate={{ scaleY: [1, 0.96, 1], rotate: [0, -2, 0] }}
          transition={{ duration: 3.6, repeat: Infinity, ease: 'easeInOut' }}
          style={{ originX: '64px', originY: '60px' }}
        />
        <path
          d="M49 69 C46 79, 51 87, 61 85 C69 83, 72 74, 67 64 C62 58, 53 61, 49 69 Z"
          fill="#74C69D"
          fillOpacity="0.72"
        />

        {/* Bird head & crest */}
        <circle cx="76" cy="46" r="16" fill="#2D6A4F" />
        <path
          d="M62 42 C64 31, 78 27, 87 34 C82 32, 74 35, 69 44 Z"
          fill="#74C69D"
        />
        {/* Cream cheek patch */}
        <path
          d="M72 47 C75 43, 83 44, 86 50 C82 54, 75 54, 72 47 Z"
          fill="#FAF7F0"
        />
        {/* Crisp eye */}
        <circle cx="81" cy="44" r="2.6" fill="#133E2B" />
        <circle cx="81.9" cy="43.1" r="0.9" fill="#FFFFFF" />

        {/* Pointed beak */}
        <path d="M90 42 L113 46 L90 50 Z" fill="#E76F51" />
        <path d="M90 46 L113 46 L90 50 Z" fill="#D46044" />
      </motion.svg>
    </div>
  );
}
