import { useEffect, useState } from 'react';
import { AnimatePresence, MotionConfig, motion } from 'framer-motion';
import {
  BarChart3,
  BookOpen,
  Camera,
  FileDown,
  FlaskConical,
  History,
  Home,
  LayoutDashboard,
  Menu,
  X,
} from 'lucide-react';
import { api } from './services/api';
import type { EvaluationResponse, HealthResponse } from './types/api';
import AboutMethodologyPage from './pages/AboutMethodologyPage';
import AmbientBackground from './components/AmbientBackground';
import BiodiversityPage from './pages/BiodiversityPage';
import DashboardPage from './pages/DashboardPage';
import HistoryPage from './pages/HistoryPage';
import IdentifyPage from './pages/IdentifyPage';
import LandingPage from './pages/LandingPage';
import ReportsPage from './pages/ReportsPage';
import SpeciesExplorerPage from './pages/SpeciesExplorerPage';

const NAV_ITEMS = [
  { id: 'landing', label: 'Overview', icon: Home },
  { id: 'identify', label: 'AI Identification', icon: Camera },
  { id: 'explorer', label: 'Explore Bird Species', icon: BookOpen },
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'biodiversity', label: 'Biodiversity', icon: BarChart3 },
  { id: 'history', label: 'History', icon: History },
  { id: 'reports', label: 'PDF Reports', icon: FileDown },
  { id: 'about', label: 'Methodology', icon: FlaskConical },
];

export default function App() {
  const [page, setPage] = useState('dashboard');
  const [mobileOpen, setMobileOpen] = useState(false);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [evalData, setEvalData] = useState<EvaluationResponse | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const [explorerContinent, setExplorerContinent] = useState('All');
  const [explorerQuery, setExplorerQuery] = useState('');

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth(null));
    api.evaluation().then(setEvalData).catch(() => setEvalData(null));
  }, []);

  const navigate = (target: string, continentFilter?: string, queryText?: string) => {
    if (continentFilter !== undefined) {
      setExplorerContinent(continentFilter);
    }
    if (queryText !== undefined) {
      setExplorerQuery(queryText);
    } else if (continentFilter !== undefined) {
      setExplorerQuery('');
    }
    setPage(target);
    setMobileOpen(false);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <MotionConfig reducedMotion="user">
      <div className="relative min-h-screen overflow-x-clip text-[#1F2924]">
        <AmbientBackground />
        <header className="sticky top-0 z-30 border-b border-[#DCE6DF] bg-white/75 backdrop-blur-md">
          <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
            <motion.button
              whileHover={{ scale: 1.01 }}
              whileTap={{ scale: 0.98 }}
              onClick={() => navigate('dashboard')}
              className="flex items-center gap-2.5 text-left"
            >
              <motion.span
                whileHover={{ rotate: -6, scale: 1.06 }}
                transition={{ type: 'spring', stiffness: 320, damping: 18 }}
                className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#133E2B] text-sm font-bold text-white shadow-sm"
              >
                BV
              </motion.span>
              <div>
                <div className="font-display text-base font-bold leading-tight text-[#133E2B]">BIRD VISION AI</div>
                <div className="text-[10px] font-semibold uppercase tracking-wider text-[#40916C]">
                  Global Bird Identification &amp; Biodiversity
                </div>
              </div>
            </motion.button>

            <nav className="hidden items-center gap-1 lg:flex">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const active = page === item.id;
                return (
                  <motion.button
                    key={item.id}
                    whileHover={{ y: -1 }}
                    whileTap={{ scale: 0.97 }}
                    onClick={() => navigate(item.id)}
                    className={`relative inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-xs font-semibold transition-colors ${
                      active
                        ? '!text-white'
                        : 'text-[#384940] hover:bg-[#EAF4EE]/80 hover:text-[#133E2B]'
                    }`}
                  >
                    {active && (
                      <motion.span
                        layoutId="bv-nav-active-pill"
                        transition={{ type: 'spring', stiffness: 380, damping: 30 }}
                        className="absolute inset-0 rounded-xl bg-[#133E2B] shadow-sm"
                      />
                    )}
                    <Icon className="relative z-10 h-3.5 w-3.5" />
                    <span className="relative z-10">{item.label}</span>
                  </motion.button>
                );
              })}
            </nav>

            <motion.button
              whileTap={{ scale: 0.94 }}
              onClick={() => setMobileOpen(!mobileOpen)}
              className="rounded-xl border border-[#DCE6DF] p-2 text-[#133E2B] lg:hidden"
              aria-label="Toggle Menu"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </motion.button>
          </div>

          <AnimatePresence>
            {mobileOpen && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: 'auto' }}
                exit={{ opacity: 0, height: 0 }}
                transition={{ duration: 0.2 }}
                className="overflow-hidden border-t border-[#DCE6DF] bg-white/95 px-4 py-3 backdrop-blur-md lg:hidden"
              >
                <div className="grid grid-cols-2 gap-2">
                  {NAV_ITEMS.map((item) => {
                    const Icon = item.icon;
                    const active = page === item.id;
                    return (
                      <button
                        key={item.id}
                        onClick={() => navigate(item.id)}
                        className={`flex items-center gap-2 rounded-xl px-3 py-2 text-xs font-semibold transition ${
                          active ? 'bg-[#133E2B] text-white' : 'bg-[#FAF7F0] text-[#133E2B]'
                        }`}
                      >
                        <Icon className="h-3.5 w-3.5" />
                        {item.label}
                      </button>
                    );
                  })}
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </header>

        <main className="bv-main relative z-10 mx-auto max-w-7xl px-4 py-8 sm:px-6">
          <AnimatePresence mode="wait">
            <motion.div
              key={page}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
            >
              {page === 'landing' && <LandingPage health={health} evalData={evalData} onNavigate={navigate} />}
              {page === 'identify' && (
                <IdentifyPage
                  defaultThreshold={health?.recommended_threshold ?? 0.5}
                  onAnalysisComplete={() => setRefreshKey((k) => k + 1)}
                />
              )}
              {page === 'explorer' && (
                <SpeciesExplorerPage
                  initialContinent={explorerContinent}
                  initialQuery={explorerQuery}
                  onContinentChange={setExplorerContinent}
                  onQueryChange={setExplorerQuery}
                />
              )}
              {page === 'dashboard' && <DashboardPage refreshKey={refreshKey} onNavigate={navigate} />}
              {page === 'biodiversity' && <BiodiversityPage refreshKey={refreshKey} />}
              {page === 'history' && <HistoryPage refreshKey={refreshKey} onChanged={() => setRefreshKey((k) => k + 1)} />}
              {page === 'reports' && <ReportsPage refreshKey={refreshKey} />}
              {page === 'about' && <AboutMethodologyPage />}
            </motion.div>
          </AnimatePresence>
        </main>
      </div>
    </MotionConfig>
  );
}
