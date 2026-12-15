import React, { useEffect, useState } from 'react';
import { Award, CheckCircle2, Flame, Mail, Megaphone, ShieldCheck, Trophy } from 'lucide-react';
import api from '../services/api';
import { Footer, PublicNavbar } from '../components/PublicNavbar';

export const AboutPage = () => (<div className="min-h-screen flex flex-col">
    <PublicNavbar />
    <main className="max-w-5xl mx-auto px-4 sm:px-6 py-12 flex-1 space-y-8">
      <div className="lms-card p-8 space-y-4">
        <span className="text-xs font-bold uppercase text-blue-600">About LMS – Learning Management System</span>
        <h1 className="text-3xl font-extrabold">Learn. Practice. Achieve.</h1>
        <p className="text-slate-600 dark:text-slate-300 leading-relaxed">
          LMS – Learning Management System was built to make structured, industry-grade technical
          education accessible and completely free for every learner. From complete beginners writing
          their first line of Python to engineers mastering Oracle SQL and Algorithms, LMS pairs
          thorough theory notes with gamified streaks, randomized assessments, peer study groups,
          and verified PDF certificates.
        </p>
      </div>
      <div className="grid sm:grid-cols-3 gap-5">
        {[
        { title: '100% Free Forever', desc: 'All courses, notes, tests, and PDF certificates are free for students.' },
        { title: 'Verified Mastery', desc: 'Server-validated XP, daily streaks, and randomized course assessments.' },
        { title: 'Enterprise Architecture', desc: 'Powered by Python, Django REST Framework, React.js, and Oracle Database.' },
    ].map((item) => (<div key={item.title} className="lms-card p-6 space-y-2">
            <CheckCircle2 className="h-6 w-6 text-green-600"/>
            <h3 className="font-bold">{item.title}</h3>
            <p className="text-sm text-slate-500 dark:text-slate-400">{item.desc}</p>
          </div>))}
      </div>
    </main>
    <Footer />
  </div>);

export const AnnouncementsPage = () => {
    const [items, setItems] = useState([]);
    useEffect(() => {
        api.get('/public/announcements/').then((r) => setItems(r.data.announcements || []));
    }, []);

    return (<div className="min-h-screen flex flex-col">
      <PublicNavbar />
      <main className="max-w-4xl mx-auto px-4 sm:px-6 py-10 w-full flex-1 space-y-6">
        <h1 className="text-3xl font-extrabold flex items-center gap-2">
          <Megaphone className="h-7 w-7 text-blue-600"/> Public Announcements
        </h1>
        <div className="space-y-4">
          {items.map((a) => (<div key={a.announcement_id} className="lms-card p-6 space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="px-2.5 py-0.5 rounded-full bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-sky-300 font-bold">
                  {a.category}
                </span>
                <span className="text-slate-400">{String(a.created_at).slice(0, 10)}</span>
              </div>
              <h2 className="text-lg font-bold">{a.title}</h2>
              <p className="text-sm text-slate-600 dark:text-slate-300">{a.content}</p>
            </div>))}
        </div>
      </main>
      <Footer />
    </div>);
};

export const PublicLeaderboardPage = () => {
    const [mode, setMode] = useState('global');
    const [rows, setRows] = useState([]);

    useEffect(() => {
        api.get('/public/leaderboard/', { params: { mode } }).then((r) => setRows(r.data.leaderboard || []));
    }, [mode]);

    return (<div className="min-h-screen flex flex-col">
      <PublicNavbar />
      <main className="max-w-4xl mx-auto px-4 sm:px-6 py-10 w-full flex-1 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-extrabold flex items-center gap-2">
              <Trophy className="h-7 w-7 text-amber-500"/> Public Leaderboards
            </h1>
            <p className="text-sm text-slate-500">Server-verified Oracle SQL rankings across LMS.</p>
          </div>
          <div className="flex gap-2 bg-white dark:bg-slate-900 p-1 rounded-xl border border-slate-200 dark:border-slate-800">
            {['global', 'weekly', 'streak'].map((m) => (<button key={m} onClick={() => setMode(m)} className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold capitalize transition ${mode === m ? 'bg-blue-600 text-white' : 'text-slate-600 dark:text-slate-300'}`}>
                {m}
              </button>))}
          </div>
        </div>

        <div className="lms-card overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 dark:bg-slate-800/60 text-left text-xs uppercase text-slate-500">
              <tr>
                <th className="p-4">Rank</th>
                <th className="p-4">Student</th>
                <th className="p-4">Level</th>
                <th className="p-4">Streak</th>
                <th className="p-4 text-right">XP</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {rows.map((r) => (<tr key={r.user_id} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40">
                  <td className="p-4 font-extrabold text-blue-600">#{r.rank_pos}</td>
                  <td className="p-4">
                    <div className="font-semibold">{r.first_name} {r.last_name}</div>
                    <div className="text-xs text-slate-400">{r.student_code}</div>
                  </td>
                  <td className="p-4">Lvl {r.current_level}</td>
                  <td className="p-4">
                    <span className="inline-flex items-center gap-1 text-amber-600 font-semibold">
                      <Flame className="h-4 w-4"/> {r.current_streak}d
                    </span>
                  </td>
                  <td className="p-4 text-right font-bold text-slate-900 dark:text-white">{r.xp_points} XP</td>
                </tr>))}
            </tbody>
          </table>
        </div>
      </main>
      <Footer />
    </div>);
};

export const ContactPage = () => {
    const [form, setForm] = useState({ name: '', email: '', message: '' });
    const [sent, setSent] = useState(null);

    const submit = async (e) => {
        e.preventDefault();
        const res = await api.post('/public/contact/', form);
        setSent(res.data.message);
        setForm({ name: '', email: '', message: '' });
    };

    return (<div className="min-h-screen flex flex-col">
      <PublicNavbar />
      <main className="max-w-2xl mx-auto px-4 sm:px-6 py-12 w-full flex-1">
        <div className="lms-card p-8 space-y-6">
          <div className="flex items-center gap-3">
            <Mail className="h-6 w-6 text-blue-600"/>
            <div>
              <h1 className="text-2xl font-extrabold">Contact LMS Support</h1>
              <p className="text-xs text-slate-500">Questions about courses, certificates, or accounts?</p>
            </div>
          </div>
          {sent && <div className="p-3 rounded-xl bg-green-50 text-green-700 text-sm">{sent}</div>}
          <form onSubmit={submit} className="space-y-4">
            <input required placeholder="Your Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="w-full px-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm"/>
            <input required type="email" placeholder="Email Address" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="w-full px-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm"/>
            <textarea required rows={4} placeholder="How can we help?" value={form.message} onChange={(e) => setForm({ ...form, message: e.target.value })} className="w-full px-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm"/>
            <button className="w-full py-3 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-semibold text-sm">
              Send Message
            </button>
          </form>
        </div>
      </main>
      <Footer />
    </div>);
};

export const VerifyCertificatePage = () => {
    const [vid, setVid] = useState('');
    const [result, setResult] = useState(null);
    const [error, setError] = useState(null);

    const verify = async (e) => {
        e.preventDefault();
        setError(null);
        setResult(null);
        try {
            const res = await api.get(`/public/certificates/verify/${encodeURIComponent(vid)}/`);
            setResult(res.data.certificate);
        }
        catch {
            setError('Certificate Verification ID not found in Oracle records.');
        }
    };

    return (<div className="min-h-screen flex flex-col">
      <PublicNavbar />
      <main className="max-w-xl mx-auto px-4 sm:px-6 py-12 w-full flex-1">
        <div className="lms-card p-8 space-y-5">
          <h1 className="text-2xl font-extrabold flex items-center gap-2">
            <ShieldCheck className="h-6 w-6 text-green-600"/> Verify LMS Certificate
          </h1>
          <form onSubmit={verify} className="flex gap-2">
            <input required placeholder="Enter Verification ID (e.g. LMS-CERT-2026-...)" value={vid} onChange={(e) => setVid(e.target.value)} className="flex-1 px-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm"/>
            <button className="px-5 py-2.5 rounded-xl bg-blue-600 text-white text-sm font-semibold">
              Verify
            </button>
          </form>
          {error && <div className="p-3 rounded-xl bg-red-50 text-red-700 text-sm">{error}</div>}
          {result && (<div className="p-4 rounded-xl bg-green-50 dark:bg-green-950/40 border border-green-200 dark:border-green-800 space-y-1 text-sm">
              <div className="font-bold text-green-700 dark:text-green-300 flex items-center gap-1.5">
                <Award className="h-4 w-4"/> Authentic LMS Certificate
              </div>
              <div>Recipient: <strong>{result.first_name} {result.last_name}</strong> ({result.student_code})</div>
              <div>Course: <strong>{result.course_title}</strong></div>
              <div>Score: {result.final_score}% • Issued: {String(result.issued_at).slice(0, 10)}</div>
            </div>)}
        </div>
      </main>
      <Footer />
    </div>);
};

