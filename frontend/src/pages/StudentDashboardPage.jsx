import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Award, BookOpen, Calendar as CalendarIcon, CheckCircle2, ChevronLeft, ChevronRight, Clock, Code2, Flame, Play, Sparkles, Target, Trophy, X, Zap, } from 'lucide-react';
import { Bar, BarChart, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, } from 'recharts';
import api from '../services/api';
import { DashboardLayout } from '../layouts/DashboardLayout';

export const StudentDashboardPage = () => {
    const now = new Date();
    const [calYear, setCalYear] = useState(now.getFullYear());
    const [calMonth, setCalMonth] = useState(now.getMonth() + 1);
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [lbMode, setLbMode] = useState('global');
    const [courseTab, setCourseTab] = useState('ongoing');

    // Daily Challenge Modal State
    const [chalOpen, setChalOpen] = useState(false);
    const [chalCode, setChalCode] = useState('');
    const [chalOut, setChalOut] = useState(null);
    const [chalBusy, setChalBusy] = useState(false);

    const loadDashboard = (y = calYear, m = calMonth) => {
        setLoading(true);
        api
            .get('/student/dashboard/', { params: { year: y, month: m } })
            .then((res) => {
            setData(res.data);
            if (res.data?.today_challenge?.starter_code && !chalCode) {
                setChalCode(res.data.today_challenge.starter_code);
            }
            setError(null);
        })
            .catch((err) => {
            setError(err.response?.data?.error || 'Could not load dashboard from Oracle Database.');
        })
            .finally(() => setLoading(false));
    };

    useEffect(() => {
        loadDashboard(calYear, calMonth);
    }, [calYear, calMonth]);

    const runChallenge = async (submit) => {
        setChalBusy(true);
        try {
            const res = await api.post('/student/daily-challenge/run/', {
                code: chalCode,
                submit,
                time_taken_sec: 90,
            });
            setChalOut(res.data);
            if (submit && res.data.passed) {
                loadDashboard(calYear, calMonth);
            }
        }
        catch (err) {
            setChalOut({ stderr: err.response?.data?.error || 'Execution error' });
        }
        finally {
            setChalBusy(false);
        }
    };

    const student = data?.student || {};
    const ongoing = data?.ongoing_courses || [];
    const completed = data?.completed_courses || [];
    const challenge = data?.today_challenge;
    const eff = data?.efficiency || {};
    const leaderboard = data?.leaderboards?.[lbMode] || [];

    // Calendar calculation
    const completedDateSet = new Set((data?.calendar?.completed_dates || []).map((d) => d.act_date));
    const firstWeekday = new Date(calYear, calMonth - 1, 1).getDay();
    const daysInMonth = new Date(calYear, calMonth, 0).getDate();
    const todayStr = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
    const monthLabel = new Date(calYear, calMonth - 1, 1).toLocaleString('en-US', {
        month: 'long',
        year: 'numeric',
    });

    const shiftMonth = (delta) => {
        const dt = new Date(calYear, calMonth - 1 + delta, 1);
        setCalYear(dt.getFullYear());
        setCalMonth(dt.getMonth() + 1);
    };

    const effPct = Number(eff.efficiency_percentage || 0);
    const gaugeData = [
        { name: 'Efficiency', value: effPct },
        { name: 'Remaining', value: Math.max(0, 100 - effPct) },
    ];

    return (<DashboardLayout>
      {error && (<div className="mb-4 p-4 rounded-2xl bg-red-50 dark:bg-red-950/40 border border-red-200 text-red-700 dark:text-red-300 text-sm">
          {error}
        </div>)}

      {loading && !data ? (<div className="grid xl:grid-cols-12 gap-6">
          <div className="xl:col-span-8 space-y-6">
            <div className="lms-card h-36 animate-pulse"/>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              {[1, 2, 3, 4].map((i) => (<div key={i} className="lms-card h-28 animate-pulse"/>))}
            </div>
            <div className="lms-card h-64 animate-pulse"/>
          </div>
          <div className="xl:col-span-4 space-y-6">
            <div className="lms-card h-72 animate-pulse"/>
            <div className="lms-card h-80 animate-pulse"/>
          </div>
        </div>) : (<div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
          {/* CENTER COLUMN */}
          <div className="xl:col-span-8 space-y-6">
            {/* Welcome Banner */}
            <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-blue-600 via-blue-700 to-slate-900 text-white p-6 sm:p-7 shadow-lg shadow-blue-600/15">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-5 relative z-10">
                <div className="space-y-2">
                  <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/15 text-xs font-semibold text-amber-200">
                    <Flame className="h-3.5 w-3.5 text-amber-400"/>
                    {student.current_streak || 0}-Day Learning Streak
                  </div>
                  <h1 className="text-2xl sm:text-3xl font-extrabold">
                    Welcome back, {student.first_name || 'Learner'}!
                  </h1>
                  <p className="text-sm text-blue-100 max-w-lg">
                    Consistency beats intensity. Complete a lesson, quiz, or daily coding challenge
                    today to keep your streak alive!
                  </p>
                </div>

                {/* Friendly Mascot Illustration */}
                <div className="shrink-0 flex items-center justify-center">
                  <div className="h-24 w-24 rounded-3xl bg-white/15 backdrop-blur border border-white/20 flex items-center justify-center shadow-inner">
                    <svg viewBox="0 0 80 80" className="h-16 w-16">
                      <circle cx="40" cy="42" r="24" fill="#38BDF8"/>
                      <circle cx="32" cy="38" r="4" fill="#0F172A"/>
                      <circle cx="48" cy="38" r="4" fill="#0F172A"/>
                      <path d="M31 49 Q40 57 49 49" stroke="#0F172A" strokeWidth="3" fill="none" strokeLinecap="round"/>
                      <polygon points="40,8 58,20 40,26 22,20" fill="#F59E0B"/>
                      <rect x="38" y="20" width="4" height="6" fill="#0F172A"/>
                    </svg>
                  </div>
                </div>
              </div>
            </div>

            {/* 4 Statistics Cards */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              {[
                {
                    label: 'Total XP Earned',
                    value: `${student.total_xp || 0}`,
                    sub: 'Verified Points',
                    icon: Zap,
                    accent: 'bg-amber-100 text-amber-600 dark:bg-amber-900/40 dark:text-amber-300',
                },
                {
                    label: 'Current Level',
                    value: `Lvl ${student.current_level || 1}`,
                    sub: `${500 - ((student.total_xp || 0) % 500)} XP to next`,
                    icon: Award,
                    accent: 'bg-blue-100 text-blue-600 dark:bg-blue-900/40 dark:text-sky-300',
                },
                {
                    label: 'Daily Streak',
                    value: `${student.current_streak || 0} Days`,
                    sub: `Best: ${student.longest_streak || 0}d`,
                    icon: Flame,
                    accent: 'bg-orange-100 text-orange-600 dark:bg-orange-900/40 dark:text-orange-300',
                },
                {
                    label: 'Global Rank',
                    value: student.global_rank ? `#${student.global_rank}` : '—',
                    sub: 'Worldwide LMS',
                    icon: Trophy,
                    accent: 'bg-emerald-100 text-emerald-600 dark:bg-emerald-900/40 dark:text-emerald-300',
                },
            ].map((stat) => {
                const Icon = stat.icon;
                return (<div key={stat.label} className="lms-card lms-card-hover p-4 space-y-2.5">
                    <div className={`h-10 w-10 rounded-xl flex items-center justify-center ${stat.accent}`}>
                      <Icon className="h-5 w-5"/>
                    </div>
                    <div>
                      <div className="text-2xl font-extrabold text-slate-900 dark:text-white">
                        {stat.value}
                      </div>
                      <div className="text-xs font-semibold text-slate-600 dark:text-slate-300">
                        {stat.label}
                      </div>
                      <div className="text-[11px] text-slate-400">{stat.sub}</div>
                    </div>
                  </div>);
            })}
            </div>

            {/* Course Progress Card */}
            <div className="lms-card p-5 sm:p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="text-lg font-bold flex items-center gap-2">
                    <BookOpen className="h-5 w-5 text-blue-600"/> Course Progress
                  </h2>
                  <p className="text-xs text-slate-500">
                    Up to 5 ongoing courses • Completed courses stay archived here.
                  </p>
                </div>
                <div className="flex gap-1 bg-slate-100 dark:bg-slate-800 p-1 rounded-xl">
                  <button onClick={() => setCourseTab('ongoing')} className={`px-3 py-1 rounded-lg text-xs font-semibold ${courseTab === 'ongoing' ? 'bg-white dark:bg-slate-700 shadow-sm text-blue-600 dark:text-white' : 'text-slate-500'}`}>
                    Ongoing ({ongoing.length}/5)
                  </button>
                  <button onClick={() => setCourseTab('completed')} className={`px-3 py-1 rounded-lg text-xs font-semibold ${courseTab === 'completed' ? 'bg-white dark:bg-slate-700 shadow-sm text-green-600 dark:text-white' : 'text-slate-500'}`}>
                    Completed ({completed.length})
                  </button>
                </div>
              </div>

              {(courseTab === 'ongoing' ? ongoing : completed).length === 0 ? (<div className="p-6 rounded-2xl bg-slate-50 dark:bg-slate-800/50 text-center space-y-3">
                  <p className="text-sm text-slate-500">
                    {courseTab === 'ongoing'
                    ? 'You have no ongoing courses yet. Enroll in a free course to begin!'
                    : 'Complete 100% of a course to unlock your certificate here.'}
                  </p>
                  <Link to="/courses" className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-blue-600 text-white text-xs font-semibold">
                    Browse Courses
                  </Link>
                </div>) : (<div className="space-y-4">
                  {(courseTab === 'ongoing' ? ongoing : completed).map((c) => (<div key={c.enrollment_id} className="p-4 rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-800/40 flex flex-col sm:flex-row gap-4 items-center">
                      <img src={c.thumbnail_url || 'https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&w=400&q=80'} alt={c.course_title} className="h-24 w-full sm:w-36 rounded-xl object-cover shrink-0"/>
                      <div className="flex-1 min-w-0 w-full space-y-2">
                        <div className="flex items-center justify-between gap-2">
                          <h3 className="font-bold text-base truncate">{c.course_title}</h3>
                          <span className="px-2.5 py-0.5 rounded-full bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300 text-[11px] font-bold shrink-0">
                            +{c.xp_reward} XP
                          </span>
                        </div>
                        <div className="text-xs text-slate-500 dark:text-slate-400">
                          Current Module: <strong className="text-slate-700 dark:text-slate-200">{c.current_module_title || 'Module 1'}</strong> • {c.completed_lessons}/{c.total_lessons} Lessons
                        </div>
                        <div className="flex items-center gap-3">
                          <div className="flex-1 h-2.5 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
                            <div className="h-full rounded-full bg-gradient-to-r from-blue-600 to-sky-400 transition-all duration-500" style={{ width: `${Math.min(100, Number(c.progress_pct || 0))}%` }}/>
                          </div>
                          <span className="text-xs font-bold text-blue-600 dark:text-sky-400 w-12 text-right">
                            {Math.round(Number(c.progress_pct || 0))}%
                          </span>
                        </div>
                      </div>
                      <Link to={`/learn/${c.course_id}`} className="w-full sm:w-auto inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold shrink-0 transition">
                        <Play className="h-3.5 w-3.5"/>
                        {c.status === 'COMPLETED' ? 'Review' : 'Continue'}
                      </Link>
                    </div>))}
                </div>)}
            </div>

            {/* Today's Challenge & Learning Efficiency Grid */}
            <div className="grid md:grid-cols-2 gap-6">
              {/* Today's Challenge */}
              <div className="lms-card p-6 flex flex-col justify-between space-y-4 border-t-4 border-t-amber-500">
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300 text-[11px] font-bold">
                      <Code2 className="h-3.5 w-3.5"/> Today's Coding Challenge
                    </span>
                    <span className="text-xs font-bold text-green-600">
                      +{challenge?.xp_reward || 100} XP
                    </span>
                  </div>
                  <h3 className="text-lg font-extrabold">
                    {challenge?.title || 'Daily Coding Practice'}
                  </h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-3">
                    {challenge?.description || 'Complete a daily coding problem to protect your streak.'}
                  </p>
                </div>

                <div className="space-y-3 pt-2 border-t border-slate-100 dark:border-slate-800">
                  <div className="flex items-center justify-between text-xs text-slate-500">
                    <span className="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 font-semibold">
                      {challenge?.difficulty || 'MEDIUM'}
                    </span>
                    <span className="flex items-center gap-1">
                      <Clock className="h-3.5 w-3.5"/> {challenge?.time_limit_min || 15} min limit
                    </span>
                  </div>
                  <button disabled={!challenge} onClick={() => {
                setChalCode(challenge?.starter_code || '');
                setChalOut(null);
                setChalOpen(true);
            }} className={`w-full py-2.5 rounded-xl text-xs font-bold flex items-center justify-center gap-2 transition ${challenge?.is_completed
                ? 'bg-green-600 text-white'
                : 'bg-amber-500 hover:bg-amber-600 text-white'}`}>
                    {challenge?.is_completed ? (<>
                        <CheckCircle2 className="h-4 w-4"/> Completed Today (Replay)
                      </>) : (<>
                        <Sparkles className="h-4 w-4"/> Start Challenge
                      </>)}
                  </button>
                </div>
              </div>

              {/* Learning Efficiency */}
              <div className="lms-card p-6 space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-lg font-bold flex items-center gap-2">
                    <Target className="h-5 w-5 text-blue-600"/> Learning Efficiency
                  </h3>
                  <span className="text-sm font-extrabold text-blue-600 dark:text-sky-400">
                    {effPct}%
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-3 items-center">
                  <div className="h-32 relative">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie data={gaugeData} innerRadius={38} outerRadius={52} startAngle={90} endAngle={-270} dataKey="value" stroke="none">
                          <Cell fill="#2563EB"/>
                          <Cell fill="#E2E8F0"/>
                        </Pie>
                      </PieChart>
                    </ResponsiveContainer>
                    <div className="absolute inset-0 flex items-center justify-center flex-col pointer-events-none">
                      <span className="text-lg font-extrabold">{effPct}%</span>
                      <span className="text-[10px] text-slate-400">Score</span>
                    </div>
                  </div>

                  <div className="space-y-2 text-xs">
                    <div className="flex justify-between">
                      <span className="text-slate-500">Quiz Accuracy</span>
                      <span className="font-bold">{eff.quiz_accuracy || 0}%</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">Active Days (30d)</span>
                      <span className="font-bold">{eff.active_learning_days || 0}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">Pending Tasks</span>
                      <span className="font-bold text-amber-600">{eff.incomplete_assignments || 0}</span>
                    </div>
                  </div>
                </div>

                {/* Weekly XP Mini Bar Report */}
                <div className="pt-2 border-t border-slate-100 dark:border-slate-800">
                  <div className="text-[11px] font-semibold text-slate-400 mb-1">Weekly XP Report</div>
                  <div className="h-20">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={eff.weekly_report || []}>
                        <XAxis dataKey="day_label" tick={{ fontSize: 10 }} axisLine={false} tickLine={false}/>
                        <Tooltip />
                        <Bar dataKey="xp_earned" fill="#38BDF8" radius={[6, 6, 0, 0]}/>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>
            </div>

            {/* Smart Learning & Developer Training Integrated Hub */}
            <div className="lms-card p-6 space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-lg font-extrabold flex items-center gap-2">
                  <Sparkles className="h-5 w-5 text-blue-600"/> Smart Learning & Developer Training Hub
                </h2>
                <Link to="/smart-learning" className="text-xs font-bold text-blue-600 dark:text-sky-400 hover:underline">
                  Open Full AI Center →
                </Link>
              </div>

              <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4 text-xs">
                {/* My Learning Roadmap */}
                <Link to="/smart-learning?tab=roadmap" className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-800 hover:border-blue-500 transition space-y-2">
                  <div className="font-bold text-blue-600 dark:text-sky-400 uppercase text-[10px]">My Learning Roadmap</div>
                  <div className="font-bold text-sm truncate">
                    {data?.smart_summary?.roadmap?.career_goal || 'Set Career Goal'}
                  </div>
                  <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
                    <div className="h-full bg-blue-600" style={{ width: `${Math.min(100, Number(data?.smart_summary?.roadmap?.completion_pct || 0))}%` }}/>
                  </div>
                  <div className="text-slate-500">
                    {data?.smart_summary?.roadmap ? `${Math.round(data.smart_summary.roadmap.completion_pct)}% Complete` : 'Take initial assessment'}
                  </div>
                </Link>

                {/* Skill Gap Overview */}
                <Link to="/smart-learning?tab=skills" className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-800 hover:border-blue-500 transition space-y-2">
                  <div className="font-bold text-amber-600 uppercase text-[10px]">Skill Gap Overview</div>
                  {(data?.smart_summary?.skill_gaps || []).length === 0 ? (<div className="text-slate-500">Run skill gap analyzer to spot priority skills.</div>) : (data.smart_summary.skill_gaps.slice(0, 2).map((sg) => (<div key={sg.skill_name} className="flex justify-between">
                        <span className="font-semibold truncate">{sg.skill_name}</span>
                        <span className="text-slate-500">{sg.current_score}/{sg.target_score}</span>
                      </div>)))}
                </Link>

                {/* Revision Schedule */}
                <Link to="/smart-learning?tab=revision" className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-800 hover:border-blue-500 transition space-y-2">
                  <div className="font-bold text-rose-600 uppercase text-[10px]">Revision Schedule</div>
                  <div className="font-extrabold text-lg">
                    {data?.smart_summary?.revision?.due_count || 0} Due
                  </div>
                  <div className="text-slate-500 truncate">
                    {data?.smart_summary?.revision?.top_topic ? `Priority: ${data.smart_summary.revision.top_topic}` : 'Spaced repetition active'}
                  </div>
                </Link>

                {/* Project Progress */}
                <Link to="/projects" className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-800 hover:border-blue-500 transition space-y-1.5">
                  <div className="font-bold text-emerald-600 uppercase text-[10px]">Project Progress</div>
                  <div className="font-extrabold text-sm">
                    {data?.smart_summary?.project_progress?.evaluated_projects || 0} / {data?.smart_summary?.project_progress?.total_projects || 0} Portfolio Projects
                  </div>
                  <div className="text-slate-500">Build & evaluate real-world capstones</div>
                </Link>

                {/* Upcoming Competitions */}
                <Link to="/competitions" className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-800 hover:border-blue-500 transition space-y-1.5">
                  <div className="font-bold text-purple-600 uppercase text-[10px]">Upcoming Competitions</div>
                  <div className="font-bold text-sm truncate">
                    {data?.smart_summary?.upcoming_competitions?.[0]?.title || 'Live Coding Contests'}
                  </div>
                  <div className="text-slate-500">
                    {data?.smart_summary?.upcoming_competitions?.length || 0} active contests available
                  </div>
                </Link>

                {/* Interview Preparation */}
                <Link to="/interviews" className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-800 hover:border-blue-500 transition space-y-1.5">
                  <div className="font-bold text-sky-600 uppercase text-[10px]">Interview Preparation</div>
                  <div className="font-bold text-sm truncate">
                    {data?.smart_summary?.latest_interview
                ? `Last Score: ${data.smart_summary.latest_interview.overall_score}%`
                : 'Start Mock Interview'}
                  </div>
                  <div className="text-slate-500">Timed Q&A, Coding & Voice Simulator</div>
                </Link>
              </div>

              {(data?.smart_summary?.recommended_courses || []).length > 0 && (<div className="pt-3 border-t border-slate-100 dark:border-slate-800 space-y-2">
                  <div className="text-xs font-bold text-slate-500">Recommended Free Courses</div>
                  <div className="grid sm:grid-cols-3 gap-3">
                    {data.smart_summary.recommended_courses.map((rc) => (<Link key={rc.course_id} to={`/courses/${rc.slug}`} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 hover:border-blue-500 text-xs flex items-center justify-between gap-2">
                        <div className="min-w-0">
                          <div className="font-bold truncate">{rc.title}</div>
                          <div className="text-[10px] text-slate-400">{rc.difficulty} • +{rc.xp_reward} XP</div>
                        </div>
                        <span className="text-blue-600 font-bold shrink-0">Free →</span>
                      </Link>))}
                  </div>
                </div>)}
            </div>
          </div>

          {/* RIGHT SIDEBAR */}
          <div className="xl:col-span-4 space-y-6">
            {/* Monthly Activity Calendar */}
            <div className="lms-card p-5 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-base flex items-center gap-2">
                  <CalendarIcon className="h-4 w-4 text-blue-600"/> Activity Calendar
                </h3>
                <div className="flex items-center gap-1">
                  <button onClick={() => shiftMonth(-1)} className="p-1 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800">
                    <ChevronLeft className="h-4 w-4"/>
                  </button>
                  <span className="text-xs font-semibold px-1">{monthLabel}</span>
                  <button onClick={() => shiftMonth(1)} className="p-1 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800">
                    <ChevronRight className="h-4 w-4"/>
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-7 gap-1.5 text-center text-[11px] font-semibold text-slate-400">
                {['S', 'M', 'T', 'W', 'T', 'F', 'S'].map((d, idx) => (<div key={idx}>{d}</div>))}
              </div>

              <div className="grid grid-cols-7 gap-1.5 text-center text-xs">
                {Array.from({ length: firstWeekday }).map((_, i) => (<div key={`empty-${i}`}/>))}
                {Array.from({ length: daysInMonth }).map((_, idx) => {
                const dayNum = idx + 1;
                const iso = `${calYear}-${String(calMonth).padStart(2, '0')}-${String(dayNum).padStart(2, '0')}`;
                const isToday = iso === todayStr;
                const isDone = completedDateSet.has(iso);
                const isPastMissed = iso < todayStr && !isDone;

                return (<div key={iso} title={isDone ? 'Activity Completed' : isPastMissed ? 'Missed Day' : 'Upcoming'} className={`h-8 rounded-lg flex items-center justify-center font-semibold transition ${isDone
                        ? 'bg-green-500 text-white shadow-sm'
                        : isToday
                            ? 'bg-blue-600 text-white ring-2 ring-sky-300'
                            : isPastMissed
                                ? 'bg-rose-50 text-rose-500 dark:bg-rose-950/30 dark:text-rose-400'
                                : 'bg-slate-50 dark:bg-slate-800/60 text-slate-500'}`}>
                      {dayNum}
                    </div>);
            })}
              </div>

              <div className="grid grid-cols-2 gap-2 pt-2 border-t border-slate-100 dark:border-slate-800 text-xs">
                <div className="p-2.5 rounded-xl bg-amber-50 dark:bg-amber-950/30 flex items-center justify-between">
                  <span className="text-slate-600 dark:text-slate-300">Current</span>
                  <strong className="text-amber-600">{student.current_streak || 0}d 🔥</strong>
                </div>
                <div className="p-2.5 rounded-xl bg-blue-50 dark:bg-blue-950/30 flex items-center justify-between">
                  <span className="text-slate-600 dark:text-slate-300">Longest</span>
                  <strong className="text-blue-600">{student.longest_streak || 0}d 🏆</strong>
                </div>
              </div>
            </div>

            {/* Leaderboard Card */}
            <div className="lms-card p-5 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-base flex items-center gap-2">
                  <Trophy className="h-4 w-4 text-amber-500"/> Leaderboard
                </h3>
                <div className="flex bg-slate-100 dark:bg-slate-800 p-0.5 rounded-lg text-[11px] font-semibold">
                  <button onClick={() => setLbMode('global')} className={`px-2.5 py-1 rounded-md ${lbMode === 'global' ? 'bg-white dark:bg-slate-700 shadow-sm text-blue-600 dark:text-white' : 'text-slate-500'}`}>
                    Global
                  </button>
                  <button onClick={() => setLbMode('weekly')} className={`px-2.5 py-1 rounded-md ${lbMode === 'weekly' ? 'bg-white dark:bg-slate-700 shadow-sm text-blue-600 dark:text-white' : 'text-slate-500'}`}>
                    Weekly
                  </button>
                </div>
              </div>

              <div className="space-y-2.5">
                {leaderboard.map((row) => {
                const isMe = row.user_id === student.user_id;
                return (<div key={row.user_id} className={`flex items-center justify-between p-2.5 rounded-xl border transition ${isMe
                        ? 'bg-blue-50 border-blue-300 dark:bg-blue-950/50 dark:border-blue-700'
                        : 'border-slate-100 dark:border-slate-800'}`}>
                      <div className="flex items-center gap-2.5 min-w-0">
                        <span className={`h-6 w-6 rounded-lg text-[11px] font-extrabold flex items-center justify-center shrink-0 ${row.rank_pos === 1
                        ? 'bg-amber-400 text-slate-900'
                        : row.rank_pos === 2
                            ? 'bg-slate-300 text-slate-900'
                            : row.rank_pos === 3
                                ? 'bg-orange-300 text-slate-900'
                                : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300'}`}>
                          {row.rank_pos}
                        </span>
                        <div className="h-8 w-8 rounded-full bg-gradient-to-br from-blue-600 to-sky-400 text-white text-xs font-bold flex items-center justify-center shrink-0">
                          {row.first_name?.[0]}
                        </div>
                        <div className="min-w-0">
                          <Link to={isMe ? '/profile' : `/u/${row.student_code}`} className="text-xs font-bold truncate block hover:text-blue-600">
                            {row.first_name} {row.last_name} {isMe && '(You)'}
                          </Link>
                          <div className="text-[10px] text-slate-400">{row.current_streak}d streak</div>
                        </div>
                      </div>
                      <span className="text-xs font-extrabold text-amber-600 dark:text-amber-400 shrink-0">
                        {row.xp_points} XP
                      </span>
                    </div>);
            })}
              </div>
            </div>
          </div>
        </div>)}

      {/* Daily Coding Challenge Modal */}
      {chalOpen && challenge && (<div className="fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="lms-card max-w-2xl w-full p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <span className="text-[11px] font-bold uppercase text-amber-600">
                  Daily Coding Game • +{challenge.xp_reward} XP
                </span>
                <h2 className="text-xl font-extrabold">{challenge.title}</h2>
              </div>
              <button onClick={() => setChalOpen(false)} className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800">
                <X className="h-5 w-5"/>
              </button>
            </div>
            <p className="text-sm text-slate-600 dark:text-slate-300">{challenge.description}</p>
            {challenge.hint_text && (<div className="text-xs p-2.5 rounded-xl bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-sky-300">
                Hint: {challenge.hint_text}
              </div>)}
            <textarea rows={7} value={chalCode} onChange={(e) => setChalCode(e.target.value)} className="w-full font-mono text-xs p-3.5 rounded-xl bg-slate-900 text-sky-200 border border-slate-700 focus:outline-none"/>
            {chalOut && (<div className={`p-3 rounded-xl text-xs font-mono ${chalOut.passed ? 'bg-green-50 text-green-800 border border-green-200' : 'bg-slate-100 dark:bg-slate-800'}`}>
                {chalOut.stderr ? (<div className="text-red-600">Error: {chalOut.stderr}</div>) : (<div>Output: {chalOut.stdout || '(no output)'}</div>)}
                {chalOut.passed && (<div className="font-sans font-bold text-green-700 mt-1">
                    Passed! {chalOut.xp_gained ? `+${chalOut.xp_gained} XP awarded & streak updated!` : 'Verified!'}
                  </div>)}
              </div>)}
            <div className="flex justify-end gap-2">
              <button disabled={chalBusy} onClick={() => runChallenge(false)} className="px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold">
                Run in Sandbox
              </button>
              <button disabled={chalBusy} onClick={() => runChallenge(true)} className="px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold">
                {chalBusy ? 'Evaluating...' : 'Submit Solution'}
              </button>
            </div>
          </div>
        </div>)}
    </DashboardLayout>);
};

