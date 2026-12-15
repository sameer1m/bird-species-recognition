import { useState, type ChangeEvent } from 'react';
import { motion } from 'framer-motion';
import {
  AlertTriangle,
  CheckCircle2,
  Crop,
  FileDown,
  FileWarning,
  Info,
  Loader2,
  RotateCcw,
  Sparkles,
  Trash2,
  Upload,
  XCircle,
} from 'lucide-react';
import ImageCropModal from '../components/ImageCropModal';
import { api } from '../services/api';
import type { IdentificationResult } from '../types/api';

interface StagedFile {
  id: string;
  file: File;
  previewUrl: string;
  sizeLabel: string;
  originalFile: File;
  originalPreviewUrl: string;
  originalSizeLabel: string;
  isCropped: boolean;
  cropDimensions?: string;
}

interface Props {
  defaultThreshold: number;
  onAnalysisComplete: () => void;
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function IdentifyPage({ defaultThreshold, onAnalysisComplete }: Props) {
  const [staged, setStaged] = useState<StagedFile[]>([]);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [results, setResults] = useState<IdentificationResult[]>([]);
  const [originalPreviews, setOriginalPreviews] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<string | null>(null);
  const [showBoxes, setShowBoxes] = useState<Record<number, boolean>>({});
  const [cropTargetId, setCropTargetId] = useState<string | null>(null);

  const handleFilesSelected = (e: ChangeEvent<HTMLInputElement>) => {
    const incoming = Array.from(e.target.files ?? []);
    if (!incoming.length) return;

    const skipped: string[] = [];
    const added: StagedFile[] = [];

    incoming.forEach((file) => {
      const sig = `${file.name}::${file.size}::${file.lastModified}`;
      if (staged.some((s) => s.id === sig) || added.some((s) => s.id === sig)) {
        skipped.push(file.name);
        return;
      }
      const objUrl = URL.createObjectURL(file);
      const sizeStr = formatBytes(file.size);
      added.push({
        id: sig,
        file,
        previewUrl: objUrl,
        sizeLabel: sizeStr,
        originalFile: file,
        originalPreviewUrl: objUrl,
        originalSizeLabel: sizeStr,
        isCropped: false,
      });
    });

    if (added.length) {
      setStaged((prev) => [...prev, ...added]);
    }
    setNotice(skipped.length ? `Skipped duplicate file(s): ${skipped.join(', ')}` : null);
    e.target.value = '';
  };

  const applyCropToStaged = (id: string, croppedFile: File, croppedPreviewUrl: string, dimsLabel: string) => {
    setStaged((prev) =>
      prev.map((item) => {
        if (item.id !== id) return item;
        if (item.isCropped && item.previewUrl !== item.originalPreviewUrl) {
          URL.revokeObjectURL(item.previewUrl);
        }
        return {
          ...item,
          file: croppedFile,
          previewUrl: croppedPreviewUrl,
          sizeLabel: formatBytes(croppedFile.size),
          isCropped: true,
          cropDimensions: dimsLabel,
        };
      }),
    );
    setCropTargetId(null);
  };

  const resetCropForStaged = (id: string) => {
    setStaged((prev) =>
      prev.map((item) => {
        if (item.id !== id || !item.isCropped) return item;
        if (item.previewUrl !== item.originalPreviewUrl) {
          URL.revokeObjectURL(item.previewUrl);
        }
        return {
          ...item,
          file: item.originalFile,
          previewUrl: item.originalPreviewUrl,
          sizeLabel: item.originalSizeLabel,
          isCropped: false,
          cropDimensions: undefined,
        };
      }),
    );
  };

  const removeStaged = (id: string) => {
    setStaged((prev) => {
      const target = prev.find((x) => x.id === id);
      if (target) {
        URL.revokeObjectURL(target.previewUrl);
        if (target.originalPreviewUrl !== target.previewUrl) {
          URL.revokeObjectURL(target.originalPreviewUrl);
        }
      }
      return prev.filter((x) => x.id !== id);
    });
  };

  const clearStaged = () => {
    staged.forEach((s) => {
      URL.revokeObjectURL(s.previewUrl);
      if (s.originalPreviewUrl !== s.previewUrl) {
        URL.revokeObjectURL(s.originalPreviewUrl);
      }
    });
    setStaged([]);
  };

  const runAnalysis = async () => {
    if (!staged.length) return;
    setIsAnalyzing(true);
    setNotice(null);
    const previewMap: Record<string, string> = {};
    await Promise.all(
      staged.map(
        (s) =>
          new Promise<void>((resolve) => {
            const reader = new FileReader();
            reader.onload = () => {
              if (typeof reader.result === 'string') previewMap[s.file.name] = reader.result;
              resolve();
            };
            reader.onerror = () => resolve();
            reader.readAsDataURL(s.file);
          }),
      ),
    );
    try {
      const resp = await api.identify(
        staged.map((s) => s.file),
        defaultThreshold,
      );
      setOriginalPreviews(previewMap);
      setResults(resp.results);
      const boxDefaults: Record<number, boolean> = {};
      resp.results.forEach((r, idx) => {
        if (r.annotated_image_b64) boxDefaults[idx] = true;
      });
      setShowBoxes(boxDefaults);
      clearStaged();
      onAnalysisComplete();
    } catch (err) {
      setNotice(`Analysis failed: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setIsAnalyzing(false);
    }
  };

  return (
    <div className="space-y-8">
      <div className="rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
        <span className="text-xs font-bold uppercase tracking-wider text-[#40916C]">
          Two-Stage Calibrated Inference
        </span>
        <h2 className="mt-1 text-2xl font-bold text-[#133E2B]">AI Bird Identification</h2>
        <p className="mt-1 text-sm text-[#4B5E54]">
          Upload one or more bird photographs (JPG, JPEG, PNG). Non-bird images and low-confidence / unsupported birds are
          abstained rather than forced into incorrect species guesses.
        </p>
      </div>

      {/* Step 1: Upload */}
      <div className="rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
        <div>
          <h3 className="text-lg font-bold text-[#133E2B]">Step 1: Upload Photographs</h3>
          <p className="text-xs text-[#4B5E54]">Duplicate files are prevented automatically. Images are analyzed in memory.</p>
        </div>

        <label className="mt-4 flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-[#95D5B2] bg-[#F7FBF8] px-6 py-10 text-center transition hover:border-[#2D6A4F] hover:bg-[#EFF8F2]">
          <Upload className="h-8 w-8 text-[#2D6A4F]" />
          <span className="mt-3 text-sm font-semibold text-[#133E2B]">Click to select JPG, JPEG, or PNG images</span>
          <span className="mt-1 text-xs text-[#4B5E54]">Up to 15 MB per file &bull; Multiple selection supported</span>
          <input
            type="file"
            accept=".jpg,.jpeg,.png,image/jpeg,image/png"
            multiple
            onChange={handleFilesSelected}
            className="hidden"
          />
        </label>

        {notice && (
          <div className="mt-3 flex items-center gap-2 rounded-xl border border-amber-300 bg-amber-50 px-4 py-2.5 text-xs font-medium text-amber-900">
            <FileWarning className="h-4 w-4 shrink-0" />
            <span>{notice}</span>
          </div>
        )}

        {staged.length > 0 && (
          <div className="mt-5 space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-sm font-semibold text-[#133E2B]">
                Staged Queue ({staged.length} image{staged.length > 1 ? 's' : ''})
              </span>
              <button
                onClick={clearStaged}
                className="inline-flex items-center gap-1.5 rounded-lg border border-[#DCE6DF] px-3 py-1.5 text-xs font-semibold text-[#4B5E54] hover:bg-[#FAF7F0]"
              >
                <Trash2 className="h-3.5 w-3.5" />
                Clear Queue
              </button>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {staged.map((item) => (
                <div key={item.id} className="overflow-hidden rounded-xl border border-[#DCE6DF] bg-[#FAF7F0]">
                  <div className="relative h-48 bg-[#E9F1EC]">
                    <img src={item.previewUrl} alt={item.file.name} className="h-full w-full object-contain" />
                    {item.isCropped && (
                      <span className="absolute left-2.5 top-2.5 rounded-full bg-[#133E2B] px-2.5 py-0.5 text-[10px] font-bold text-white shadow">
                        Cropped Preview
                      </span>
                    )}
                  </div>
                  <div className="space-y-2.5 p-3">
                    <div className="min-w-0">
                      <div className="truncate text-xs font-bold text-[#133E2B]">{item.file.name}</div>
                      <div className="text-[11px] text-[#4B5E54]">
                        {item.sizeLabel}
                        {item.cropDimensions ? ` • ${item.cropDimensions}` : ''}
                      </div>
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      <button
                        type="button"
                        onClick={() => setCropTargetId(item.id)}
                        className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg border border-[#2D6A4F] bg-white px-2.5 py-1.5 text-xs font-bold text-[#133E2B] hover:bg-[#EAF4EE]"
                      >
                        <Crop className="h-3.5 w-3.5" />
                        {item.isCropped ? 'Adjust Crop' : 'Crop Bird'}
                      </button>
                      {item.isCropped && (
                        <button
                          type="button"
                          onClick={() => resetCropForStaged(item.id)}
                          className="inline-flex items-center gap-1 rounded-lg border border-[#DCE6DF] bg-white px-2.5 py-1.5 text-xs font-semibold text-[#4B5E54] hover:bg-[#FAF7F0]"
                        >
                          <RotateCcw className="h-3.5 w-3.5" />
                          Reset
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => removeStaged(item.id)}
                        className="rounded-lg border border-red-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-50"
                      >
                        Remove
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>

            <motion.button
              whileHover={{ y: -1, scale: 1.01 }}
              whileTap={{ scale: 0.985 }}
              onClick={runAnalysis}
              disabled={isAnalyzing}
              className="bv-btn-interactive inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#133E2B] px-6 py-3.5 text-sm font-bold text-white shadow-sm hover:bg-[#1B4332] disabled:opacity-60"
            >
              {isAnalyzing ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Running Stage 1 Detector &amp; Calibrated Species Classifier...
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  {staged.length === 1 ? 'Identify Bird' : `Identify Birds (${staged.length})`}
                </>
              )}
            </motion.button>
          </div>
        )}
      </div>

      {isAnalyzing && (
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          className="rounded-2xl border border-[#95D5B2] bg-white p-6 text-center shadow-sm"
        >
          <div className="mx-auto flex max-w-md flex-col items-center gap-3">
            <Loader2 className="h-7 w-7 animate-spin text-[#1B4332]" />
            <div className="text-sm font-bold text-[#133E2B]">
              Analyzing bird morphology and ecological profile...
            </div>
            <div className="h-1.5 w-full overflow-hidden rounded-full bg-[#EAF4EE]">
              <div className="bv-shimmer-bar h-full w-1/2 rounded-full bg-gradient-to-r from-[#133E2B] via-[#52B788] to-[#133E2B]" />
            </div>
          </div>
        </motion.div>
      )}

      {cropTargetId && (() => {
        const target = staged.find((s) => s.id === cropTargetId);
        if (!target) return null;
        return (
          <ImageCropModal
            filename={target.originalFile.name}
            imageUrl={target.originalPreviewUrl}
            onCancel={() => setCropTargetId(null)}
            onApply={(croppedFile, croppedUrl, dims) => applyCropToStaged(target.id, croppedFile, croppedUrl, dims)}
          />
        );
      })()}

      {/* Step 3: Results */}
      {results.length > 0 && (
        <div className="space-y-5">
          <h3 className="text-xl font-bold text-[#133E2B]">Identification Results ({results.length})</h3>
          {results.map((res, idx) => {
            const isRejected = res.detection_status === 'NO_BIRD' || Boolean(res.error);
            const isVerified = res.bird_detected && !res.is_uncertain && !res.error;
            const useBox = Boolean(showBoxes[idx] && res.annotated_image_b64);

            return (
              <motion.div
                key={`${res.filename}-${idx}`}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                className="rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm"
              >
                <div className="grid gap-6 lg:grid-cols-12">
                  <div className="space-y-3 lg:col-span-5">
                    {(res.annotated_image_b64 || originalPreviews[res.filename]) ? (
                      <>
                        <img
                          src={useBox && res.annotated_image_b64 ? res.annotated_image_b64 : (originalPreviews[res.filename] ?? res.annotated_image_b64 ?? '')}
                          alt={res.filename}
                          className="max-h-80 w-full rounded-xl border border-[#DCE6DF] bg-[#FAF7F0] object-contain"
                        />
                        <div className="flex items-center justify-between text-xs text-[#4B5E54]">
                          {res.annotated_image_b64 && originalPreviews[res.filename] ? (
                            <button
                              onClick={() => setShowBoxes((prev) => ({ ...prev, [idx]: !useBox }))}
                              className="rounded-lg border border-[#DCE6DF] bg-[#FAF7F0] px-2.5 py-1 font-semibold text-[#133E2B] hover:bg-[#EAF4EE]"
                            >
                              {useBox ? 'Show Original Image' : 'Show Bounding Box'}
                            </button>
                          ) : (
                            <span>{res.annotated_image_b64 ? 'Stage 1 bounding box rendered' : 'Uploaded image'}</span>
                          )}
                          <span className="font-mono-num">{res.dimensions}</span>
                        </div>
                      </>
                    ) : (
                      <div className="flex h-60 flex-col items-center justify-center rounded-xl border border-[#DCE6DF] bg-[#FAF7F0] p-4 text-center text-xs text-[#4B5E54]">
                        <span>{res.filename}</span>
                        <span className="mt-1 font-mono-num">{res.dimensions}</span>
                      </div>
                    )}
                    <div className="rounded-xl bg-[#FAF7F0] px-3 py-2 text-xs text-[#4B5E54]">
                      <b>File:</b> {res.filename} &bull; <b>Analysis ID:</b>{' '}
                      <span className="font-mono-num">{res.analysis_id ?? 'N/A'}</span>
                    </div>
                  </div>

                  <div className="space-y-4 lg:col-span-7">
                    {isRejected ? (
                      <div className="rounded-xl border border-red-200 bg-red-50/70 p-4">
                        <div className="inline-flex items-center gap-1.5 rounded-full bg-red-100 px-3 py-1 text-xs font-bold text-red-800">
                          <XCircle className="h-3.5 w-3.5" />
                          {res.confidence_status}
                        </div>
                        <h4 className="mt-2 text-lg font-bold text-red-900">{res.status_message}</h4>
                        {res.detected_non_birds.length > 0 && (
                          <p className="mt-1 text-xs text-red-800">
                            Non-avian subjects detected:{' '}
                            {res.detected_non_birds.map((n) => `${n.label} (${n.score_percent})`).join(', ')}
                          </p>
                        )}
                      </div>
                    ) : !isVerified ? (
                      <div className="rounded-xl border border-amber-300 bg-amber-50/70 p-4">
                        <div className="inline-flex items-center gap-1.5 rounded-full bg-amber-100 px-3 py-1 text-xs font-bold text-amber-900">
                          <AlertTriangle className="h-3.5 w-3.5" />
                          {res.confidence_status}
                        </div>
                        <h4 className="mt-2 text-lg font-bold text-amber-950">{res.status_message}</h4>
                        <p className="mt-1 text-xs text-amber-900">
                          Top calibrated probability: <b className="font-mono-num">{res.confidence_percent}</b> &bull;
                          Normalized entropy: <b className="font-mono-num">{res.normalized_entropy.toFixed(3)}</b>.
                          Species identification was abstained to prevent an unreliable prediction.
                        </p>
                        {res.top_3_predictions.length > 0 && (
                          <div className="mt-3 border-t border-amber-200 pt-2">
                            <div className="text-xs font-semibold text-amber-900">
                              Low-confidence top-3 candidates (unverified):
                            </div>
                            <div className="mt-1.5 flex flex-wrap gap-2">
                              {res.top_3_predictions.map((p) => (
                                <span
                                  key={p.species}
                                  className="rounded-lg border border-amber-200 bg-white px-2.5 py-1 text-xs text-amber-950"
                                >
                                  {p.species} ({p.confidence_percent})
                                </span>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    ) : (
                      <div className="rounded-xl border border-[#86EFAC] bg-[#F2FBF5] p-5">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#DCFCE7] px-3 py-1 text-xs font-bold text-[#166534]">
                            <CheckCircle2 className="h-3.5 w-3.5" />
                            {res.confidence_status}
                          </span>
                          <span className="font-mono-num text-sm font-bold text-[#133E2B]">
                            Confidence: {res.confidence_percent}
                          </span>
                        </div>
                        <h4 className="mt-2 text-2xl font-bold text-[#133E2B]">{res.predicted_species}</h4>
                        <p className="text-sm italic text-[#2D6A4F]">{res.scientific_name}</p>

                        <div className="mt-3 h-2.5 w-full overflow-hidden rounded-full bg-[#DCE8E0]">
                          <div
                            className="h-full rounded-full bg-gradient-to-r from-[#52B788] to-[#133E2B]"
                            style={{ width: `${Math.min(100, Math.max(0, res.confidence * 100))}%` }}
                          />
                        </div>

                        {res.top_3_predictions.length > 0 && (
                          <div className="mt-4">
                            <div className="text-xs font-bold uppercase tracking-wider text-[#40916C]">
                              Top-3 Calibrated Predictions
                            </div>
                            <div className="mt-2 grid gap-2 sm:grid-cols-3">
                              {res.top_3_predictions.map((p, i) => (
                                <div key={p.species} className="rounded-lg border border-[#DCE6DF] bg-white px-3 py-2">
                                  <div className="text-[11px] font-semibold text-[#4B5E54]">Rank #{i + 1}</div>
                                  <div className="truncate text-xs font-bold text-[#133E2B]">{p.species}</div>
                                  <div className="font-mono-num text-xs text-[#2D6A4F]">{p.confidence_percent}</div>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}

                        {res.species_info && (
                          <div className="mt-4 space-y-2.5 rounded-xl border border-[#DCE6DF] bg-white p-4 text-xs">
                            <div className="grid gap-2.5 sm:grid-cols-2">
                              <div>
                                <span className="font-bold text-[#2D6A4F]">Bird Family &amp; Order:</span>{' '}
                                {res.species_info.family || 'Aves Catalog'} ({res.species_info.order || 'Aves'})
                              </div>
                              <div>
                                <span className="font-bold text-[#2D6A4F]">Conservation Status:</span>{' '}
                                <span className="font-semibold text-[#133E2B]">
                                  {res.species_info.conservation_status || res.species_info.iucn_status}
                                </span>
                              </div>
                              <div>
                                <span className="font-bold text-[#2D6A4F]">Geographical Region:</span>{' '}
                                {(res.species_info.continents && res.species_info.continents.length > 0)
                                  ? `${res.species_info.continents.join(', ')} — ${res.species_info.region || res.species_info.distribution}`
                                  : res.species_info.region || res.species_info.distribution}
                              </div>
                              <div>
                                <span className="font-bold text-[#2D6A4F]">Food Habits &amp; Diet:</span>{' '}
                                {res.species_info.diet}
                              </div>
                            </div>
                            <div>
                              <span className="font-bold text-[#2D6A4F]">Habitat:</span> {res.species_info.habitat}
                            </div>
                            {(res.species_info.description || res.species_info.behaviour) && (
                              <div>
                                <span className="font-bold text-[#2D6A4F]">Description:</span>{' '}
                                {res.species_info.description || res.species_info.behaviour}
                              </div>
                            )}
                            {res.species_info.interesting_facts && (
                              <div className="rounded-lg bg-[#FAF7F0] p-2.5 text-[#1F2924]">
                                <span className="font-bold text-[#133E2B]">Interesting Facts:</span>{' '}
                                {res.species_info.interesting_facts}
                              </div>
                            )}
                          </div>
                        )}

                        {res.analysis_id && (
                          <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#CBE0D2] bg-white p-3">
                            <div className="text-xs text-[#4B5E54]">
                              Includes uploaded photo, taxonomy, habitat, diet, facts &amp; confidence.
                            </div>
                            <a
                              href={api.singlePdfUrl(res.analysis_id)}
                              download={`bird_vision_ai_report_${res.analysis_id}.pdf`}
                              className="inline-flex items-center gap-2 rounded-xl bg-[#133E2B] px-4 py-2.5 text-xs font-bold text-white shadow-sm transition hover:bg-[#1B4332]"
                            >
                              <FileDown className="h-4 w-4" />
                              Download Bird Report (PDF)
                            </a>
                          </div>
                        )}
                      </div>
                    )}

                    <div className="flex items-start gap-2 rounded-xl border border-[#DCE6DF] bg-[#FAF7F0] p-3 text-xs text-[#4B5E54]">
                      <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#40916C]" />
                      <span>
                        <b>Model Limitations:</b> {res.model_limitations}
                      </span>
                    </div>
                  </div>
                </div>
              </motion.div>
            );
          })}
        </div>
      )}
    </div>
  );
}
