import React, { useState, useEffect, useRef } from 'react';
import { BrowserRouter as Router, Routes, Route, Link, useLocation } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  PieChart, Pie, Cell, Legend, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area
} from 'recharts';
import { 
  AlertTriangle, Lightbulb, Activity, DollarSign,
  Home, LayoutDashboard, BrainCircuit, UploadCloud, PieChart as PieIcon,
  ChevronRight, Sparkles, BarChart3, ArrowUpRight
} from 'lucide-react';

// --- Types ---
interface ForecastData {
  Channel: string;
  'Campaign Type': string;
  planning_period_days: number;
  expected_spend: number;
  revenue_p10: number;
  revenue_p50: number;
  revenue_p90: number;
  roas_p10: number;
  roas_p50: number;
  roas_p90: number;
}

interface Insights {
  summary: string;
  explainable_ai: {
    top_features: string[];
    seasonality_impact: string;
    budget_impact: string;
    confidence_level: string;
  };
  risks: string[];
  recommendations: string[];
}

// --- Layout Component ---
const Layout = ({ children }: { children: React.ReactNode }) => {
  const location = useLocation();
  const navItems = [
    { path: '/', label: 'Overview', icon: Home },
    { path: '/dashboard', label: 'Forecast', icon: LayoutDashboard },
    { path: '/simulator', label: 'Simulator', icon: DollarSign },
    { path: '/insights', label: 'AI Analyst', icon: BrainCircuit },
    { path: '/copilot', label: 'AI Copilot', icon: BrainCircuit },
    { path: '/optimizer', label: 'Optimizer', icon: Lightbulb },
    { path: '/executive', label: 'Executive', icon: LayoutDashboard },
  ];

  return (
    <div className="flex min-h-screen bg-[#09090b] text-gray-100 font-sans selection:bg-brand-primary/30">
      {/* Premium Sidebar */}
      <aside className="w-72 fixed h-screen p-6 z-50 flex flex-col">
        <div className="glass-panel flex-1 flex flex-col overflow-hidden relative">
          {/* Subtle top glow */}
          <div className="absolute top-0 left-1/2 -translate-x-1/2 w-32 h-32 bg-brand-primary/20 blur-3xl rounded-full"></div>
          
          <div className="p-8 relative z-10">
            <h1 className="text-2xl font-bold tracking-tight text-white flex items-center">
              <Sparkles className="w-5 h-5 mr-2 text-brand-primary" />
              AIgnition
            </h1>
            <p className="text-xs text-gray-400 mt-1 uppercase tracking-wider font-semibold">Revenue Forecaster</p>
          </div>
          
          <nav className="flex-1 px-4 space-y-2 mt-4 relative z-10">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = location.pathname === item.path;
              return (
                <Link key={item.path} to={item.path} className="block relative">
                  {isActive && (
                    <motion.div 
                      layoutId="activeNavIndicator"
                      className="absolute inset-0 bg-white/10 rounded-2xl border border-white/5 shadow-inner"
                      initial={false}
                      transition={{ type: "spring", stiffness: 300, damping: 30 }}
                    />
                  )}
                  <div className={`relative flex items-center p-4 rounded-2xl transition-all duration-300 ${isActive ? 'text-white' : 'text-gray-400 hover:text-white hover:bg-white/5'}`}>
                    <Icon className={`w-5 h-5 mr-3 transition-colors ${isActive ? 'text-brand-primary' : ''}`} />
                    <span className="font-medium">{item.label}</span>
                    {isActive && <ChevronRight className="w-4 h-4 ml-auto opacity-50" />}
                  </div>
                </Link>
              );
            })}
          </nav>
          
          <div className="p-6 relative z-10">
            <div className="glass-pill justify-between w-full">
              <div className="flex items-center">
                <div className="relative flex h-3 w-3 mr-3">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
                  <span className="relative inline-flex rounded-full h-3 w-3 bg-green-500"></span>
                </div>
                <span className="text-sm font-medium text-gray-200">System Online</span>
              </div>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 ml-72 pl-6 pr-12 py-10 min-h-screen">
        <AnimatePresence mode="wait">
          <motion.div
            key={location.pathname}
            initial={{ opacity: 0, y: 20, filter: 'blur(10px)' }}
            animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
            exit={{ opacity: 0, y: -20, filter: 'blur(10px)' }}
            transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
            className="h-full"
          >
            {children}
          </motion.div>
        </AnimatePresence>
      </main>
    </div>
  );
};

// --- Page Components ---

const HomePage = () => {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [fileStatuses, setFileStatuses] = useState<{name:string,size:number,status:string,progress:number,error?:string}[]>([]);
  const [uploading, setUploading] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const maxFileSize = 50 * 1024 * 1024; // 50MB

  const onFilesSelected = (files: FileList | null) => {
    if (!files) return;
    const arr = Array.from(files);
    const valid: File[] = [];
    const statuses: any[] = [];
    for (const f of arr) {
      const isCsv = f.name.toLowerCase().endsWith('.csv') || f.type === 'text/csv';
      if (!isCsv) {
        statuses.push({ name: f.name, size: f.size, status: 'invalid', progress: 0, error: 'Only .csv files allowed' });
        continue;
      }
      if (f.size > maxFileSize) {
        statuses.push({ name: f.name, size: f.size, status: 'invalid', progress: 0, error: 'File too large' });
        continue;
      }
      valid.push(f);
      statuses.push({ name: f.name, size: f.size, status: 'ready', progress: 0 });
    }
    setSelectedFiles(valid);
    setFileStatuses(statuses);
  };

  const handleBrowseClick = () => inputRef.current?.click();

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    onFilesSelected(e.target.files);
  };

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault(); e.stopPropagation(); setDragActive(false);
    onFilesSelected(e.dataTransfer.files);
  };

  const onDragOver = (e: React.DragEvent) => {
    e.preventDefault(); e.stopPropagation(); setDragActive(true);
  };

  const onDragLeave = (e: React.DragEvent) => {
    e.preventDefault(); e.stopPropagation(); setDragActive(false);
  };

  const updateFileStatus = (name:string, patch: Partial<{status:string,progress:number,error:string}>) => {
    setFileStatuses(prev => prev.map(s => s.name === name ? {...s, ...patch} : s));
  };

  const uploadAll = async () => {
    if (selectedFiles.length === 0) return;
    setUploading(true);
    setStatusMsg('Uploading files...');
    for (const f of selectedFiles) {
      updateFileStatus(f.name, { status: 'uploading', progress: 0 });
      try {
        await new Promise<void>((resolve, reject) => {
          const xhr = new XMLHttpRequest();
          xhr.open('POST', 'http://localhost:8000/upload');
          xhr.onload = () => {
            if (xhr.status >= 200 && xhr.status < 300) {
              updateFileStatus(f.name, { status: 'uploaded', progress: 100 });
              resolve();
            } else {
              updateFileStatus(f.name, { status: 'error', progress: 0, error: `Upload failed: ${xhr.status}` });
              reject(new Error(`Upload failed: ${xhr.status}`));
            }
          };
          xhr.onerror = () => { updateFileStatus(f.name, { status: 'error', progress: 0, error: 'Network error' }); reject(new Error('Network error')); };
          xhr.upload.onprogress = (ev) => {
            if (ev.lengthComputable) {
              const pct = Math.round((ev.loaded / ev.total) * 100);
              updateFileStatus(f.name, { progress: pct });
            }
          };
          const fd = new FormData();
          fd.append('file', f, f.name);
          xhr.send(fd);
        });
      } catch (err:any) {
        console.error('Upload error', err);
      }
    }
    setStatusMsg('Triggering pipeline...');
    try {
      const res = await fetch('http://localhost:8000/trigger-pipeline', { method: 'POST' });
      if (!res.ok) throw new Error('Pipeline trigger failed');
      setStatusMsg('Processing complete. Refreshing dashboard...');
      try {
        const f = await fetch('http://localhost:8000/api/forecast');
        const forecasts = await f.json();
        window.dispatchEvent(new CustomEvent('forecasts-updated', { detail: forecasts }));
      } catch (e) { console.error('Forecast refresh failed', e); }
      try {
        const i = await fetch('http://localhost:8000/api/insights');
        const insights = await i.json();
        window.dispatchEvent(new CustomEvent('insights-updated', { detail: insights }));
      } catch (e) { console.error('Insights refresh failed', e); }
      setStatusMsg('Upload and processing complete.');
    } catch (e) {
      console.error('Pipeline error', e);
      setStatusMsg('Pipeline failed. See console for details.');
    }
    setUploading(false);
  };

  return (
    <div className="space-y-10 max-w-5xl">
      <header>
        <motion.h2 
          initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.1 }}
          className="text-4xl font-extrabold tracking-tight"
        >
          Welcome back.
        </motion.h2>
        <motion.p 
          initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.2 }}
          className="text-gray-400 mt-2 text-lg"
        >
          Your forecasting engine is primed and ready.
        </motion.p>
      </header>
      
      <motion.div 
        onDrop={onDrop} onDragOver={onDragOver} onDragLeave={onDragLeave}
        initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }}
        className={`glass-panel p-12 border-dashed border-2 ${dragActive ? 'border-brand-primary/80' : 'border-white/20'} hover:border-brand-primary/50 text-center transition-all duration-300 cursor-pointer group`}
      >
        <input ref={inputRef} type="file" accept=".csv,text/csv" multiple style={{display: 'none'}} onChange={handleInputChange} />
        <div className="bg-white/5 w-20 h-20 rounded-full flex items-center justify-center mx-auto mb-6 group-hover:scale-110 group-hover:bg-brand-primary/20 transition-transform duration-500">
          <UploadCloud className="w-10 h-10 text-brand-primary" />
        </div>
        <h3 className="text-2xl font-semibold mb-2">Drop datasets here</h3>
        <p className="text-gray-400 mb-4 max-w-md mx-auto">Drag & drop CSVs — or click Browse Files below. Forecasts update automatically after upload.</p>
        <div className="flex items-center justify-center gap-4">
          <button onClick={handleBrowseClick} className="px-8 py-3 bg-white text-black rounded-full font-semibold hover:bg-gray-200 transition-colors shadow-[0_0_20px_rgba(255,255,255,0.3)]">
            Browse Files
          </button>
          <button onClick={uploadAll} disabled={uploading || selectedFiles.length===0} className="px-6 py-3 bg-brand-primary text-white rounded-full font-semibold disabled:opacity-50">
            {uploading ? 'Uploading...' : 'Upload'}
          </button>
        </div>

        {statusMsg && <div className="mt-4 text-sm text-gray-300">{statusMsg}</div>}

        {fileStatuses.length > 0 && (
          <div className="mt-6 text-left max-w-3xl mx-auto">
            <h4 className="text-sm text-gray-400 mb-2">Selected files</h4>
            <ul className="space-y-2">
              {fileStatuses.map((f) => (
                <li key={f.name} className="p-3 bg-black/20 rounded flex justify-between items-center">
                  <div>
                    <div className="font-medium">{f.name}</div>
                    <div className="text-xs text-gray-400">{(f.size/1024).toFixed(1)} KB • {f.status}{f.error ? ` • ${f.error}`: ''}</div>
                  </div>
                  <div className="w-48">
                    <div className="h-2 bg-white/10 rounded overflow-hidden">
                      <div style={{width: `${f.progress}%`}} className="h-full bg-green-400"></div>
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          </div>
        )}
      </motion.div>

      <div className="grid grid-cols-3 gap-6">
        {[
          { title: 'Data Pipeline', value: 'Auto-Clean Active', color: 'text-green-400' },
          { title: 'Model Engine', value: 'LightGBM Quantile', color: 'text-brand-secondary' },
          { title: 'Forecast Horizons', value: '30 / 60 / 90 Days', color: 'text-brand-primary' },
        ].map((stat, i) => (
          <motion.div 
            key={stat.title}
            initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.4 + (i * 0.1) }}
            className="glass-panel p-6 hover:bg-white-[0.02] transition-colors"
          >
            <h4 className="text-gray-400 text-sm font-medium mb-2 uppercase tracking-wider">{stat.title}</h4>
            <div className={`text-xl font-bold ${stat.color}`}>{stat.value}</div>
          </motion.div>
        ))}
      </div>
    </div>
  );
};

const DashboardPage = ({ data }: { data: ForecastData[] }) => {
  if (data.length === 0) return <div className="text-center mt-20 text-gray-400">Loading forecast data...</div>;

  const chartData = data.filter(d => d.planning_period_days === 30).map(d => ({
    name: d.Channel,
    p10: d.revenue_p10,
    p50: d.revenue_p50,
    p90: d.revenue_p90,
  }));

  const totalRevenue = chartData.reduce((acc, curr) => acc + curr.p50, 0);

  const COLORS = ['#3b82f6', '#8b5cf6', '#10b981', '#f59e0b'];

  return (
    <div className="space-y-8">
      <header className="flex justify-between items-end">
        <div>
          <h2 className="text-4xl font-extrabold tracking-tight">Forecast Overview</h2>
          <p className="text-gray-400 mt-2 text-lg">30-day aggregate revenue projections.</p>
        </div>
        <div className="text-right">
          <p className="text-sm text-gray-400 uppercase tracking-widest font-semibold mb-1">Expected 30-Day Revenue</p>
          <div className="text-4xl font-bold text-white tracking-tight flex items-center justify-end">
            ${(totalRevenue / 1000).toFixed(1)}k
            <ArrowUpRight className="w-6 h-6 text-green-500 ml-2" />
          </div>
        </div>
      </header>

      <div className="grid grid-cols-3 gap-8">
        <motion.div 
          initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} transition={{ duration: 0.5 }}
          className="col-span-2 glass-panel p-8"
        >
          <h3 className="text-lg font-semibold mb-6 flex items-center text-gray-200">
            <BarChart3 className="w-5 h-5 mr-3 text-brand-secondary"/> 
            Probabilistic Revenue Range
          </h3>
          <div className="h-[400px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <defs>
                  <linearGradient id="colorP90" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.4}/>
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <XAxis dataKey="name" stroke="#52525b" tick={{fill: '#a1a1aa'}} axisLine={false} tickLine={false} />
                <YAxis stroke="#52525b" tick={{fill: '#a1a1aa'}} axisLine={false} tickLine={false} tickFormatter={(value) => `$${value/1000}k`} />
                <CartesianGrid strokeDasharray="3 3" stroke="#27272a" vertical={false} />
                <Tooltip 
                  contentStyle={{ backgroundColor: 'rgba(24, 24, 27, 0.9)', borderColor: 'rgba(255,255,255,0.1)', borderRadius: '16px', backdropFilter: 'blur(10px)', color: '#fff' }}
                  itemStyle={{ color: '#fff' }}
                  formatter={(value: any) => `$${Number(value).toLocaleString(undefined, {maximumFractionDigits: 0})}`}
                />
                <Area type="monotone" dataKey="p90" stroke="none" fillOpacity={1} fill="url(#colorP90)" name="Optimistic (P90)" />
                <Area type="monotone" dataKey="p50" stroke="#3b82f6" strokeWidth={4} fill="none" name="Expected (P50)" />
                <Area type="monotone" dataKey="p10" stroke="#10b981" strokeWidth={2} strokeDasharray="4 4" fill="none" name="Pessimistic (P10)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </motion.div>

        <motion.div 
          initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} transition={{ duration: 0.5, delay: 0.1 }}
          className="glass-panel p-8 flex flex-col"
        >
          <h3 className="text-lg font-semibold mb-6 flex items-center text-gray-200">
            <PieIcon className="w-5 h-5 mr-3 text-brand-primary"/> 
            Revenue Share
          </h3>
          <div className="flex-1 w-full min-h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie 
                  data={chartData} dataKey="p50" nameKey="name" 
                  cx="50%" cy="50%" innerRadius={70} outerRadius={100} 
                  stroke="rgba(24, 24, 27, 1)" strokeWidth={4}
                >
                  {chartData.map((_, index) => <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />)}
                </Pie>
                <Tooltip 
                  contentStyle={{ backgroundColor: 'rgba(24, 24, 27, 0.9)', borderColor: 'rgba(255,255,255,0.1)', borderRadius: '16px', color: '#fff' }} 
                  formatter={(value: any) => `$${Number(value).toLocaleString(undefined, {maximumFractionDigits: 0})}`} 
                />
                <Legend verticalAlign="bottom" height={36} iconType="circle" />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </motion.div>
      </div>
    </div>
  );
};

const SimulatorPage = ({ data, setData }: { data: ForecastData[], setData: any }) => {
  const [budget, setBudget] = useState({ google_ads: 100, ms_ads: 100, meta_ads: 100 });
  const [isSimulating, setIsSimulating] = useState(false);

  const handleSimulate = async () => {
    setIsSimulating(true);
    const res = await fetch('http://localhost:8000/api/simulate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(budget)
    });
    const newData = await res.json();
    setTimeout(() => {
      setData(newData);
      setIsSimulating(false);
    }, 600); // Artificial delay for effect
  };

  return (
    <div className="space-y-8 max-w-6xl mx-auto">
      <header>
        <h2 className="text-4xl font-extrabold tracking-tight">Scenario Simulator</h2>
        <p className="text-gray-400 mt-2 text-lg">Adjust future media budgets and predict outcomes.</p>
      </header>

      <div className="grid grid-cols-12 gap-8">
        <div className="col-span-5 glass-panel p-8">
          <h3 className="text-xl font-bold mb-8">Budget Allocations</h3>
          <div className="space-y-8">
            {Object.keys(budget).map((key) => (
              <div key={key} className="space-y-3">
                <div className="flex justify-between items-end">
                  <label className="text-sm font-semibold text-gray-300 capitalize tracking-wide">{key.replace('_', ' ')}</label>
                  <span className="text-xl font-bold text-white">{budget[key as keyof typeof budget]}%</span>
                </div>
                <input 
                  type="range" min="0" max="200" step="5"
                  value={budget[key as keyof typeof budget]}
                  onChange={(e) => setBudget({...budget, [key]: parseInt(e.target.value)})}
                  className="w-full custom-range"
                />
              </div>
            ))}
          </div>
          <button 
            onClick={handleSimulate}
            disabled={isSimulating}
            className="mt-12 w-full py-4 bg-white text-black hover:bg-gray-200 rounded-2xl font-bold text-lg transition-colors flex justify-center items-center relative overflow-hidden"
          >
            {isSimulating ? (
              <span className="flex items-center">
                <Activity className="w-5 h-5 mr-2 animate-spin" /> Processing...
              </span>
            ) : (
              "Run Simulation"
            )}
          </button>
        </div>

        <div className="col-span-7 glass-panel p-8 overflow-hidden flex flex-col">
          <h3 className="text-xl font-bold mb-6">Predicted Outcomes</h3>
          <div className="flex-1 overflow-y-auto pr-2 space-y-4">
            <AnimatePresence>
              {data.filter(d => d.planning_period_days === 30).map((row, i) => (
                <motion.div 
                  key={`${row.Channel}-${row.roas_p50}`} // re-animate on data change
                  initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.1 }}
                  className="p-5 border border-white/5 rounded-2xl bg-white/[0.02] hover:bg-white/[0.04] transition-colors"
                >
                  <div className="flex justify-between items-center mb-4">
                    <span className="font-bold text-lg text-white">{row.Channel}</span>
                    <div className="glass-pill py-1 px-3 bg-brand-primary/10 border-brand-primary/20 text-brand-primary font-mono text-sm">
                      ROAS: {row.roas_p50.toFixed(2)}x
                    </div>
                  </div>
                  <div className="grid grid-cols-2 gap-4 text-sm">
                    <div className="bg-black/20 p-3 rounded-xl">
                      <div className="text-gray-500 mb-1 text-xs uppercase tracking-wider font-semibold">Expected Spend</div>
                      <div className="font-mono text-lg text-gray-200">${row.expected_spend.toLocaleString()}</div>
                    </div>
                    <div className="bg-green-500/10 p-3 rounded-xl border border-green-500/10">
                      <div className="text-green-500/70 mb-1 text-xs uppercase tracking-wider font-semibold">Expected Revenue</div>
                      <div className="font-mono text-lg text-green-400">${row.revenue_p50.toLocaleString(undefined, {maximumFractionDigits:0})}</div>
                    </div>
                  </div>
                </motion.div>
              ))}
            </AnimatePresence>
          </div>
        </div>
      </div>
    </div>
  );
};

const InsightsPage = ({ insights }: { insights: Insights | null }) => {
  if (!insights) return (
    <div className="flex items-center justify-center h-full">
      <div className="animate-pulse flex flex-col items-center text-gray-400">
        <BrainCircuit className="w-12 h-12 mb-4 opacity-50" />
        <p>Synthesizing insights...</p>
      </div>
    </div>
  );

  return (
    <div className="space-y-8 max-w-6xl mx-auto">
      <header>
        <h2 className="text-4xl font-extrabold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-purple-400 to-brand-primary">AI Business Analyst</h2>
        <p className="text-gray-400 mt-2 text-lg">Natural language strategy powered by Generative AI.</p>
      </header>

      <div className="grid grid-cols-12 gap-8">
        <div className="col-span-8 space-y-8">
          <motion.div 
            initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}
            className="glass-panel p-8 relative overflow-hidden"
          >
            <div className="absolute top-0 right-0 w-64 h-64 bg-purple-500/10 blur-3xl rounded-full translate-x-1/2 -translate-y-1/2"></div>
            <h3 className="text-lg font-bold mb-4 flex items-center text-white relative z-10">
              <BrainCircuit className="w-6 h-6 mr-3 text-purple-400"/> Executive Summary
            </h3>
            <p className="text-gray-300 leading-relaxed text-lg relative z-10">{insights.summary}</p>
          </motion.div>

          <div className="grid grid-cols-2 gap-6">
            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }} className="glass-panel p-8">
              <h4 className="font-bold text-red-400 mb-6 flex items-center text-lg"><AlertTriangle className="w-5 h-5 mr-3"/> Key Risks</h4>
              <ul className="space-y-4">
                {insights.risks.map((r, i) => (
                  <li key={i} className="flex items-start bg-red-500/5 p-4 rounded-xl border border-red-500/10 text-gray-300 leading-relaxed">
                    <span className="text-red-500 mr-3 mt-1">•</span>{r}
                  </li>
                ))}
              </ul>
            </motion.div>
            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }} className="glass-panel p-8">
              <h4 className="font-bold text-brand-accent mb-6 flex items-center text-lg"><Lightbulb className="w-5 h-5 mr-3"/> Recommendations</h4>
              <ul className="space-y-4">
                {insights.recommendations.map((r, i) => (
                  <li key={i} className="flex items-start bg-green-500/5 p-4 rounded-xl border border-green-500/10 text-gray-300 leading-relaxed">
                    <span className="text-brand-accent mr-3 mt-1">•</span>{r}
                  </li>
                ))}
              </ul>
            </motion.div>
          </div>
        </div>

        <motion.div 
          initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.3 }}
          className="col-span-4 glass-panel p-8 bg-gradient-to-b from-white/[0.05] to-transparent"
        >
          <h3 className="text-xl font-bold mb-8 text-white">Explainable AI (XAI)</h3>
          
          <div className="space-y-8">
            <div>
              <h4 className="text-xs uppercase tracking-widest font-semibold text-gray-400 mb-3">Top Impact Features</h4>
              <div className="flex flex-col gap-2">
                {insights.explainable_ai.top_features.map((f, i) => (
                  <div key={i} className="flex justify-between items-center p-3 bg-black/20 rounded-lg">
                    <span className="text-sm text-gray-300">{f.split(' (')[0]}</span>
                    <span className="text-xs font-mono text-purple-400">{f.split(' (')[1]?.replace(')', '')}</span>
                  </div>
                ))}
              </div>
            </div>
            
            <div className="pt-4 border-t border-white/5">
              <h4 className="text-xs uppercase tracking-widest font-semibold text-gray-400 mb-2">Seasonality Impact</h4>
              <p className="text-sm text-gray-300 leading-relaxed">{insights.explainable_ai.seasonality_impact}</p>
            </div>

            <div className="pt-4 border-t border-white/5">
              <h4 className="text-xs uppercase tracking-widest font-semibold text-gray-400 mb-3">Model Confidence</h4>
              <div className="flex items-center mb-2">
                <div className="flex-1 h-3 bg-black/30 rounded-full mr-4 overflow-hidden border border-white/5">
                  <motion.div 
                    initial={{ width: 0 }} animate={{ width: '82%' }} transition={{ duration: 1, delay: 0.5 }}
                    className="h-full bg-gradient-to-r from-green-500 to-brand-accent rounded-full"
                  ></motion.div>
                </div>
                <span className="text-lg font-bold text-white">82%</span>
              </div>
              <p className="text-xs text-gray-500">{insights.explainable_ai.confidence_level}</p>
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  );
};

const CopilotPage = () => {
  const [q, setQ] = useState('');
  const [reply, setReply] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const send = async () => {
    setLoading(true);
    const res = await fetch('http://localhost:8000/ai/copilot', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: q }) });
    const j = await res.json();
    setReply(j.reply || j.text || JSON.stringify(j, null, 2));
    setLoading(false);
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <h2 className="text-3xl font-bold">AI Marketing Copilot</h2>
      <p className="text-gray-400">Ask questions about your uploaded datasets and forecasts. The copilot uses only your data.</p>
      <textarea value={q} onChange={(e) => setQ(e.target.value)} rows={4} className="w-full p-4 rounded-lg bg-black/20" placeholder="Ask: Which campaign should I pause? Why is ROAS decreasing?" />
      <div className="flex gap-4">
        <button onClick={send} className="px-6 py-3 bg-white text-black rounded-xl font-semibold" disabled={loading || !q}>{loading ? 'Thinking...' : 'Ask AI'}</button>
        <button onClick={() => { setQ(''); setReply(null); }} className="px-4 py-3 bg-gray-800 text-gray-200 rounded-xl">Clear</button>
      </div>
      <div className="glass-panel p-6">
        <h4 className="font-bold mb-3">Answer</h4>
        {reply ? <pre className="whitespace-pre-wrap text-sm text-gray-200">{reply}</pre> : <p className="text-gray-500">No answer yet — ask a question above.</p>}
      </div>
    </div>
  );
};

const OptimizerPage = () => {
  const [budget, setBudget] = useState({ google_ads: 100, ms_ads: 100, meta_ads: 100 });
  const [result, setResult] = useState<any>(null);
  const [running, setRunning] = useState(false);

  const run = async () => {
    setRunning(true);
    const res = await fetch('http://localhost:8000/ai/optimize', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(budget) });
    const j = await res.json();
    setResult(j);
    setRunning(false);
  };

  return (
    <div className="space-y-6 max-w-6xl">
      <h2 className="text-3xl font-bold">AI Budget Optimizer</h2>
      <p className="text-gray-400">Provide budgets and the optimizer will recommend a redistribution to maximize profit (uses only your uploaded data).</p>

      <div className="grid grid-cols-3 gap-4">
        {(['google_ads','ms_ads','meta_ads'] as const).map((k) => (
          <div key={k} className="p-4 bg-black/20 rounded-lg">
            <label className="text-sm text-gray-300 uppercase">{k.replace('_',' ')}</label>
            <input type="number" value={budget[k]} onChange={(e) => setBudget({...budget, [k]: Number(e.target.value)})} className="w-full mt-2 p-2 rounded bg-black/10" />
          </div>
        ))}
      </div>

      <div className="flex gap-4">
        <button onClick={run} className="px-6 py-3 bg-white text-black rounded-xl" disabled={running}>{running ? 'Optimizing...' : 'Run Optimizer'}</button>
      </div>

      {result && (
        <div className="glass-panel p-6">
          <h4 className="font-bold mb-3">Recommendation</h4>
          <pre className="text-sm text-gray-200">{JSON.stringify(result.best, null, 2)}</pre>
          <h5 className="mt-4 font-semibold">Sample Results</h5>
          <pre className="text-sm text-gray-300 max-h-60 overflow-auto">{JSON.stringify(result.results_sample, null, 2)}</pre>
        </div>
      )}
    </div>
  );
};

const ExecutivePage = () => {
  const [data, setData] = useState<any>(null);
  const [loadingExec, setLoadingExec] = useState(false);

  useEffect(() => { (async () => { setLoadingExec(true); const res = await fetch('http://localhost:8000/ai/explain'); const j = await res.json(); setData(j); setLoadingExec(false); })(); }, []);

  return (
    <div className="space-y-6 max-w-6xl">
      <h2 className="text-3xl font-bold">Executive Decision Center</h2>
      <p className="text-gray-400">Top opportunities, risks, and a one-click executive PDF.</p>

      {loadingExec && <div className="text-gray-400">Loading...</div>}
      {data && (
        <div className="grid grid-cols-3 gap-6">
          <div className="glass-panel p-6 col-span-2">
            <h4 className="font-bold mb-3">Top Revenue Opportunities</h4>
            <pre className="text-sm">{JSON.stringify(data.top_campaigns, null, 2)}</pre>
            <h4 className="font-bold mt-4 mb-2">AI Executive Summary</h4>
            <p className="text-gray-300">Based on the explainability module, top channels and campaign opportunities are listed above. Use the PDF report for a printable executive brief.</p>
          </div>
          <div className="glass-panel p-6">
            <h4 className="font-bold mb-3">Alerts</h4>
            <ul className="space-y-2">
              {data.alerts.map((a: any, i: number) => (
                <li key={i} className={`p-3 rounded ${a.severity === 'high' ? 'bg-red-600/10' : 'bg-yellow-500/10'}`}>{a.message}</li>
              ))}
            </ul>
            <a href="http://localhost:8000/export/pdf" className="mt-6 inline-block px-4 py-2 bg-white text-black rounded">Download Executive PDF</a>
          </div>
        </div>
      )}
    </div>
  );
};

// --- App Root ---
const App = () => {
  const [data, setData] = useState<ForecastData[]>([]);
  const [insights, setInsights] = useState<Insights | null>(null);

  useEffect(() => {
    fetch('http://localhost:8000/api/forecast')
      .then(res => res.json())
      .then(d => setData(d))
      .catch(err => console.error("Forecast fetch error", err));
      
    fetch('http://localhost:8000/api/insights')
      .then(res => res.json())
      .then(d => setInsights(d))
      .catch(err => console.error("Insights fetch error", err));

    const onForecasts = (e: any) => { try { setData(e.detail); } catch {} };
    const onInsights = (e: any) => { try { setInsights(e.detail); } catch {} };
    window.addEventListener('forecasts-updated', onForecasts as EventListener);
    window.addEventListener('insights-updated', onInsights as EventListener);
    return () => {
      window.removeEventListener('forecasts-updated', onForecasts as EventListener);
      window.removeEventListener('insights-updated', onInsights as EventListener);
    };
  }, []);

  return (
    <Router>
      <Layout>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/dashboard" element={<DashboardPage data={data} />} />
          <Route path="/simulator" element={<SimulatorPage data={data} setData={setData} />} />
          <Route path="/insights" element={<InsightsPage insights={insights} />} />
          <Route path="/copilot" element={<CopilotPage />} />
          <Route path="/optimizer" element={<OptimizerPage />} />
          <Route path="/executive" element={<ExecutivePage />} />
        </Routes>
      </Layout>
    </Router>
  );
};

export default App;
