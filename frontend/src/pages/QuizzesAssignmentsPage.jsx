import React, { useEffect, useState } from 'react';
import { Award, CheckCircle2, ClipboardList, Clock, Play, Sparkles, TrendingUp, XCircle } from 'lucide-react';
import api from '../services/api';
import { DashboardLayout } from '../layouts/DashboardLayout';

export const QuizzesPage = () => {
    const [historyData, setHistoryData] = useState(null);
    const [courseId, setCourseId] = useState(1);
    const [difficulty, setDifficulty] = useState('EASY');
    const [topicTag, setTopicTag] = useState('');
    const [activeAttempt, setActiveAttempt] = useState(null);
    const [answers, setAnswers] = useState({});
    const [secondsLeft, setSecondsLeft] = useState(0);
    const [result, setResult] = useState(null);
    const [error, setError] = useState(null);
    const [busy, setBusy] = useState(false);

    const loadHistory = () => {
        api.get('/tests/history/').then((res) => {
            setHistoryData(res.data);
            if (res.data.courses?.length && !courseId) {
                setCourseId(res.data.courses[0].course_id);
            }
        });
    };

    useEffect(() => {
        loadHistory();
    }, []);

    useEffect(() => {
        if (!activeAttempt || secondsLeft <= 0)
            return;
        const t = setInterval(() => setSecondsLeft((s) => Math.max(0, s - 1)), 1000);
        return () => clearInterval(t);
    }, [activeAttempt, secondsLeft]);

    const startTest = async () => {
        setError(null);
        setResult(null);
        setBusy(true);
        try {
            const res = await api.post('/tests/start/', {
                course_id: courseId,
                difficulty,
                topic_tag: topicTag,
            });
            setActiveAttempt(res.data);
            setAnswers({});
            setSecondsLeft(res.data.time_limit_sec || 600);
        }
        catch (err) {
            setError(err.response?.data?.error || 'Unable to start randomized test.');
        }
        finally {
            setBusy(false);
        }
    };

    const submitTest = async () => {
        if (!activeAttempt)
            return;
        setBusy(true);
        try {
            const timeTaken = (activeAttempt.time_limit_sec || 600) - secondsLeft;
            const res = await api.post(`/tests/${activeAttempt.attempt_id}/submit/`, {
                answers,
                time_taken_sec: timeTaken,
            });
            setResult(res.data);
            setActiveAttempt(null);
            loadHistory();
        }
        catch (err) {
            setError(err.response?.data?.error || 'Submission failed.');
        }
        finally {
            setBusy(false);
        }
    };

    const courses = historyData?.courses || [];
    const dailyLimit = historyData?.daily_limit || 3;

    return (<DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold flex items-center gap-2">
            <Award className="h-6 w-6 text-blue-600"/> Randomized Course Assessments
          </h1>
          <p className="text-sm text-slate-500">
            Unique question sets per attempt • Daily cap: {dailyLimit} tests per course per day.
          </p>
        </div>

        {error && (<div className="p-3.5 rounded-xl bg-red-50 dark:bg-red-950/40 border border-red-200 text-red-700 dark:text-red-300 text-sm">
            {error}
          </div>)}

        {/* Active Test Runner */}
        {activeAttempt ? (<div className="lms-card p-6 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 dark:border-slate-800 pb-4">
              <div>
                <span className="text-xs font-bold uppercase text-blue-600">{activeAttempt.difficulty} Assessment</span>
                <h2 className="text-lg font-bold">Attempt #{activeAttempt.attempt_id}</h2>
              </div>
              <div className="px-3.5 py-1.5 rounded-xl bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300 text-sm font-bold flex items-center gap-1.5">
                <Clock className="h-4 w-4"/>
                {Math.floor(secondsLeft / 60)}:{String(secondsLeft % 60).padStart(2, '0')}
              </div>
            </div>

            <div className="space-y-5">
              {(activeAttempt.questions || []).map((q, idx) => (<div key={q.question_id} className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/50 space-y-3">
                  <div className="flex items-center justify-between text-xs text-slate-500">
                    <span className="font-bold text-blue-600">Q{idx + 1} • {q.question_type}</span>
                    <span>{q.topic_tag} • +{q.xp_value} XP</span>
                  </div>
                  <p className="font-semibold text-sm">{q.prompt_text}</p>
                  {q.code_snippet && (<pre className="p-3 rounded-xl bg-slate-900 text-sky-200 text-xs font-mono overflow-x-auto">
                      {q.code_snippet}
                    </pre>)}

                  {q.question_type === 'CODING' ? (<textarea rows={5} placeholder="Write your Python solution..." value={answers[String(q.question_id)] || ''} onChange={(e) => setAnswers({ ...answers, [String(q.question_id)]: e.target.value })} className="w-full p-3 rounded-xl bg-slate-900 text-sky-200 font-mono text-xs border border-slate-700"/>) : (<div className="grid sm:grid-cols-2 gap-2">
                      {(q.options || []).map((opt) => {
                        const selected = answers[String(q.question_id)] === opt;
                        return (<button key={opt} type="button" onClick={() => setAnswers({ ...answers, [String(q.question_id)]: opt })} className={`text-left px-3.5 py-2.5 rounded-xl border text-xs font-medium transition ${selected
                                ? 'bg-blue-600 text-white border-blue-600'
                                : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700 hover:border-blue-400'}`}>
                            {opt}
                          </button>);
                    })}
                    </div>)}
                </div>))}
            </div>

            <div className="flex justify-end gap-3">
              <button onClick={() => setActiveAttempt(null)} className="px-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold">
                Cancel
              </button>
              <button disabled={busy} onClick={submitTest} className="px-6 py-2.5 rounded-xl bg-green-600 hover:bg-green-700 text-white text-xs font-bold">
                {busy ? 'Evaluating...' : 'Submit Assessment'}
              </button>
            </div>
          </div>) : (<div className="lms-card p-6 grid md:grid-cols-4 gap-4 items-end">
            <div>
              <label className="block text-xs font-semibold text-slate-500 mb-1">Course</label>
              <select value={courseId} onChange={(e) => setCourseId(Number(e.target.value))} className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm">
                {courses.map((c) => (<option key={c.course_id} value={c.course_id}>
                    {c.title} ({c.used_today}/{dailyLimit} today)
                  </option>))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-500 mb-1">Difficulty</label>
              <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm">
                <option value="EASY">Easy</option>
                <option value="MEDIUM">Medium</option>
                <option value="HARD">Hard</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-500 mb-1">Topic (Optional)</label>
              <input placeholder="e.g. Functions, OOP" value={topicTag} onChange={(e) => setTopicTag(e.target.value)} className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm"/>
            </div>
            <button disabled={busy} onClick={startTest} className="py-2.5 px-5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-sm font-bold flex items-center justify-center gap-2">
              <Play className="h-4 w-4"/> Start Randomized Test
            </button>
          </div>)}

        {/* Evaluation Result */}
        {result && (<div className="lms-card p-6 space-y-4 border-l-4 border-l-blue-600">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="text-xl font-extrabold">
                  Score: {result.score_pct}% ({result.correct_count}/{result.total_questions})
                </h2>
                <p className="text-xs text-green-600 font-semibold flex items-center gap-1 mt-1">
                  <Sparkles className="h-3.5 w-3.5"/> +{result.xp_gained} XP awarded & streak updated!
                </p>
              </div>
              <div className="flex gap-2 text-xs">
                {result.strengths?.length > 0 && (<span className="px-3 py-1 rounded-full bg-green-100 text-green-700 font-semibold">
                    Strengths: {result.strengths.join(', ')}
                  </span>)}
                {result.weaknesses?.length > 0 && (<span className="px-3 py-1 rounded-full bg-amber-100 text-amber-800 font-semibold">
                    Review: {result.weaknesses.join(', ')}
                  </span>)}
              </div>
            </div>

            <div className="space-y-2.5">
              {(result.results || []).map((r) => (<div key={r.question_id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 text-xs space-y-1">
                  <div className="flex items-center gap-1.5 font-bold">
                    {r.is_correct ? (<CheckCircle2 className="h-4 w-4 text-green-600"/>) : (<XCircle className="h-4 w-4 text-red-600"/>)}
                    <span>{r.prompt_text}</span>
                  </div>
                  <div className="text-slate-500">
                    Your Answer: <strong>{r.user_answer || '—'}</strong> • Correct: <strong>{r.correct_answer}</strong>
                  </div>
                  {r.explanation && <div className="text-blue-600 dark:text-sky-400">{r.explanation}</div>}
                </div>))}
            </div>
          </div>)}

        {/* Topic Strength / Weakness & Attempt History */}
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="lms-card p-5 space-y-3">
            <h3 className="font-bold flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-blue-600"/> Topic Strengths & Weaknesses
            </h3>
            {(historyData?.topic_stats || []).length === 0 ? (<p className="text-xs text-slate-500">Complete a test to unlock topic analytics.</p>) : (<div className="space-y-2.5">
                {historyData.topic_stats.map((t) => (<div key={t.topic_tag} className="space-y-1">
                    <div className="flex justify-between text-xs font-semibold">
                      <span>{t.topic_tag}</span>
                      <span>{t.accuracy_pct}%</span>
                    </div>
                    <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
                      <div className={`h-full ${Number(t.accuracy_pct) >= 70 ? 'bg-green-500' : 'bg-amber-500'}`} style={{ width: `${t.accuracy_pct}%` }}/>
                    </div>
                  </div>))}
              </div>)}
          </div>

          <div className="lms-card p-5 space-y-3">
            <h3 className="font-bold">Recent Assessment History</h3>
            {(historyData?.attempts || []).length === 0 ? (<p className="text-xs text-slate-500">No attempts yet.</p>) : (<div className="space-y-2 max-h-64 overflow-y-auto">
                {historyData.attempts.map((a) => (<div key={a.attempt_id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 flex items-center justify-between text-xs">
                    <div>
                      <div className="font-bold">{a.course_title}</div>
                      <div className="text-slate-400">{a.difficulty} • {String(a.started_at).slice(0, 10)}</div>
                    </div>
                    <div className="text-right">
                      <div className="font-extrabold text-blue-600">{a.score_pct}%</div>
                      <div className="text-amber-600">+{a.xp_earned} XP</div>
                    </div>
                  </div>))}
              </div>)}
          </div>
        </div>
      </div>
    </DashboardLayout>);
};

export const AssignmentsPage = () => {
    const [items, setItems] = useState([]);
    const [selected, setSelected] = useState(null);
    const [subText, setSubText] = useState('');
    const [codeUrl, setCodeUrl] = useState('');
    const [msg, setMsg] = useState(null);

    const load = () => {
        api.get('/assignments/').then((res) => setItems(res.data.assignments || []));
    };

    useEffect(() => {
        load();
    }, []);

    const submit = async (e) => {
        e.preventDefault();
        const res = await api.post(`/assignments/${selected.assignment_id}/submit/`, {
            submission_text: subText,
            code_url: codeUrl,
        });
        setMsg(`${res.data.message} ${res.data.xp_gained ? `(+${res.data.xp_gained} XP)` : ''}`);
        setSelected(null);
        setSubText('');
        setCodeUrl('');
        load();
    };

    return (<DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold flex items-center gap-2">
            <ClipboardList className="h-6 w-6 text-blue-600"/> Course Assignments
          </h1>
          <p className="text-sm text-slate-500">Submit practical tasks to earn verified XP and maintain streaks.</p>
        </div>

        {msg && <div className="p-3 rounded-xl bg-green-50 text-green-700 text-sm">{msg}</div>}

        <div className="grid md:grid-cols-2 gap-5">
          {items.map((a) => (<div key={a.assignment_id} className="lms-card p-5 space-y-3 flex flex-col justify-between">
              <div className="space-y-2">
                <div className="flex items-center justify-between text-xs font-bold">
                  <span className="text-blue-600">{a.course_title}</span>
                  <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-800">+{a.xp_reward} XP</span>
                </div>
                <h3 className="font-bold text-base">{a.title}</h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">{a.description}</p>
              </div>
              <div className="pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs">
                <span className={a.sub_status ? 'text-green-600 font-bold' : 'text-amber-600 font-semibold'}>
                  {a.sub_status ? `Status: ${a.sub_status}` : 'Pending Submission'}
                </span>
                <button onClick={() => {
                setSelected(a);
                setSubText(a.submission_text || '');
                setCodeUrl(a.code_url || '');
            }} className="px-4 py-1.5 rounded-xl bg-blue-600 text-white font-semibold">
                  {a.sub_status ? 'Update Submission' : 'Submit Solution'}
                </button>
              </div>
            </div>))}
        </div>

        {selected && (<div className="fixed inset-0 z-50 bg-slate-950/60 flex items-center justify-center p-4">
            <form onSubmit={submit} className="lms-card max-w-lg w-full p-6 space-y-4">
              <h2 className="text-lg font-extrabold">Submit: {selected.title}</h2>
              <textarea rows={5} required placeholder="Paste your solution explanation or code..." value={subText} onChange={(e) => setSubText(e.target.value)} className="w-full p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm"/>
              <input placeholder="GitHub / Gist URL (optional)" value={codeUrl} onChange={(e) => setCodeUrl(e.target.value)} className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm"/>
              <div className="flex justify-end gap-2">
                <button type="button" onClick={() => setSelected(null)} className="px-4 py-2 rounded-xl border text-xs font-semibold">
                  Cancel
                </button>
                <button className="px-5 py-2 rounded-xl bg-blue-600 text-white text-xs font-bold">
                  Submit Assignment
                </button>
              </div>
            </form>
          </div>)}
      </div>
    </DashboardLayout>);
};

