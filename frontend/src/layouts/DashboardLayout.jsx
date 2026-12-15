import React, { useEffect, useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import { Award, Bell, BookOpen, Brain, Briefcase, ClipboardList, Code2, Compass, FileBadge, FolderGit2, GitPullRequest, HelpCircle, LayoutDashboard, LogOut, Menu, Mic, Moon, Settings, ShieldCheck, Sun, Swords, Trophy, User, Users, X, } from 'lucide-react';
import api, { getStoredToken } from '../services/api';
import { BrandLogo } from '../components/BrandLogo';
import { useAuth } from '../context/AuthContext';

export const DashboardLayout = ({ children }) => {
    const { user, theme, toggleTheme, logout } = useAuth();
    const navigate = useNavigate();
    const [mobileOpen, setMobileOpen] = useState(false);
    const [notifs, setNotifs] = useState([]);
    const [unreadCount, setUnreadCount] = useState(0);
    const [notifOpen, setNotifOpen] = useState(false);

    useEffect(() => {
        if (!user)
            return;
        api.get('/notifications/').then((res) => {
            setNotifs(res.data.notifications || []);
            setUnreadCount(res.data.unread_count || 0);
        }).catch(() => { });

        const token = getStoredToken();
        if (!token)
            return;
        const proto = window.location.protocol === 'https:' ? 'wss' : 'ws';
        let ws = null;
        try {
            ws = new WebSocket(`${proto}://${window.location.host}/ws/lms/?token=${encodeURIComponent(token)}`);
            ws.onmessage = (ev) => {
                try {
                    const msg = JSON.parse(ev.data);
                    if (msg.event === 'notification') {
                        setNotifs((prev) => [{ ...msg, is_read: 0, created_at: new Date().toISOString() }, ...prev]);
                        setUnreadCount((c) => c + 1);
                    }
                }
                catch {
                    // ignore malformed messages
                }
            };
        }
        catch {
            // ignore websocket fallback
        }
        return () => {
            ws?.close();
        };
    }, [user]);

    const markAllRead = async () => {
        await api.post('/notifications/', {});
        setNotifs((prev) => prev.map((n) => ({ ...n, is_read: 1 })));
        setUnreadCount(0);
    };

    const learningLinks = [
        { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
        { to: '/smart-learning', label: 'Smart Learning', icon: Brain },
        { to: '/my-learning', label: 'My Learning', icon: BookOpen },
        { to: '/courses', label: 'Explore Courses', icon: Compass },
        { to: '/playground', label: 'Coding Playground', icon: Code2 },
        { to: '/projects', label: 'Project Lab', icon: FolderGit2 },
        { to: '/peer-review', label: 'Peer Code Review', icon: GitPullRequest },
        { to: '/interviews', label: 'Interview Sim', icon: Mic },
        { to: '/achievements', label: 'Achievements', icon: Trophy },
        { to: '/certifications', label: 'Certifications', icon: FileBadge },
        { to: '/quizzes', label: 'Quizzes & Tests', icon: Award },
        { to: '/assignments', label: 'Assignments', icon: ClipboardList },
        { to: '/competitions', label: 'Competitions', icon: Swords },
        { to: '/friends', label: 'Friends & Chat', icon: Users },
        { to: '/career', label: 'Career Guidance', icon: Briefcase },
    ];

    const accountLinks = [
        { to: '/profile', label: 'Profile', icon: User },
        { to: '/settings', label: 'Settings', icon: Settings },
        { to: '/contact', label: 'Support', icon: HelpCircle },
    ];

    const handleLogout = async () => {
        await logout();
        navigate('/login');
    };

    const initials = `${user?.first_name?.[0] || 'L'}${user?.last_name?.[0] || 'M'}`.toUpperCase();

    const SidebarContent = () => (<div className="flex flex-col h-full justify-between py-5 px-4">
      <div className="space-y-6">
        <div className="flex items-center justify-between px-1">
          <Link to="/" onClick={() => setMobileOpen(false)}>
            <BrandLogo />
          </Link>
          <button onClick={() => setMobileOpen(false)} className="lg:hidden p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800">
            <X className="h-5 w-5"/>
          </button>
        </div>

        {/* Student Profile Summary */}
        <div className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200/70 dark:border-slate-700/60 flex items-center gap-3">
          {user?.avatar_url ? (<img src={user.avatar_url} alt={user.first_name} className="h-11 w-11 rounded-xl object-cover border-2 border-blue-500/40"/>) : (<div className="h-11 w-11 rounded-xl bg-gradient-to-br from-blue-600 to-sky-400 text-white font-bold flex items-center justify-center shadow-sm">
              {initials}
            </div>)}
          <div className="min-w-0 flex-1">
            <div className="text-sm font-bold text-slate-900 dark:text-white truncate">
              {user?.first_name} {user?.last_name}
            </div>
            <div className="text-[11px] font-medium text-blue-600 dark:text-sky-400 truncate">
              {user?.role === 'ADMIN' ? 'Administrator' : 'Student'} • {user?.student_code}
            </div>
          </div>
        </div>

        {/* Learning Section */}
        <div>
          <div className="px-3 mb-2 text-[11px] font-bold uppercase tracking-wider text-slate-400">
            Learning
          </div>
          <nav className="space-y-1">
            {learningLinks.map((item) => {
            const Icon = item.icon;
            return (<NavLink key={item.to} to={item.to} onClick={() => setMobileOpen(false)} className={({ isActive }) => `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all ${isActive
                    ? 'bg-blue-600 text-white shadow-md shadow-blue-600/20'
                    : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 hover:translate-x-0.5'}`}>
                  <Icon className="h-4 w-4 shrink-0"/>
                  <span>{item.label}</span>
                </NavLink>);
        })}
          </nav>
        </div>

        {/* Account Section */}
        <div>
          <div className="px-3 mb-2 text-[11px] font-bold uppercase tracking-wider text-slate-400">
            Account
          </div>
          <nav className="space-y-1">
            {accountLinks.map((item) => {
            const Icon = item.icon;
            return (<NavLink key={item.to} to={item.to} onClick={() => setMobileOpen(false)} className={({ isActive }) => `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all ${isActive
                    ? 'bg-blue-600 text-white shadow-md shadow-blue-600/20'
                    : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 hover:translate-x-0.5'}`}>
                  <Icon className="h-4 w-4 shrink-0"/>
                  <span>{item.label}</span>
                </NavLink>);
        })}

            {user?.role === 'ADMIN' && (<NavLink to="/admin" onClick={() => setMobileOpen(false)} className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-semibold text-amber-600 dark:text-amber-400 hover:bg-amber-50 dark:hover:bg-amber-950/30 transition">
                <ShieldCheck className="h-4 w-4 shrink-0"/>
                <span>Admin Panel</span>
              </NavLink>)}
          </nav>
        </div>
      </div>

      <div className="pt-4 border-t border-slate-200 dark:border-slate-800 space-y-2">
        <button onClick={() => setNotifOpen(!notifOpen)} className="w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-sm font-medium text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition">
          <span className="flex items-center gap-3">
            <Bell className="h-4 w-4 text-blue-600"/>
            <span>Notifications</span>
          </span>
          {unreadCount > 0 && (<span className="px-2 py-0.5 rounded-full bg-rose-600 text-white text-[10px] font-bold">
              {unreadCount}
            </span>)}
        </button>
        <button onClick={toggleTheme} className="w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-sm font-medium text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition">
          <span className="flex items-center gap-3">
            {theme === 'light' ? <Moon className="h-4 w-4"/> : <Sun className="h-4 w-4 text-amber-400"/>}
            <span>{theme === 'light' ? 'Dark Mode' : 'Light Mode'}</span>
          </span>
        </button>
        <button onClick={handleLogout} className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/30 transition">
          <LogOut className="h-4 w-4"/>
          <span>Sign Out</span>
        </button>
      </div>
    </div>);

    return (<div className="min-h-screen bg-slate-50 dark:bg-slate-950 flex">
      {/* Desktop Left Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 sticky top-0 h-screen overflow-y-auto">
        <SidebarContent />
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (<div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm" onClick={() => setMobileOpen(false)}/>
          <aside className="relative w-72 max-w-[85vw] bg-white dark:bg-slate-900 h-full overflow-y-auto shadow-2xl">
            <SidebarContent />
          </aside>
        </div>)}

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col pb-16 lg:pb-0">
        {/* Mobile Top Bar */}
        <header className="lg:hidden sticky top-0 z-30 h-14 bg-white/95 dark:bg-slate-900/95 backdrop-blur border-b border-slate-200 dark:border-slate-800 px-4 flex items-center justify-between">
          <button onClick={() => setMobileOpen(true)} className="p-2 -ml-2 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800">
            <Menu className="h-5 w-5"/>
          </button>
          <BrandLogo compact/>
          <button onClick={toggleTheme} className="p-2 rounded-xl border border-slate-200 dark:border-slate-700">
            {theme === 'light' ? <Moon className="h-4 w-4"/> : <Sun className="h-4 w-4 text-amber-400"/>}
          </button>
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto">{children}</main>

        {/* Live WebSocket Notification Drawer */}
        {notifOpen && (<div className="fixed inset-0 z-50 bg-slate-950/40 backdrop-blur-sm flex justify-end">
            <div className="w-full max-w-md bg-white dark:bg-slate-900 h-full shadow-2xl border-l border-slate-200 dark:border-slate-800 flex flex-col">
              <div className="p-4 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
                <h3 className="font-extrabold text-base flex items-center gap-2">
                  <Bell className="h-4 w-4 text-blue-600"/> Live LMS Notifications
                </h3>
                <div className="flex items-center gap-3">
                  <button onClick={markAllRead} className="text-xs font-bold text-blue-600 hover:underline">Mark all read</button>
                  <button onClick={() => setNotifOpen(false)} className="p-1 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800">
                    <X className="h-4 w-4"/>
                  </button>
                </div>
              </div>
              <div className="flex-1 overflow-y-auto p-4 space-y-2.5">
                {notifs.length === 0 ? (<p className="text-xs text-slate-400 text-center py-8">No notifications yet.</p>) : (notifs.map((n, idx) => (<Link key={n.notif_id || idx} to={n.link_url || '/dashboard'} onClick={() => setNotifOpen(false)} className={`block p-3 rounded-xl border text-xs space-y-1 transition ${n.is_read
                    ? 'border-slate-200 dark:border-slate-800 opacity-75'
                    : 'border-blue-300 bg-blue-50/70 dark:bg-blue-950/40 dark:border-blue-800'}`}>
                      <div className="flex justify-between font-bold">
                        <span>{n.title}</span>
                        <span className="text-[10px] text-blue-600">{n.notif_type}</span>
                      </div>
                      <p className="text-slate-600 dark:text-slate-300">{n.message}</p>
                    </Link>)))}
              </div>
            </div>
          </div>)}
      </div>

      {/* Mobile Bottom Navigation */}
      <nav className="lg:hidden fixed bottom-0 inset-x-0 z-30 bg-white/95 dark:bg-slate-900/95 backdrop-blur border-t border-slate-200 dark:border-slate-800 flex justify-around py-1.5">
        {[
            { to: '/dashboard', label: 'Home', icon: LayoutDashboard },
            { to: '/my-learning', label: 'Learning', icon: BookOpen },
            { to: '/quizzes', label: 'Tests', icon: Award },
            { to: '/competitions', label: 'Compete', icon: Swords },
            { to: '/profile', label: 'Profile', icon: User },
        ].map((item) => {
            const Icon = item.icon;
            return (<NavLink key={item.to} to={item.to} className={({ isActive }) => `flex flex-col items-center gap-0.5 px-2 py-1 text-[11px] font-medium ${isActive ? 'text-blue-600 dark:text-sky-400' : 'text-slate-500 dark:text-slate-400'}`}>
              <Icon className="h-4 w-4"/>
              <span>{item.label}</span>
            </NavLink>);
        })}
      </nav>
    </div>);
};

