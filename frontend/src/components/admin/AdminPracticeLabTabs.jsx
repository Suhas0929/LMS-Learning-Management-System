import React, { useEffect, useState } from 'react';
import { Code2, ExternalLink, FolderGit2, Trash2, Trophy } from 'lucide-react';
import api, { safeHref } from '../../services/api';

export const AdminCodingTab = ({ courses, onToast, onConfirm }) => {
    const [problems, setProblems] = useState([]);
    const [bugs, setBugs] = useState([]);
    const [form, setForm] = useState({
        course_id: String(courses[0]?.course_id || ''),
        title: '',
        category: 'Algorithms',
        difficulty: 'MEDIUM',
        description: '',
        constraints_text: 'Time <= 3000ms, Memory <= 256MB',
        time_limit_ms: '3000',
        memory_limit_mb: '256',
        allowed_languages: 'python,javascript,java,c,cpp,sql',
        xp_reward: '75',
        starter_code_json: JSON.stringify({ python: "def solve():\n    pass\n" }, null, 2),
        test_cases_json: JSON.stringify([{ input: '2 3', expected: '5' }], null, 2),
    });

    const load = async () => {
        try {
            const res = await api.get('/admin/coding/');
            setProblems(res.data.problems || []);
            setBugs(res.data.bug_reports || []);
        }
        catch {
            onToast('Failed to load coding challenges', true);
        }
    };

    useEffect(() => {
        load();
    }, []);

    const createProblem = async (e) => {
        e.preventDefault();
        try {
            await api.post('/admin/coding/', {
                ...form,
                course_id: form.course_id ? Number(form.course_id) : null,
                time_limit_ms: Number(form.time_limit_ms),
                memory_limit_mb: Number(form.memory_limit_mb),
                xp_reward: Number(form.xp_reward),
            });
            setForm((f) => ({ ...f, title: '', description: '' }));
            onToast('Coding problem published to Sandbox Playground.');
            load();
        }
        catch (err) {
            onToast(err?.response?.data?.error || 'Failed to create problem', true);
        }
    };

    return (<div className="grid xl:grid-cols-12 gap-5">
      <form onSubmit={createProblem} className="xl:col-span-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
        <h3 className="text-sm font-bold flex items-center gap-2"><Code2 className="w-4 h-4 text-blue-600"/> Add Sandboxed Coding Challenge</h3>
        <input required placeholder="Problem Title" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
        <div className="grid grid-cols-3 gap-2">
          <select value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs">
            <option value="EASY">Easy</option><option value="MEDIUM">Medium</option><option value="HARD">Hard</option>
          </select>
          <input placeholder="Category" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
          <input type="number" placeholder="XP" value={form.xp_reward} onChange={(e) => setForm({ ...form, xp_reward: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
        </div>
        <textarea required rows={3} placeholder="Problem Statement..." value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
        <div className="grid grid-cols-3 gap-2">
          <input type="number" placeholder="Time ms" value={form.time_limit_ms} onChange={(e) => setForm({ ...form, time_limit_ms: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
          <input type="number" placeholder="Mem MB" value={form.memory_limit_mb} onChange={(e) => setForm({ ...form, memory_limit_mb: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
          <input placeholder="Languages" value={form.allowed_languages} onChange={(e) => setForm({ ...form, allowed_languages: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
        </div>
        <textarea rows={3} placeholder="Starter Code JSON" value={form.starter_code_json} onChange={(e) => setForm({ ...form, starter_code_json: e.target.value })} className="w-full font-mono rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-[11px]"/>
        <textarea rows={3} placeholder="Hidden Test Cases JSON" value={form.test_cases_json} onChange={(e) => setForm({ ...form, test_cases_json: e.target.value })} className="w-full font-mono rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-[11px]"/>
        <button className="w-full py-2.5 rounded-xl bg-blue-600 text-white text-xs font-bold">Publish Problem</button>
      </form>

      <div className="xl:col-span-7 space-y-4">
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-2.5 max-h-[450px] overflow-y-auto">
          <h3 className="text-sm font-bold">Playground Problems ({problems.length})</h3>
          {problems.map((p) => (<div key={p.problem_id} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-2 text-xs">
              <div>
                <p className="font-bold">{p.title} <span className="text-blue-600">({p.difficulty})</span></p>
                <p className="text-slate-500">
                  {p.sub_count ?? 0} Submissions ({p.accepted_count ?? 0} Accepted) • {p.time_limit_ms ?? 3000}ms / {p.memory_limit_mb ?? 256}MB • +{p.xp_reward} XP
                </p>
              </div>
              <button onClick={() => onConfirm({
                title: 'Delete Coding Problem',
                message: `Remove "${p.title}" from the playground?`,
                danger: true,
                onConfirm: async () => {
                    await api.delete(`/admin/coding/${p.problem_id}/`);
                    onToast('Problem deleted.');
                    load();
                },
            })} className="text-rose-500 p-1.5 hover:bg-rose-50 rounded">
                <Trash2 className="w-4 h-4"/>
              </button>
            </div>))}
        </div>

        {bugs.length > 0 && (<div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2">
            <h4 className="text-xs font-bold uppercase text-amber-600">Reported Problem Bugs ({bugs.length})</h4>
            {bugs.map((b) => (<div key={b.report_id} className="p-2.5 rounded-xl bg-amber-50 dark:bg-amber-950/30 text-xs">
                <strong>{b.subject}</strong> — {b.details} ({b.status})
              </div>))}
          </div>)}
      </div>
    </div>);
};

export const AdminCompetitionsTab = ({ courses, onToast, onConfirm }) => {
    const [comps, setComps] = useState([]);
    const [results, setResults] = useState([]);
    const [form, setForm] = useState({
        course_id: String(courses[0]?.course_id || ''),
        title: '',
        comp_type: 'CODING',
        difficulty: 'MEDIUM',
        description: '',
        time_limit_min: '30',
        xp_reward: '250',
        duration_days: '14',
    });

    const load = async () => {
        try {
            const res = await api.get('/admin/competitions/');
            setComps(res.data.competitions || []);
            setResults(res.data.results || []);
        }
        catch {
            onToast('Failed to load competitions', true);
        }
    };

    useEffect(() => {
        load();
    }, []);

    const createComp = async (e) => {
        e.preventDefault();
        try {
            await api.post('/admin/competitions/', {
                ...form,
                course_id: form.course_id ? Number(form.course_id) : null,
                time_limit_min: Number(form.time_limit_min),
                xp_reward: Number(form.xp_reward),
                duration_days: Number(form.duration_days),
            });
            setForm((f) => ({ ...f, title: '', description: '' }));
            onToast('Competition scheduled & active.');
            load();
        }
        catch (err) {
            onToast(err?.response?.data?.error || 'Failed to schedule competition', true);
        }
    };

    const toggleActive = async (c) => {
        await api.put(`/admin/competitions/${c.competition_id}/`, { is_active: c.is_active ? 0 : 1 });
        onToast('Competition status updated.');
        load();
    };

    return (<div className="space-y-5">
      <div className="grid xl:grid-cols-12 gap-5">
        <form onSubmit={createComp} className="xl:col-span-4 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <h3 className="text-sm font-bold flex items-center gap-2"><Trophy className="w-4 h-4 text-amber-500"/> Schedule Competition</h3>
          <input required placeholder="Competition Title" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
          <div className="grid grid-cols-2 gap-2">
            <select value={form.comp_type} onChange={(e) => setForm({ ...form, comp_type: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs">
              <option value="CODING">Coding Challenge</option>
              <option value="QUIZ">Programming Quiz</option>
              <option value="APTITUDE">Aptitude Test</option>
              <option value="OUTPUT_PREDICTION">Output Prediction</option>
              <option value="DEBUGGING">Debugging</option>
            </select>
            <select value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs">
              <option value="EASY">Easy</option><option value="MEDIUM">Medium</option><option value="HARD">Hard</option>
            </select>
          </div>
          <select value={form.course_id} onChange={(e) => setForm({ ...form, course_id: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs">
            <option value="">Platform-Wide</option>
            {courses.map((c) => <option key={c.course_id} value={c.course_id}>{c.title}</option>)}
          </select>
          <textarea rows={2} placeholder="Rules & description..." value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
          <div className="grid grid-cols-3 gap-2">
            <input type="number" placeholder="Mins" value={form.time_limit_min} onChange={(e) => setForm({ ...form, time_limit_min: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
            <input type="number" placeholder="XP" value={form.xp_reward} onChange={(e) => setForm({ ...form, xp_reward: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
            <input type="number" placeholder="Days open" value={form.duration_days} onChange={(e) => setForm({ ...form, duration_days: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
          </div>
          <button className="w-full py-2.5 rounded-xl bg-blue-600 text-white text-xs font-bold">Launch Competition</button>
        </form>

        <div className="xl:col-span-8 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <h3 className="text-sm font-bold">All Competitions ({comps.length})</h3>
          {comps.map((c) => (<div key={c.competition_id} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 flex flex-wrap items-center justify-between gap-2 text-xs">
              <div>
                <p className="font-bold">{c.title} <span className="text-blue-600">({c.comp_type})</span></p>
                <p className="text-slate-500">{c.participants ?? 0} Participants • {c.time_limit_min}m • +{c.xp_reward} XP</p>
              </div>
              <div className="flex items-center gap-2">
                <button onClick={() => toggleActive(c)} className={`px-2.5 py-1 rounded-lg font-bold ${c.is_active ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-200 text-slate-600'}`}>
                  {c.is_active ? 'Active' : 'Closed'}
                </button>
                <button onClick={() => onConfirm({
                title: 'Delete Competition',
                message: `Delete "${c.title}"?`,
                danger: true,
                onConfirm: async () => {
                    await api.delete(`/admin/competitions/${c.competition_id}/`);
                    onToast('Competition deleted.');
                    load();
                },
            })} className="text-rose-500 p-1.5 hover:bg-rose-50 rounded">
                  <Trash2 className="w-4 h-4"/>
                </button>
              </div>
            </div>))}
        </div>
      </div>

      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 overflow-x-auto">
        <h3 className="text-sm font-bold mb-3">Server-Verified Competition Standings</h3>
        <table className="w-full text-xs">
          <thead>
            <tr className="text-left text-slate-500 border-b border-slate-200 dark:border-slate-800">
              <th className="py-2">Competition</th>
              <th className="py-2">Student</th>
              <th className="py-2">Score</th>
              <th className="py-2">Time (sec)</th>
              <th className="py-2">XP Earned</th>
            </tr>
          </thead>
          <tbody>
            {results.map((r) => (<tr key={r.submission_id} className="border-b border-slate-100 dark:border-slate-800">
                <td className="py-2 font-semibold">{r.comp_title}</td>
                <td className="py-2">{r.student_name} ({r.student_code})</td>
                <td className="py-2 font-bold text-blue-600">{r.score}/{r.max_score}</td>
                <td className="py-2">{r.time_taken_sec}s</td>
                <td className="py-2 font-bold text-emerald-600">+{r.xp_earned} XP</td>
              </tr>))}
          </tbody>
        </table>
      </div>
    </div>);
};

export const AdminProjectsTab = ({ courses, onToast }) => {
    const [projects, setProjects] = useState([]);
    const [submissions, setSubmissions] = useState([]);
    const [reviewMap, setReviewMap] = useState({});
    const [form, setForm] = useState({
        course_id: String(courses[0]?.course_id || ''),
        title: '',
        category: 'Backend API',
        tech_stack: 'Python, Django, Oracle SQL',
        difficulty: 'INTERMEDIATE',
        description: '',
        skills_required: 'SQL, REST APIs, Security',
        xp_reward: '350',
        estimated_hours: '15',
    });

    const load = async () => {
        try {
            const res = await api.get('/admin/projects/');
            setProjects(res.data.projects || []);
            setSubmissions(res.data.submissions || []);
        }
        catch {
            onToast('Failed to load Project Lab data', true);
        }
    };

    useEffect(() => {
        load();
    }, []);

    const createProject = async (e) => {
        e.preventDefault();
        try {
            await api.post('/admin/projects/', {
                ...form,
                course_id: form.course_id ? Number(form.course_id) : null,
                xp_reward: Number(form.xp_reward),
                estimated_hours: Number(form.estimated_hours),
            });
            setForm((f) => ({ ...f, title: '', description: '' }));
            onToast('Real-world project created.');
            load();
        }
        catch (err) {
            onToast(err?.response?.data?.error || 'Failed to add project', true);
        }
    };

    const evaluate = async (psid, statusVal) => {
        const r = reviewMap[psid] || { score: '90', feedback: 'Strong architecture & SQL optimization.' };
        try {
            await api.put(`/admin/projects/submissions/${psid}/`, {
                score: Number(r.score || 90),
                feedback: r.feedback,
                status: statusVal,
            });
            onToast(`Project submission marked ${statusVal}.`);
            load();
        }
        catch {
            onToast('Evaluation failed', true);
        }
    };

    return (<div className="grid xl:grid-cols-12 gap-5">
      <form onSubmit={createProject} className="xl:col-span-4 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
        <h3 className="text-sm font-bold flex items-center gap-2"><FolderGit2 className="w-4 h-4 text-blue-600"/> Add Real-World Project</h3>
        <input required placeholder="Project Title" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
        <div className="grid grid-cols-2 gap-2">
          <input placeholder="Category" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
          <select value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs">
            <option value="BEGINNER">Beginner</option><option value="INTERMEDIATE">Intermediate</option><option value="ADVANCED">Advanced</option>
          </select>
        </div>
        <input placeholder="Tech Stack" value={form.tech_stack} onChange={(e) => setForm({ ...form, tech_stack: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
        <textarea required rows={3} placeholder="Requirements & Problem Statement..." value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
        <button className="w-full py-2.5 rounded-xl bg-blue-600 text-white text-xs font-bold">Publish Project</button>
        <div className="pt-3 border-t border-slate-200 dark:border-slate-800 space-y-1.5 text-xs">
          <p className="font-bold text-slate-500">Catalog ({projects.length})</p>
          {projects.map((p) => (<div key={p.project_id} className="p-2 rounded-lg bg-slate-50 dark:bg-slate-800">
              <span className="font-semibold">{p.title}</span> • <span className="text-blue-600">{p.difficulty}</span>
            </div>))}
        </div>
      </form>

      <div className="xl:col-span-8 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
        <h3 className="text-sm font-bold">Student GitHub & Portfolio Submissions ({submissions.length})</h3>
        {submissions.length === 0 ? (<p className="text-xs text-slate-400 py-8 text-center">No student project submissions yet.</p>) : (submissions.map((s) => (<div key={s.proj_sub_id} className="p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 space-y-2 text-xs">
              <div className="flex flex-wrap justify-between gap-2 font-bold">
                <span>{s.student_name} ({s.student_code}) — {s.project_title}</span>
                <span className="text-blue-600">{s.status} {s.score != null ? `• ${s.score}/100` : ''}</span>
              </div>
              {s.repo_url && (<a href={safeHref(s.repo_url)} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-blue-600 hover:underline">
                  {s.repo_url} <ExternalLink className="w-3 h-3"/>
                </a>)}
              <div className="flex flex-wrap gap-2">
                <input type="number" placeholder="Score" value={reviewMap[s.proj_sub_id]?.score ?? String(s.score ?? 90)} onChange={(e) => setReviewMap({ ...reviewMap, [s.proj_sub_id]: { ...(reviewMap[s.proj_sub_id] || { feedback: '' }), score: e.target.value } })} className="w-20 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2.5 py-1.5 text-xs"/>
                <input placeholder="Review feedback..." value={reviewMap[s.proj_sub_id]?.feedback ?? s.feedback ?? ''} onChange={(e) => setReviewMap({ ...reviewMap, [s.proj_sub_id]: { ...(reviewMap[s.proj_sub_id] || { score: '90' }), feedback: e.target.value } })} className="flex-1 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2.5 py-1.5 text-xs"/>
                <button onClick={() => evaluate(s.proj_sub_id, 'EVALUATED')} className="px-3 py-1.5 rounded-xl bg-emerald-600 text-white font-bold">
                  Approve
                </button>
                <button onClick={() => evaluate(s.proj_sub_id, 'REVISION_NEEDED')} className="px-3 py-1.5 rounded-xl bg-amber-500 text-white font-bold">
                  Request Revision
                </button>
              </div>
            </div>)))}
      </div>
    </div>);
};

