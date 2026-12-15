import { useEffect, useState } from 'react';
import { Download, FileSpreadsheet, FileText, Globe } from 'lucide-react';
import { ScrollReveal } from '../components/MotionPrimitives';
import { api } from '../services/api';
import type { DashboardResponse } from '../types/api';

export default function ReportsPage({ refreshKey }: { refreshKey: number }) {
  const [dash, setDash] = useState<DashboardResponse | null>(null);

  useEffect(() => {
    api.dashboard().then(setDash).catch(() => setDash(null));
  }, [refreshKey]);

  const total = dash?.summary.total_images_analyzed ?? 0;

  return (
    <div className="space-y-6">
      <ScrollReveal>
        <div className="bv-glass-hover rounded-2xl border border-[#DCE6DF] bg-white p-6 shadow-sm">
          <span className="text-xs font-bold uppercase tracking-wider text-[#40916C]">Export &amp; Documentation</span>
          <h2 className="mt-1 text-2xl font-bold text-[#133E2B]">Downloadable Reports</h2>
          <p className="mt-1 text-sm text-[#4B5E54]">
            Export PDF (ReportLab), CSV, and HTML reports generated directly from your persisted analysis results and
            biodiversity calculations.
          </p>
        </div>
      </ScrollReveal>

      {total === 0 ? (
        <ScrollReveal delay={0.06}>
          <div className="bv-glass-hover rounded-2xl border-2 border-dashed border-[#95D5B2] bg-white p-12 text-center shadow-sm">
            <h3 className="text-xl font-bold text-[#133E2B]">No Analysis Data to Export</h3>
            <p className="mt-2 text-sm text-[#4B5E54]">
              Analyze one or more bird images first to generate reports with real predictions and metrics.
            </p>
          </div>
        </ScrollReveal>
      ) : (
        <div className="grid gap-5 md:grid-cols-3">
          <ScrollReveal delay={0.04}>
            <a
              href="/api/reports/pdf"
              download
              className="bv-glass-hover group flex h-full flex-col justify-between rounded-2xl border border-[#DCE6DF] bg-white/75 p-6 shadow-sm backdrop-blur-md"
            >
              <div>
                <div className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-[#EAF4EE] text-[#133E2B] transition group-hover:bg-[#133E2B] group-hover:text-white">
                  <FileText className="h-6 w-6" />
                </div>
                <h3 className="mt-4 text-lg font-bold text-[#133E2B]">PDF Summary Report</h3>
                <p className="mt-1 text-xs leading-relaxed text-[#4B5E54]">
                  Includes project title, analysis dates, image details, predictions, scientific names, confidence values,
                  and biodiversity indices.
                </p>
              </div>
              <span className="bv-btn-interactive mt-5 inline-flex items-center gap-2 rounded-xl bg-[#EAF4EE] px-3.5 py-2 text-sm font-bold text-[#1B4332] group-hover:bg-[#133E2B] group-hover:text-white">
                <Download className="h-4 w-4" />
                Download .PDF ({total} record{total > 1 ? 's' : ''})
              </span>
            </a>
          </ScrollReveal>

          <ScrollReveal delay={0.1}>
            <a
              href="/api/reports/csv"
              download
              className="bv-glass-hover group flex h-full flex-col justify-between rounded-2xl border border-[#DCE6DF] bg-white/75 p-6 shadow-sm backdrop-blur-md"
            >
              <div>
                <div className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-[#EAF4EE] text-[#133E2B] transition group-hover:bg-[#133E2B] group-hover:text-white">
                  <FileSpreadsheet className="h-6 w-6" />
                </div>
                <h3 className="mt-4 text-lg font-bold text-[#133E2B]">CSV Results Table</h3>
                <p className="mt-1 text-xs leading-relaxed text-[#4B5E54]">
                  Structured spreadsheet export of every analysis ID, timestamp, filename, species, and confidence score.
                </p>
              </div>
              <span className="bv-btn-interactive mt-5 inline-flex items-center gap-2 rounded-xl bg-[#EAF4EE] px-3.5 py-2 text-sm font-bold text-[#1B4332] group-hover:bg-[#133E2B] group-hover:text-white">
                <Download className="h-4 w-4" />
                Download .CSV
              </span>
            </a>
          </ScrollReveal>

          <ScrollReveal delay={0.16}>
            <a
              href="/api/reports/html"
              download
              className="bv-glass-hover group flex h-full flex-col justify-between rounded-2xl border border-[#DCE6DF] bg-white/75 p-6 shadow-sm backdrop-blur-md"
            >
              <div>
                <div className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-[#EAF4EE] text-[#133E2B] transition group-hover:bg-[#133E2B] group-hover:text-white">
                  <Globe className="h-6 w-6" />
                </div>
                <h3 className="mt-4 text-lg font-bold text-[#133E2B]">HTML Report</h3>
                <p className="mt-1 text-xs leading-relaxed text-[#4B5E54]">
                  Self-contained printable web report summarizing all recorded identifications and ecological indices.
                </p>
              </div>
              <span className="bv-btn-interactive mt-5 inline-flex items-center gap-2 rounded-xl bg-[#EAF4EE] px-3.5 py-2 text-sm font-bold text-[#1B4332] group-hover:bg-[#133E2B] group-hover:text-white">
                <Download className="h-4 w-4" />
                Download .HTML
              </span>
            </a>
          </ScrollReveal>
        </div>
      )}
    </div>
  );
}
