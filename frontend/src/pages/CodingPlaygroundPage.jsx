import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import Editor from '@monaco-editor/react';
import { CheckCircle2, Code2, Download, History, Play, RotateCcw, Save, Send, Terminal, XCircle, } from 'lucide-react';
import api from '../services/api';
import { DashboardLayout } from '../layouts/DashboardLayout';
import { useAuth } from '../context/AuthContext';

const MONACO_LANG_MAP = {
    python: 'python',
    javascript: 'javascript',
    java: 'java',
    c: 'c',
    cpp: 'cpp',
    sql: 'sql',
    html: 'html',
    css: 'css',
};

const FILE_EXT_MAP = {
    python: 'py',
    javascript: 'js',
    java: 'java',
    c: 'c',
    cpp: 'cpp',
    sql: 'sql',
    html: 'html',
    css: 'css',
};

export const CodingPlaygroundPage = () => {
    const { theme } = useAuth();
    const [searchParams] = useSearchParams();
    const [data, setData] = useState(null);
    const [selectedProblem, setSelectedProblem] = useState(null);
    const [language, setLanguage] = useState('python');
    const [code, setCode] = useState('');
    const [customInput, setCustomInput] = useState('');
    const [busy, setBusy] = useState(false);
    const [result, setResult] = useState(null);
    const [showHistory, setShowHistory] = useState(false);

    const loadWorkspace = async () => {
        const courseFilter = searchParams.get('course');
        const slugFilter = searchParams.get('problem');
        const res = await api.get('/playground/', { params: courseFilter ? { course_id: courseFilter } : {} });
        setData(res.data);
        const probs = res.data.problems || [];
        const pick = slugFilter ? probs.find((p) => p.slug === slugFilter) || probs[0] : probs[0];
        if (pick) {
            setSelectedProblem(pick);
            const starter = pick.starter_code?.python || res.data.templates?.python || '';
            setCode(starter);
            setCustomInput(pick.test_cases?.[0]?.input || '');
        }
        else {
            setCode(res.data.templates?.python || '');
        }
    };

    useEffect(() => {
        loadWorkspace();
    }, []);

    const selectProblem = (pb) => {
        setSelectedProblem(pb);
        setResult(null);
        if (pb) {
            const starter = pb.starter_code?.[language] || data?.templates?.[language] || '';
            setCode(starter);
            setCustomInput(pb.test_cases?.[0]?.input || '');
        }
        else {
            setCode(data?.templates?.[language] || '');
            setCustomInput('');
        }
    };

    const changeLanguage = (lang) => {
        setLanguage(lang);
        setResult(null);
        const starter = selectedProblem?.starter_code?.[lang] || data?.templates?.[lang] || '';
        setCode(starter);
    };

    const resetCode = () => {
        const starter = selectedProblem?.starter_code?.[language] || data?.templates?.[language] || '';
        setCode(starter);
        setResult(null);
    };

    const downloadCode = () => {
        const ext = FILE_EXT_MAP[language] || 'txt';
        const blob = new Blob([code], { type: 'text/plain;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${selectedProblem?.slug || 'lms_solution'}.${ext}`;
        a.click();
        URL.revokeObjectURL(url);
    };

    const runAction = async (action) => {
        setBusy(true);
        try {
            const res = await api.post('/playground/run/', {
                action,
                language,
                code,
                custom_input: customInput,
                problem_id: selectedProblem?.problem_id || null,
                title: selectedProblem?.title || `Freeform (${language.toUpperCase()})`,
            });
            setResult(res.data);
            const refreshed = await api.get('/playground/');
            setData(refreshed.data);
        }
        catch (err) {
            setResult({ stderr: err.response?.data?.error || 'Execution request failed' });
        }
        finally {
            setBusy(false);
        }
    };

    const htmlPreviewDoc = language === 'html'
        ? code
        : language === 'css'
            ? `<html><head><style>${code}</style></head><body><div class="hero card"><h2>CSS Live Preview</h2><p>Styled inside isolated iframe sandbox.</p></div></body></html>`
            : '';

    return (<DashboardLayout>
      <div className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-blue-600 dark:text-sky-400">
              Built-in Monaco IDE • Isolated Multi-Language Sandbox
            </span>
            <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
              <Code2 className="h-6 w-6 text-blue-600"/> Coding Playground
            </h1>
          </div>
          <div className="flex flex-wrap gap-2">
            <button onClick={() => setShowHistory(!showHistory)} className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold flex items-center gap-1.5">
              <History className="h-3.5 w-3.5"/> Practice History ({data?.history?.length || 0})
            </button>
            <button onClick={downloadCode} className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold flex items-center gap-1.5">
              <Download className="h-3.5 w-3.5"/> Download
            </button>
          </div>
        </div>

        <div className="grid lg:grid-cols-12 gap-5">
          {/* Left: Problem Statement & Practice List */}
          <div className="lg:col-span-4 space-y-4">
            <div className="lms-card p-4 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase text-slate-400">Challenges & Freeform</span>
                <button onClick={() => selectProblem(null)} className={`text-xs font-bold px-2.5 py-1 rounded-lg ${!selectedProblem ? 'bg-blue-600 text-white' : 'bg-slate-100 dark:bg-slate-800'}`}>
                  Freeform Mode
                </button>
              </div>
              <div className="space-y-1.5 max-h-44 overflow-y-auto pr-1">
                {(data?.problems || []).map((pb) => (<button key={pb.problem_id} onClick={() => selectProblem(pb)} className={`w-full text-left p-2.5 rounded-xl border text-xs transition flex items-center justify-between ${selectedProblem?.problem_id === pb.problem_id
                ? 'border-blue-600 bg-blue-50 dark:bg-blue-950/40'
                : 'border-slate-200 dark:border-slate-800 hover:border-blue-400'}`}>
                    <div>
                      <div className="font-bold">{pb.title}</div>
                      <div className="text-[10px] text-slate-500">
                        {pb.difficulty} • {pb.category} • +{pb.xp_reward} XP
                      </div>
                    </div>
                    {pb.is_solved ? <CheckCircle2 className="h-4 w-4 text-green-600 shrink-0"/> : null}
                  </button>))}
              </div>
            </div>

            {selectedProblem ? (<div className="lms-card p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="px-2 py-0.5 rounded bg-amber-100 text-amber-800 text-[10px] font-bold">
                    {selectedProblem.difficulty}
                  </span>
                  <span className="text-xs font-bold text-green-600">+{selectedProblem.xp_reward} XP</span>
                </div>
                <h2 className="font-extrabold text-base">{selectedProblem.title}</h2>
                <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">{selectedProblem.description}</p>
                {selectedProblem.constraints_text && (<div className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 text-[11px] font-mono">
                    Constraints: {selectedProblem.constraints_text}
                  </div>)}
              </div>) : (<div className="lms-card p-5 text-xs text-slate-500 space-y-2">
                <div className="font-bold text-slate-700 dark:text-slate-200">Freeform Developer Sandbox</div>
                <p>Experiment freely with Python, JavaScript, Java, C, C++, read-only Oracle SQL queries, HTML, and CSS.</p>
              </div>)}
          </div>

          {/* Right: Monaco Editor + IO / Automated Test Cases */}
          <div className="lg:col-span-8 space-y-4">
            <div className="lms-card overflow-hidden">
              <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900">
                <select value={language} onChange={(e) => changeLanguage(e.target.value)} className="px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs font-bold">
                  {(data?.supported_languages || ['python', 'javascript', 'java', 'c', 'cpp', 'sql', 'html', 'css']).map((l) => (<option key={l} value={l}>{l.toUpperCase()}</option>))}
                </select>

                <div className="flex flex-wrap gap-2">
                  <button onClick={resetCode} className="px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold flex items-center gap-1">
                    <RotateCcw className="h-3.5 w-3.5"/> Reset
                  </button>
                  <button disabled={busy} onClick={() => runAction('save')} className="px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold flex items-center gap-1">
                    <Save className="h-3.5 w-3.5"/> Save
                  </button>
                  <button disabled={busy} onClick={() => runAction('run')} className="px-4 py-1.5 rounded-xl bg-slate-900 dark:bg-slate-700 text-white text-xs font-bold flex items-center gap-1">
                    <Play className="h-3.5 w-3.5"/> Run
                  </button>
                  <button disabled={busy} onClick={() => runAction('submit')} className="px-4 py-1.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold flex items-center gap-1">
                    <Send className="h-3.5 w-3.5"/> {busy ? 'Running...' : 'Submit'}
                  </button>
                </div>
              </div>

              <div className="h-[340px]">
                <Editor height="100%" language={MONACO_LANG_MAP[language] || 'python'} theme={theme === 'dark' ? 'vs-dark' : 'light'} value={code} onChange={(v) => setCode(v || '')} options={{
            minimap: { enabled: false },
            fontSize: 13,
            scrollBeyondLastLine: false,
            automaticLayout: true,
        }}/>
              </div>
            </div>

            {['html', 'css'].includes(language) ? (<div className="lms-card p-4 space-y-2">
                <div className="text-xs font-bold text-slate-500">Live HTML / CSS Sandboxed Preview</div>
                <iframe title="LMS Sandbox Preview" sandbox="" srcDoc={htmlPreviewDoc} className="w-full h-44 rounded-xl border border-slate-200 dark:border-slate-800 bg-white"/>
              </div>) : (<div className="grid md:grid-cols-2 gap-4">
                <div className="lms-card p-4 space-y-2">
                  <label className="text-xs font-bold text-slate-500 block">Custom Input (stdin)</label>
                  <textarea rows={4} value={customInput} onChange={(e) => setCustomInput(e.target.value)} placeholder="Optional standard input..." className="w-full font-mono text-xs p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"/>
                </div>

                <div className="lms-card p-4 space-y-2">
                  <div className="flex items-center justify-between text-xs font-bold text-slate-500">
                    <span className="flex items-center gap-1"><Terminal className="h-3.5 w-3.5"/> Console Output</span>
                    {result?.xp_gained ? <span className="text-green-600">+{result.xp_gained} XP!</span> : null}
                  </div>
                  <div className="min-h-[92px] max-h-40 overflow-y-auto font-mono text-xs p-2.5 rounded-xl bg-slate-900 text-slate-100 whitespace-pre-wrap">
                    {result ? (<>
                        {result.stderr ? <div className="text-rose-400">{result.stderr}</div> : null}
                        {result.stdout ? <div className="text-emerald-300">{result.stdout}</div> : null}
                        {!result.stderr && !result.stdout ? <span className="text-slate-400">Saved / Ready.</span> : null}
                      </>) : (<span className="text-slate-400">Click Run or Submit to execute in isolated sandbox...</span>)}
                  </div>
                </div>
              </div>)}

            {result?.test_results?.length > 0 && (<div className="lms-card p-4 space-y-2">
                <div className="text-xs font-bold">
                  Automated Test Cases: {result.passed_cases}/{result.total_cases} Passed ({result.status})
                </div>
                <div className="grid sm:grid-cols-3 gap-2">
                  {result.test_results.map((tc) => (<div key={tc.case_number} className={`p-2.5 rounded-xl border text-xs ${tc.passed ? 'bg-green-50 border-green-200 text-green-800' : 'bg-rose-50 border-rose-200 text-rose-800'}`}>
                      <div className="font-bold flex items-center gap-1">
                        {tc.passed ? <CheckCircle2 className="h-3.5 w-3.5"/> : <XCircle className="h-3.5 w-3.5"/>} Case {tc.case_number}
                      </div>
                      <div className="text-[11px] font-mono mt-1">Exp: {tc.expected} | Got: {tc.actual || tc.stderr}</div>
                    </div>))}
                </div>
              </div>)}
          </div>
        </div>

        {showHistory && (<div className="lms-card p-5 space-y-3">
            <h3 className="font-bold text-base">Recent Coding Practice History</h3>
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-3">
              {(data?.history || []).map((h) => (<button key={h.sub_id} onClick={() => {
                    setLanguage(h.language);
                    setCode(h.code_text);
                    setShowHistory(false);
                }} className="text-left p-3 rounded-xl border border-slate-200 dark:border-slate-800 hover:border-blue-500 text-xs space-y-1">
                  <div className="flex justify-between font-bold">
                    <span className="truncate">{h.title}</span>
                    <span className="text-blue-600">{h.language.toUpperCase()}</span>
                  </div>
                  <div className="text-[11px] text-slate-500">
                    Status: {h.status} {h.total_cases > 0 ? `(${h.passed_cases}/${h.total_cases})` : ''}
                  </div>
                </button>))}
            </div>
          </div>)}
      </div>
    </DashboardLayout>);
};

