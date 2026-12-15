import React, { useEffect, useState } from 'react';
import { Award, Bell, Brain, CheckCircle2, Download, FileBarChart, KeyRound, MessageSquareWarning, Save, Shield, Trash2 } from 'lucide-react';
import api from '../../services/api';
import { ALL_MODULE_KEYS, downloadAuthenticatedCsv } from './adminTypes';

/* ============================================================================
   I. COMMUNITY MODERATION
============================================================================ */
export const AdminCommunityTab = ({ onToast, onConfirm }) => {
    const [discussions, setDiscussions] = useState([]);
    const [comments, setComments] = useState([]);
    const [reports, setReports] = useState([]);
    const [guidelines, setGuidelines] = useState('');

    const load = async () => {
        try {
            const r = await api.get('/admin/community/');
            setDiscussions(r.data.discussions || []);
            setComments(r.data.review_comments || []);
            setReports(r.data.reports || []);
            setGuidelines(r.data.guidelines || '');
        }
        catch {
            onToast('Failed to load moderation queue', true);
        }
    };
    useEffect(() => { load(); }, []);

    const modAction = async (payload, msg) => {
        try {
            await api.post('/admin/community/', payload);
            onToast(msg);
            load();
        }
        catch {
            onToast('Moderation action failed', true);
        }
    };

    return (<div className="space-y-5">
      <div className="grid xl:grid-cols-2 gap-5">
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <h3 className="text-sm font-bold flex items-center gap-2">
            <MessageSquareWarning className="w-4 h-4 text-amber-500"/> Support Reports & Complaints ({reports.length})
          </h3>
          <div className="space-y-2.5 max-h-80 overflow-y-auto">
            {reports.map((rep) => (<div key={rep.report_id} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 text-xs space-y-1.5">
                <div className="flex justify-between font-bold">
                  <span>{rep.subject} ({rep.category})</span>
                  <span className="text-blue-600">{rep.status}</span>
                </div>
                <p className="text-slate-600 dark:text-slate-300">{rep.details}</p>
                <p className="text-slate-400">From: {rep.reporter_name} ({rep.reporter_email})</p>
                {rep.status !== 'RESOLVED' && (<div className="flex gap-2 pt-1">
                    <button onClick={() => modAction({ action: 'resolve_report', report_id: rep.report_id, status: 'RESOLVED', resolution_note: 'Resolved by Moderator' }, 'Report resolved.')} className="px-2.5 py-1 rounded-lg bg-emerald-600 text-white font-bold">
                      Resolve
                    </button>
                    <button onClick={() => modAction({ action: 'resolve_report', report_id: rep.report_id, status: 'DISMISSED', resolution_note: 'Reviewed & dismissed' }, 'Report dismissed.')} className="px-2.5 py-1 rounded-lg bg-slate-200 dark:bg-slate-700 font-bold">
                      Dismiss
                    </button>
                  </div>)}
              </div>))}
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <h3 className="text-sm font-bold">Community Guidelines</h3>
          <textarea rows={8} value={guidelines} onChange={(e) => setGuidelines(e.target.value)} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-3 text-xs"/>
          <button onClick={() => modAction({ action: 'update_guidelines', guidelines }, 'Guidelines saved.')} className="px-4 py-2 rounded-xl bg-blue-600 text-white text-xs font-bold">
            Save Community Guidelines
          </button>
        </div>
      </div>

      <div className="grid xl:grid-cols-2 gap-5">
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-2">
          <h3 className="text-sm font-bold">Course Discussions ({discussions.length})</h3>
          {discussions.map((d) => (<div key={d.discussion_id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 flex justify-between gap-2 text-xs">
              <div>
                <p className="font-bold">{d.title} — <span className="text-blue-600">{d.author_name}</span></p>
                <p className="text-slate-500">{d.body}</p>
              </div>
              <button onClick={() => onConfirm({ title: 'Delete Discussion', message: 'Remove this discussion post?', danger: true, onConfirm: () => modAction({ action: 'delete_discussion', discussion_id: d.discussion_id }, 'Discussion deleted.') })} className="text-rose-500 p-1 hover:bg-rose-50 rounded self-start">
                <Trash2 className="w-4 h-4"/>
              </button>
            </div>))}
        </div>
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-2">
          <h3 className="text-sm font-bold">Peer Code Review Comments ({comments.length})</h3>
          {comments.map((c) => (<div key={c.comment_id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 flex justify-between gap-2 text-xs">
              <div>
                <p className="font-bold">{c.reviewer_name} ({c.verdict})</p>
                <p className="text-slate-500">{c.comment_text}</p>
              </div>
              <button onClick={() => onConfirm({ title: 'Remove Comment', message: 'Delete this peer review comment?', danger: true, onConfirm: () => modAction({ action: 'delete_comment', comment_id: c.comment_id }, 'Comment deleted.') })} className="text-rose-500 p-1 hover:bg-rose-50 rounded self-start">
                <Trash2 className="w-4 h-4"/>
              </button>
            </div>))}
        </div>
      </div>
    </div>);
};

/* ============================================================================
   J & K. CAREER DEVELOPMENT & SMART LEARNING SYSTEM
============================================================================ */
export const AdminCareerSmartTab = ({ onToast }) => {
    const [data, setData] = useState({});
    const [roleForm, setRoleForm] = useState({ career_role: '', description: '', skills_json: '{"Python":85,"Oracle SQL":85}' });
    const [resForm, setResForm] = useState({ category: 'INTERVIEW_HR', title: '', content: '', resource_url: '' });
    const [fcForm, setFcForm] = useState({ topic_tag: 'Oracle SQL', front_text: '', back_text: '', difficulty: 'INTERMEDIATE' });

    const load = async () => {
        try {
            const r = await api.get('/admin/career/');
            setData(r.data);
        }
        catch {
            onToast('Failed to load career & AI learning config', true);
        }
    };
    useEffect(() => { load(); }, []);

    const submit = async (payload, reset, msg) => {
        try {
            await api.post('/admin/career/', payload);
            reset();
            onToast(msg);
            load();
        }
        catch (err) {
            onToast(err?.response?.data?.error || 'Action failed', true);
        }
    };

    const s = data.smart_stats || {};

    return (<div className="space-y-5">
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        {[
            { k: 'AI Roadmaps', v: s.total_roadmaps ?? 0 },
            { k: 'Skill Diagnostics', v: s.total_diagnostics ?? 0 },
            { k: 'Revisions Due', v: s.due_revisions ?? 0 },
            { k: 'Topics Mastered', v: s.mastered_revisions ?? 0 },
            { k: 'Mock Interviews', v: s.interviews_done ?? 0 },
        ].map((st) => (<div key={st.k} className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
            <p className="text-2xl font-black text-blue-600">{st.v}</p>
            <p className="text-xs font-semibold text-slate-500">{st.k}</p>
          </div>))}
      </div>

      <div className="grid lg:grid-cols-3 gap-5">
        <form onSubmit={(e) => { e.preventDefault(); submit({ kind: 'benchmark', ...roleForm }, () => setRoleForm({ ...roleForm, career_role: '', description: '' }), 'Career role added.'); }} className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2.5">
          <h3 className="text-sm font-bold flex items-center gap-1.5"><Brain className="w-4 h-4 text-blue-600"/> Add Career Skill Benchmark</h3>
          <input required placeholder="Job Role (e.g. Cloud Data Engineer)" value={roleForm.career_role} onChange={(e) => setRoleForm({ ...roleForm, career_role: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
          <input placeholder="Role Description" value={roleForm.description} onChange={(e) => setRoleForm({ ...roleForm, description: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
          <textarea rows={2} placeholder="Required Skills JSON" value={roleForm.skills_json} onChange={(e) => setRoleForm({ ...roleForm, skills_json: e.target.value })} className="w-full font-mono rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-[11px]"/>
          <button className="w-full py-2 rounded-xl bg-blue-600 text-white text-xs font-bold">Add Role Benchmark</button>
        </form>

        <form onSubmit={(e) => { e.preventDefault(); submit({ kind: 'resource', ...resForm }, () => setResForm({ ...resForm, title: '', content: '' }), 'Career resource added.'); }} className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2.5">
          <h3 className="text-sm font-bold">Add HR / Resume / Aptitude Resource</h3>
          <select value={resForm.category} onChange={(e) => setResForm({ ...resForm, category: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs">
            <option value="INTERVIEW_HR">HR Interview Prep</option>
            <option value="RESUME">Resume Checklist</option>
            <option value="APTITUDE">Aptitude Guide</option>
            <option value="ROADMAP_GUIDE">Career Roadmap Guide</option>
          </select>
          <input required placeholder="Resource Title" value={resForm.title} onChange={(e) => setResForm({ ...resForm, title: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
          <textarea required rows={2} placeholder="Guide Content..." value={resForm.content} onChange={(e) => setResForm({ ...resForm, content: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
          <button className="w-full py-2 rounded-xl bg-blue-600 text-white text-xs font-bold">Publish Resource</button>
        </form>

        <form onSubmit={(e) => { e.preventDefault(); submit({ kind: 'flashcard', ...fcForm }, () => setFcForm({ ...fcForm, front_text: '', back_text: '' }), 'Flashcard added.'); }} className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2.5">
          <h3 className="text-sm font-bold">Add Smart Revision Flashcard</h3>
          <input required placeholder="Topic Tag" value={fcForm.topic_tag} onChange={(e) => setFcForm({ ...fcForm, topic_tag: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
          <input required placeholder="Front Question..." value={fcForm.front_text} onChange={(e) => setFcForm({ ...fcForm, front_text: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
          <textarea required rows={2} placeholder="Back Answer..." value={fcForm.back_text} onChange={(e) => setFcForm({ ...fcForm, back_text: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
          <button className="w-full py-2 rounded-xl bg-blue-600 text-white text-xs font-bold">Add Flashcard</button>
        </form>
      </div>

      <div className="grid md:grid-cols-2 gap-4 text-xs">
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2">
          <h4 className="font-bold text-sm">Active Career Benchmarks ({(data.benchmarks || []).length})</h4>
          {(data.benchmarks || []).map((b) => (<div key={b.benchmark_id} className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60">
              <p className="font-bold">{b.career_role}</p>
              <p className="text-slate-500">{b.skills_json}</p>
            </div>))}
        </div>
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2">
          <h4 className="font-bold text-sm">Career & HR Resources ({(data.resources || []).length})</h4>
          {(data.resources || []).map((r) => (<div key={r.res_id} className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60">
              <p className="font-bold">[{r.category}] {r.title}</p>
              <p className="text-slate-500">{r.content}</p>
            </div>))}
        </div>
      </div>
    </div>);
};

/* ============================================================================
   L. CERTIFICATES & AUDIT
============================================================================ */
export const AdminCertificatesTab = ({ onToast, onConfirm }) => {
    const [templates, setTemplates] = useState([]);
    const [certs, setCerts] = useState([]);
    const [tForm, setTForm] = useState({ name: '', org_name: 'LMS – Learning Management System', primary_color: '#2563EB', min_score_pct: '70', require_lessons_pct: '100' });

    const load = async () => {
        try {
            const r = await api.get('/admin/certificates/');
            setTemplates(r.data.templates || []);
            setCerts(r.data.certificates || []);
        }
        catch {
            onToast('Failed to load certificates', true);
        }
    };
    useEffect(() => { load(); }, []);

    return (<div className="grid xl:grid-cols-12 gap-5">
      <form onSubmit={async (e) => {
            e.preventDefault();
            await api.post('/admin/certificates/', {
                action: 'template',
                ...tForm,
                min_score_pct: Number(tForm.min_score_pct),
                require_lessons_pct: Number(tForm.require_lessons_pct),
            });
            setTForm({ ...tForm, name: '' });
            onToast('Certificate template saved.');
            load();
        }} className="xl:col-span-4 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
        <h3 className="text-sm font-bold flex items-center gap-2"><Award className="w-4 h-4 text-yellow-500"/> Certificate Template</h3>
        <input required placeholder="Template Name" value={tForm.name} onChange={(e) => setTForm({ ...tForm, name: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
        <input placeholder="Issuing Organization" value={tForm.org_name} onChange={(e) => setTForm({ ...tForm, org_name: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
        <div className="grid grid-cols-2 gap-2">
          <input type="number" placeholder="Min Score %" value={tForm.min_score_pct} onChange={(e) => setTForm({ ...tForm, min_score_pct: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
          <input type="number" placeholder="Lessons %" value={tForm.require_lessons_pct} onChange={(e) => setTForm({ ...tForm, require_lessons_pct: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
        </div>
        <button className="w-full py-2.5 rounded-xl bg-blue-600 text-white text-xs font-bold">Save Template</button>
        <div className="pt-2 space-y-1.5 text-xs">
          {templates.map((t) => (<div key={t.template_id} className="p-2 rounded-lg bg-slate-50 dark:bg-slate-800">
              <p className="font-bold">{t.name}</p>
              <p className="text-slate-500">Min Score {t.min_score_pct}% • Lessons {t.require_lessons_pct}%</p>
            </div>))}
        </div>
      </form>

      <div className="xl:col-span-8 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 overflow-x-auto">
        <h3 className="text-sm font-bold mb-3">Issued Certificates & Verification Registry ({certs.length})</h3>
        <table className="w-full text-xs">
          <thead>
            <tr className="text-left text-slate-500 border-b border-slate-200 dark:border-slate-800">
              <th className="py-2">Verification ID</th>
              <th className="py-2">Student</th>
              <th className="py-2">Course</th>
              <th className="py-2">Status</th>
              <th className="py-2 text-right">Audit Action</th>
            </tr>
          </thead>
          <tbody>
            {certs.map((c) => (<tr key={c.certificate_id} className="border-b border-slate-100 dark:border-slate-800">
                <td className="py-2 font-mono text-blue-600 font-bold">{c.verification_id}</td>
                <td className="py-2">{c.student_name} ({c.student_code})</td>
                <td className="py-2">{c.course_title}</td>
                <td className="py-2">
                  <span className={`px-2 py-0.5 rounded-full font-bold ${(c.status || 'ACTIVE') === 'ACTIVE' ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'}`}>
                    {c.status || 'ACTIVE'}
                  </span>
                </td>
                <td className="py-2 text-right">
                  {(c.status || 'ACTIVE') === 'ACTIVE' ? (<button onClick={() => onConfirm({
                    title: 'Revoke Certificate',
                    message: `Revoke certificate ${c.verification_id} with audit log?`,
                    danger: true,
                    onConfirm: async () => {
                        await api.post('/admin/certificates/', { action: 'revoke', certificate_id: c.certificate_id, reason: 'Revoked by LMS Certificate Audit' });
                        onToast('Certificate revoked.');
                        load();
                    },
                })} className="px-2.5 py-1 rounded-lg bg-rose-600 text-white font-bold">
                      Revoke
                    </button>) : (<button onClick={async () => {
                    await api.post('/admin/certificates/', { action: 'reinstate', certificate_id: c.certificate_id });
                    onToast('Certificate reinstated.');
                    load();
                }} className="px-2.5 py-1 rounded-lg bg-emerald-600 text-white font-bold">
                      Reinstate
                    </button>)}
                </td>
              </tr>))}
          </tbody>
        </table>
      </div>
    </div>);
};

/* ============================================================================
   M. BROADCAST NOTIFICATIONS
============================================================================ */
export const AdminNotificationsTab = ({ courses, onToast }) => {
    const [announcements, setAnnouncements] = useState([]);
    const [history, setHistory] = useState([]);
    const [form, setForm] = useState({ audience: 'ALL', course_id: '', notif_type: 'ANNOUNCEMENT', title: '', message: '', link_url: '/dashboard', also_announcement: true });

    const load = async () => {
        try {
            const r = await api.get('/admin/notifications/');
            setAnnouncements(r.data.announcements || []);
            setHistory(r.data.delivery_history || []);
        }
        catch {
            onToast('Failed to load notification history', true);
        }
    };
    useEffect(() => { load(); }, []);

    const broadcast = async (e) => {
        e.preventDefault();
        try {
            const r = await api.post('/admin/notifications/', {
                ...form,
                course_id: form.course_id ? Number(form.course_id) : undefined,
            });
            setForm((f) => ({ ...f, title: '', message: '' }));
            onToast(r.data.message || 'Broadcast sent live!');
            load();
        }
        catch (err) {
            onToast(err?.response?.data?.error || 'Broadcast failed', true);
        }
    };

    return (<div className="grid xl:grid-cols-12 gap-5">
      <form onSubmit={broadcast} className="xl:col-span-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
        <h3 className="text-sm font-bold flex items-center gap-2"><Bell className="w-4 h-4 text-blue-600"/> Live WebSocket Notification & Announcement Studio</h3>
        <div className="grid grid-cols-2 gap-2">
          <select value={form.audience} onChange={(e) => setForm({ ...form, audience: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs">
            <option value="ALL">All Active Students</option>
            <option value="COURSE">Course Enrolled Students</option>
          </select>
          <select value={form.notif_type} onChange={(e) => setForm({ ...form, notif_type: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs">
            <option value="ANNOUNCEMENT">Announcement</option>
            <option value="COMPETITION">Competition Reminder</option>
            <option value="ASSIGNMENT">Assignment Deadline</option>
            <option value="SYSTEM">Platform Notice</option>
          </select>
        </div>
        {form.audience === 'COURSE' && (<select value={form.course_id} onChange={(e) => setForm({ ...form, course_id: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs">
            <option value="">Select target course...</option>
            {courses.map((c) => <option key={c.course_id} value={c.course_id}>{c.title}</option>)}
          </select>)}
        <input required placeholder="Headline / Title" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
        <textarea required rows={4} placeholder="Notification content..." value={form.message} onChange={(e) => setForm({ ...form, message: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
        <label className="flex items-center gap-2 text-xs">
          <input type="checkbox" checked={form.also_announcement} onChange={(e) => setForm({ ...form, also_announcement: e.target.checked })}/>
          Also post on Public Announcements feed
        </label>
        <button className="w-full py-2.5 rounded-xl bg-blue-600 text-white text-xs font-bold">Send Real-Time Broadcast</button>
      </form>

      <div className="xl:col-span-7 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4">
        <h3 className="text-sm font-bold">Recent Delivery Log ({history.length}) & Public Bulletins ({announcements.length})</h3>
        <div className="space-y-2 max-h-96 overflow-y-auto text-xs">
          {history.map((h) => (<div key={h.notif_id} className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 flex justify-between gap-2">
              <div>
                <p className="font-bold">[{h.notif_type}] {h.title} → {h.student_name}</p>
                <p className="text-slate-500">{h.message}</p>
              </div>
              <span className="text-[10px] text-slate-400 shrink-0">Delivered</span>
            </div>))}
        </div>
      </div>
    </div>);
};

/* ============================================================================
   N. REPORTS & CSV EXPORTS (10 TYPES)
============================================================================ */
export const AdminReportsTab = ({ onToast }) => {
    const [rtype, setRtype] = useState('courses');
    const [rows, setRows] = useState([]);
    const types = [
        'students', 'courses', 'enrollments', 'completions', 'assessments',
        'competitions', 'coding', 'projects', 'certificates', 'moderation',
    ];

    const load = async (t) => {
        try {
            const r = await api.get(`/admin/reports/?type=${t}`);
            setRows(r.data.rows || []);
        }
        catch {
            onToast('Failed to run report', true);
        }
    };
    useEffect(() => { load(rtype); }, [rtype]);

    const cols = rows.length ? Object.keys(rows[0]) : [];

    return (<div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
        <div className="flex flex-wrap gap-1.5">
          {types.map((t) => (<button key={t} onClick={() => setRtype(t)} className={`px-3 py-1.5 rounded-xl text-xs font-bold capitalize ${rtype === t ? 'bg-blue-600 text-white' : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300'}`}>
              {t}
            </button>))}
        </div>
        <button onClick={() => downloadAuthenticatedCsv(`/admin/reports/?type=${rtype}&export=csv`, `lms_report_${rtype}.csv`)} className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-600 text-white text-xs font-bold hover:bg-emerald-700">
          <Download className="w-3.5 h-3.5"/> Export {rtype.toUpperCase()} CSV
        </button>
      </div>

      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 overflow-x-auto">
        <h3 className="text-sm font-bold flex items-center gap-2 mb-3 capitalize">
          <FileBarChart className="w-4 h-4 text-blue-600"/> {rtype} Report ({rows.length} rows)
        </h3>
        {rows.length === 0 ? (<p className="text-xs text-slate-400 py-8 text-center">No records matched this report.</p>) : (<table className="w-full text-xs">
            <thead>
              <tr className="text-left text-slate-500 border-b border-slate-200 dark:border-slate-800">
                {cols.map((c) => <th key={c} className="p-2 uppercase">{c}</th>)}
              </tr>
            </thead>
            <tbody>
              {rows.slice(0, 60).map((r, i) => (<tr key={i} className="border-b border-slate-100 dark:border-slate-800">
                  {cols.map((c) => <td key={c} className="p-2 max-w-xs truncate">{String(r[c] ?? '')}</td>)}
                </tr>))}
            </tbody>
          </table>)}
      </div>
    </div>);
};

/* ============================================================================
   O. ADMIN RBAC, SECURITY, AUDIT LOGS & PLATFORM SETTINGS
============================================================================ */
export const AdminSecurityTab = ({ onToast }) => {
    const [sec, setSec] = useState({ admins: [], roles: [], logins: [], audit_logs: [] });
    const [settings, setSettings] = useState([]);
    const [newAdmin, setNewAdmin] = useState({ first_name: '', last_name: '', email: '', password: '', admin_role: 'COURSE_ADMIN' });

    const load = async () => {
        try {
            const [sr, st] = await Promise.all([api.get('/admin/security/'), api.get('/admin/settings/')]);
            setSec(sr.data);
            setSettings(st.data.settings || []);
        }
        catch (err) {
            onToast(err?.response?.data?.error || 'Super Admin access required for Security & RBAC', true);
        }
    };
    useEffect(() => { load(); }, []);

    const toggleRolePerm = async (role, modKey) => {
        if (role.role_key === 'SUPER_ADMIN')
            return;
        const current = role.permissions || [];
        const next = current.includes(modKey) ? current.filter((x) => x !== modKey) : [...current, modKey];
        await api.post('/admin/security/', { action: 'update_role_perms', role_key: role.role_key, permissions: next });
        onToast(`Updated ${role.role_key} permissions.`);
        load();
    };

    const createAdmin = async (e) => {
        e.preventDefault();
        try {
            await api.post('/admin/security/', { action: 'create_admin', ...newAdmin });
            setNewAdmin({ first_name: '', last_name: '', email: '', password: '', admin_role: 'COURSE_ADMIN' });
            onToast('Admin user created cleanly.');
            load();
        }
        catch (err) {
            onToast(err?.response?.data?.error || 'Could not create admin', true);
        }
    };

    const saveSettings = async () => {
        await api.put('/admin/settings/', { settings });
        onToast('Platform security & limit settings saved.');
        load();
    };

    return (<div className="space-y-6">
      <div className="grid xl:grid-cols-12 gap-5">
        <form onSubmit={createAdmin} className="xl:col-span-4 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <h3 className="text-sm font-bold flex items-center gap-2"><Shield className="w-4 h-4 text-blue-600"/> Provision Admin Account</h3>
          <div className="grid grid-cols-2 gap-2">
            <input required placeholder="First Name" value={newAdmin.first_name} onChange={(e) => setNewAdmin({ ...newAdmin, first_name: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
            <input required placeholder="Last Name" value={newAdmin.last_name} onChange={(e) => setNewAdmin({ ...newAdmin, last_name: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
          </div>
          <input required type="email" placeholder="Admin Email" value={newAdmin.email} onChange={(e) => setNewAdmin({ ...newAdmin, email: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
          <input required type="password" placeholder="Strong Password (8+ chars)" value={newAdmin.password} onChange={(e) => setNewAdmin({ ...newAdmin, password: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs"/>
          <select value={newAdmin.admin_role} onChange={(e) => setNewAdmin({ ...newAdmin, admin_role: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2 text-xs">
            {(sec.roles || []).map((r) => <option key={r.role_key} value={r.role_key}>{r.display_name} ({r.role_key})</option>)}
          </select>
          <button className="w-full py-2.5 rounded-xl bg-blue-600 text-white text-xs font-bold">Create Admin Account</button>
        </form>

        <div className="xl:col-span-8 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <h3 className="text-sm font-bold">Admin Directory ({(sec.admins || []).length})</h3>
          <div className="space-y-2">
            {(sec.admins || []).map((a) => (<div key={a.user_id} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 flex flex-wrap items-center justify-between gap-2 text-xs">
                <div>
                  <p className="font-bold">{a.first_name} {a.last_name} <span className="font-mono text-blue-600">({a.student_code})</span></p>
                  <p className="text-slate-500">{a.email}</p>
                </div>
                <div className="flex items-center gap-2">
                  <select value={a.admin_role || 'SUPER_ADMIN'} onChange={async (e) => {
                await api.post('/admin/security/', { action: 'update_admin', user_id: a.user_id, admin_role: e.target.value });
                onToast('Admin role updated.');
                load();
            }} className="rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2 py-1 text-xs font-semibold">
                    {(sec.roles || []).map((r) => <option key={r.role_key} value={r.role_key}>{r.role_key}</option>)}
                  </select>
                  <button onClick={async () => {
                const next = a.status === 'ACTIVE' ? 'SUSPENDED' : 'ACTIVE';
                await api.post('/admin/security/', { action: 'update_admin', user_id: a.user_id, status: next });
                onToast(`Admin set to ${next}`);
                load();
            }} className={`px-2.5 py-1 rounded-lg font-bold ${a.status === 'ACTIVE' ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'}`}>
                    {a.status}
                  </button>
                </div>
              </div>))}
          </div>
        </div>
      </div>

      {/* 7-Role RBAC Matrix */}
      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 overflow-x-auto">
        <h3 className="text-sm font-bold flex items-center gap-2 mb-3"><KeyRound className="w-4 h-4 text-blue-600"/> Role-Based Access Control (RBAC) Permission Matrix</h3>
        <table className="w-full text-[11px]">
          <thead>
            <tr className="text-left text-slate-500 border-b border-slate-200 dark:border-slate-800">
              <th className="p-2">Admin Role</th>
              {ALL_MODULE_KEYS.map((m) => <th key={m.key} className="p-1.5 text-center capitalize">{m.key}</th>)}
            </tr>
          </thead>
          <tbody>
            {(sec.roles || []).map((r) => (<tr key={r.role_key} className="border-b border-slate-100 dark:border-slate-800">
                <td className="p-2 font-bold whitespace-nowrap">{r.display_name}</td>
                {ALL_MODULE_KEYS.map((m) => {
                const has = r.role_key === 'SUPER_ADMIN' || (r.permissions || []).includes(m.key);
                return (<td key={m.key} className="p-1.5 text-center">
                      <button disabled={r.role_key === 'SUPER_ADMIN'} onClick={() => toggleRolePerm(r, m.key)} className={`w-6 h-6 rounded-md font-bold inline-flex items-center justify-center ${has ? 'bg-blue-600 text-white' : 'bg-slate-100 dark:bg-slate-800 text-slate-400'}`}>
                        {has ? <CheckCircle2 className="w-3.5 h-3.5"/> : '—'}
                      </button>
                    </td>);
            })}
              </tr>))}
          </tbody>
        </table>
      </div>

      {/* Settings + Logs */}
      <div className="grid xl:grid-cols-2 gap-5">
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold">Platform, Auth & Maintenance Settings</h3>
            <button onClick={saveSettings} className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-blue-600 text-white text-xs font-bold">
              <Save className="w-3.5 h-3.5"/> Save Settings
            </button>
          </div>
          <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
            {settings.map((st, idx) => (<div key={st.setting_key} className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 text-xs space-y-1">
                <p className="font-mono font-bold text-blue-600">{st.setting_key}</p>
                <p className="text-slate-400 text-[11px]">{st.description}</p>
                <input value={st.setting_value} onChange={(e) => {
                const copy = [...settings];
                copy[idx] = { ...st, setting_value: e.target.value };
                setSettings(copy);
            }} className="w-full rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-2.5 py-1.5 text-xs"/>
              </div>))}
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <h3 className="text-sm font-bold">Admin Login & Audit History</h3>
          <div className="space-y-2 max-h-72 overflow-y-auto text-xs">
            {(sec.audit_logs || []).map((log) => (<div key={log.log_id} className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                <div className="flex justify-between font-bold">
                  <span className="text-blue-600">{log.action} ({log.target_type})</span>
                  <span>{log.admin_name}</span>
                </div>
                <p className="text-slate-500">{log.details}</p>
              </div>))}
            {(sec.logins || []).map((lg) => (<div key={`lg-${lg.login_id}`} className="p-2 rounded-xl border border-slate-200 dark:border-slate-800 flex justify-between">
                <span>Login: <strong>{lg.admin_name}</strong> ({lg.admin_role})</span>
                <span className="font-mono text-slate-500">{lg.ip_address} • {lg.status}</span>
              </div>))}
          </div>
        </div>
      </div>
    </div>);
};

