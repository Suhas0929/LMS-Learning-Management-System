import React, { useEffect, useMemo, useState } from 'react';
import { AlertTriangle, Award, BarChart3, Bell, BookOpen, Brain, CheckCircle2, ClipboardCheck, Code2, FileBarChart, FileText, FolderGit2, Layers, LogOut, Menu, MessageSquareWarning, Moon, Search, Settings, ShieldCheck, Sun, Trophy, Users, X, } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import { ADMIN_NAV_GROUPS, ALL_MODULE_KEYS } from '../components/admin/adminTypes';
import { AdminOverviewTab } from '../components/admin/AdminOverviewTab';
import { AdminCoursesTab, AdminLessonsTab, AdminQualityTab } from '../components/admin/AdminCurriculumTabs';
import { AdminAssessmentsTab, AdminStudentsTab } from '../components/admin/AdminStudentsAssessTab';
import { AdminCodingTab, AdminCompetitionsTab, AdminProjectsTab } from '../components/admin/AdminPracticeLabTabs';
import { AdminCareerSmartTab, AdminCertificatesTab, AdminCommunityTab, AdminNotificationsTab, AdminReportsTab, AdminSecurityTab, } from '../components/admin/AdminPlatformTabs';

const TAB_ICONS = {
    overview: BarChart3,
    courses: BookOpen,
    lessons: Layers,
    quality: ClipboardCheck,
    students: Users,
    assessments: FileText,
    coding: Code2,
    competitions: Trophy,
    projects: FolderGit2,
    community: MessageSquareWarning,
    career: Brain,
    certificates: Award,
    notifications: Bell,
    reports: FileBarChart,
    security: Settings,
};

export const AdminDashboardPage = () => {
    const { user, logout, theme, toggleTheme } = useAuth();
    const allowedSet = useMemo(() => {
        const perms = user?.admin_permissions || [];
        if (user?.admin_role === 'SUPER_ADMIN' || perms.length === 0) {
            return new Set(ALL_MODULE_KEYS.map((m) => m.key));
        }
        return new Set(perms);
    }, [user]);

    const firstAllowed = (ALL_MODULE_KEYS.find((m) => allowedSet.has(m.key))?.key || 'overview');
    const [tab, setTab] = useState(firstAllowed);
    const [sidebarOpen, setSidebarOpen] = useState(false);
    const [globalSearch, setGlobalSearch] = useState('');

    const [overviewData, setOverviewData] = useState({});
    const [courses, setCourses] = useState([]);
    const [categories, setCategories] = useState([]);
    const [loading, setLoading] = useState(true);

    const [toast, setToast] = useState(null);
    const [confirm, setConfirm] = useState({
        open: false,
        title: '',
        message: '',
        onConfirm: () => { },
    });

    const showToast = (msg, isError = false) => {
        setToast({ msg, isError });
        window.setTimeout(() => setToast(null), 3500);
    };

    const openConfirm = (cfg) => {
        setConfirm({ ...cfg, open: true });
    };

    const loadCore = async () => {
        setLoading(true);
        try {
            const requests = [];
            const keys = [];

            if (allowedSet.has('overview')) {
                requests.push(api.get('/admin/overview/'));
                keys.push('overview');
            }
            if (allowedSet.has('courses') || allowedSet.has('lessons') || allowedSet.has('assessments') || allowedSet.has('coding') || allowedSet.has('competitions') || allowedSet.has('projects') || allowedSet.has('notifications')) {
                requests.push(api.get('/admin/courses/'));
                requests.push(api.get('/admin/categories/'));
                keys.push('courses', 'categories');
            }

            const settled = await Promise.allSettled(requests);
            settled.forEach((res, idx) => {
                if (res.status === 'fulfilled') {
                    const k = keys[idx];
                    if (k === 'overview')
                        setOverviewData(res.value.data);
                    if (k === 'courses')
                        setCourses(res.value.data.courses || []);
                    if (k === 'categories')
                        setCategories(res.value.data.categories || []);
                }
            });
        }
        catch {
            showToast('Failed to load initial admin telemetry.', true);
        }
        finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        if (!allowedSet.has(tab))
            setTab(firstAllowed);
        loadCore();
    }, [user?.admin_role]);

    const matchingNavs = useMemo(() => {
        const q = globalSearch.trim().toLowerCase();
        if (!q)
            return [];
        return ALL_MODULE_KEYS.filter((m) => allowedSet.has(m.key) && (m.label.toLowerCase().includes(q) || m.key.includes(q)));
    }, [globalSearch, allowedSet]);

    const activeTitle = ALL_MODULE_KEYS.find((m) => m.key === tab)?.label || 'Admin Control Center';

    return (<div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 flex">
      {/* Mobile Sidebar Backdrop */}
      {sidebarOpen && (<div onClick={() => setSidebarOpen(false)} className="fixed inset-0 z-30 bg-black/50 lg:hidden"/>)}

      {/* Left Collapsible Admin Sidebar */}
      <aside className={`fixed lg:static inset-y-0 left-0 z-40 w-72 shrink-0 bg-slate-900 text-slate-100 border-r border-slate-800 flex flex-col transition-transform duration-200 ${sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}`}>
        <div className="px-5 py-4 border-b border-slate-800 flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-xl bg-blue-600 flex items-center justify-center font-black text-white text-sm">
                L
              </div>
              <span className="font-black text-base tracking-tight">LMS Admin</span>
            </div>
            <p className="text-[11px] text-sky-400 mt-0.5 font-semibold">Learn. Practice. Achieve.</p>
          </div>
          <button onClick={() => setSidebarOpen(false)} className="lg:hidden p-1.5 rounded-lg hover:bg-slate-800">
            <X className="w-5 h-5"/>
          </button>
        </div>

        {/* Admin Identity */}
        <div className="px-5 py-3.5 border-b border-slate-800/80 bg-slate-900/60">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-full bg-gradient-to-br from-blue-500 to-sky-400 flex items-center justify-center font-black text-white text-xs">
              {user?.first_name?.[0] || 'A'}
              {user?.last_name?.[0] || ''}
            </div>
            <div className="min-w-0">
              <p className="text-xs font-bold text-white truncate">
                {user?.first_name} {user?.last_name}
              </p>
              <span className="inline-flex items-center gap-1 text-[10px] font-bold text-amber-300">
                <ShieldCheck className="w-3 h-3"/> {user?.admin_role || 'SUPER_ADMIN'}
              </span>
            </div>
          </div>
        </div>

        {/* Navigation Groups Filtered by RBAC */}
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
          {ADMIN_NAV_GROUPS.map((grp) => {
            const visibleItems = grp.items.filter((it) => allowedSet.has(it.key));
            if (visibleItems.length === 0)
                return null;
            return (<div key={grp.label}>
                <p className="px-3 mb-1.5 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                  {grp.label}
                </p>
                <div className="space-y-1">
                  {visibleItems.map((it) => {
                    const Icon = TAB_ICONS[it.key];
                    const active = tab === it.key;
                    return (<button key={it.key} onClick={() => {
                            setTab(it.key);
                            setSidebarOpen(false);
                        }} className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs font-semibold transition ${active
                            ? 'bg-blue-600 text-white shadow-sm'
                            : 'text-slate-300 hover:bg-slate-800 hover:text-white'}`}>
                        <Icon className="w-4 h-4 shrink-0"/>
                        <span className="truncate">{it.label}</span>
                      </button>);
                })}
                </div>
              </div>);
        })}
        </nav>

        <div className="p-3 border-t border-slate-800">
          <button onClick={logout} className="w-full flex items-center justify-center gap-2 py-2.5 rounded-xl bg-slate-800 hover:bg-rose-600 text-xs font-bold transition">
            <LogOut className="w-4 h-4"/> Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Sticky Top Navbar */}
        <header className="sticky top-0 z-20 bg-white/95 dark:bg-slate-900/95 backdrop-blur border-b border-slate-200 dark:border-slate-800 px-4 lg:px-6 py-3 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <button onClick={() => setSidebarOpen(true)} className="lg:hidden p-2 rounded-xl border border-slate-200 dark:border-slate-700" aria-label="Open menu">
              <Menu className="w-5 h-5"/>
            </button>
            <div className="min-w-0">
              <h1 className="text-base sm:text-lg font-black truncate">{activeTitle}</h1>
              <p className="text-[11px] text-slate-500 hidden sm:block">
                LMS Enterprise Governance • Free & Open Student Platform
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            {/* Global Search Jump */}
            <div className="relative hidden md:block">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5"/>
              <input value={globalSearch} onChange={(e) => setGlobalSearch(e.target.value)} onKeyDown={(e) => {
            if (e.key === 'Enter' && matchingNavs.length > 0) {
                setTab(matchingNavs[0].key);
                setGlobalSearch('');
            }
        }} placeholder="Jump to admin module..." className="pl-9 pr-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs w-56"/>
              {matchingNavs.length > 0 && (<div className="absolute right-0 mt-1 w-64 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 shadow-lg p-1.5 z-50">
                  {matchingNavs.map((m) => (<button key={m.key} onClick={() => {
                    setTab(m.key);
                    setGlobalSearch('');
                }} className="w-full text-left px-3 py-1.5 rounded-lg text-xs font-semibold hover:bg-blue-50 dark:hover:bg-slate-800">
                      {m.label}
                    </button>))}
                </div>)}
            </div>

            {allowedSet.has('notifications') && (<button onClick={() => setTab('notifications')} className="p-2 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800" title="Broadcast Center">
                <Bell className="w-4 h-4"/>
              </button>)}

            <button onClick={toggleTheme} className="p-2 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800" title="Toggle Light / Dark theme">
              {theme === 'dark' ? <Sun className="w-4 h-4 text-amber-400"/> : <Moon className="w-4 h-4"/>}
            </button>
          </div>
        </header>

        {/* Workspace Content */}
        <main className="flex-1 p-4 lg:p-6 max-w-[1600px] w-full mx-auto space-y-5">
          {toast && (<div className={`rounded-2xl px-4 py-3 text-sm font-semibold flex items-center justify-between shadow-sm ${toast.isError
                ? 'bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-900 text-rose-700 dark:text-rose-200'
                : 'bg-emerald-50 dark:bg-emerald-950/50 border border-emerald-200 dark:border-emerald-900 text-emerald-700 dark:text-emerald-200'}`}>
              <span className="flex items-center gap-2">
                {toast.isError ? <AlertTriangle className="w-4 h-4"/> : <CheckCircle2 className="w-4 h-4"/>}
                {toast.msg}
              </span>
              <button onClick={() => setToast(null)}><X className="w-4 h-4"/></button>
            </div>)}

          {loading ? (<div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              {[1, 2, 3, 4].map((n) => (<div key={n} className="h-28 rounded-2xl bg-slate-200/70 dark:bg-slate-800/70 animate-pulse"/>))}
            </div>) : (<>
              {tab === 'overview' && <AdminOverviewTab data={overviewData} onNavigateTab={setTab}/>}
              {tab === 'courses' && (<AdminCoursesTab courses={courses} categories={categories} onRefresh={loadCore} onToast={showToast} onConfirm={openConfirm}/>)}
              {tab === 'lessons' && <AdminLessonsTab courses={courses} onToast={showToast} onConfirm={openConfirm}/>}
              {tab === 'quality' && <AdminQualityTab onToast={showToast}/>}
              {tab === 'students' && <AdminStudentsTab onToast={showToast} onConfirm={openConfirm}/>}
              {tab === 'assessments' && <AdminAssessmentsTab courses={courses} onToast={showToast} onConfirm={openConfirm}/>}
              {tab === 'coding' && <AdminCodingTab courses={courses} onToast={showToast} onConfirm={openConfirm}/>}
              {tab === 'competitions' && <AdminCompetitionsTab courses={courses} onToast={showToast} onConfirm={openConfirm}/>}
              {tab === 'projects' && <AdminProjectsTab courses={courses} onToast={showToast} onConfirm={openConfirm}/>}
              {tab === 'community' && <AdminCommunityTab onToast={showToast} onConfirm={openConfirm}/>}
              {tab === 'career' && <AdminCareerSmartTab onToast={showToast}/>}
              {tab === 'certificates' && <AdminCertificatesTab onToast={showToast} onConfirm={openConfirm}/>}
              {tab === 'notifications' && <AdminNotificationsTab courses={courses} onToast={showToast}/>}
              {tab === 'reports' && <AdminReportsTab onToast={showToast}/>}
              {tab === 'security' && <AdminSecurityTab onToast={showToast}/>}
            </>)}
        </main>
      </div>

      {/* Global Confirmation Dialog for Destructive Actions */}
      {confirm.open && (<div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 rounded-2xl max-w-md w-full p-6 space-y-4 border border-slate-200 dark:border-slate-800 shadow-xl">
            <div className="flex items-center gap-3">
              <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${confirm.danger ? 'bg-rose-100 text-rose-600' : 'bg-blue-100 text-blue-600'}`}>
                <AlertTriangle className="w-5 h-5"/>
              </div>
              <div>
                <h3 className="font-bold text-base">{confirm.title}</h3>
                <p className="text-xs text-slate-500 mt-0.5">{confirm.message}</p>
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button onClick={() => setConfirm({ ...confirm, open: false })} className="px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold">
                Cancel
              </button>
              <button onClick={async () => {
                const fn = confirm.onConfirm;
                setConfirm({ ...confirm, open: false });
                await fn();
            }} className={`px-4 py-2 rounded-xl text-white text-xs font-bold ${confirm.danger ? 'bg-rose-600 hover:bg-rose-700' : 'bg-blue-600 hover:bg-blue-700'}`}>
                {confirm.confirmLabel || 'Confirm'}
              </button>
            </div>
          </div>
        </div>)}
    </div>);
};

