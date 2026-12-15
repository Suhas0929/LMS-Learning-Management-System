import React, { useState } from 'react';
import { Link, NavLink } from 'react-router-dom';
import { Menu, Moon, Sun, X } from 'lucide-react';
import { BrandLogo } from './BrandLogo';
import { useAuth } from '../context/AuthContext';

export const PublicNavbar = () => {
    const { user, theme, toggleTheme } = useAuth();
    const [open, setOpen] = useState(false);

    const navItems = [
        { to: '/', label: 'Home' },
        { to: '/courses', label: 'Courses' },
        { to: '/leaderboard', label: 'Leaderboards' },
        { to: '/announcements', label: 'Announcements' },
        { to: '/about', label: 'About Us' },
        { to: '/contact', label: 'Contact' },
    ];

    return (<header className="sticky top-0 z-40 bg-white/90 dark:bg-slate-900/90 backdrop-blur border-b border-slate-200 dark:border-slate-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
        <Link to="/">
          <BrandLogo />
        </Link>

        <nav className="hidden lg:flex items-center gap-1">
          {navItems.map((item) => (<NavLink key={item.to} to={item.to} end={item.to === '/'} className={({ isActive }) => `px-3 py-2 rounded-xl text-sm font-medium transition ${isActive
                ? 'bg-blue-50 text-blue-600 dark:bg-blue-950/60 dark:text-sky-400'
                : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'}`}>
              {item.label}
            </NavLink>))}
        </nav>

        <div className="flex items-center gap-2">
          <button onClick={toggleTheme} aria-label="Toggle theme" className="p-2 rounded-xl border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition">
            {theme === 'light' ? <Moon className="h-4 w-4"/> : <Sun className="h-4 w-4 text-amber-400"/>}
          </button>

          {user ? (<Link to={user.role === 'ADMIN' ? '/admin' : '/dashboard'} className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold shadow-sm transition">
              {user.role === 'ADMIN' ? 'Admin Panel' : 'Go to Dashboard'}
            </Link>) : (<div className="hidden sm:flex items-center gap-2">
              <Link to="/login" className="px-4 py-2 rounded-xl text-sm font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition">
                Sign In
              </Link>
              <Link to="/register" className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold shadow-sm transition">
                Start Learning Free
              </Link>
            </div>)}

          <button onClick={() => setOpen(!open)} className="lg:hidden p-2 rounded-xl border border-slate-200 dark:border-slate-700">
            {open ? <X className="h-5 w-5"/> : <Menu className="h-5 w-5"/>}
          </button>
        </div>
      </div>

      {open && (<div className="lg:hidden border-t border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-4 py-3 space-y-1">
          {navItems.map((item) => (<Link key={item.to} to={item.to} onClick={() => setOpen(false)} className="block px-3 py-2 rounded-xl text-sm font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800">
              {item.label}
            </Link>))}
          {!user && (<div className="pt-2 flex gap-2">
              <Link to="/login" onClick={() => setOpen(false)} className="flex-1 text-center py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-sm font-semibold">
                Sign In
              </Link>
              <Link to="/register" onClick={() => setOpen(false)} className="flex-1 text-center py-2 rounded-xl bg-blue-600 text-white text-sm font-semibold">
                Register
              </Link>
            </div>)}
        </div>)}
    </header>);
};

export const Footer = () => {
    return (<footer className="border-t border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 mt-16">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 grid grid-cols-1 md:grid-cols-4 gap-8">
        <div className="md:col-span-2 space-y-3">
          <BrandLogo />
          <p className="text-sm text-slate-500 dark:text-slate-400 max-w-md">
            <strong>LMS – Learning Management System</strong> is a 100% free technical education
            platform helping learners progress from zero knowledge to industry-ready mastery.
          </p>
        </div>
        <div>
          <h4 className="font-semibold text-sm text-slate-900 dark:text-white mb-3">Platform</h4>
          <ul className="space-y-2 text-sm text-slate-500 dark:text-slate-400">
            <li><Link to="/courses" className="hover:text-blue-600">Available Courses</Link></li>
            <li><Link to="/leaderboard" className="hover:text-blue-600">Public Leaderboards</Link></li>
            <li><Link to="/announcements" className="hover:text-blue-600">Announcements</Link></li>
            <li><Link to="/verify-certificate" className="hover:text-blue-600">Verify Certificate</Link></li>
          </ul>
        </div>
        <div>
          <h4 className="font-semibold text-sm text-slate-900 dark:text-white mb-3">Company</h4>
          <ul className="space-y-2 text-sm text-slate-500 dark:text-slate-400">
            <li><Link to="/about" className="hover:text-blue-600">About Us</Link></li>
            <li><Link to="/contact" className="hover:text-blue-600">Contact Support</Link></li>
            <li><Link to="/register" className="hover:text-blue-600">Student Registration</Link></li>
            <li><Link to="/login" className="hover:text-blue-600">Student & Admin Login</Link></li>
          </ul>
        </div>
      </div>
      <div className="border-t border-slate-100 dark:border-slate-800 py-4 text-center text-xs text-slate-500 dark:text-slate-400">
        © {new Date().getFullYear()} LMS – Learning Management System. Learn. Practice. Achieve.
      </div>
    </footer>);
};

