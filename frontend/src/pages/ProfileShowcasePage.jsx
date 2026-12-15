import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { Award, BookOpen, Briefcase, Check, Code2, Copy, Download, Edit3, ExternalLink, FileText, Flame, FolderGit2, Github, Globe, GraduationCap, Linkedin, Lock, MapPin, Shield, Sparkles, Terminal, Trophy, UserPlus, Users, X, Zap, } from 'lucide-react';
import { Cell, Pie, PieChart, ResponsiveContainer } from 'recharts';
import api, { downloadCertificatePdf, safeHref } from '../services/api';
import { DashboardLayout } from '../layouts/DashboardLayout';

const SHAREABLE_FIELD_OPTIONS = [
    { key: 'ABOUT_BIO', label: 'About Bio' },
    { key: 'CITY', label: 'City / Location' },
    { key: 'EDUCATION', label: 'Education' },
    { key: 'EXPERIENCE', label: 'Experience' },
    { key: 'SKILLS_JSON', label: 'Skills' },
    { key: 'PROJECTS_JSON', label: 'Projects' },
    { key: 'GITHUB_URL', label: 'GitHub' },
    { key: 'LEETCODE_URL', label: 'LeetCode' },
    { key: 'HACKERRANK_URL', label: 'HackerRank' },
    { key: 'LINKEDIN_URL', label: 'LinkedIn' },
    { key: 'PORTFOLIO_URL', label: 'Portfolio' },
    { key: 'EMAIL', label: 'Email Address' },
];

const ProfileShowcaseView = ({ profile, stats, difficultyBreakdown, heatmap, badges, recentActivity, certificates, portfolioProjects = [], isOwn, visibility, isFriend, onOpenEdit, onAddFriend, friendFeedback, }) => {
    const [copied, setCopied] = useState(false);

    const initials = `${profile?.first_name?.[0] || 'L'}${profile?.last_name?.[0] || 'M'}`.toUpperCase();
    const skills = String(profile?.skills_json || '')
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);

    const projects = String(profile?.projects_json || '')
        .split(/\n|;/)
        .map((s) => s.trim())
        .filter(Boolean);

    // Build 16-week (112-day) activity grid
    const activityMap = new Map();
    (heatmap || []).forEach((h) => {
        activityMap.set(h.act_date, { xp: Number(h.xp_earned || 0), type: h.activity_type });
    });

    const today = new Date();
    const days112 = [];
    for (let i = 111; i >= 0; i--) {
        const dt = new Date(today);
        dt.setDate(today.getDate() - i);
        const iso = `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, '0')}-${String(dt.getDate()).padStart(2, '0')}`;
        const found = activityMap.get(iso);
        days112.push({ date: iso, xp: found?.xp || 0, type: found?.type || '' });
    }

    // LeetCode-style difficulty counts
    const diffMap = {
        EASY: { solved: 0, total: 0 },
        MEDIUM: { solved: 0, total: 0 },
        HARD: { solved: 0, total: 0 },
    };
    (difficultyBreakdown || []).forEach((r) => {
        const d = String(r.difficulty || '').toUpperCase();
        if (diffMap[d]) {
            diffMap[d] = { solved: Number(r.solved_cnt || 0), total: Number(r.total_cnt || 0) };
        }
    });
    const totalSolved = diffMap.EASY.solved + diffMap.MEDIUM.solved + diffMap.HARD.solved;
    const totalQuestions = Math.max(1, diffMap.EASY.total + diffMap.MEDIUM.total + diffMap.HARD.total);
    const solvedDonut = [
        { name: 'Easy', value: Math.max(0.01, diffMap.EASY.solved), color: '#16A34A' },
        { name: 'Medium', value: Math.max(0.01, diffMap.MEDIUM.solved), color: '#F59E0B' },
        { name: 'Hard', value: Math.max(0.01, diffMap.HARD.solved), color: '#DC2626' },
        { name: 'Remaining', value: Math.max(0.1, totalQuestions - totalSolved), color: '#E2E8F0' },
    ];

    const externalLinks = [
        { label: 'GitHub', url: profile?.github_url, icon: Github, badge: 'bg-slate-900 text-white dark:bg-slate-700' },
        { label: 'LeetCode', url: profile?.leetcode_url, icon: Code2, badge: 'bg-amber-500 text-white' },
        { label: 'HackerRank', url: profile?.hackerrank_url, icon: Terminal, badge: 'bg-emerald-600 text-white' },
        { label: 'LinkedIn', url: profile?.linkedin_url, icon: Linkedin, badge: 'bg-blue-700 text-white' },
        { label: 'Portfolio', url: profile?.portfolio_url, icon: Globe, badge: 'bg-sky-500 text-white' },
        { label: 'Resume', url: profile?.resume_url, icon: FileText, badge: 'bg-indigo-600 text-white' },
    ].filter((item) => Boolean(item.url));

    const copyProfileUrl = () => {
        const url = `${window.location.origin}/u/${profile?.student_code}`;
        navigator.clipboard.writeText(url).catch(() => { });
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };

    return (<div className="max-w-6xl mx-auto space-y-6">
      {/* LINKEDIN-STYLE COVER + PROFILE HEADER CARD */}
      <div className="lms-card overflow-hidden">
        <div className="h-36 sm:h-44 bg-gradient-to-r from-slate-900 via-blue-700 to-sky-500 relative">
          <div className="absolute inset-0 opacity-20 bg-[radial-gradient(#ffffff_1px,transparent_1px)] [background-size:18px_18px]"/>
          <div className="absolute top-4 right-4 flex items-center gap-2">
            <span className="px-3 py-1 rounded-full bg-black/35 backdrop-blur text-white text-xs font-semibold flex items-center gap-1.5">
              <Shield className="h-3.5 w-3.5 text-sky-300"/>
              {isOwn ? `Visibility: ${profile?.profile_vis || 'PRIVATE'}` : visibility || 'PUBLIC'}
            </span>
          </div>
        </div>

        <div className="px-6 pb-6">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 -mt-14 relative z-10">
            <div className="flex flex-col sm:flex-row sm:items-end gap-4">
              {profile?.avatar_url ? (<img src={profile.avatar_url} alt={profile.first_name} className="h-28 w-28 rounded-2xl object-cover border-4 border-white dark:border-slate-900 shadow-lg bg-white"/>) : (<div className="h-28 w-28 rounded-2xl bg-gradient-to-br from-blue-600 to-sky-400 text-white text-3xl font-extrabold flex items-center justify-center border-4 border-white dark:border-slate-900 shadow-lg">
                  {initials}
                </div>)}

              <div className="space-y-1 pt-2 sm:pt-0">
                <div className="flex flex-wrap items-center gap-2">
                  <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white">
                    {profile?.first_name} {profile?.last_name}
                  </h1>
                  <span className="px-2.5 py-0.5 rounded-full bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-sky-300 text-xs font-bold">
                    Level {profile?.current_level || 1}
                  </span>
                  {stats?.global_rank && (<span className="px-2.5 py-0.5 rounded-full bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300 text-xs font-bold">
                      Rank #{stats.global_rank}
                    </span>)}
                </div>

                <div className="text-sm text-slate-600 dark:text-slate-300 font-medium">
                  {profile?.education || 'LMS Technical Learner'} • <span className="font-mono text-xs text-blue-600 dark:text-sky-400">{profile?.student_code}</span>
                </div>

                <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500 dark:text-slate-400 pt-0.5">
                  {profile?.city && (<span className="flex items-center gap-1">
                      <MapPin className="h-3.5 w-3.5"/> {profile.city}
                    </span>)}
                  <span className="flex items-center gap-1">
                    <Users className="h-3.5 w-3.5 text-blue-600"/> {stats?.friends_count || 0} Connections
                  </span>
                  <span className="flex items-center gap-1">
                    <Zap className="h-3.5 w-3.5 text-amber-500"/> {profile?.total_xp || 0} Total XP
                  </span>
                </div>
              </div>
            </div>

            {/* Action Buttons */}
            <div className="flex flex-wrap gap-2">
              {isOwn ? (<>
                  <button onClick={() => onOpenEdit?.('details')} className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold flex items-center gap-1.5 shadow-sm transition">
                    <Edit3 className="h-3.5 w-3.5"/> Edit Profile
                  </button>
                  <button onClick={() => onOpenEdit?.('privacy')} className="px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold hover:bg-slate-50 dark:hover:bg-slate-800 flex items-center gap-1.5 transition">
                    <Shield className="h-3.5 w-3.5 text-blue-600"/> Privacy
                  </button>
                  <button onClick={copyProfileUrl} className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold hover:bg-slate-50 dark:hover:bg-slate-800 flex items-center gap-1.5 transition">
                    {copied ? <Check className="h-3.5 w-3.5 text-green-600"/> : <Copy className="h-3.5 w-3.5"/>}
                    {copied ? 'Link Copied' : 'Share Profile'}
                  </button>
                </>) : (<>
                  {isFriend ? (<span className="px-4 py-2 rounded-xl bg-green-100 text-green-700 dark:bg-green-950 dark:text-green-300 text-xs font-bold flex items-center gap-1.5">
                      <Check className="h-3.5 w-3.5"/> Connected
                    </span>) : (<button onClick={onAddFriend} className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold flex items-center gap-1.5">
                      <UserPlus className="h-3.5 w-3.5"/> Connect
                    </button>)}
                </>)}
            </div>
          </div>
          {friendFeedback && (<div className="mt-3 text-xs font-semibold text-blue-600">{friendFeedback}</div>)}
        </div>
      </div>

      {/* MAIN TWO-COLUMN LINKEDIN + LEETCODE GRID */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* LEFT COLUMN: LEETCODE STATS, LINKS, SKILLS */}
        <aside className="lg:col-span-4 space-y-6">
          {/* LeetCode-style Problem Mastery Card */}
          <div className="lms-card p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-bold text-sm flex items-center gap-2">
                <Code2 className="h-4 w-4 text-amber-500"/> Problem & Quiz Mastery
              </h2>
              <span className="text-xs font-bold text-blue-600 dark:text-sky-400">
                {stats?.quiz_accuracy || 0}% Accuracy
              </span>
            </div>

            <div className="grid grid-cols-2 gap-3 items-center">
              <div className="h-32 relative">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={solvedDonut} innerRadius={36} outerRadius={50} dataKey="value" stroke="none">
                      {solvedDonut.map((entry, idx) => (<Cell key={idx} fill={entry.color}/>))}
                    </Pie>
                  </PieChart>
                </ResponsiveContainer>
                <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
                  <span className="text-lg font-extrabold">{totalSolved}</span>
                  <span className="text-[10px] text-slate-400">/ {totalQuestions} Solved</span>
                </div>
              </div>

              <div className="space-y-2.5 text-xs">
                {[
            { label: 'Easy', key: 'EASY', bar: 'bg-green-500', text: 'text-green-600' },
            { label: 'Medium', key: 'MEDIUM', bar: 'bg-amber-500', text: 'text-amber-600' },
            { label: 'Hard', key: 'HARD', bar: 'bg-red-500', text: 'text-red-600' },
        ].map((tier) => {
            const d = diffMap[tier.key];
            const pct = d.total > 0 ? Math.round((d.solved / d.total) * 100) : 0;
            return (<div key={tier.key} className="space-y-1">
                      <div className="flex justify-between font-semibold">
                        <span className={tier.text}>{tier.label}</span>
                        <span>{d.solved}/{d.total}</span>
                      </div>
                      <div className="h-1.5 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
                        <div className={`h-full ${tier.bar}`} style={{ width: `${pct}%` }}/>
                      </div>
                    </div>);
        })}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2 pt-2 border-t border-slate-100 dark:border-slate-800 text-xs">
              <div className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                <div className="text-slate-400">Daily Challenges</div>
                <div className="font-extrabold text-sm mt-0.5">{stats?.challenges_solved || 0} Solved</div>
              </div>
              <div className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                <div className="text-slate-400">Competitions</div>
                <div className="font-extrabold text-sm mt-0.5">{stats?.competitions_joined || 0} Joined</div>
              </div>
              <div className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                <div className="text-slate-400">Lessons Done</div>
                <div className="font-extrabold text-sm mt-0.5">{stats?.lessons_completed || 0}</div>
              </div>
              <div className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                <div className="text-slate-400">Best Streak</div>
                <div className="font-extrabold text-sm mt-0.5 text-amber-600">{stats?.longest_streak || 0} Days</div>
              </div>
            </div>
          </div>

          {/* Coding & Social Profiles Card */}
          <div className="lms-card p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-bold text-sm">Coding & Social Profiles</h2>
              {isOwn && (<button onClick={() => onOpenEdit?.('links')} className="text-xs text-blue-600 hover:underline font-semibold">
                  Edit Links
                </button>)}
            </div>
            {externalLinks.length === 0 ? (<p className="text-xs text-slate-400">
                {isOwn
                ? 'Add your GitHub, LeetCode, HackerRank, LinkedIn, or Portfolio links.'
                : 'No external developer links shared.'}
              </p>) : (<div className="space-y-2">
                {externalLinks.map((item) => {
                const Icon = item.icon;
                return (<a key={item.label} href={safeHref(item.url)} target="_blank" rel="noopener noreferrer" className="flex items-center justify-between p-2.5 rounded-xl border border-slate-100 dark:border-slate-800 hover:border-blue-300 dark:hover:border-blue-700 transition group">
                      <div className="flex items-center gap-2.5">
                        <span className={`h-7 w-7 rounded-lg flex items-center justify-center ${item.badge}`}>
                          <Icon className="h-3.5 w-3.5"/>
                        </span>
                        <span className="text-xs font-bold">{item.label}</span>
                      </div>
                      <ExternalLink className="h-3.5 w-3.5 text-slate-400 group-hover:text-blue-600"/>
                    </a>);
            })}
              </div>)}
          </div>

          {/* Skills Pills */}
          <div className="lms-card p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-bold text-sm">Technical Skills</h2>
              {isOwn && (<button onClick={() => onOpenEdit?.('details')} className="text-xs text-blue-600 hover:underline font-semibold">
                  Edit
                </button>)}
            </div>
            {skills.length === 0 ? (<p className="text-xs text-slate-400">No skills added yet (comma-separated, e.g. Python, Oracle SQL, React).</p>) : (<div className="flex flex-wrap gap-1.5">
                {skills.map((skill) => (<span key={skill} className="px-3 py-1 rounded-full bg-blue-50 text-blue-700 dark:bg-blue-950/60 dark:text-sky-300 text-xs font-semibold border border-blue-200/60 dark:border-blue-800/50">
                    {skill}
                  </span>))}
              </div>)}
          </div>
        </aside>

        {/* RIGHT COLUMN: HEATMAP, ABOUT, EXPERIENCE, EDUCATION, PROJECTS, BADGES, CERTS */}
        <div className="lg:col-span-8 space-y-6">
          {/* LeetCode / GitHub-style 16-Week Activity Heatmap */}
          <div className="lms-card p-5 sm:p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-bold text-base flex items-center gap-2">
                <Flame className="h-5 w-5 text-amber-500"/> Learning Activity Heatmap (Last 16 Weeks)
              </h2>
              <div className="flex items-center gap-3 text-xs text-slate-500">
                <span>Current Streak: <strong className="text-amber-600">{stats?.current_streak || 0}d</strong></span>
                <span>Active Days: <strong>{heatmap.length}</strong></span>
              </div>
            </div>

            <div className="grid grid-flow-col grid-rows-7 gap-1.5 overflow-x-auto pb-1">
              {days112.map((day) => {
            const intensity = day.xp >= 150
                ? 'bg-emerald-600'
                : day.xp >= 60
                    ? 'bg-emerald-500'
                    : day.xp > 0
                        ? 'bg-emerald-300 dark:bg-emerald-700'
                        : 'bg-slate-100 dark:bg-slate-800';
            return (<div key={day.date} title={day.xp > 0 ? `${day.date}: +${day.xp} XP (${day.type})` : `${day.date}: No activity`} className={`h-3.5 w-3.5 rounded-[3px] ${intensity} transition-transform hover:scale-125`}/>);
        })}
            </div>
            <div className="flex items-center justify-end gap-1.5 text-[11px] text-slate-400">
              <span>Less</span>
              <span className="h-3 w-3 rounded-[2px] bg-slate-100 dark:bg-slate-800"/>
              <span className="h-3 w-3 rounded-[2px] bg-emerald-300 dark:bg-emerald-700"/>
              <span className="h-3 w-3 rounded-[2px] bg-emerald-500"/>
              <span className="h-3 w-3 rounded-[2px] bg-emerald-600"/>
              <span>More</span>
            </div>
          </div>

          {/* LinkedIn-style About */}
          <div className="lms-card p-6 space-y-2">
            <h2 className="font-bold text-base">About</h2>
            <p className="text-sm text-slate-600 dark:text-slate-300 whitespace-pre-line leading-relaxed">
              {profile?.about_bio || 'No bio added yet. Share your background, engineering interests, and career goals.'}
            </p>
          </div>

          {/* LinkedIn-style Experience & Education */}
          <div className="grid sm:grid-cols-2 gap-6">
            <div className="lms-card p-5 space-y-3">
              <h2 className="font-bold text-sm flex items-center gap-2">
                <Briefcase className="h-4 w-4 text-blue-600"/> Experience
              </h2>
              <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-300 whitespace-pre-line leading-relaxed">
                {profile?.experience || 'Add internships, roles, or open-source experience.'}
              </p>
            </div>
            <div className="lms-card p-5 space-y-3">
              <h2 className="font-bold text-sm flex items-center gap-2">
                <GraduationCap className="h-4 w-4 text-blue-600"/> Education
              </h2>
              <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-300 whitespace-pre-line leading-relaxed">
                {profile?.education || 'Add your university, degree, or bootcamp details.'}
              </p>
            </div>
          </div>

          {/* Projects Showcase */}
          <div className="lms-card p-6 space-y-3">
            <h2 className="font-bold text-base flex items-center gap-2">
              <FolderGit2 className="h-5 w-5 text-blue-600"/> Featured Projects
            </h2>
            {projects.length === 0 && portfolioProjects.length === 0 ? (<p className="text-xs text-slate-400">No projects added yet. Build real-world projects in the Project Lab or list projects in your bio.</p>) : (<div className="grid sm:grid-cols-2 gap-3">
                {portfolioProjects.map((pp) => (<div key={pp.proj_sub_id} className="p-3.5 rounded-xl bg-blue-50/70 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-800 text-xs space-y-1.5">
                    <div className="flex justify-between font-bold text-slate-900 dark:text-white">
                      <span>{pp.title}</span>
                      <span className="text-green-600">{pp.score}/100</span>
                    </div>
                    <div className="text-[11px] text-slate-500">{pp.category} • {pp.tech_stack}</div>
                    <div className="flex gap-3">
                      {pp.repo_url && (<a href={safeHref(pp.repo_url)} target="_blank" rel="noopener noreferrer" className="text-blue-600 font-semibold hover:underline">GitHub Repo</a>)}
                      {pp.live_url && (<a href={safeHref(pp.live_url)} target="_blank" rel="noopener noreferrer" className="text-blue-600 font-semibold hover:underline">Live Demo</a>)}
                    </div>
                  </div>))}
                {projects.map((proj, i) => (<div key={i} className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200/70 dark:border-slate-700/60 text-xs sm:text-sm font-medium">
                    {proj}
                  </div>))}
              </div>)}
          </div>

          {/* Achievement Badges & Verified Certificates */}
          <div className="grid sm:grid-cols-2 gap-6">
            <div className="lms-card p-5 space-y-3">
              <h2 className="font-bold text-sm flex items-center gap-2">
                <Trophy className="h-4 w-4 text-amber-500"/> Badges ({badges.length})
              </h2>
              {badges.length === 0 ? (<p className="text-xs text-slate-400">Complete lessons, tests, and streaks to unlock badges.</p>) : (<div className="space-y-2">
                  {badges.map((b) => (<div key={b.achievement_id} className="flex items-center gap-3 p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                      <span className="h-8 w-8 rounded-lg flex items-center justify-center text-white shrink-0" style={{ backgroundColor: b.badge_color || '#F59E0B' }}>
                        <Sparkles className="h-4 w-4"/>
                      </span>
                      <div className="min-w-0">
                        <div className="text-xs font-bold truncate">{b.title}</div>
                        <div className="text-[11px] text-slate-400 truncate">{b.description}</div>
                      </div>
                    </div>))}
                </div>)}
            </div>

            <div className="lms-card p-5 space-y-3">
              <h2 className="font-bold text-sm flex items-center gap-2">
                <Award className="h-4 w-4 text-blue-600"/> Certificates ({certificates.length})
              </h2>
              {certificates.length === 0 ? (<p className="text-xs text-slate-400">No course certificates earned yet.</p>) : (<div className="space-y-2">
                  {certificates.map((c) => (<div key={c.certificate_id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 space-y-1.5 text-xs">
                      <div className="font-bold">{c.course_title}</div>
                      <div className="flex items-center justify-between text-slate-500">
                        <span className="font-mono">{c.verification_id}</span>
                        <button type="button" onClick={() => downloadCertificatePdf(c.certificate_id, c.verification_id)} className="text-blue-600 font-semibold flex items-center gap-1 hover:underline">
                          <Download className="h-3.5 w-3.5"/> PDF
                        </button>
                      </div>
                    </div>))}
                </div>)}
            </div>
          </div>

          {/* LeetCode-style Recent Submissions / XP Feed */}
          <div className="lms-card p-5 space-y-3">
            <h2 className="font-bold text-sm flex items-center gap-2">
              <BookOpen className="h-4 w-4 text-blue-600"/> Recent Learning Activity
            </h2>
            {recentActivity.length === 0 ? (<p className="text-xs text-slate-400">No recent XP activity yet.</p>) : (<div className="divide-y divide-slate-100 dark:divide-slate-800">
                {recentActivity.map((ev) => (<div key={ev.event_id} className="py-2.5 flex items-center justify-between text-xs">
                    <div>
                      <span className="font-semibold">{ev.description}</span>
                      <div className="text-[11px] text-slate-400">{ev.source_type} • {String(ev.created_at).slice(0, 10)}</div>
                    </div>
                    <span className="font-bold text-green-600">+{ev.xp_amount} XP</span>
                  </div>))}
              </div>)}
          </div>
        </div>
      </div>
    </div>);
};

export const ProfilePage = () => {
    const [payload, setPayload] = useState(null);
    const [form, setForm] = useState({});
    const [editOpen, setEditOpen] = useState(false);
    const [editTab, setEditTab] = useState('details');
    const [savedMsg, setSavedMsg] = useState(null);

    const load = () => {
        api.get('/student/profile/').then((res) => {
            setPayload(res.data);
            setForm(res.data.profile || {});
        });
    };

    useEffect(() => {
        load();
    }, []);

    const sharedSet = new Set(String(form.shared_fields || 'FIRST_NAME,LAST_NAME,STUDENT_CODE,AVATAR_URL')
        .split(',')
        .map((s) => s.trim().toUpperCase())
        .filter(Boolean));

    const toggleSharedField = (key) => {
        const next = new Set(sharedSet);
        if (next.has(key))
            next.delete(key);
        else
            next.add(key);
        setForm({ ...form, shared_fields: Array.from(next).join(',') });
    };

    const save = async (e) => {
        e.preventDefault();
        const res = await api.put('/student/profile/', form);
        setSavedMsg(res.data.message);
        setEditOpen(false);
        load();
        setTimeout(() => setSavedMsg(null), 3000);
    };

    return (<DashboardLayout>
      {savedMsg && (<div className="max-w-6xl mx-auto mb-4 p-3 rounded-xl bg-green-50 dark:bg-green-950/40 border border-green-200 text-green-700 dark:text-green-300 text-xs font-semibold">
          {savedMsg}
        </div>)}

      {!payload ? (<div className="max-w-6xl mx-auto lms-card h-72 animate-pulse"/>) : (<ProfileShowcaseView profile={payload.profile} stats={payload.stats} difficultyBreakdown={payload.difficulty_breakdown || []} heatmap={payload.heatmap || []} badges={payload.badges || []} recentActivity={payload.recent_activity || []} certificates={payload.certificates || []} portfolioProjects={payload.portfolio_projects || []} isOwn={true} onOpenEdit={(t = 'details') => {
                setEditTab(t);
                setEditOpen(true);
            }}/>)}

      {editOpen && (<div className="fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-sm flex items-center justify-center p-4">
          <form onSubmit={save} className="lms-card max-w-2xl w-full max-h-[90vh] flex flex-col overflow-hidden">
            <div className="p-5 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
              <div className="flex gap-2">
                {['details', 'links', 'privacy'].map((t) => (<button key={t} type="button" onClick={() => setEditTab(t)} className={`px-3.5 py-1.5 rounded-xl text-xs font-bold capitalize ${editTab === t ? 'bg-blue-600 text-white' : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300'}`}>
                    {t === 'details' ? 'Profile Details' : t === 'links' ? 'Coding & Social Links' : 'Privacy Controls'}
                  </button>))}
              </div>
              <button type="button" onClick={() => setEditOpen(false)} className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800">
                <X className="h-5 w-5"/>
              </button>
            </div>

            <div className="p-5 overflow-y-auto space-y-4 text-sm flex-1">
              {editTab === 'details' && (<div className="grid sm:grid-cols-2 gap-3">
                  <input placeholder="First Name" value={form.first_name || ''} onChange={(e) => setForm({ ...form, first_name: e.target.value })} className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent"/>
                  <input placeholder="Last Name" value={form.last_name || ''} onChange={(e) => setForm({ ...form, last_name: e.target.value })} className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent"/>
                  <input placeholder="City" value={form.city || ''} onChange={(e) => setForm({ ...form, city: e.target.value })} className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent"/>
                  <input placeholder="Avatar Image URL" value={form.avatar_url || ''} onChange={(e) => setForm({ ...form, avatar_url: e.target.value })} className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent"/>
                  <textarea rows={3} placeholder="About Bio" value={form.about_bio || ''} onChange={(e) => setForm({ ...form, about_bio: e.target.value })} className="sm:col-span-2 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent"/>
                  <textarea rows={2} placeholder="Education (e.g. B.Tech CSE, XYZ University)" value={form.education || ''} onChange={(e) => setForm({ ...form, education: e.target.value })} className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent"/>
                  <textarea rows={2} placeholder="Experience (Internships / Roles)" value={form.experience || ''} onChange={(e) => setForm({ ...form, experience: e.target.value })} className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent"/>
                  <input placeholder="Skills (comma-separated: Python, SQL, React)" value={form.skills_json || ''} onChange={(e) => setForm({ ...form, skills_json: e.target.value })} className="sm:col-span-2 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent"/>
                  <textarea rows={3} placeholder="Projects (separate multiple projects with new lines)" value={form.projects_json || ''} onChange={(e) => setForm({ ...form, projects_json: e.target.value })} className="sm:col-span-2 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent"/>
                </div>)}

              {editTab === 'links' && (<div className="space-y-3">
                  <input placeholder="GitHub URL" value={form.github_url || ''} onChange={(e) => setForm({ ...form, github_url: e.target.value })} className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent"/>
                  <input placeholder="LeetCode URL" value={form.leetcode_url || ''} onChange={(e) => setForm({ ...form, leetcode_url: e.target.value })} className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent"/>
                  <input placeholder="HackerRank URL" value={form.hackerrank_url || ''} onChange={(e) => setForm({ ...form, hackerrank_url: e.target.value })} className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent"/>
                  <input placeholder="LinkedIn URL" value={form.linkedin_url || ''} onChange={(e) => setForm({ ...form, linkedin_url: e.target.value })} className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent"/>
                  <input placeholder="Portfolio Website URL" value={form.portfolio_url || ''} onChange={(e) => setForm({ ...form, portfolio_url: e.target.value })} className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent"/>
                  <input placeholder="Resume PDF URL" value={form.resume_url || ''} onChange={(e) => setForm({ ...form, resume_url: e.target.value })} className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent"/>
                </div>)}

              {editTab === 'privacy' && (<div className="space-y-4">
                  <div className="grid sm:grid-cols-2 gap-3">
                    <div>
                      <label className="text-xs font-semibold text-slate-500">Profile Visibility</label>
                      <select value={form.profile_vis || 'PRIVATE'} onChange={(e) => setForm({ ...form, profile_vis: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent">
                        <option value="PRIVATE">Private (Only Me)</option>
                        <option value="FRIENDS">Friends Only</option>
                        <option value="PUBLIC">Public</option>
                      </select>
                    </div>
                    <div>
                      <label className="text-xs font-semibold text-slate-500">Friend Requests</label>
                      <select value={form.friend_req_pol || 'EVERYONE'} onChange={(e) => setForm({ ...form, friend_req_pol: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent">
                        <option value="EVERYONE">Everyone</option>
                        <option value="NOBODY">Nobody</option>
                      </select>
                    </div>
                    <div>
                      <label className="text-xs font-semibold text-slate-500">Friends List Visibility</label>
                      <select value={form.friend_list_vis || 'FRIENDS'} onChange={(e) => setForm({ ...form, friend_list_vis: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent">
                        <option value="FRIENDS">Friends</option>
                        <option value="ME">Only Me</option>
                      </select>
                    </div>
                    <div>
                      <label className="text-xs font-semibold text-slate-500">Direct Messaging</label>
                      <select value={form.msg_policy || 'FRIENDS'} onChange={(e) => setForm({ ...form, msg_policy: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent">
                        <option value="FRIENDS">Friends Only</option>
                        <option value="NOBODY">Nobody</option>
                      </select>
                    </div>
                  </div>
                  <label className="flex items-center gap-2 text-xs font-medium">
                    <input type="checkbox" checked={Number(form.show_online) === 1} onChange={(e) => setForm({ ...form, show_online: e.target.checked ? 1 : 0 })}/>
                    <span>Show online status to friends</span>
                  </label>
                  <div className="pt-2 border-t border-slate-100 dark:border-slate-800">
                    <div className="text-xs font-bold text-slate-600 dark:text-slate-300 mb-2">
                      Fields Visible on Public Profile:
                    </div>
                    <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-xs">
                      {SHAREABLE_FIELD_OPTIONS.map((f) => (<label key={f.key} className="flex items-center gap-1.5">
                          <input type="checkbox" checked={sharedSet.has(f.key)} onChange={() => toggleSharedField(f.key)}/>
                          <span>{f.label}</span>
                        </label>))}
                    </div>
                  </div>
                </div>)}
            </div>

            <div className="p-4 border-t border-slate-100 dark:border-slate-800 flex justify-end gap-2">
              <button type="button" onClick={() => setEditOpen(false)} className="px-4 py-2 rounded-xl border text-xs font-semibold">
                Cancel
              </button>
              <button className="px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold">
                Save Changes
              </button>
            </div>
          </form>
        </div>)}
    </DashboardLayout>);
};

export const PeerProfilePage = () => {
    const { studentCode } = useParams();
    const [payload, setPayload] = useState(null);
    const [error, setError] = useState(null);
    const [feedback, setFeedback] = useState(null);

    useEffect(() => {
        api
            .get(`/student/users/${encodeURIComponent(studentCode || '')}/`)
            .then((res) => setPayload(res.data))
            .catch((err) => setError(err.response?.data?.error || 'Profile not found.'));
    }, [studentCode]);

    const sendFriendReq = async () => {
        try {
            const res = await api.post('/social/friends/request/', { student_code: studentCode });
            setFeedback(res.data.message);
        }
        catch (err) {
            setFeedback(err.response?.data?.error || 'Could not send request.');
        }
    };

    return (<DashboardLayout>
      {error ? (<div className="max-w-xl mx-auto lms-card p-8 text-center text-sm text-red-600">{error}</div>) : !payload ? (<div className="max-w-6xl mx-auto lms-card h-72 animate-pulse"/>) : payload.visibility === 'PRIVATE' || payload.visibility === 'FRIENDS_ONLY' ? (<div className="max-w-xl mx-auto lms-card p-8 text-center space-y-4">
          <div className="h-14 w-14 mx-auto rounded-2xl bg-slate-100 dark:bg-slate-800 flex items-center justify-center">
            <Lock className="h-7 w-7 text-slate-500"/>
          </div>
          <h1 className="text-xl font-extrabold">
            {payload.profile?.first_name} {payload.profile?.last_name}
          </h1>
          <div className="text-xs font-mono text-blue-600">{payload.profile?.student_code}</div>
          <p className="text-sm text-slate-500">{payload.profile?.message}</p>
          {payload.visibility === 'FRIENDS_ONLY' && (<button onClick={sendFriendReq} className="px-5 py-2 rounded-xl bg-blue-600 text-white text-xs font-bold">
              Send Friend Request
            </button>)}
          {feedback && <div className="text-xs text-blue-600 font-semibold">{feedback}</div>}
        </div>) : (<ProfileShowcaseView profile={payload.profile} stats={payload.stats} difficultyBreakdown={payload.difficulty_breakdown || []} heatmap={payload.heatmap || []} badges={payload.badges || []} recentActivity={payload.recent_activity || []} certificates={payload.certificates || []} portfolioProjects={payload.portfolio_projects || []} isOwn={payload.visibility === 'SELF'} visibility={payload.visibility} isFriend={payload.is_friend} onAddFriend={sendFriendReq} friendFeedback={feedback}/>)}
    </DashboardLayout>);
};

