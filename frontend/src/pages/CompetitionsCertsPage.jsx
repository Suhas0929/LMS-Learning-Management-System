import React, { useEffect, useState } from 'react';
import { Award, Briefcase, CheckCircle2, Clock, Download, FileBadge, Lock, Sparkles, Swords, Trophy } from 'lucide-react';
import api, { downloadCertificatePdf } from '../services/api';
import { DashboardLayout } from '../layouts/DashboardLayout';

export const CompetitionsPage = () => {
    const [comps, setComps] = useState([]);
    const [active, setActive] = useState(null);
    const [leaderboard, setLeaderboard] = useState([]);
    const [answers, setAnswers] = useState({});
    const [secondsLeft, setSecondsLeft] = useState(0);
    const [result, setResult] = useState(null);

    const load = () => {
        api.get('/competitions/').then((res) => setComps(res.data.competitions || []));
    };

    useEffect(() => {
        load();
    }, []);

    useEffect(() => {
        if (!active || secondsLeft <= 0)
            return;
        const t = setInterval(() => setSecondsLeft((s) => Math.max(0, s - 1)), 1000);
        return () => clearInterval(t);
    }, [active, secondsLeft]);

    const openComp = async (compId) => {
        setResult(null);
        const res = await api.get(`/competitions/${compId}/`);
        setActive(res.data.competition);
        setLeaderboard(res.data.leaderboard || []);
        setAnswers({});
        setSecondsLeft((res.data.competition.time_limit_min || 20) * 60);
    };

    const submitComp = async () => {
        const timeTaken = (active.time_limit_min * 60) - secondsLeft;
        const res = await api.post(`/competitions/${active.competition_id}/submit/`, {
            answers,
            time_taken_sec: Math.max(1, timeTaken),
        });
        setResult(res.data);
        load();
        const detail = await api.get(`/competitions/${active.competition_id}/`);
        setLeaderboard(detail.data.leaderboard || []);
    };

    return (<DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold flex items-center gap-2">
            <Swords className="h-6 w-6 text-blue-600"/> LMS Coding & Quiz Competitions
          </h1>
          <p className="text-sm text-slate-500">Server-evaluated timed challenges ranked by score and speed.</p>
        </div>

        <div className="grid md:grid-cols-2 gap-5">
          {comps.map((c) => (<div key={c.competition_id} className="lms-card p-6 space-y-4">
              <div className="flex items-center justify-between text-xs font-bold">
                <span className="px-2.5 py-0.5 rounded-full bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-sky-300">
                  {c.comp_type} • {c.difficulty}
                </span>
                <span className="text-amber-600">+{c.xp_reward} XP Prize</span>
              </div>
              <div>
                <h3 className="text-lg font-bold">{c.title}</h3>
                <p className="text-xs text-slate-500 mt-1">{c.description}</p>
              </div>
              <div className="flex items-center justify-between text-xs text-slate-500 pt-2 border-t border-slate-100 dark:border-slate-800">
                <span>{c.time_limit_min} min • {c.participants} Participants</span>
                <button onClick={() => openComp(c.competition_id)} className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-semibold">
                  {c.submission_id ? `View Leaderboard (${c.my_score}%)` : 'Enter Arena'}
                </button>
              </div>
            </div>))}
        </div>

        {active && (<div className="lms-card p-6 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 dark:border-slate-800 pb-4">
              <div>
                <h2 className="text-xl font-extrabold">{active.title}</h2>
                <p className="text-xs text-slate-500">{active.course_title || 'General Technical'}</p>
              </div>
              <div className="px-3.5 py-1.5 rounded-xl bg-amber-100 text-amber-800 font-bold text-sm flex items-center gap-1.5">
                <Clock className="h-4 w-4"/>
                {Math.floor(secondsLeft / 60)}:{String(secondsLeft % 60).padStart(2, '0')}
              </div>
            </div>

            {result ? (<div className="p-4 rounded-xl bg-green-50 text-green-800 border border-green-200 text-sm font-semibold">
                Evaluated on server: {result.score}% ({result.correct}/{result.total}) • +{result.xp_gained} XP awarded!
              </div>) : (<div className="space-y-4">
                {(active.questions || []).map((q, idx) => (<div key={q.id} className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/50 space-y-2.5">
                    <div className="font-semibold text-sm">
                      {idx + 1}. {q.prompt}
                    </div>
                    <div className="grid sm:grid-cols-2 gap-2">
                      {(q.options || []).map((opt) => (<button key={opt} type="button" onClick={() => setAnswers({ ...answers, [String(q.id)]: opt })} className={`text-left px-3 py-2 rounded-xl border text-xs font-medium ${answers[String(q.id)] === opt
                            ? 'bg-blue-600 text-white border-blue-600'
                            : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700'}`}>
                          {opt}
                        </button>))}
                    </div>
                  </div>))}
                <button onClick={submitComp} className="px-6 py-2.5 rounded-xl bg-green-600 hover:bg-green-700 text-white text-xs font-bold">
                  Submit Competition Entry
                </button>
              </div>)}

            <div className="pt-4 border-t border-slate-100 dark:border-slate-800 space-y-3">
              <h3 className="font-bold text-sm flex items-center gap-1.5">
                <Trophy className="h-4 w-4 text-amber-500"/> Competition Leaderboard
              </h3>
              {leaderboard.length === 0 ? (<p className="text-xs text-slate-500">Be the first student on the leaderboard!</p>) : (<div className="space-y-2">
                  {leaderboard.map((r) => (<div key={r.user_id} className="flex items-center justify-between p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 text-xs">
                      <span className="font-bold">#{r.rank_pos} {r.first_name} {r.last_name} ({r.student_code})</span>
                      <span className="font-semibold text-blue-600">{r.score}% • {r.time_taken_sec}s</span>
                    </div>))}
                </div>)}
            </div>
          </div>)}
      </div>
    </DashboardLayout>);
};

export const AchievementsPage = () => {
    const [items, setItems] = useState([]);

    useEffect(() => {
        api.get('/achievements/').then((res) => setItems(res.data.achievements || []));
    }, []);

    return (<DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold flex items-center gap-2">
            <Trophy className="h-6 w-6 text-amber-500"/> Achievement Badges
          </h1>
          <p className="text-sm text-slate-500">Earn bonus XP by unlocking verified learning milestones.</p>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {items.map((a) => (<div key={a.achievement_id} className={`lms-card p-5 space-y-3 ${a.unlocked ? 'border-amber-300 dark:border-amber-700' : 'opacity-70'}`}>
              <div className="flex items-center justify-between">
                <div className="h-11 w-11 rounded-2xl flex items-center justify-center text-white" style={{ backgroundColor: a.unlocked ? a.badge_color : '#94A3B8' }}>
                  {a.unlocked ? <Sparkles className="h-5 w-5"/> : <Lock className="h-5 w-5"/>}
                </div>
                <span className="text-xs font-bold text-amber-600">+{a.xp_bonus} XP</span>
              </div>
              <div>
                <h3 className="font-bold">{a.title}</h3>
                <p className="text-xs text-slate-500 mt-1">{a.description}</p>
              </div>
              <div className="text-[11px] font-semibold">
                {a.unlocked ? (<span className="text-green-600">Unlocked • {String(a.awarded_at).slice(0, 10)}</span>) : (<span className="text-slate-400">Locked</span>)}
              </div>
            </div>))}
        </div>
      </div>
    </DashboardLayout>);
};

export const CertificationsPage = () => {
    const [certs, setCerts] = useState([]);

    useEffect(() => {
        api.get('/certificates/').then((res) => setCerts(res.data.certificates || []));
    }, []);

    return (<DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold flex items-center gap-2">
            <FileBadge className="h-6 w-6 text-blue-600"/> Verified Certificates
          </h1>
          <p className="text-sm text-slate-500">
            Certificates are issued automatically upon 100% completion of any LMS course.
          </p>
        </div>

        {certs.length === 0 ? (<div className="lms-card p-8 text-center text-sm text-slate-500">
            Complete all lessons in an enrolled course to earn your downloadable PDF certificate!
          </div>) : (<div className="grid md:grid-cols-2 gap-5">
            {certs.map((c) => (<div key={c.certificate_id} className="lms-card p-6 space-y-4 border-t-4 border-t-blue-600">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold uppercase text-blue-600">LMS Official Certificate</span>
                  <Award className="h-6 w-6 text-amber-500"/>
                </div>
                <div>
                  <h3 className="text-lg font-extrabold">{c.course_title}</h3>
                  <p className="text-xs text-slate-500 mt-1">
                    Verification ID: <strong>{c.verification_id}</strong> • Score: {c.final_score}%
                  </p>
                </div>
                <button type="button" onClick={() => downloadCertificatePdf(c.certificate_id, c.verification_id)} className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold">
                  <Download className="h-4 w-4"/> Download PDF Certificate
                </button>
              </div>))}
          </div>)}
      </div>
    </DashboardLayout>);
};

export const CareerGuidancePage = () => {
    const [data, setData] = useState(null);

    useEffect(() => {
        api.get('/career/guidance/').then((res) => setData(res.data));
    }, []);

    return (<DashboardLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-extrabold flex items-center gap-2">
              <Briefcase className="h-6 w-6 text-blue-600"/> Career Guidance & Readiness
            </h1>
            <p className="text-sm text-slate-500">Personalized learning roadmaps, skill gaps, and interview prep.</p>
          </div>
          <div className="lms-card px-5 py-3 text-center">
            <div className="text-xs text-slate-400 font-semibold">Job Readiness</div>
            <div className="text-2xl font-extrabold text-blue-600">{data?.job_readiness_pct || 0}%</div>
          </div>
        </div>

        <div className="grid md:grid-cols-2 gap-6">
          {(data?.roadmaps || []).map((r) => (<div key={r.track} className="lms-card p-6 space-y-3">
              <h3 className="font-bold text-lg text-blue-600">{r.track}</h3>
              <div className="space-y-2">
                {r.steps.map((s, i) => (<div key={s} className="flex items-center gap-2 text-sm">
                    <span className="h-6 w-6 rounded-full bg-blue-100 text-blue-700 text-xs font-bold flex items-center justify-center">
                      {i + 1}
                    </span>
                    <span>{s}</span>
                  </div>))}
              </div>
              <div className="pt-2 text-xs text-slate-500">
                Target Roles: <strong>{r.target_roles.join(' • ')}</strong>
              </div>
            </div>))}
        </div>

        <div className="grid md:grid-cols-2 gap-6">
          <div className="lms-card p-6 space-y-3">
            <h3 className="font-bold">Interview Preparation</h3>
            <ul className="space-y-2 text-sm text-slate-600 dark:text-slate-300">
              {(data?.interview_tips || []).map((t) => (<li key={t} className="flex gap-2">
                  <CheckCircle2 className="h-4 w-4 text-green-600 shrink-0 mt-0.5"/>
                  <span>{t}</span>
                </li>))}
            </ul>
          </div>
          <div className="lms-card p-6 space-y-3">
            <h3 className="font-bold">Resume Checklist</h3>
            <ul className="space-y-2 text-sm text-slate-600 dark:text-slate-300">
              {(data?.resume_checklist || []).map((t) => (<li key={t} className="flex gap-2">
                  <CheckCircle2 className="h-4 w-4 text-blue-600 shrink-0 mt-0.5"/>
                  <span>{t}</span>
                </li>))}
            </ul>
          </div>
        </div>
      </div>
    </DashboardLayout>);
};

