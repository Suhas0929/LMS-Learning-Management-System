import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, ArrowRight, Award, Check, CheckCircle2, Circle, Code2, Copy, Download, ExternalLink, FileText, FolderGit2, Lightbulb, MessageSquare, Play, Sparkles, Youtube, } from 'lucide-react';
import api, { safeHref } from '../services/api';
import { DashboardLayout } from '../layouts/DashboardLayout';

function getYoutubeEmbed(url) {
    if (!url)
        return null;
    const match = url.match(/(?:v=|youtu\.be\/)([A-Za-z0-9_-]{6,})/);
    return match ? `https://www.youtube.com/embed/${match[1]}` : null;
}

export const CourseLearnPage = () => {
    const { courseId } = useParams();
    const [payload, setPayload] = useState(null);
    const [activeIdx, setActiveIdx] = useState(0);
    const [loading, setLoading] = useState(true);
    const [banner, setBanner] = useState(null);
    const [error, setError] = useState(null);

    // Hands-on Sandbox Practice
    const [practiceCode, setPracticeCode] = useState('');
    const [practiceOut, setPracticeOut] = useState(null);
    const [runningCode, setRunningCode] = useState(false);

    // Quick Discussion Forum
    const [discussions, setDiscussions] = useState([]);
    const [qTitle, setQTitle] = useState('');
    const [qBody, setQBody] = useState('');

    // Topic-Wise MCQs & Copy Feedback
    const [lessonMcqs, setLessonMcqs] = useState([]);
    const [mcqAns, setMcqAns] = useState({});
    const [mcqResults, setMcqResults] = useState({});
    const [copiedKey, setCopiedKey] = useState(null);

    const fetchCourse = () => {
        setLoading(true);
        api
            .get(`/student/learn/${courseId}/`)
            .then((res) => {
            setPayload(res.data);
            const curLessonId = res.data.enrollment?.current_lsn_id;
            if (curLessonId && res.data.lessons) {
                const found = res.data.lessons.findIndex((l) => l.lesson_id === curLessonId);
                if (found >= 0)
                    setActiveIdx(found);
            }
        })
            .catch((err) => setError(err.response?.data?.error || 'Could not load course.'))
            .finally(() => setLoading(false));

        api
            .get(`/student/courses/${courseId}/discussions/`)
            .then((r) => setDiscussions(r.data.discussions || []))
            .catch(() => { });
    };

    useEffect(() => {
        fetchCourse();
    }, [courseId]);

    const lessons = payload?.lessons || [];
    const modules = payload?.modules || [];
    const currentLesson = lessons[activeIdx];

    useEffect(() => {
        if (currentLesson?.code_snippet) {
            setPracticeCode(currentLesson.code_snippet);
            setPracticeOut(null);
        }
        if (currentLesson?.lesson_id) {
            api
                .get(`/student/lessons/${currentLesson.lesson_id}/mcqs/`)
                .then((r) => {
                setLessonMcqs(r.data.mcqs || []);
                setMcqAns({});
                setMcqResults({});
            })
                .catch(() => setLessonMcqs([]));
        }
    }, [currentLesson?.lesson_id]);

    const copySnippet = (key, text) => {
        navigator.clipboard.writeText(text);
        setCopiedKey(key);
        setTimeout(() => setCopiedKey(null), 1800);
    };

    const checkTopicMcq = async (qid) => {
        if (!currentLesson || !mcqAns[qid])
            return;
        const res = await api.post(`/student/lessons/${currentLesson.lesson_id}/mcqs/`, {
            question_id: qid,
            answer: mcqAns[qid],
        });
        setMcqResults((prev) => ({ ...prev, [qid]: res.data }));
    };

    const markCompleted = async () => {
        if (!currentLesson)
            return;
        const res = await api.post(`/student/lessons/${currentLesson.lesson_id}/complete/`);
        const xpMsg = res.data.xp_gained ? ` (+${res.data.xp_gained} XP!)` : '';
        const certMsg = res.data.course_completed ? ' Course 100% completed—Certificate issued!' : '';
        setBanner(`${res.data.message}${xpMsg}${certMsg}`);
        fetchCourse();
    };

    const downloadAuthenticatedFile = async (url, filename) => {
        const res = await api.get(url, { responseType: 'blob' });
        const blobUrl = URL.createObjectURL(res.data);
        const link = document.createElement('a');
        link.href = blobUrl;
        link.download = filename;
        link.click();
        URL.revokeObjectURL(blobUrl);
    };

    const runPractice = async () => {
        if (!currentLesson)
            return;
        setRunningCode(true);
        try {
            const lang = String(payload?.course?.slug || '').includes('sql') ? 'sql' : 'python';
            const res = await api.post(`/student/lessons/${currentLesson.lesson_id}/practice/`, {
                code: practiceCode,
                language: lang,
            });
            setPracticeOut(res.data);
        }
        catch (err) {
            setPracticeOut({ stderr: err.response?.data?.error || 'Execution error' });
        }
        finally {
            setRunningCode(false);
        }
    };

    const postQuestion = async (e) => {
        e.preventDefault();
        await api.post(`/student/courses/${courseId}/discussions/`, { title: qTitle, body: qBody });
        setQTitle('');
        setQBody('');
        const r = await api.get(`/student/courses/${courseId}/discussions/`);
        setDiscussions(r.data.discussions || []);
    };

    const embedUrl = getYoutubeEmbed(currentLesson?.youtube_url);
    const extLinks = String(currentLesson?.ext_resources || '')
        .split('|')
        .map((s) => s.trim())
        .filter(Boolean);

    let realProjects = [];
    try {
        realProjects = JSON.parse(payload?.course?.real_projects || '[]');
    }
    catch {
        realProjects = [];
    }

    let fullSections = null;
    try {
        if (currentLesson?.full_sections_json) {
            fullSections = JSON.parse(currentLesson.full_sections_json);
        }
    }
    catch {
        fullSections = null;
    }

    return (<DashboardLayout>
      {loading ? (<div className="lms-card h-96 animate-pulse"/>) : error ? (<div className="lms-card p-8 text-center space-y-3">
          <div className="text-red-600 font-semibold">{error}</div>
          <Link to="/courses" className="inline-block px-4 py-2 rounded-xl bg-blue-600 text-white text-xs font-semibold">
            Back to Courses
          </Link>
        </div>) : (<div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <Link to="/my-learning" className="text-xs font-semibold text-blue-600 hover:underline flex items-center gap-1">
                <ArrowLeft className="h-3.5 w-3.5"/> Back to My Learning
              </Link>
              <h1 className="text-xl sm:text-2xl font-extrabold mt-1">{payload.course?.title}</h1>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {currentLesson && (<>
                  <button onClick={() => downloadAuthenticatedFile(`/student/lessons/${currentLesson.lesson_id}/notes-pdf/`, `LMS-Lesson-${currentLesson.lesson_id}-Notes.pdf`)} className="px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold flex items-center gap-1.5 hover:bg-slate-50 dark:hover:bg-slate-800">
                    <FileText className="h-3.5 w-3.5 text-blue-600"/> PDF Notes
                  </button>
                  <button onClick={() => downloadAuthenticatedFile(`/student/lessons/${currentLesson.lesson_id}/source-download/`, `lms-lesson-${currentLesson.lesson_id}.txt`)} className="px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold flex items-center gap-1.5 hover:bg-slate-50 dark:hover:bg-slate-800">
                    <Download className="h-3.5 w-3.5 text-green-600"/> Source Code
                  </button>
                </>)}
              <span className="text-xs font-bold px-3 py-1.5 rounded-xl bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-sky-300">
                Progress: {Math.round(Number(payload.enrollment?.progress_pct || 0))}%
              </span>
            </div>
          </div>

          {banner && (<div className="p-3.5 rounded-xl bg-green-50 dark:bg-green-950/40 border border-green-200 text-green-700 dark:text-green-300 text-sm font-medium flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-amber-500"/> {banner}
            </div>)}

          {/* Three-Part Learning Layout */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
            {/* LEFT: Modules & Lessons */}
            <aside className="lg:col-span-3 lms-card p-4 space-y-4 max-h-[82vh] overflow-y-auto">
              <div className="text-xs font-bold uppercase tracking-wider text-slate-400">
                Course Syllabus
              </div>
              {modules.map((m) => (<div key={m.module_id} className="space-y-1.5">
                  <div className="text-xs font-bold text-slate-800 dark:text-slate-200">{m.title}</div>
                  <div className="space-y-1">
                    {(m.lessons || []).map((l) => {
                    const idx = lessons.findIndex((x) => x.lesson_id === l.lesson_id);
                    const isActive = idx === activeIdx;
                    return (<button key={l.lesson_id} onClick={() => {
                            setActiveIdx(idx);
                            setBanner(null);
                        }} className={`w-full text-left px-2.5 py-2 rounded-xl text-xs flex items-center gap-2 transition ${isActive
                            ? 'bg-blue-600 text-white font-semibold'
                            : 'hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300'}`}>
                          {l.is_completed ? (<CheckCircle2 className={`h-4 w-4 shrink-0 ${isActive ? 'text-white' : 'text-green-500'}`}/>) : (<Circle className="h-4 w-4 shrink-0 opacity-50"/>)}
                          <span className="truncate">{l.title}</span>
                        </button>);
                })}
                  </div>
                </div>))}
            </aside>

            {/* CENTER: Structured Notes + Coding Practice + YouTube */}
            <section className="lg:col-span-6 lms-card p-6 space-y-5">
              {currentLesson ? (<>
                  <div className="border-b border-slate-100 dark:border-slate-800 pb-4">
                    <div className="text-xs font-bold text-blue-600 dark:text-sky-400">
                      Lesson {activeIdx + 1} of {lessons.length} • +{currentLesson.xp_reward} XP
                    </div>
                    <h2 className="text-2xl font-extrabold mt-1">{currentLesson.title}</h2>
                  </div>

                  {fullSections ? (<div className="space-y-5">
                      {[
                        { title: 'Learning Objectives', val: fullSections.learning_objectives },
                        { title: 'Introduction', val: fullSections.introduction },
                        { title: 'Definition', val: fullSections.definition },
                        { title: 'Detailed Theory', val: fullSections.detailed_theory },
                        { title: 'Key Concepts', val: fullSections.key_concepts },
                        { title: 'Features & Types', val: fullSections.features_and_types },
                    ].map((sec) => sec.val ? (<div key={sec.title} className="space-y-1.5">
                            <h3 className="text-sm font-bold text-slate-900 dark:text-white">{sec.title}</h3>
                            <p className="text-sm text-slate-600 dark:text-slate-300 whitespace-pre-line leading-relaxed">{sec.val}</p>
                          </div>) : null)}

                      {fullSections.syntax && (<div className="space-y-1.5">
                          <div className="flex items-center justify-between">
                            <h3 className="text-sm font-bold text-slate-900 dark:text-white">Oracle SQL / PL/SQL Syntax</h3>
                            <button type="button" onClick={() => copySnippet('syntax', fullSections.syntax)} className="text-xs font-semibold text-blue-600 flex items-center gap-1">
                              {copiedKey === 'syntax' ? <Check className="h-3.5 w-3.5"/> : <Copy className="h-3.5 w-3.5"/>}
                              {copiedKey === 'syntax' ? 'Copied' : 'Copy Syntax'}
                            </button>
                          </div>
                          <pre className="p-4 rounded-xl bg-slate-900 text-amber-200 text-xs overflow-x-auto font-mono">
                            {fullSections.syntax}
                          </pre>
                          {fullSections.syntax_explanation && (<div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 text-xs text-slate-600 dark:text-slate-300 whitespace-pre-line">
                              <strong>Syntax Explanation:</strong>{'\n'}
                              {fullSections.syntax_explanation}
                            </div>)}
                        </div>)}

                      {fullSections.sample_tables_and_data && (<div className="p-4 rounded-xl bg-blue-50/70 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-900 space-y-1.5">
                          <h3 className="text-sm font-bold text-blue-900 dark:text-sky-300">Sample Tables & Input Data</h3>
                          <pre className="text-xs font-mono text-slate-700 dark:text-slate-200 whitespace-pre-wrap overflow-x-auto">
                            {fullSections.sample_tables_and_data}
                          </pre>
                        </div>)}

                      {fullSections.practical_examples && (<div className="space-y-2">
                          <div className="flex items-center justify-between">
                            <h3 className="text-sm font-bold text-slate-900 dark:text-white">Practical Examples (Basic → Advanced)</h3>
                            <button type="button" onClick={() => copySnippet('examples', currentLesson.code_snippet || fullSections.practical_examples)} className="text-xs font-semibold text-blue-600 flex items-center gap-1">
                              {copiedKey === 'examples' ? <Check className="h-3.5 w-3.5"/> : <Copy className="h-3.5 w-3.5"/>}
                              {copiedKey === 'examples' ? 'Copied' : 'Copy Queries'}
                            </button>
                          </div>
                          <pre className="p-4 rounded-xl bg-slate-900 text-sky-200 text-xs overflow-x-auto font-mono whitespace-pre-wrap">
                            {fullSections.practical_examples}
                          </pre>
                        </div>)}

                      {fullSections.step_by_step_explanation && (<div className="space-y-1.5">
                          <h3 className="text-sm font-bold text-slate-900 dark:text-white">Step-by-Step Query Explanation</h3>
                          <p className="text-sm text-slate-600 dark:text-slate-300 whitespace-pre-line leading-relaxed">
                            {fullSections.step_by_step_explanation}
                          </p>
                        </div>)}

                      {fullSections.expected_output && (<div className="space-y-1.5">
                          <h3 className="text-sm font-bold text-slate-900 dark:text-white">Expected Output</h3>
                          <pre className="p-3.5 rounded-xl bg-slate-100 dark:bg-slate-800 text-emerald-700 dark:text-emerald-300 text-xs font-mono whitespace-pre-wrap overflow-x-auto">
                            {fullSections.expected_output}
                          </pre>
                        </div>)}

                      {[
                        { title: 'Real-World Software Applications', val: fullSections.real_world_applications },
                        { title: 'Advantages & Disadvantages', val: fullSections.advantages_and_disadvantages },
                        { title: 'Common Mistakes & How to Fix Them', val: fullSections.common_mistakes },
                        { title: 'Practice Exercises (Progressive Difficulty)', val: fullSections.practice_exercises },
                        { title: 'Topic Summary', val: fullSections.topic_summary },
                    ].map((sec) => sec.val ? (<div key={sec.title} className="space-y-1.5">
                            <h3 className="text-sm font-bold text-slate-900 dark:text-white">{sec.title}</h3>
                            <p className="text-sm text-slate-600 dark:text-slate-300 whitespace-pre-line leading-relaxed">{sec.val}</p>
                          </div>) : null)}
                    </div>) : (<>
                      {[
                        { title: 'Definition', val: currentLesson.definition_txt },
                        { title: 'Detailed Explanation', val: currentLesson.explanation_txt },
                        { title: 'Key Features', val: currentLesson.features_txt },
                        { title: 'Advantages', val: currentLesson.advantages_txt },
                        { title: 'Disadvantages & Limitations', val: currentLesson.disadv_txt },
                        { title: 'Types / Variants', val: currentLesson.types_txt },
                        { title: 'Practical Examples', val: currentLesson.examples_txt },
                    ].map((sec) => sec.val && (<div key={sec.title} className="space-y-1.5">
                              <h3 className="text-sm font-bold text-slate-900 dark:text-white">{sec.title}</h3>
                              <p className="text-sm text-slate-600 dark:text-slate-300 whitespace-pre-line leading-relaxed">
                                {sec.val}
                              </p>
                            </div>))}

                      {currentLesson.code_snippet && (<div className="space-y-2">
                          <div className="flex items-center justify-between">
                            <h3 className="text-sm font-bold">Code Example</h3>
                            <button type="button" onClick={() => copySnippet('code', currentLesson.code_snippet)} className="text-xs font-semibold text-blue-600 flex items-center gap-1">
                              {copiedKey === 'code' ? <Check className="h-3.5 w-3.5"/> : <Copy className="h-3.5 w-3.5"/>}
                              {copiedKey === 'code' ? 'Copied' : 'Copy Code'}
                            </button>
                          </div>
                          <pre className="p-4 rounded-xl bg-slate-900 text-sky-200 text-xs overflow-x-auto font-mono">
                            {currentLesson.code_snippet}
                          </pre>
                        </div>)}

                      {currentLesson.expected_output && (<div className="space-y-1.5">
                          <h3 className="text-sm font-bold">Expected Output</h3>
                          <pre className="p-3.5 rounded-xl bg-slate-100 dark:bg-slate-800 text-emerald-700 dark:text-emerald-300 text-xs font-mono whitespace-pre-wrap">
                            {currentLesson.expected_output}
                          </pre>
                        </div>)}
                    </>)}

                  {/* Hands-On Coding Practice Sandbox */}
                  <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700 space-y-3">
                    <div className="flex items-center justify-between">
                      <h3 className="text-sm font-bold flex items-center gap-1.5">
                        <Code2 className="h-4 w-4 text-blue-600"/> Hands-On Coding Practice
                      </h3>
                      <button disabled={runningCode} onClick={runPractice} className="px-3.5 py-1.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold flex items-center gap-1">
                        <Play className="h-3 w-3"/> {runningCode ? 'Running...' : 'Run Code'}
                      </button>
                    </div>
                    <div className="flex justify-end">
                      <Link to={`/playground?course=${courseId}`} className="text-xs font-bold text-blue-600 dark:text-sky-400 hover:underline">
                        Open Full Monaco IDE Playground →
                      </Link>
                    </div>
                    {currentLesson.practice_ex && (<p className="text-xs text-slate-600 dark:text-slate-300">{currentLesson.practice_ex}</p>)}
                    <textarea rows={5} value={practiceCode} onChange={(e) => setPracticeCode(e.target.value)} className="w-full p-3 rounded-xl bg-slate-900 text-sky-200 font-mono text-xs border border-slate-700"/>
                    {practiceOut && (<div className="p-2.5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 font-mono text-xs">
                        {practiceOut.stderr ? (<span className="text-red-600">{practiceOut.stderr}</span>) : (<span className="text-emerald-600">{practiceOut.stdout || '(no output)'}</span>)}
                      </div>)}
                  </div>

                  {currentLesson.interview_qs && (<div className="p-4 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200/70 dark:border-amber-800/50 space-y-1.5">
                      <h3 className="text-sm font-bold text-amber-800 dark:text-amber-300">
                        Interview Questions & Answers
                      </h3>
                      <p className="text-xs text-amber-900 dark:text-amber-200 whitespace-pre-line leading-relaxed">
                        {currentLesson.interview_qs}
                      </p>
                    </div>)}

                  {/* Topic-Wise Quick MCQs */}
                  {lessonMcqs.length > 0 && (<div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700 space-y-3">
                      <h3 className="text-sm font-bold flex items-center gap-1.5 text-slate-900 dark:text-white">
                        <Award className="h-4 w-4 text-blue-600"/> Topic Check — Practice MCQs
                      </h3>
                      <div className="space-y-3">
                        {lessonMcqs.map((q) => {
                        const res = mcqResults[q.question_id];
                        return (<div key={q.question_id} className="p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-2 text-xs">
                              <div className="font-bold">{q.prompt_text}</div>
                              <div className="grid sm:grid-cols-2 gap-1.5">
                                {(q.options || []).map((opt) => (<label key={opt} className="flex items-center gap-2 p-2 rounded-lg border border-slate-200 dark:border-slate-700 cursor-pointer">
                                    <input type="radio" name={`lmcq_${q.question_id}`} checked={mcqAns[q.question_id] === opt} onChange={() => setMcqAns((p) => ({ ...p, [q.question_id]: opt }))}/>
                                    <span>{opt}</span>
                                  </label>))}
                              </div>
                              <div className="flex items-center justify-between">
                                <button type="button" disabled={!mcqAns[q.question_id]} onClick={() => checkTopicMcq(q.question_id)} className="px-3 py-1 rounded-lg bg-blue-600 disabled:opacity-40 text-white font-bold">
                                  Check Answer
                                </button>
                                {res && (<span className={`font-bold ${res.is_correct ? 'text-green-600' : 'text-rose-600'}`}>
                                    {res.is_correct ? `Correct! ${res.xp_gained ? `+${res.xp_gained} XP` : ''}` : `Answer: ${res.correct_answer}`}
                                  </span>)}
                              </div>
                              {res?.explanation && <div className="text-[11px] text-slate-500">{res.explanation}</div>}
                            </div>);
                    })}
                      </div>
                    </div>)}

                  {embedUrl && (<div className="space-y-2">
                      <h3 className="text-sm font-bold flex items-center gap-1.5">
                        <Youtube className="h-4 w-4 text-red-600"/> Video Learning Resource
                      </h3>
                      <div className="aspect-video rounded-2xl overflow-hidden border border-slate-200 dark:border-slate-700">
                        <iframe src={embedUrl} title={currentLesson.title} className="w-full h-full" allowFullScreen/>
                      </div>
                    </div>)}

                  {/* Navigation Buttons */}
                  <div className="flex flex-wrap items-center justify-between gap-3 pt-4 border-t border-slate-100 dark:border-slate-800">
                    <button disabled={activeIdx === 0} onClick={() => setActiveIdx((i) => Math.max(0, i - 1))} className="px-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold flex items-center gap-1.5 disabled:opacity-40">
                      <ArrowLeft className="h-4 w-4"/> Previous Lesson
                    </button>

                    <button onClick={markCompleted} className={`px-5 py-2.5 rounded-xl text-xs font-bold flex items-center gap-1.5 transition ${currentLesson.is_completed
                    ? 'bg-green-600 text-white'
                    : 'bg-blue-600 hover:bg-blue-700 text-white'}`}>
                      <CheckCircle2 className="h-4 w-4"/>
                      {currentLesson.is_completed ? 'Completed' : 'Mark as Completed'}
                    </button>

                    <button disabled={activeIdx >= lessons.length - 1} onClick={() => setActiveIdx((i) => Math.min(lessons.length - 1, i + 1))} className="px-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold flex items-center gap-1.5 disabled:opacity-40">
                      Next Lesson <ArrowRight className="h-4 w-4"/>
                    </button>
                  </div>
                </>) : (<div className="text-sm text-slate-500">No published lessons in this course yet.</div>)}
            </section>

            {/* RIGHT: Progress, Projects, External Resources, Q&A */}
            <aside className="lg:col-span-3 space-y-4">
              <div className="lms-card p-4 space-y-2">
                <div className="text-xs font-bold uppercase text-slate-400">Lesson Progress</div>
                <div className="text-2xl font-extrabold text-blue-600">
                  {Math.round(Number(payload.enrollment?.progress_pct || 0))}%
                </div>
                <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
                  <div className="h-full bg-blue-600" style={{ width: `${payload.enrollment?.progress_pct || 0}%` }}/>
                </div>
              </div>

              {currentLesson?.important_pts && (<div className="lms-card p-4 space-y-2">
                  <div className="text-xs font-bold uppercase text-amber-600 flex items-center gap-1">
                    <Lightbulb className="h-3.5 w-3.5"/> Important Points
                  </div>
                  <p className="text-xs text-slate-600 dark:text-slate-300 whitespace-pre-line leading-relaxed">
                    {currentLesson.important_pts}
                  </p>
                </div>)}

              <div className="lms-card p-4 space-y-2.5">
                <div className="text-xs font-bold uppercase text-slate-400">External Resources</div>
                {currentLesson?.youtube_url && (<a href={safeHref(currentLesson.youtube_url)} target="_blank" rel="noopener noreferrer" className="flex items-center justify-between text-xs font-semibold text-blue-600 hover:underline">
                    <span>YouTube Video</span>
                    <ExternalLink className="h-3.5 w-3.5"/>
                  </a>)}
                {extLinks.map((url, idx) => (<a key={idx} href={safeHref(url)} target="_blank" rel="noopener noreferrer" className="flex items-center justify-between text-xs text-blue-600 hover:underline truncate">
                    <span className="truncate">{url.replace(/^https?:\/\//, '')}</span>
                    <ExternalLink className="h-3 w-3 shrink-0 ml-1"/>
                  </a>))}
              </div>

              {realProjects.length > 0 && (<div className="lms-card p-4 space-y-2">
                  <div className="text-xs font-bold uppercase text-blue-600 flex items-center gap-1">
                    <FolderGit2 className="h-3.5 w-3.5"/> Course Projects
                  </div>
                  {realProjects.map((p, i) => (<div key={i} className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 text-xs space-y-0.5">
                      <div className="font-bold">{p.title}</div>
                      <div className="text-[11px] text-slate-500">{p.desc}</div>
                    </div>))}
                </div>)}

              <div className="lms-card p-4 space-y-2.5">
                <div className="text-xs font-bold uppercase text-slate-400 flex items-center gap-1">
                  <MessageSquare className="h-3.5 w-3.5 text-blue-600"/> Ask a Course Question
                </div>
                <form onSubmit={postQuestion} className="space-y-2">
                  <input required placeholder="Question title..." value={qTitle} onChange={(e) => setQTitle(e.target.value)} className="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-transparent text-xs"/>
                  <textarea rows={2} required placeholder="Details..." value={qBody} onChange={(e) => setQBody(e.target.value)} className="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-transparent text-xs"/>
                  <button className="w-full py-1.5 rounded-lg bg-blue-600 text-white text-xs font-semibold">
                    Post to Forum
                  </button>
                </form>
                {discussions.slice(0, 3).map((d) => (<div key={d.discussion_id} className="text-[11px] pt-1 border-t border-slate-100 dark:border-slate-800">
                    <div className="font-bold">{d.title}</div>
                    <div className="text-slate-500">{d.body}</div>
                  </div>))}
              </div>
            </aside>
          </div>
        </div>)}
    </DashboardLayout>);
};

