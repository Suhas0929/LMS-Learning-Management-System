import React, { useEffect, useState } from 'react';
import { Download, Eye, Search, Trash2, UserCheck, UserX, X } from 'lucide-react';
import api from '../../services/api';
import { downloadAuthenticatedCsv } from './adminTypes';

export const AdminStudentsTab = ({ onToast, onConfirm }) => {
    const [students, setStudents] = useState([]);
    const [q, setQ] = useState('');
    const [statusFilter, setStatusFilter] = useState('ALL');
    const [dossier, setDossier] = useState(null);

    const load = async () => {
        try {
            const params = new URLSearchParams();
            if (q.trim())
                params.set('q', q.trim());
            if (statusFilter !== 'ALL')
                params.set('status', statusFilter);
            const res = await api.get(`/admin/students/?${params.toString()}`);
            setStudents(res.data.students || []);
        }
        catch {
            onToast('Failed to load student directory', true);
        }
    };

    useEffect(() => {
        load();
    }, [statusFilter]);

    const openDossier = async (userId) => {
        try {
            const res = await api.get(`/admin/students/${userId}/`);
            setDossier(res.data);
        }
        catch {
            onToast('Failed to load student dossier', true);
        }
    };

    const toggleStatus = (student) => {
        const next = student.status === 'ACTIVE' ? 'SUSPENDED' : 'ACTIVE';
        onConfirm({
            title: `${next === 'SUSPENDED' ? 'Suspend' : 'Activate'} Student`,
            message: `${next === 'SUSPENDED' ? 'Suspend' : 'Reactivate'} ${student.first_name} ${student.last_name} (${student.student_code})?`,
            danger: next === 'SUSPENDED',
            confirmLabel: next === 'SUSPENDED' ? 'Suspend Account' : 'Activate Account',
            onConfirm: async () => {
                await api.patch(`/admin/students/${student.user_id}/status/`, { status: next });
                onToast(`Student status set to ${next}.`);
                await load();
            },
        });
    };

    return (<div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5"/>
            <input value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && load()} placeholder="Search name, email or LMS ID..." className="pl-9 pr-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs w-64"/>
          </div>
          <button onClick={load} className="px-3 py-1.5 rounded-xl bg-blue-600 text-white text-xs font-bold">
            Search
          </button>
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-1.5 text-xs">
            <option value="ALL">All Statuses</option>
            <option value="ACTIVE">Active</option>
            <option value="SUSPENDED">Suspended</option>
          </select>
        </div>

        <button onClick={() => downloadAuthenticatedCsv('/admin/students/?export=csv', 'lms_students.csv')} className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold hover:bg-slate-50 dark:hover:bg-slate-800">
          <Download className="w-3.5 h-3.5 text-blue-600"/> Export Students CSV
        </button>
      </div>

      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-x-auto shadow-sm">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs text-slate-500 border-b border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-800/40">
              <th className="p-3.5">LMS ID</th>
              <th className="p-3.5">Student</th>
              <th className="p-3.5">Level & XP</th>
              <th className="p-3.5">Enrolled / Certs</th>
              <th className="p-3.5">Status</th>
              <th className="p-3.5 text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            {students.map((s) => (<tr key={s.user_id} className="border-b border-slate-100 dark:border-slate-800/60 hover:bg-slate-50/50 dark:hover:bg-slate-800/30">
                <td className="p-3.5 font-mono text-xs text-blue-600 font-bold">{s.student_code}</td>
                <td className="p-3.5">
                  <p className="font-semibold text-slate-900 dark:text-white">{s.first_name} {s.last_name}</p>
                  <p className="text-xs text-slate-500">{s.email}</p>
                </td>
                <td className="p-3.5 text-xs">
                  <span className="font-bold">Lvl {s.current_level}</span> • {s.total_xp} XP
                </td>
                <td className="p-3.5 text-xs text-slate-600 dark:text-slate-300">
                  {s.enrolled_count ?? 0} Courses • {s.cert_count ?? 0} Certs
                </td>
                <td className="p-3.5">
                  <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold ${s.status === 'ACTIVE' ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'}`}>
                    {s.status}
                  </span>
                </td>
                <td className="p-3.5 text-right space-x-2">
                  <button onClick={() => openDossier(s.user_id)} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-semibold hover:bg-slate-100 dark:hover:bg-slate-800">
                    <Eye className="w-3.5 h-3.5 text-blue-600"/> Dossier
                  </button>
                  <button onClick={() => toggleStatus(s)} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-semibold hover:bg-slate-100 dark:hover:bg-slate-800">
                    {s.status === 'ACTIVE' ? <UserX className="w-3.5 h-3.5 text-rose-500"/> : <UserCheck className="w-3.5 h-3.5 text-emerald-500"/>}
                    {s.status === 'ACTIVE' ? 'Suspend' : 'Activate'}
                  </button>
                </td>
              </tr>))}
          </tbody>
        </table>
      </div>

      {/* Student Full Dossier Modal */}
      {dossier && (<div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 rounded-2xl max-w-4xl w-full max-h-[85vh] overflow-y-auto p-6 space-y-5">
            <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
              <div>
                <h3 className="text-lg font-black">{dossier.student?.first_name} {dossier.student?.last_name} ({dossier.student?.student_code})</h3>
                <p className="text-xs text-slate-500">{dossier.student?.email} • Skills: {dossier.student?.skills_list || 'Not specified'} • Streak: {dossier.student?.current_streak ?? 0}d</p>
              </div>
              <button onClick={() => setDossier(null)} className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800">
                <X className="w-5 h-5"/>
              </button>
            </div>
            <div className="grid md:grid-cols-2 gap-4 text-xs">
              <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 space-y-2">
                <h4 className="font-bold text-sm">Enrollments & Progress</h4>
                {(dossier.enrollments || []).map((e) => (<div key={e.enrollment_id} className="flex justify-between">
                    <span>{e.title}</span>
                    <span className="font-bold">{Math.round(Number(e.progress_pct || 0))}% ({e.status})</span>
                  </div>))}
                {(dossier.enrollments || []).length === 0 && <p className="text-slate-400">No enrollments.</p>}
              </div>
              <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 space-y-2">
                <h4 className="font-bold text-sm">Recent Assessment Results</h4>
                {(dossier.tests || []).map((a) => (<div key={a.attempt_id} className="flex justify-between">
                    <span>{a.course_title} ({a.difficulty})</span>
                    <span className="font-bold text-blue-600">{Math.round(Number(a.score_pct || 0))}%</span>
                  </div>))}
                {(dossier.tests || []).length === 0 && <p className="text-slate-400">No assessments taken.</p>}
              </div>
              <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 space-y-2">
                <h4 className="font-bold text-sm">Competition History</h4>
                {(dossier.competitions || []).map((c) => (<div key={c.submission_id} className="flex justify-between">
                    <span>{c.title}</span>
                    <span className="font-bold">{c.score}/{c.max_score}</span>
                  </div>))}
                {(dossier.competitions || []).length === 0 && <p className="text-slate-400">No competitions yet.</p>}
              </div>
              <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 space-y-2">
                <h4 className="font-bold text-sm">Project Submissions</h4>
                {(dossier.projects || []).map((p) => (<div key={p.proj_sub_id} className="flex justify-between">
                    <span>{p.title}</span>
                    <span className="font-bold">{p.score != null ? `${p.score}/100` : p.status}</span>
                  </div>))}
                {(dossier.projects || []).length === 0 && <p className="text-slate-400">No project submissions.</p>}
              </div>
            </div>
          </div>
        </div>)}
    </div>);
};

export const AdminAssessmentsTab = ({ courses, onToast, onConfirm }) => {
    const [subTab, setSubTab] = useState('questions');
    const [questions, setQuestions] = useState([]);
    const [assignments, setAssignments] = useState([]);
    const [submissions, setSubmissions] = useState([]);
    const [attempts, setAttempts] = useState([]);

    const [qForm, setQForm] = useState({
        course_id: String(courses[0]?.course_id || 1),
        topic_tag: 'SQL Joins',
        difficulty: 'MEDIUM',
        question_type: 'MCQ',
        prompt_text: '',
        optA: '',
        optB: '',
        optC: '',
        optD: '',
        correct_answer: '',
        explanation: '',
        xp_value: '25',
    });

    const [aForm, setAForm] = useState({
        course_id: String(courses[0]?.course_id || 1),
        title: '',
        description: '',
        difficulty: 'MEDIUM',
        xp_reward: '100',
        due_days: '14',
    });

    const [gradeMap, setGradeMap] = useState({});

    const loadAll = async () => {
        try {
            const [qRes, aRes] = await Promise.all([api.get('/admin/questions/'), api.get('/admin/assignments/')]);
            setQuestions(qRes.data.questions || []);
            setAssignments(aRes.data.assignments || []);
            setSubmissions(aRes.data.submissions || []);
            setAttempts(aRes.data.test_attempts || []);
        }
        catch {
            onToast('Failed to load assessments data', true);
        }
    };

    useEffect(() => {
        loadAll();
    }, []);

    const createQuestion = async (e) => {
        e.preventDefault();
        try {
            const options = [qForm.optA, qForm.optB, qForm.optC, qForm.optD].filter(Boolean);
            await api.post('/admin/questions/', {
                course_id: Number(qForm.course_id),
                topic_tag: qForm.topic_tag,
                difficulty: qForm.difficulty,
                question_type: qForm.question_type,
                prompt_text: qForm.prompt_text,
                options,
                correct_answer: qForm.correct_answer || options[0] || 'True',
                explanation: qForm.explanation,
                xp_value: Number(qForm.xp_value),
            });
            setQForm((f) => ({ ...f, prompt_text: '', optA: '', optB: '', optC: '', optD: '', correct_answer: '', explanation: '' }));
            onToast('Question added to bank.');
            loadAll();
        }
        catch (err) {
            onToast(err?.response?.data?.error || 'Failed to save question', true);
        }
    };

    const createAssignment = async (e) => {
        e.preventDefault();
        try {
            await api.post('/admin/assignments/', {
                ...aForm,
                course_id: Number(aForm.course_id),
                xp_reward: Number(aForm.xp_reward),
                due_days: Number(aForm.due_days),
            });
            setAForm((f) => ({ ...f, title: '', description: '' }));
            onToast('Assignment created.');
            loadAll();
        }
        catch (err) {
            onToast(err?.response?.data?.error || 'Failed to create assignment', true);
        }
    };

    const gradeSubmission = async (subId) => {
        const g = gradeMap[subId] || { score: '90', feedback: 'Great practical solution!' };
        try {
            await api.put('/admin/assignments/', {
                action: 'grade_submission',
                submission_id: subId,
                score: Number(g.score || 90),
                feedback: g.feedback || 'Evaluated by Assessment Admin',
                status: 'GRADED',
            });
            onToast('Submission graded & XP awarded!');
            loadAll();
        }
        catch {
            onToast('Failed to grade submission', true);
        }
    };

    return (<div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        {[
            { k: 'questions', label: `Question Bank (${questions.length})` },
            { k: 'assignments', label: `Assignments & Grading (${submissions.length})` },
            { k: 'results', label: `Test Attempts & Analytics (${attempts.length})` },
        ].map((t) => (<button key={t.k} onClick={() => setSubTab(t.k)} className={`px-4 py-2 rounded-xl text-xs font-bold ${subTab === t.k ? 'bg-blue-600 text-white' : 'bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800'}`}>
            {t.label}
          </button>))}
      </div>

      {subTab === 'questions' && (<div className="grid xl:grid-cols-12 gap-5">
          <form onSubmit={createQuestion} className="xl:col-span-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
            <h3 className="text-sm font-bold">Add Question Bank Item</h3>
            <div className="grid grid-cols-2 gap-2.5">
              <select value={qForm.course_id} onChange={(e) => setQForm({ ...qForm, course_id: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs">
                {courses.map((c) => <option key={c.course_id} value={c.course_id}>{c.title}</option>)}
              </select>
              <select value={qForm.difficulty} onChange={(e) => setQForm({ ...qForm, difficulty: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs">
                <option value="EASY">Easy</option>
                <option value="MEDIUM">Medium</option>
                <option value="HARD">Hard</option>
              </select>
              <select value={qForm.question_type} onChange={(e) => setQForm({ ...qForm, question_type: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs">
                <option value="MCQ">Multiple Choice</option>
                <option value="TRUE_FALSE">True / False</option>
                <option value="PREDICT_OUTPUT">Predict Output</option>
                <option value="FIND_ERROR">Find Error</option>
                <option value="CODING">Coding</option>
              </select>
              <input placeholder="Topic Tag" value={qForm.topic_tag} onChange={(e) => setQForm({ ...qForm, topic_tag: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
            </div>
            <textarea required rows={3} placeholder="Question prompt..." value={qForm.prompt_text} onChange={(e) => setQForm({ ...qForm, prompt_text: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2.5 text-xs"/>
            <div className="grid grid-cols-2 gap-2">
              <input placeholder="Option A" value={qForm.optA} onChange={(e) => setQForm({ ...qForm, optA: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
              <input placeholder="Option B" value={qForm.optB} onChange={(e) => setQForm({ ...qForm, optB: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
              <input placeholder="Option C" value={qForm.optC} onChange={(e) => setQForm({ ...qForm, optC: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
              <input placeholder="Option D" value={qForm.optD} onChange={(e) => setQForm({ ...qForm, optD: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
            </div>
            <input required placeholder="Exact Correct Answer" value={qForm.correct_answer} onChange={(e) => setQForm({ ...qForm, correct_answer: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
            <textarea rows={2} placeholder="Explanation for students..." value={qForm.explanation} onChange={(e) => setQForm({ ...qForm, explanation: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
            <button className="w-full py-2.5 rounded-xl bg-blue-600 text-white text-xs font-bold">Add Question</button>
          </form>

          <div className="xl:col-span-7 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-2.5 max-h-[600px] overflow-y-auto">
            <h3 className="text-sm font-bold">Question Bank ({questions.length})</h3>
            {questions.map((q) => (<div key={q.question_id} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 flex justify-between gap-3 text-xs">
                <div>
                  <p className="font-semibold text-slate-900 dark:text-white">{q.prompt_text}</p>
                  <p className="text-slate-500 mt-1">
                    {q.course_title} • {q.topic_tag} • {q.difficulty} • Answer: <span className="text-emerald-600 font-bold">{q.correct_answer}</span>
                  </p>
                </div>
                <button onClick={() => onConfirm({
                    title: 'Delete Question',
                    message: 'Remove this question from the active bank?',
                    danger: true,
                    onConfirm: async () => {
                        await api.delete(`/admin/questions/${q.question_id}/`);
                        onToast('Question deleted.');
                        loadAll();
                    },
                })} className="text-rose-500 p-1.5 hover:bg-rose-50 rounded-lg self-start">
                  <Trash2 className="w-4 h-4"/>
                </button>
              </div>))}
          </div>
        </div>)}

      {subTab === 'assignments' && (<div className="grid xl:grid-cols-12 gap-5">
          <form onSubmit={createAssignment} className="xl:col-span-4 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
            <h3 className="text-sm font-bold">Create Practical Assignment</h3>
            <select value={aForm.course_id} onChange={(e) => setAForm({ ...aForm, course_id: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs">
              {courses.map((c) => <option key={c.course_id} value={c.course_id}>{c.title}</option>)}
            </select>
            <input required placeholder="Assignment Title" value={aForm.title} onChange={(e) => setAForm({ ...aForm, title: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
            <textarea required rows={3} placeholder="Requirements & Instructions..." value={aForm.description} onChange={(e) => setAForm({ ...aForm, description: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
            <div className="grid grid-cols-2 gap-2">
              <select value={aForm.difficulty} onChange={(e) => setAForm({ ...aForm, difficulty: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs">
                <option value="EASY">Easy</option><option value="MEDIUM">Medium</option><option value="HARD">Hard</option>
              </select>
              <input type="number" placeholder="XP Reward" value={aForm.xp_reward} onChange={(e) => setAForm({ ...aForm, xp_reward: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
            </div>
            <button className="w-full py-2.5 rounded-xl bg-blue-600 text-white text-xs font-bold">Publish Assignment</button>
            <div className="pt-3 border-t border-slate-200 dark:border-slate-800 space-y-2">
              <h4 className="text-xs font-bold text-slate-500">Existing Assignments</h4>
              {assignments.map((a) => (<div key={a.assignment_id} className="flex items-center justify-between text-xs p-2 rounded-lg bg-slate-50 dark:bg-slate-800">
                  <span className="truncate font-semibold">{a.title}</span>
                  <button type="button" onClick={() => onConfirm({
                    title: 'Delete Assignment',
                    message: `Delete "${a.title}"?`,
                    danger: true,
                    onConfirm: async () => {
                        await api.delete(`/admin/assignments/${a.assignment_id}/`);
                        onToast('Assignment deleted.');
                        loadAll();
                    },
                })} className="text-rose-500">
                    <Trash2 className="w-3.5 h-3.5"/>
                  </button>
                </div>))}
            </div>
          </form>

          <div className="xl:col-span-8 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
            <h3 className="text-sm font-bold">Student Assignment Submissions</h3>
            {submissions.length === 0 ? (<p className="text-xs text-slate-400 py-8 text-center">No assignment submissions yet.</p>) : (submissions.map((s) => (<div key={s.submission_id} className="p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 space-y-2 text-xs">
                  <div className="flex justify-between font-bold">
                    <span>{s.student_name} ({s.student_code}) — {s.assignment_title}</span>
                    <span className="text-blue-600">{s.status} {s.score != null ? `• ${s.score}/100` : ''}</span>
                  </div>
                  <p className="text-slate-600 dark:text-slate-300 bg-slate-50 dark:bg-slate-800 p-2 rounded-lg">{s.submission_text || s.code_url}</p>
                  <div className="flex flex-wrap gap-2">
                    <input type="number" placeholder="Score (0-100)" value={gradeMap[s.submission_id]?.score ?? String(s.score ?? 90)} onChange={(e) => setGradeMap({ ...gradeMap, [s.submission_id]: { ...(gradeMap[s.submission_id] || { feedback: '' }), score: e.target.value } })} className="w-24 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2.5 py-1.5 text-xs"/>
                    <input placeholder="Mentor feedback..." value={gradeMap[s.submission_id]?.feedback ?? s.feedback ?? ''} onChange={(e) => setGradeMap({ ...gradeMap, [s.submission_id]: { ...(gradeMap[s.submission_id] || { score: '90' }), feedback: e.target.value } })} className="flex-1 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2.5 py-1.5 text-xs"/>
                    <button onClick={() => gradeSubmission(s.submission_id)} className="px-3 py-1.5 rounded-xl bg-emerald-600 text-white font-bold">
                      Grade & Award XP
                    </button>
                  </div>
                </div>)))}
          </div>
        </div>)}

      {subTab === 'results' && (<div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-left text-slate-500 border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/40">
                <th className="p-3">Student</th>
                <th className="p-3">Course</th>
                <th className="p-3">Difficulty</th>
                <th className="p-3">Score</th>
                <th className="p-3">Correct / Total</th>
              </tr>
            </thead>
            <tbody>
              {attempts.map((a) => (<tr key={a.attempt_id} className="border-b border-slate-100 dark:border-slate-800">
                  <td className="p-3 font-semibold">{a.student_name} ({a.student_code})</td>
                  <td className="p-3">{a.course_title}</td>
                  <td className="p-3">{a.difficulty}</td>
                  <td className="p-3 font-bold text-blue-600">{Math.round(Number(a.score_pct || 0))}%</td>
                  <td className="p-3">{a.correct_count}/{a.total_questions}</td>
                </tr>))}
            </tbody>
          </table>
        </div>)}
    </div>);
};

