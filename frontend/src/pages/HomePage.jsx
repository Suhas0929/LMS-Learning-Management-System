import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Award, BookOpen, CheckCircle2, Flame, Sparkles, Trophy, Users, Zap, } from 'lucide-react';
import api from '../services/api';
import { Footer, PublicNavbar } from '../components/PublicNavbar';

export const HomePage = () => {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        api
            .get('/public/home/')
            .then((res) => setData(res.data))
            .catch(() => { })
            .finally(() => setLoading(false));
    }, []);

    const stats = data?.stats || {};
    const courses = data?.featured_courses || [];
    const topLearners = data?.top_learners || [];
    const announcements = data?.announcements || [];

    return (<div className="min-h-screen flex flex-col">
      <PublicNavbar />

      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-br from-slate-900 via-blue-950 to-slate-900 text-white py-16 sm:py-24">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_right,rgba(56,189,248,0.18),transparent_45%)]"/>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 relative grid lg:grid-cols-2 gap-12 items-center">
          <div className="space-y-6">
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-blue-500/20 border border-sky-400/30 text-sky-300 text-xs font-semibold">
              <Sparkles className="h-3.5 w-3.5 text-amber-400"/>
              100% Free Gamified Technical Education
            </div>
            <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight leading-tight">
              LMS – Learning Management System
            </h1>
            <p className="text-xl font-semibold text-sky-300">Learn. Practice. Achieve.</p>
            <p className="text-slate-300 text-base sm:text-lg max-w-xl leading-relaxed">
              Start from zero knowledge and progress to industry-level engineering skills with
              structured notes, YouTube video guides, randomized tests, coding competitions, daily
              streaks, and verified PDF certificates—completely free.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link to="/register" className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-blue-600 hover:bg-blue-500 font-semibold text-white shadow-lg shadow-blue-600/30 transition">
                Create Free Student ID
                <ArrowRight className="h-4 w-4"/>
              </Link>
              <Link to="/courses" className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-white/10 hover:bg-white/20 border border-white/15 font-semibold text-white transition">
                Explore Courses
              </Link>
            </div>
          </div>

          {/* Gamified Highlight Card */}
          <div className="bg-white/10 backdrop-blur-md border border-white/15 rounded-3xl p-6 space-y-5 shadow-2xl">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-xs uppercase tracking-wider text-sky-300 font-bold">
                  Platform Live Metrics
                </div>
                <div className="text-lg font-bold">Powered by Oracle Database</div>
              </div>
              <div className="h-11 w-11 rounded-2xl bg-amber-400/20 border border-amber-400/40 flex items-center justify-center">
                <Trophy className="h-5 w-5 text-amber-300"/>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              {[
            { label: 'Free Courses', val: stats.total_courses ?? '—', icon: BookOpen },
            { label: 'Structured Lessons', val: stats.total_lessons ?? '—', icon: CheckCircle2 },
            { label: 'Active Learners', val: stats.total_students ?? '—', icon: Users },
            { label: 'Certificates Issued', val: stats.total_certificates ?? '—', icon: Award },
        ].map((s) => {
            const Icon = s.icon;
            return (<div key={s.label} className="rounded-2xl bg-slate-900/60 border border-white/10 p-4">
                    <Icon className="h-4 w-4 text-sky-400 mb-2"/>
                    <div className="text-2xl font-extrabold">{loading ? '...' : s.val}</div>
                    <div className="text-xs text-slate-300">{s.label}</div>
                  </div>);
        })}
            </div>

            <div className="flex items-center justify-between text-xs text-slate-300 pt-1">
              <span className="flex items-center gap-1.5">
                <Flame className="h-4 w-4 text-amber-400"/> Daily Streak Rewards
              </span>
              <span className="flex items-center gap-1.5">
                <Zap className="h-4 w-4 text-sky-400"/> Verified XP & Badges
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* Featured Courses */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-14 w-full">
        <div className="flex items-end justify-between mb-8">
          <div>
            <h2 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white">
              Structured Career Tracks
            </h2>
            <p className="text-slate-500 dark:text-slate-400 mt-1">
              Beginner → Intermediate → Advanced progression with complete theory notes.
            </p>
          </div>
          <Link to="/courses" className="text-sm font-semibold text-blue-600 hover:underline flex items-center gap-1">
            View all <ArrowRight className="h-4 w-4"/>
          </Link>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {courses.map((c) => (<Link key={c.course_id} to={`/courses/${c.slug}`} className="lms-card lms-card-hover overflow-hidden flex flex-col">
              <img src={c.thumbnail_url || 'https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&w=600&q=80'} alt={c.title} className="h-40 w-full object-cover"/>
              <div className="p-5 flex-1 flex flex-col justify-between space-y-4">
                <div>
                  <div className="flex items-center justify-between text-[11px] font-bold mb-2">
                    <span className="text-blue-600 dark:text-sky-400 uppercase">{c.category_name}</span>
                    <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300">
                      +{c.xp_reward} XP
                    </span>
                  </div>
                  <h3 className="font-bold text-slate-900 dark:text-white line-clamp-2">{c.title}</h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-1.5 line-clamp-2">{c.short_desc}</p>
                </div>
                <div className="flex items-center justify-between text-xs text-slate-500 pt-2 border-t border-slate-100 dark:border-slate-800">
                  <span>{c.difficulty}</span>
                  <span>{c.module_count} Modules • {c.lesson_count} Lessons</span>
                </div>
              </div>
            </Link>))}
        </div>
      </section>

      {/* Top Leaderboard & Announcements */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 pb-8 w-full grid lg:grid-cols-2 gap-8">
        <div className="lms-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-bold text-lg flex items-center gap-2">
              <Trophy className="h-5 w-5 text-amber-500"/> Top LMS Learners
            </h3>
            <Link to="/leaderboard" className="text-xs font-semibold text-blue-600 hover:underline">
              Full Leaderboard
            </Link>
          </div>
          <div className="space-y-3">
            {topLearners.map((u) => (<div key={u.user_id} className="flex items-center justify-between p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                <div className="flex items-center gap-3">
                  <span className="h-7 w-7 rounded-lg bg-blue-600 text-white text-xs font-bold flex items-center justify-center">
                    #{u.global_rank}
                  </span>
                  <div>
                    <div className="text-sm font-semibold">{u.first_name} {u.last_name}</div>
                    <div className="text-[11px] text-slate-500">{u.student_code} • {u.current_streak}d streak</div>
                  </div>
                </div>
                <span className="text-sm font-bold text-amber-600 dark:text-amber-400">{u.total_xp} XP</span>
              </div>))}
          </div>
        </div>

        <div className="lms-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-bold text-lg">Latest Announcements</h3>
            <Link to="/announcements" className="text-xs font-semibold text-blue-600 hover:underline">
              View All
            </Link>
          </div>
          <div className="space-y-3">
            {announcements.map((a) => (<div key={a.announcement_id} className="p-3.5 rounded-xl border border-slate-100 dark:border-slate-800">
                <div className="text-[11px] font-bold uppercase text-blue-600 dark:text-sky-400">{a.category}</div>
                <div className="font-semibold text-sm mt-0.5">{a.title}</div>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">{a.content}</p>
              </div>))}
          </div>
        </div>
      </section>

      <Footer />
    </div>);
};

