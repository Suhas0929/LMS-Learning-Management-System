import React, { useEffect, useState } from 'react';
import { Briefcase, CheckCircle2, FolderGit2, Send, } from 'lucide-react';
import api from '../services/api';
import { DashboardLayout } from '../layouts/DashboardLayout';

export const ProjectsLabPage = () => {
    const [projects, setProjects] = useState([]);
    const [selected, setSelected] = useState(null);
    const [catFilter, setCatFilter] = useState('');
    const [diffFilter, setDiffFilter] = useState('');
    const [techFilter, setTechFilter] = useState('');
    const [notice, setNotice] = useState(null);

    // Submission fields
    const [repoUrl, setRepoUrl] = useState('');
    const [liveUrl, setLiveUrl] = useState('');
    const [screenshotUrl, setScreenshotUrl] = useState('');
    const [docText, setDocText] = useState('');
    const [codeSnippet, setCodeSnippet] = useState('');
    const [milestonesDone, setMilestonesDone] = useState([]);
    const [addPortfolio, setAddPortfolio] = useState(true);
    const [busy, setBusy] = useState(false);

    const loadProjects = async () => {
        const res = await api.get('/projects/', {
            params: { category: catFilter, difficulty: diffFilter, tech: techFilter },
        });
        const list = res.data.projects || [];
        setProjects(list);
        if (list.length > 0 && !selected) {
            selectProject(list[0]);
        }
        else if (selected) {
            const updated = list.find((p) => p.project_id === selected.project_id);
            if (updated)
                selectProject(updated);
        }
    };

    const selectProject = (p) => {
        setSelected(p);
        setRepoUrl(p.repo_url || '');
        setLiveUrl(p.live_url || '');
        setScreenshotUrl(p.screenshot_url || '');
        setDocText(p.doc_text || '');
        setCodeSnippet(p.code_snippet || '');
        setMilestonesDone(Array.isArray(p.milestones_done) ? p.milestones_done : []);
        setAddPortfolio(p.added_to_portfolio !== 0);
    };

    useEffect(() => {
        loadProjects();
    }, [catFilter, diffFilter, techFilter]);

    const toggleMilestone = (id) => {
        setMilestonesDone((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
    };

    const handleSubmit = async (submitFinal) => {
        if (!selected)
            return;
        setBusy(true);
        try {
            const res = await api.post(`/projects/${selected.project_id}/submit/`, {
                repo_url: repoUrl,
                live_url: liveUrl,
                screenshot_url: screenshotUrl,
                doc_text: docText,
                code_snippet: codeSnippet,
                milestones_done: milestonesDone,
                submit: submitFinal,
                add_to_portfolio: addPortfolio,
            });
            setNotice(submitFinal
                ? `Project evaluated at ${res.data.score}/100! ${res.data.xp_gained ? `+${res.data.xp_gained} XP awarded!` : ''}`
                : 'Milestone progress saved!');
            await loadProjects();
        }
        catch (err) {
            setNotice(err.response?.data?.error || 'Could not save project submission.');
        }
        finally {
            setBusy(false);
        }
    };

    return (<DashboardLayout>
      <div className="space-y-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-blue-600 dark:text-sky-400">
              Real-World Project Lab • Portfolio Builder
            </span>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2 mt-1">
              <Briefcase className="h-6 w-6 text-blue-600"/> Industry Capstone Projects
            </h1>
          </div>

          <div className="flex flex-wrap gap-2">
            <select value={catFilter} onChange={(e) => setCatFilter(e.target.value)} className="lms-input text-xs w-auto">
              <option value="">All Categories</option>
              <option value="Backend API">Backend API</option>
              <option value="Full-Stack Web">Full-Stack Web</option>
              <option value="Database Engineering">Database Engineering</option>
            </select>
            <select value={diffFilter} onChange={(e) => setDiffFilter(e.target.value)} className="lms-input text-xs w-auto">
              <option value="">All Levels</option>
              <option value="BEGINNER">Beginner</option>
              <option value="INTERMEDIATE">Intermediate</option>
              <option value="ADVANCED">Advanced</option>
              <option value="INDUSTRY_READY">Industry Ready</option>
            </select>
            <input value={techFilter} onChange={(e) => setTechFilter(e.target.value)} placeholder="Filter tech (e.g. Oracle, React)..." className="lms-input text-xs w-48"/>
          </div>
        </div>

        {notice && (<div className="p-3.5 rounded-xl bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800 text-sm text-blue-800 dark:text-sky-300 flex justify-between">
            <span>{notice}</span>
            <button onClick={() => setNotice(null)} className="text-xs font-bold underline">Dismiss</button>
          </div>)}

        <div className="grid lg:grid-cols-12 gap-6">
          {/* Left Project List */}
          <div className="lg:col-span-4 space-y-3">
            {projects.map((p) => (<button key={p.project_id} onClick={() => selectProject(p)} className={`w-full text-left lms-card p-4 space-y-2 border-2 transition ${selected?.project_id === p.project_id ? 'border-blue-600' : 'border-transparent hover:border-slate-300'}`}>
                <div className="flex justify-between items-center text-[11px] font-bold">
                  <span className="px-2 py-0.5 rounded bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-sky-300">
                    {p.difficulty}
                  </span>
                  <span className="text-amber-600">+{p.xp_reward} XP • {p.estimated_hours}h</span>
                </div>
                <h3 className="font-extrabold text-sm">{p.title}</h3>
                <div className="text-xs text-slate-500">{p.tech_stack}</div>
                {p.sub_status === 'EVALUATED' && (<div className="text-xs font-bold text-green-600 flex items-center gap-1">
                    <CheckCircle2 className="h-3.5 w-3.5"/> Evaluated: {p.score}/100 {p.added_to_portfolio ? '• In Portfolio' : ''}
                  </div>)}
              </button>))}
          </div>

          {/* Right Project Workspace */}
          {selected && (<div className="lg:col-span-8 space-y-6">
              <div className="lms-card p-6 space-y-4">
                <div className="flex flex-wrap justify-between items-start gap-3">
                  <div>
                    <div className="text-xs font-bold text-blue-600 dark:text-sky-400">
                      {selected.category} • {selected.difficulty}
                    </div>
                    <h2 className="text-xl font-extrabold mt-0.5">{selected.title}</h2>
                  </div>
                  <span className="px-3 py-1 rounded-full bg-amber-100 text-amber-800 text-xs font-bold">
                    +{selected.xp_reward} XP Reward
                  </span>
                </div>

                <p className="text-sm text-slate-600 dark:text-slate-300">{selected.description}</p>
                <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 space-y-1">
                  <div className="text-xs font-bold uppercase text-slate-400">Problem Statement</div>
                  <p className="text-xs text-slate-700 dark:text-slate-200 leading-relaxed">{selected.problem_statement}</p>
                </div>

                <div className="flex flex-wrap gap-1.5">
                  {String(selected.skills_required || '').split(',').map((sk) => (<span key={sk} className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-xs font-semibold">
                      {sk.trim()}
                    </span>))}
                </div>

                {/* Milestones */}
                <div className="space-y-2 pt-2 border-t border-slate-100 dark:border-slate-800">
                  <div className="text-xs font-bold uppercase text-slate-400">Tasks & Milestones</div>
                  {(selected.milestones || []).map((m) => {
                const checked = milestonesDone.includes(m.id);
                return (<label key={m.id} className="flex items-center gap-2.5 p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/40 cursor-pointer text-xs">
                        <input type="checkbox" checked={checked} onChange={() => toggleMilestone(m.id)}/>
                        <span className={checked ? 'line-through text-slate-400 font-semibold' : 'font-semibold'}>{m.title}</span>
                      </label>);
            })}
                </div>
              </div>

              {/* Submission & Rubric Evaluation */}
              <div className="lms-card p-6 space-y-4">
                <h3 className="font-bold text-lg flex items-center gap-2">
                  <FolderGit2 className="h-5 w-5 text-blue-600"/> Repository & Documentation Submission
                </h3>
                <div className="grid sm:grid-cols-2 gap-3">
                  <div>
                    <label className="text-xs font-semibold text-slate-500 block mb-1">GitHub Repository URL</label>
                    <input value={repoUrl} onChange={(e) => setRepoUrl(e.target.value)} placeholder="https://github.com/username/project" className="lms-input text-xs"/>
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-slate-500 block mb-1">Live Demo / Architecture URL</label>
                    <input value={liveUrl} onChange={(e) => setLiveUrl(e.target.value)} placeholder="https://demo.example.com" className="lms-input text-xs"/>
                  </div>
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-500 block mb-1">Project Screenshot URL (Optional)</label>
                  <input value={screenshotUrl} onChange={(e) => setScreenshotUrl(e.target.value)} placeholder="https://.../screenshot.png" className="lms-input text-xs"/>
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-500 block mb-1">Technical Documentation & Architecture Notes</label>
                  <textarea rows={3} value={docText} onChange={(e) => setDocText(e.target.value)} placeholder="Explain schema decisions, security measures, and setup steps..." className="lms-input text-xs"/>
                </div>
                <div>
                  <label className="text-xs font-semibold text-slate-500 block mb-1">Key Source Code Snippet</label>
                  <textarea rows={4} value={codeSnippet} onChange={(e) => setCodeSnippet(e.target.value)} placeholder="Paste core implementation code..." className="w-full font-mono text-xs p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-900 text-sky-200"/>
                </div>

                <label className="flex items-center gap-2 text-xs font-semibold cursor-pointer">
                  <input type="checkbox" checked={addPortfolio} onChange={(e) => setAddPortfolio(e.target.checked)}/>
                  <span>Showcase completed project on my Student Portfolio</span>
                </label>

                <div className="flex flex-wrap justify-end gap-2">
                  <button disabled={busy} onClick={() => handleSubmit(false)} className="px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold">
                    Save Progress
                  </button>
                  <button disabled={busy} onClick={() => handleSubmit(true)} className="px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold flex items-center gap-1.5">
                    <Send className="h-3.5 w-3.5"/> {busy ? 'Evaluating...' : 'Submit & Evaluate'}
                  </button>
                </div>

                {selected.sub_status === 'EVALUATED' && (<div className="p-4 rounded-2xl bg-green-50 dark:bg-green-950/30 border border-green-200 dark:border-green-900 space-y-3">
                    <div className="flex justify-between items-center">
                      <div className="font-extrabold text-sm text-green-800 dark:text-green-300">
                        Evaluation Score: {selected.score}/100
                      </div>
                      {selected.added_to_portfolio ? (<span className="px-2.5 py-0.5 rounded-full bg-green-600 text-white text-[10px] font-bold">
                          Added to Portfolio
                        </span>) : null}
                    </div>
                    <p className="text-xs text-slate-700 dark:text-slate-300">{selected.feedback}</p>
                    <div className="grid sm:grid-cols-2 gap-2">
                      {(selected.criteria_scores || []).map((cs) => (<div key={cs.criterion} className="p-2.5 rounded-xl bg-white dark:bg-slate-900 text-xs flex justify-between">
                          <span>{cs.criterion}</span>
                          <strong>{cs.earned}/{cs.max_points}</strong>
                        </div>))}
                    </div>
                  </div>)}
              </div>
            </div>)}
        </div>
      </div>
    </DashboardLayout>);
};

