import { useEffect, useState } from 'react';
import { Bar, BarChart, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { AlertTriangle } from 'lucide-react';
import { AnimatedCounter, LoadingPulseCard, ScrollReveal } from '../components/MotionPrimitives';
import { api } from '../services/api';
import type { BiodiversityResponse } from '../types/api';

const COLORS = ['#133E2B', '#1B4332', '#2D6A4F', '#40916C', '#52B788', '#74C69D', '#95D5B2'];

export default function BiodiversityPage({ refreshKey }: { refreshKey: number }) {
  const [data, setData] = useState<BiodiversityResponse | null>(null);

  useEffect(() => {
    api.biodiversity().then(setData).catch(() => setData(null));
  }, [refreshKey]);

  if (!data) {
    return <LoadingPulseCard label="Loading biodiversity analytics..." />;
  }

  if (data.verified_identifications === 0) {
    return (
      <ScrollReveal>
        <div className="bv-glass-hover rounded-2xl border-2 border-dashed border-[#95D5B2] bg-white p-12 text-center shadow-sm">
          <h2 className="text-2xl font-bold text-[#133E2B]">No Verified Identifications Yet</h2>
          <p className="mx-auto mt-2 max-w-md text-sm text-[#4B5E54]">
            Biodiversity indices are calculated exclusively from verified bird identifications. Analyze photographs on the AI
            Identification page to compute Shannon and Simpson indices.
          </p>
        </div>
      </ScrollReveal>
    );
  }

  return (
    <div className="space-y-6">
      <ScrollReveal>
        <div className="bv-glass-hover rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
          <span className="text-xs font-bold uppercase tracking-wider text-[#40916C]">Ecological Informatics</span>
          <h2 className="mt-1 text-2xl font-bold text-[#133E2B]">Biodiversity Analytics</h2>
          <p className="mt-1 text-sm text-[#4B5E54]">
            Calculated strictly from stored verified identifications ({data.verified_identifications} of{' '}
            {data.total_images_analysed} analyzed images).
          </p>
        </div>
      </ScrollReveal>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <ScrollReveal delay={0.03}>
          <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] bg-white p-4 shadow-sm">
            <div className="text-xs font-bold uppercase text-[#4B5E54]">Images Analysed</div>
            <div className="font-mono-num mt-1 text-2xl font-bold text-[#133E2B]">
              <AnimatedCounter value={data.total_images_analysed} />
            </div>
          </div>
        </ScrollReveal>
        <ScrollReveal delay={0.07}>
          <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] bg-white p-4 shadow-sm">
            <div className="text-xs font-bold uppercase text-[#4B5E54]">Unique Species (S)</div>
            <div className="font-mono-num mt-1 text-2xl font-bold text-[#133E2B]">
              <AnimatedCounter value={data.unique_species_identified} />
            </div>
          </div>
        </ScrollReveal>
        <ScrollReveal delay={0.11}>
          <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] bg-white p-4 shadow-sm">
            <div className="text-xs font-bold uppercase text-[#4B5E54]">Shannon Index (H&apos;)</div>
            <div className="font-mono-num mt-1 text-2xl font-bold text-[#133E2B]">
              <AnimatedCounter value={data.shannon_diversity_index} decimals={4} />
            </div>
            <div className="text-xs text-[#4B5E54]">Evenness J&apos;: {data.pielou_evenness.toFixed(4)}</div>
          </div>
        </ScrollReveal>
        <ScrollReveal delay={0.15}>
          <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] bg-white p-4 shadow-sm">
            <div className="text-xs font-bold uppercase text-[#4B5E54]">Simpson Diversity (1 - D)</div>
            <div className="font-mono-num mt-1 text-2xl font-bold text-[#133E2B]">
              <AnimatedCounter value={data.simpson_diversity_index} decimals={4} />
            </div>
            <div className="text-xs text-[#4B5E54]">Dominance D: {data.simpson_dominance.toFixed(4)}</div>
          </div>
        </ScrollReveal>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <ScrollReveal delay={0.08}>
          <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
            <h3 className="mb-4 text-lg font-bold text-[#133E2B]">Species Frequency</h3>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.species_frequency} layout="vertical" margin={{ left: 20, right: 20 }}>
                  <XAxis type="number" allowDecimals={false} />
                  <YAxis type="category" dataKey="Species" width={140} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="Count" fill="#1B4332" radius={[0, 6, 6, 0]} isAnimationActive />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </ScrollReveal>

        <ScrollReveal delay={0.14}>
          <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
            <h3 className="mb-4 text-lg font-bold text-[#133E2B]">Habitat Distribution (Detected Species)</h3>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={data.habitat_distribution} dataKey="count" nameKey="habitat" outerRadius={85} label isAnimationActive>
                    {data.habitat_distribution.map((_, idx) => (
                      <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        </ScrollReveal>
      </div>

      <ScrollReveal delay={0.18}>
        <div className="flex items-start gap-3 rounded-2xl border border-amber-300 bg-amber-50/90 p-4 text-xs leading-relaxed text-amber-950 backdrop-blur-sm">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
          <div>
            <b>Ecological Measurement Distinction:</b> {data.disclaimer}
          </div>
        </div>
      </ScrollReveal>
    </div>
  );
}
