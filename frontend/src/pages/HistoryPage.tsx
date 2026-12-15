import { useEffect, useState } from 'react';
import { FileDown, Search, Trash2 } from 'lucide-react';
import { ScrollReveal } from '../components/MotionPrimitives';
import { api } from '../services/api';
import type { HistoryRecord } from '../types/api';

interface Props {
  refreshKey: number;
  onChanged: () => void;
}

export default function HistoryPage({ refreshKey, onChanged }: Props) {
  const [records, setRecords] = useState<HistoryRecord[]>([]);
  const [speciesList, setSpeciesList] = useState<string[]>([]);
  const [query, setQuery] = useState('');
  const [speciesFilter, setSpeciesFilter] = useState('All');
  const [confirmClear, setConfirmClear] = useState(false);

  const load = () => {
    api
      .history(query, speciesFilter)
      .then((res) => {
        setRecords(res.records);
        setSpeciesList(res.available_species);
      })
      .catch(() => setRecords([]));
  };

  useEffect(load, [query, speciesFilter, refreshKey]);

  const handleDelete = async (id: string) => {
    await api.deleteHistoryItem(id);
    onChanged();
    load();
  };

  const handleClear = async () => {
    if (!confirmClear) return;
    await api.clearHistory();
    setConfirmClear(false);
    onChanged();
    load();
  };

  return (
    <div className="space-y-6">
      <ScrollReveal>
        <div className="bv-glass-hover rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
        <span className="text-xs font-bold uppercase tracking-wider text-[#40916C]">SQLite Persistent Log</span>
        <h2 className="mt-1 text-2xl font-bold text-[#133E2B]">Identification History</h2>
        <p className="mt-1 text-sm text-[#4B5E54]">
          Search, filter, download individual BIRD VISION AI PDF dossiers, or remove stored predictions.
        </p>

        <div className="mt-4 flex flex-wrap gap-3">
          <div className="relative min-w-[220px] flex-1">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-[#4B5E54]" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search filename, species, or analysis ID..."
              className="w-full rounded-xl border border-[#DCE6DF] bg-[#FAF7F0] py-2 pl-9 pr-4 text-sm outline-none focus:border-[#2D6A4F]"
            />
          </div>
          <select
            value={speciesFilter}
            onChange={(e) => setSpeciesFilter(e.target.value)}
            className="rounded-xl border border-[#DCE6DF] bg-[#FAF7F0] px-4 py-2 text-sm font-medium text-[#133E2B]"
          >
            <option value="All">All Species</option>
            {speciesList.map((sp) => (
              <option key={sp} value={sp}>
                {sp}
              </option>
            ))}
          </select>
        </div>
        </div>
      </ScrollReveal>

      {records.length === 0 ? (
        <div className="rounded-2xl border border-[#DCE6DF] bg-white p-10 text-center text-sm text-[#4B5E54]">
          No identification records found.
        </div>
      ) : (
        <div className="overflow-hidden rounded-2xl border border-[#DCE6DF] bg-white shadow-sm">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#133E2B] text-white">
                <tr>
                  <th className="px-4 py-3">Analysis ID</th>
                  <th className="px-4 py-3">Date &amp; Time</th>
                  <th className="px-4 py-3">Filename</th>
                  <th className="px-4 py-3">Predicted Species</th>
                  <th className="px-4 py-3">Confidence</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody>
                {records.map((rec) => (
                  <tr key={rec.analysis_id} className="border-b border-[#EAF0EC] hover:bg-[#FAF7F0]">
                    <td className="font-mono-num px-4 py-3 text-[11px]">{rec.analysis_id}</td>
                    <td className="font-mono-num px-4 py-3">{rec.analyzed_at}</td>
                    <td className="px-4 py-3 font-medium">
                      {rec.filename}
                      <div className="text-[11px] text-[#4B5E54]">{rec.image_dimensions}</div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-bold text-[#133E2B]">{rec.predicted_species}</div>
                      {rec.scientific_name && <div className="italic text-[#40916C]">{rec.scientific_name}</div>}
                    </td>
                    <td className="font-mono-num px-4 py-3 font-bold">{rec.confidence_percent}</td>
                    <td className="px-4 py-3">{rec.confidence_status}</td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-2">
                        <a
                          href={api.singlePdfUrl(rec.analysis_id)}
                          download={`bird_vision_ai_report_${rec.analysis_id}.pdf`}
                          className="inline-flex items-center gap-1 rounded-lg border border-[#CBE0D2] bg-[#F2FBF5] px-2.5 py-1 font-semibold text-[#133E2B] hover:bg-[#DCFCE7]"
                        >
                          <FileDown className="h-3.5 w-3.5" />
                          PDF
                        </a>
                        <button
                          onClick={() => handleDelete(rec.analysis_id)}
                          className="inline-flex items-center gap-1 rounded-lg border border-red-200 px-2.5 py-1 text-red-700 hover:bg-red-50"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                          Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {records.length > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-red-200 bg-red-50/60 p-4">
          <label className="flex items-center gap-2 text-xs font-medium text-red-950">
            <input
              type="checkbox"
              checked={confirmClear}
              onChange={(e) => setConfirmClear(e.target.checked)}
              className="accent-red-700"
            />
            I confirm I want to permanently delete all stored analysis history records.
          </label>
          <button
            onClick={handleClear}
            disabled={!confirmClear}
            className="rounded-xl bg-red-700 px-4 py-2 text-xs font-bold text-white disabled:opacity-40"
          >
            Clear All History
          </button>
        </div>
      )}
    </div>
  );
}
