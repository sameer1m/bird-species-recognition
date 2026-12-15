import { useEffect, useState } from 'react';
import { AnimatedCounter, ScrollReveal } from '../components/MotionPrimitives';
import { api } from '../services/api';
import type { EvaluationResponse } from '../types/api';

export default function AboutMethodologyPage() {
  const [evalData, setEvalData] = useState<EvaluationResponse | null>(null);

  useEffect(() => {
    api.evaluation().then(setEvalData).catch(() => setEvalData(null));
  }, []);

  const best = evalData?.best_model;
  const globalEval = evalData?.global_evaluation;
  const evalEntries = Object.values(evalData?.evaluations ?? {});
  const primaryEval = evalEntries.find((e) => e.model_name === best?.model_name) ?? evalEntries[0];

  return (
    <div className="space-y-6">
      <ScrollReveal>
        <div className="bv-glass-hover rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
          <span className="text-xs font-bold uppercase tracking-wider text-[#40916C]">
            Scientific Methodology &amp; Benchmark Evidence
          </span>
          <h2 className="mt-1 text-2xl font-bold text-[#133E2B]">About &amp; Evaluation Methodology</h2>
          <p className="mt-1 text-sm text-[#4B5E54]">
            Architecture, leakage-free dataset curation, two-stage transfer learning, temperature-scaled calibration, and
            held-out test metrics measured directly on unseen test images.
          </p>
        </div>
      </ScrollReveal>

      <div className="grid gap-6 md:grid-cols-2">
        <ScrollReveal delay={0.04}>
          <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
            <h3 className="text-lg font-bold text-[#133E2B]">Two-Stage System Architecture</h3>
            <ul className="mt-3 space-y-2 text-sm text-[#384940]">
              <li>
                <b>1. Stage 1 Bird Detector:</b> Pretrained COCO <code>ssdlite320_mobilenet_v3_large</code> locates birds,
                crops bird bounding boxes, and rejects non-avian subjects (humans, mammals, vehicles, landscapes).
              </li>
              <li>
                <b>2. Stage 2 Species Classifier:</b> Transfer-learned CNN trained on curated Research-Grade open-licensed
                (CC0/CC-BY/CC-BY-SA) Indian bird photographs across 33 species.
              </li>
              <li>
                <b>3. Probability Calibration:</b> Scalar temperature scaling fitted on validation logits (never on test
                data) reduces overconfidence, paired with a validation-derived abstention threshold.
              </li>
            </ul>
          </div>
        </ScrollReveal>

        <ScrollReveal delay={0.1}>
          <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
            <h3 className="text-lg font-bold text-[#133E2B]">Data Integrity &amp; Splitting Protocol</h3>
            <ul className="mt-3 space-y-2 text-sm text-[#384940]">
              <li>
                <b>Provenance:</b> All training, validation, and test photos are fetched from iNaturalist Research-Grade
                observations with explicit CC0/CC-BY/CC-BY-SA licenses recorded in <code>dataset_manifest.csv</code>.
              </li>
              <li>
                <b>Deduplication:</b> SHA-256 exact hash and 64-bit perceptual dHash checks remove duplicate and
                near-duplicate images prior to splitting.
              </li>
              <li>
                <b>Observer Grouping:</b> Stratified 70% Train / 15% Val / 15% Test split grouped by photographer
                (<code>user_id</code>) and observation so related photos never leak across splits.
              </li>
            </ul>
          </div>
        </ScrollReveal>
      </div>

      {globalEval && (
        <ScrollReveal delay={0.08}>
          <div className="bv-glass-hover rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
            <h3 className="mb-3 text-lg font-bold text-[#133E2B]">
              Global Bird Recognition Benchmark (BioCLIP Global Index)
            </h3>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-xl bg-[#FAF7F0] p-3 text-xs">
                <div className="text-[#4B5E54]">Global Test Top-1 (20 Worldwide Taxa, N={globalEval.global_test_comparison.num_images})</div>
                <div className="font-mono-num mt-1 text-lg font-bold text-[#133E2B]">
                  <AnimatedCounter value={globalEval.global_test_comparison.bioclip_2500_way.top1} decimals={1} suffix="%" />
                </div>
                <div className="text-[#40916C]">Top-3: {globalEval.global_test_comparison.bioclip_2500_way.top3.toFixed(1)}%</div>
              </div>
              <div className="rounded-xl bg-[#FAF7F0] p-3 text-xs">
                <div className="text-[#4B5E54]">Global BioCLIP Test ECE</div>
                <div className="font-mono-num mt-1 text-lg font-bold text-[#133E2B]">
                  <AnimatedCounter value={globalEval.global_test_comparison.bioclip_ece_before} decimals={4} />
                </div>
                <div className="text-[#40916C]">Global zero-shot</div>
              </div>
              <div className="rounded-xl bg-[#FAF7F0] p-3 text-xs">
                <div className="text-[#4B5E54]">BioCLIP Indian Test Top-1 (N={globalEval.indian_test_comparison.num_images})</div>
                <div className="font-mono-num mt-1 text-lg font-bold text-[#133E2B]">
                  <AnimatedCounter value={globalEval.indian_test_comparison.bioclip_2500_way.top1} decimals={1} suffix="%" />
                </div>
                <div className="text-[#40916C]">Top-3: {globalEval.indian_test_comparison.bioclip_2500_way.top3.toFixed(1)}%</div>
              </div>
              <div className="rounded-xl bg-[#FAF7F0] p-3 text-xs">
                <div className="text-[#4B5E54]">Hybrid Router Global / Indian</div>
                <div className="font-mono-num mt-1 text-lg font-bold text-[#133E2B]">
                  {globalEval.global_test_comparison.hybrid_router.top1.toFixed(1)}% / {globalEval.indian_test_comparison.hybrid_router.top1.toFixed(1)}%
                </div>
                <div className="text-[#40916C]">Combines EfficientNet-B2 + BioCLIP</div>
              </div>
            </div>
          </div>
        </ScrollReveal>
      )}

      {primaryEval && (
        <div className="grid gap-6 md:grid-cols-2">
          <ScrollReveal delay={0.05}>
            <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
              <h3 className="mb-3 text-lg font-bold text-[#133E2B]">
                Calibration &amp; Reliability ({primaryEval.model_name})
              </h3>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="rounded-xl bg-[#FAF7F0] p-3">
                  <div className="text-[#4B5E54]">Fitted Temperature (T)</div>
                  <div className="font-mono-num text-lg font-bold text-[#133E2B]">
                    {primaryEval.calibration.fitted_temperature.toFixed(3)}
                  </div>
                </div>
                <div className="rounded-xl bg-[#FAF7F0] p-3">
                  <div className="text-[#4B5E54]">Test ECE (Before → After)</div>
                  <div className="font-mono-num text-lg font-bold text-[#133E2B]">
                    {primaryEval.calibration.test_ece_before.toFixed(3)} → {primaryEval.calibration.test_ece_after.toFixed(3)}
                  </div>
                </div>
                <div className="rounded-xl bg-[#FAF7F0] p-3">
                  <div className="text-[#4B5E54]">Mean Conf (Correct)</div>
                  <div className="font-mono-num text-lg font-bold text-[#133E2B]">
                    {(primaryEval.calibration.test_mean_conf_correct * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="rounded-xl bg-[#FAF7F0] p-3">
                  <div className="text-[#4B5E54]">Mean Conf (Incorrect)</div>
                  <div className="font-mono-num text-lg font-bold text-amber-800">
                    {(primaryEval.calibration.test_mean_conf_incorrect * 100).toFixed(1)}%
                  </div>
                </div>
              </div>
            </div>
          </ScrollReveal>

          <ScrollReveal delay={0.1}>
            <div className="bv-glass-hover h-full rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
              <h3 className="mb-3 text-lg font-bold text-[#133E2B]">Top Confused Species Pairs</h3>
              {primaryEval.top_confused_pairs.length === 0 ? (
                <p className="text-xs text-[#4B5E54]">No off-diagonal confusions recorded on the test split.</p>
              ) : (
                <ul className="space-y-1.5 text-xs text-[#384940]">
                  {primaryEval.top_confused_pairs.slice(0, 8).map((p, i) => (
                    <li key={i} className="flex justify-between border-b border-[#F0F4F1] pb-1">
                      <span>
                        <b>{p.true_species}</b> → {p.predicted_species}
                      </span>
                      <span className="font-mono-num font-bold text-[#133E2B]">{p.count}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </ScrollReveal>
        </div>
      )}

      {evalData && evalData.available_plots.length > 0 && (
        <ScrollReveal delay={0.12}>
          <div className="bv-glass-hover rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
            <h3 className="mb-4 text-lg font-bold text-[#133E2B]">Training Curves, Confusion Matrix &amp; Calibration Plots</h3>
            <div className="grid gap-5 md:grid-cols-2">
              {evalData.available_plots.map((plotName) => (
                <div key={plotName} className="overflow-hidden rounded-xl border border-[#DCE6DF] bg-[#FAF7F0] p-3">
                  <div className="mb-2 text-xs font-bold text-[#133E2B]">{plotName}</div>
                  <img src={`/api/artifacts/${plotName}`} alt={plotName} className="w-full rounded-lg bg-white" />
                </div>
              ))}
            </div>
          </div>
        </ScrollReveal>
      )}
    </div>
  );
}
