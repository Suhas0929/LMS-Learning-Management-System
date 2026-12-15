import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Editor from '@monaco-editor/react';
import { Clock, Mic, MicOff, Play, Send, Sparkles, Volume2, } from 'lucide-react';
import api from '../services/api';
import { DashboardLayout } from '../layouts/DashboardLayout';
import { useAuth } from '../context/AuthContext';

export const InterviewSimulatorPage = () => {
    const { theme } = useAuth();
    const [data, setData] = useState(null);
    const [jobRole, setJobRole] = useState('Backend & Oracle Systems Engineer');
    const [difficulty, setDifficulty] = useState('INTERMEDIATE');
    const [selectedTopics, setSelectedTopics] = useState(['Python', 'SQL', 'Aptitude']);
    const [durationMin, setDurationMin] = useState(20);

    // Active Mock Session
    const [session, setSession] = useState(null);
    const [answers, setAnswers] = useState({});
    const [timeLeft, setTimeLeft] = useState(0);
    const [report, setReport] = useState(null);
    const [busy, setBusy] = useState(false);

    // Optional Voice Mode (Web Speech API)
    const [listeningQid, setListeningQid] = useState(null);

    const loadData = async () => {
        const res = await api.get('/interviews/');
        setData(res.data);
    };

    useEffect(() => {
        loadData();
    }, []);

    useEffect(() => {
        if (!session || timeLeft <= 0)
            return;
        const timer = setInterval(() => {
            setTimeLeft((t) => (t <= 1 ? 0 : t - 1));
        }, 1000);
        return () => clearInterval(timer);
    }, [session, timeLeft]);

    const toggleTopic = (tp) => {
        setSelectedTopics((prev) => (prev.includes(tp) ? prev.filter((x) => x !== tp) : [...prev, tp]));
    };

    const startSession = async (e) => {
        e.preventDefault();
        setBusy(true);
        setReport(null);
        try {
            const res = await api.post('/interviews/', {
                job_role: jobRole,
                difficulty,
                topics: selectedTopics.length ? selectedTopics : ['Python', 'SQL'],
                duration_min: durationMin,
            });
            const initAns = {};
            (res.data.questions || []).forEach((q) => {
                if (q.type === 'CODING' && q.starter)
                    initAns[q.id] = q.starter;
            });
            setAnswers(initAns);
            setSession(res.data);
            setTimeLeft((res.data.duration_min || 20) * 60);
        }
        finally {
            setBusy(false);
        }
    };

    const submitSession = async () => {
        if (!session)
            return;
        setBusy(true);
        try {
            const res = await api.post(`/interviews/${session.session_id}/submit/`, { answers });
            setReport(res.data);
            setSession(null);
            loadData();
        }
        finally {
            setBusy(false);
        }
    };

    const speakPrompt = (text) => {
        if ('speechSynthesis' in window) {
            window.speechSynthesis.cancel();
            const utter = new SpeechSynthesisUtterance(text);
            window.speechSynthesis.speak(utter);
        }
    };

    const toggleVoiceDictation = (qid) => {
        const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SpeechRec)
            return;
        if (listeningQid === qid) {
            setListeningQid(null);
            return;
        }
        const rec = new SpeechRec();
        rec.lang = 'en-US';
        rec.interimResults = false;
        setListeningQid(qid);
        rec.onresult = (event) => {
            const transcript = event.results?.[0]?.[0]?.transcript || '';
            if (transcript) {
                setAnswers((prev) => ({ ...prev, [qid]: `${prev[qid] || ''} ${transcript}`.trim() }));
            }
            setListeningQid(null);
        };
        rec.onerror = () => setListeningQid(null);
        rec.onend = () => setListeningQid(null);
        rec.start();
    };

    const formatTimer = (sec) => `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, '0')}`;

    return (<DashboardLayout>
      <div className="space-y-6">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-blue-600 dark:text-sky-400">
            Technical Interview Simulator • Written, Coding & Optional Voice Mode
          </span>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2 mt-1">
            <Mic className="h-6 w-6 text-blue-600"/> Mock Technical Interviews
          </h1>
        </div>

        {/* Active Timed Interview */}
        {session ? (<div className="space-y-5">
            <div className="lms-card p-5 flex flex-wrap justify-between items-center gap-3 sticky top-4 z-20 border-2 border-blue-600">
              <div>
                <div className="text-xs font-bold text-blue-600">{session.job_role} • {session.difficulty}</div>
                <div className="font-extrabold text-base">{session.questions.length} Technical Questions</div>
              </div>
              <div className="flex items-center gap-3">
                <span className="px-3.5 py-2 rounded-xl bg-amber-100 text-amber-900 font-mono text-sm font-extrabold flex items-center gap-1.5">
                  <Clock className="h-4 w-4"/> {formatTimer(timeLeft)}
                </span>
                <button disabled={busy} onClick={submitSession} className="px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold flex items-center gap-1.5">
                  <Send className="h-4 w-4"/> {busy ? 'Evaluating...' : 'Finish & Evaluate'}
                </button>
              </div>
            </div>

            {session.questions.map((q, idx) => (<div key={q.id} className="lms-card p-6 space-y-3">
                <div className="flex flex-wrap justify-between items-center gap-2">
                  <span className="px-2.5 py-0.5 rounded bg-blue-100 text-blue-700 text-xs font-bold">
                    Q{idx + 1} • {q.topic} ({q.type})
                  </span>
                  <div className="flex items-center gap-2">
                    <button type="button" onClick={() => speakPrompt(q.prompt)} className="text-xs font-semibold px-2.5 py-1 rounded-lg border border-slate-200 dark:border-slate-700 flex items-center gap-1">
                      <Volume2 className="h-3.5 w-3.5"/> Read Aloud
                    </button>
                    {q.type === 'WRITTEN' && (<button type="button" onClick={() => toggleVoiceDictation(q.id)} className={`text-xs font-semibold px-2.5 py-1 rounded-lg border flex items-center gap-1 ${listeningQid === q.id ? 'bg-rose-600 text-white border-rose-600' : 'border-slate-200 dark:border-slate-700'}`}>
                        {listeningQid === q.id ? <MicOff className="h-3.5 w-3.5"/> : <Mic className="h-3.5 w-3.5"/>}
                        {listeningQid === q.id ? 'Listening...' : 'Voice Answer'}
                      </button>)}
                  </div>
                </div>
                <p className="font-bold text-sm">{q.prompt}</p>
                {q.type === 'CODING' ? (<div className="h-52 rounded-xl overflow-hidden border border-slate-200 dark:border-slate-700">
                    <Editor height="100%" language={q.language || 'python'} theme={theme === 'dark' ? 'vs-dark' : 'light'} value={answers[q.id] || ''} onChange={(v) => setAnswers((a) => ({ ...a, [q.id]: v || '' }))} options={{ minimap: { enabled: false }, fontSize: 13 }}/>
                  </div>) : (<textarea rows={4} value={answers[q.id] || ''} onChange={(e) => setAnswers((a) => ({ ...a, [q.id]: e.target.value }))} placeholder="Type or dictate your structured technical response..." className="lms-input text-sm"/>)}
              </div>))}
          </div>) : (<div className="grid lg:grid-cols-12 gap-6">
            {/* Configuration Panel */}
            <form onSubmit={startSession} className="lg:col-span-5 lms-card p-6 space-y-4 h-fit">
              <h2 className="font-bold text-lg flex items-center gap-2">
                <Sparkles className="h-5 w-5 text-amber-500"/> Configure Mock Interview
              </h2>
              <div>
                <label className="text-xs font-semibold text-slate-500 block mb-1">Target Job Role</label>
                <select value={jobRole} onChange={(e) => setJobRole(e.target.value)} className="lms-input text-sm">
                  {(data?.roles || ['Backend & Oracle Systems Engineer']).map((r) => (<option key={r} value={r}>{r}</option>))}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs font-semibold text-slate-500 block mb-1">Difficulty Level</label>
                  <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="lms-input text-sm">
                    <option value="BEGINNER">Beginner</option>
                    <option value="INTERMEDIATE">Intermediate</option>
                    <option value="ADVANCED">Advanced</option>
                  </select>
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-500 block mb-1">Time Limit (min)</label>
                  <input type="number" min={10} max={60} value={durationMin} onChange={(e) => setDurationMin(Number(e.target.value))} className="lms-input text-sm"/>
                </div>
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-500 block mb-1">Focus Topics</label>
                <div className="flex flex-wrap gap-1.5">
                  {(data?.topics || ['Python', 'Java', 'SQL', 'Aptitude']).map((tp) => {
                const active = selectedTopics.includes(tp);
                return (<button type="button" key={tp} onClick={() => toggleTopic(tp)} className={`px-3 py-1 rounded-lg text-xs font-bold border ${active ? 'bg-blue-600 text-white border-blue-600' : 'border-slate-200 dark:border-slate-700'}`}>
                        {tp}
                      </button>);
            })}
                </div>
              </div>
              <button disabled={busy} type="submit" className="w-full py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-sm font-bold flex items-center justify-center gap-2">
                <Play className="h-4 w-4"/> Start Timed Mock Interview
              </button>
            </form>

            {/* Latest Report & Past Sessions */}
            <div className="lg:col-span-7 space-y-6">
              {report && (<div className="lms-card p-6 space-y-4 border-t-4 border-t-green-600">
                  <div className="flex justify-between items-center">
                    <h3 className="font-extrabold text-lg">Interview Performance Report</h3>
                    <div className="text-2xl font-extrabold text-blue-600">{report.overall_score}%</div>
                  </div>
                  {report.xp_gained ? (<div className="text-xs font-bold text-green-600">+{report.xp_gained} XP awarded & daily streak updated!</div>) : null}

                  <div className="space-y-2">
                    {(report.report?.items || []).map((it) => (<div key={it.id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 text-xs space-y-1">
                        <div className="flex justify-between font-bold">
                          <span>{it.topic} ({it.type})</span>
                          <span>{it.score}/100</span>
                        </div>
                        <div className="text-slate-600 dark:text-slate-300">{it.feedback}</div>
                      </div>))}
                  </div>

                  {report.weak_areas?.length > 0 && (<div className="p-3.5 rounded-xl bg-amber-50 dark:bg-amber-950/30 text-xs space-y-2">
                      <div className="font-bold text-amber-800 dark:text-amber-300">
                        Weak Technical Areas Detected: {report.weak_areas.map((w) => `${w.topic} (${w.avg_score}%)`).join(', ')}
                      </div>
                      <div className="flex flex-wrap gap-2">
                        {(report.report?.recommended_courses || []).map((c) => (<Link key={c.course_id} to={`/courses/${c.slug}`} className="px-2.5 py-1 rounded-lg bg-white dark:bg-slate-900 border font-bold text-blue-600">
                            Recommended: {c.title}
                          </Link>))}
                      </div>
                    </div>)}
                </div>)}

              <div className="lms-card p-6 space-y-3">
                <h3 className="font-bold text-base">Interview History</h3>
                {(data?.sessions || []).length === 0 ? (<p className="text-xs text-slate-400">Complete a mock interview to view your score history & recommendations.</p>) : (<div className="space-y-2.5">
                    {data.sessions.map((s) => (<div key={s.session_id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 flex justify-between items-center text-xs">
                        <div>
                          <div className="font-bold">{s.job_role} ({s.difficulty})</div>
                          <div className="text-slate-400">Status: {s.status} • {s.duration_min} min</div>
                        </div>
                        <div className="text-sm font-extrabold text-blue-600">{s.overall_score}%</div>
                      </div>))}
                  </div>)}
              </div>
            </div>
          </div>)}
      </div>
    </DashboardLayout>);
};

