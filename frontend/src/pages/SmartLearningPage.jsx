import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { AlertTriangle, Brain, CheckCircle2, Compass, Layers, Plus, RefreshCw, RotateCw, Sparkles, Target, TrendingUp, } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis, } from 'recharts';
import api from '../services/api';
import { DashboardLayout } from '../layouts/DashboardLayout';

export const SmartLearningPage = () => {
    const [searchParams, setSearchParams] = useSearchParams();
    const initialTab = searchParams.get('tab') || 'roadmap';
    const [tab, setTab] = useState(['roadmap', 'skills', 'adaptive', 'revision'].includes(initialTab) ? initialTab : 'roadmap');
    const [loading, setLoading] = useState(true);
    const [notice, setNotice] = useState(null);

    // Roadmap state
    const [roadmapData, setRoadmapData] = useState(null);
    const [careerGoal, setCareerGoal] = useState('Backend & Oracle Systems Engineer');
    const [skillLevel, setSkillLevel] = useState('BEGINNER');
    const [interestsText, setInterestsText] = useState('Python, Oracle SQL, Django, React');
    const [diagOpen, setDiagOpen] = useState(false);
    const [diagQuestions, setDiagQuestions] = useState([]);
    const [diagAnswers, setDiagAnswers] = useState({});

    // Skill Gap state
    const [skillData, setSkillData] = useState(null);
    const [selectedRole, setSelectedRole] = useState('');

    // Adaptive Practice state
    const [adaptiveData, setAdaptiveData] = useState(null);
    const [selectedTopic, setSelectedTopic] = useState('');
    const [adaptiveAns, setAdaptiveAns] = useState('');
    const [adaptiveResult, setAdaptiveResult] = useState(null);

    // Smart Revision state
    const [revData, setRevData] = useState(null);
    const [flippedMap, setFlippedMap] = useState({});
    const [newCard, setNewCard] = useState({ topic_tag: 'Python Basics', front_text: '', back_text: '', difficulty: 'INTERMEDIATE' });

    const switchTab = (t) => {
        setTab(t);
        setSearchParams({ tab: t });
    };

    const loadRoadmap = async () => {
        const res = await api.get('/smart/roadmap/');
        setRoadmapData(res.data);
        if (res.data?.roadmap) {
            setCareerGoal(res.data.roadmap.career_goal);
            setSkillLevel(res.data.roadmap.skill_level);
            setInterestsText(res.data.roadmap.interests_text || '');
        }
    };

    const loadSkills = async (role = selectedRole) => {
        const res = await api.get('/smart/skill-gaps/', { params: role ? { career_role: role } : {} });
        setSkillData(res.data);
        if (!role && res.data?.career_role)
            setSelectedRole(res.data.career_role);
    };

    const loadAdaptive = async (topic = selectedTopic) => {
        const res = await api.get('/smart/adaptive/', { params: topic ? { topic_tag: topic } : {} });
        setAdaptiveData(res.data);
        if (!topic && res.data?.selected_topic)
            setSelectedTopic(res.data.selected_topic);
        setAdaptiveAns('');
        setAdaptiveResult(null);
    };

    const loadRevision = async () => {
        const res = await api.get('/smart/revision/');
        setRevData(res.data);
    };

    useEffect(() => {
        setLoading(true);
        Promise.all([loadRoadmap(), loadSkills(), loadAdaptive(), loadRevision()])
            .finally(() => setLoading(false));
    }, []);

    const generateRoadmap = async (e) => {
        e.preventDefault();
        const res = await api.post('/smart/roadmap/', {
            career_goal: careerGoal,
            skill_level: skillLevel,
            interests_text: interestsText,
        });
        setRoadmapData((prev) => ({ ...prev, ...res.data }));
        setNotice(res.data.message);
        loadSkills(careerGoal);
    };

    const openDiagnostic = async () => {
        const res = await api.get('/smart/roadmap/diagnostic/');
        setDiagQuestions(res.data.questions || []);
        setDiagAnswers({});
        setDiagOpen(true);
    };

    const submitDiagnostic = async (e) => {
        e.preventDefault();
        const res = await api.post('/smart/roadmap/diagnostic/', {
            career_goal: careerGoal,
            interests_text: interestsText,
            answers: diagAnswers,
        });
        setDiagOpen(false);
        setNotice(`Initial assessment scored ${res.data.score_pct}% (${res.data.assessed_level})! Roadmap updated.`);
        await Promise.all([loadRoadmap(), loadSkills(careerGoal)]);
    };

    const toggleRoadmapStep = async (stepId) => {
        const res = await api.post(`/smart/roadmap/steps/${stepId}/toggle/`);
        if (res.data.xp_gained)
            setNotice(`Milestone completed! +${res.data.xp_gained} XP`);
        loadRoadmap();
    };

    const submitAdaptive = async () => {
        if (!adaptiveData?.question || !adaptiveAns)
            return;
        const res = await api.post('/smart/adaptive/', {
            question_id: adaptiveData.question.question_id,
            answer: adaptiveAns,
        });
        setAdaptiveResult(res.data);
        loadSkills();
        loadRevision();
    };

    const rateRevision = async (revisionId, quality) => {
        const res = await api.post('/smart/revision/', { revision_id: revisionId, quality });
        setNotice(res.data.xp_gained
            ? `Scheduled next review in ${res.data.interval_days} day(s)! +${res.data.xp_gained} XP`
            : `Scheduled next review in ${res.data.interval_days} day(s).`);
        loadRevision();
    };

    const createFlashcard = async (e) => {
        e.preventDefault();
        const res = await api.post('/smart/flashcards/', newCard);
        setNotice(res.data.message);
        setNewCard({ ...newCard, front_text: '', back_text: '' });
        loadRevision();
    };

    const steps = roadmapData?.steps || [];
    const rm = roadmapData?.roadmap;

    return (<DashboardLayout>
      <div className="space-y-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-blue-600 dark:text-sky-400">
              <Brain className="h-4 w-4"/> Smart Learning System (Scikit-learn AI & Spaced Repetition)
            </span>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white mt-1">
              Personalized Intelligence & Adaptive Mastery
            </h1>
          </div>

          <div className="flex flex-wrap gap-1.5 bg-white dark:bg-slate-900 p-1.5 rounded-2xl border border-slate-200 dark:border-slate-800">
            {[
            { id: 'roadmap', label: 'AI Roadmap', icon: Compass },
            { id: 'skills', label: 'Skill Gaps', icon: Target },
            { id: 'adaptive', label: 'Adaptive Practice', icon: TrendingUp },
            { id: 'revision', label: `Smart Revision (${revData?.summary?.due_now || 0})`, icon: Layers },
        ].map((item) => {
            const Icon = item.icon;
            return (<button key={item.id} onClick={() => switchTab(item.id)} className={`flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-bold transition ${tab === item.id
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'}`}>
                  <Icon className="h-3.5 w-3.5"/> {item.label}
                </button>);
        })}
          </div>
        </div>

        {notice && (<div className="p-3.5 rounded-xl bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800 text-sm text-blue-800 dark:text-sky-300 flex justify-between items-center">
            <span>{notice}</span>
            <button onClick={() => setNotice(null)} className="text-xs font-bold underline">Dismiss</button>
          </div>)}

        {loading ? (<div className="lms-card p-10 text-center text-sm text-slate-500">Analyzing your learning telemetry...</div>) : (<>
            {/* TAB 1: AI-BASED LEARNING ROADMAP */}
            {tab === 'roadmap' && (<div className="grid lg:grid-cols-12 gap-6">
                <form onSubmit={generateRoadmap} className="lg:col-span-4 lms-card p-6 space-y-4 h-fit">
                  <div className="flex items-center justify-between">
                    <h2 className="font-bold text-lg flex items-center gap-2">
                      <Sparkles className="h-5 w-5 text-amber-500"/> Configure Roadmap
                    </h2>
                    <button type="button" onClick={openDiagnostic} className="text-xs font-bold text-blue-600 dark:text-sky-400 hover:underline">
                      Take Initial Assessment
                    </button>
                  </div>

                  <div>
                    <label className="text-xs font-semibold text-slate-500 block mb-1">Career Goal</label>
                    <select value={careerGoal} onChange={(e) => setCareerGoal(e.target.value)} className="lms-input text-sm">
                      {(roadmapData?.available_roles || []).map((r) => (<option key={r.career_role} value={r.career_role}>
                          {r.career_role}
                        </option>))}
                    </select>
                  </div>

                  <div>
                    <label className="text-xs font-semibold text-slate-500 block mb-1">Current Skill Level</label>
                    <select value={skillLevel} onChange={(e) => setSkillLevel(e.target.value)} className="lms-input text-sm">
                      <option value="BEGINNER">Beginner / Foundations</option>
                      <option value="INTERMEDIATE">Intermediate</option>
                      <option value="ADVANCED">Advanced</option>
                    </select>
                  </div>

                  <div>
                    <label className="text-xs font-semibold text-slate-500 block mb-1">Skills & Interests</label>
                    <textarea rows={3} value={interestsText} onChange={(e) => setInterestsText(e.target.value)} placeholder="Python, Oracle SQL, React, System Design..." className="lms-input text-sm"/>
                  </div>

                  <button type="submit" className="w-full py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-sm font-bold">
                    Generate / Update AI Roadmap
                  </button>

                  {roadmapData?.last_diagnostic && (<div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 text-xs space-y-1">
                      <div className="font-bold text-slate-700 dark:text-slate-200">Last Skill Assessment</div>
                      <div className="text-slate-500">
                        Score: <strong>{roadmapData.last_diagnostic.score_pct}%</strong> • Level:{' '}
                        <strong>{roadmapData.last_diagnostic.assessed_level}</strong>
                      </div>
                    </div>)}
                </form>

                <div className="lg:col-span-8 lms-card p-6 space-y-5">
                  {!rm ? (<div className="text-center py-10 space-y-4">
                      <Compass className="h-10 w-10 text-blue-600 mx-auto"/>
                      <h3 className="text-lg font-bold">Create Your Personalized AI Roadmap</h3>
                      <p className="text-sm text-slate-500 max-w-md mx-auto">
                        Take the quick 6-question skill assessment or pick your career goal on the left to build a sequenced path.
                      </p>
                      <button onClick={openDiagnostic} className="px-5 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-600 text-white text-sm font-bold">
                        Start Initial Skill Assessment
                      </button>
                    </div>) : (<>
                      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-slate-100 dark:border-slate-800">
                        <div>
                          <div className="text-xs font-bold uppercase text-blue-600 dark:text-sky-400">
                            {rm.career_goal} • {rm.skill_level}
                          </div>
                          <h2 className="text-xl font-extrabold mt-0.5">Step-by-Step Learning Sequence</h2>
                          <p className="text-xs text-slate-500 mt-1">{rm.ai_rationale}</p>
                        </div>
                        <div className="text-right shrink-0">
                          <div className="text-2xl font-extrabold text-blue-600 dark:text-sky-400">{Math.round(rm.completion_pct)}%</div>
                          <div className="text-[11px] text-slate-400">Roadmap Complete</div>
                        </div>
                      </div>

                      <div className="h-2.5 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                        <div className="h-full bg-gradient-to-r from-blue-600 to-emerald-500 transition-all duration-500" style={{ width: `${Math.min(100, Number(rm.completion_pct || 0))}%` }}/>
                      </div>

                      <div className="space-y-3">
                        {steps.map((st) => (<div key={st.step_id} className={`p-4 rounded-2xl border flex items-start gap-3.5 transition ${st.is_completed
                            ? 'bg-green-50/60 dark:bg-green-950/20 border-green-200 dark:border-green-900'
                            : 'bg-slate-50/70 dark:bg-slate-800/40 border-slate-200 dark:border-slate-800'}`}>
                            <button onClick={() => toggleRoadmapStep(st.step_id)} className={`mt-0.5 h-6 w-6 rounded-full border-2 flex items-center justify-center shrink-0 transition ${st.is_completed
                            ? 'bg-green-600 border-green-600 text-white'
                            : 'border-slate-300 dark:border-slate-600 hover:border-blue-500'}`} title="Toggle milestone completion">
                              {st.is_completed ? <CheckCircle2 className="h-4 w-4"/> : <span className="text-[10px] font-bold">{st.step_order}</span>}
                            </button>
                            <div className="flex-1 min-w-0">
                              <div className="flex flex-wrap items-center gap-2">
                                <span className="px-2 py-0.5 rounded bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-sky-300 text-[10px] font-bold">
                                  {st.step_type}
                                </span>
                                <span className="text-[11px] text-slate-400">{st.estimated_hours} hrs • {st.skill_tag}</span>
                              </div>
                              <h4 className={`font-bold text-sm mt-1 ${st.is_completed ? 'line-through text-slate-400' : ''}`}>
                                {st.title}
                              </h4>
                              <p className="text-xs text-slate-500 mt-0.5">{st.description}</p>
                            </div>
                            {st.resource_url && (<Link to={st.resource_url} className="px-3 py-1.5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-xs font-bold hover:border-blue-500 shrink-0">
                                Open
                              </Link>)}
                          </div>))}
                      </div>
                    </>)}
                </div>
              </div>)}

            {/* TAB 2: SKILL GAP ANALYZER */}
            {tab === 'skills' && skillData && (<div className="space-y-6">
                <div className="lms-card p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
                  <div>
                    <div className="text-xs font-bold uppercase text-blue-600 dark:text-sky-400">
                      Career Benchmark Readiness
                    </div>
                    <h2 className="text-xl font-extrabold mt-0.5">{skillData.career_role}</h2>
                    <p className="text-xs text-slate-500 mt-1">{skillData.benchmark_description}</p>
                  </div>
                  <div className="flex items-center gap-4">
                    <select value={selectedRole} onChange={(e) => {
                    setSelectedRole(e.target.value);
                    loadSkills(e.target.value);
                }} className="lms-input text-sm max-w-xs">
                      {(skillData.available_roles || []).map((r) => (<option key={r} value={r}>{r}</option>))}
                    </select>
                    <div className="text-center px-4 py-2 rounded-2xl bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800">
                      <div className="text-2xl font-extrabold text-blue-600 dark:text-sky-400">
                        {skillData.overall_readiness_pct}%
                      </div>
                      <div className="text-[10px] font-bold text-slate-500 uppercase">Role Match</div>
                    </div>
                  </div>
                </div>

                <div className="grid lg:grid-cols-2 gap-6">
                  <div className="lms-card p-6 space-y-4">
                    <h3 className="font-bold text-base">Current Skill vs Career Requirement</h3>
                    <div className="h-72">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={skillData.skills || []}>
                          <CartesianGrid strokeDasharray="3 3" opacity={0.2}/>
                          <XAxis dataKey="skill_name" tick={{ fontSize: 10 }}/>
                          <YAxis domain={[0, 100]} tick={{ fontSize: 11 }}/>
                          <Tooltip />
                          <Legend />
                          <Bar dataKey="current_score" name="Your Score" fill="#2563EB" radius={[6, 6, 0, 0]}/>
                          <Bar dataKey="target_score" name="Career Target" fill="#F59E0B" radius={[6, 6, 0, 0]}/>
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>

                  <div className="lms-card p-6 space-y-4">
                    <h3 className="font-bold text-base">Skill Breakdown & Improvement Trend</h3>
                    <div className="space-y-3 max-h-48 overflow-y-auto pr-1">
                      {(skillData.skills || []).map((sk) => (<div key={sk.skill_name} className="space-y-1">
                          <div className="flex justify-between text-xs">
                            <span className="font-bold">{sk.skill_name}</span>
                            <span className="flex items-center gap-2">
                              <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${sk.status_tier === 'STRONG'
                        ? 'bg-green-100 text-green-700'
                        : sk.status_tier === 'DEVELOPING'
                            ? 'bg-amber-100 text-amber-700'
                            : 'bg-rose-100 text-rose-700'}`}>
                                {sk.status_tier}
                              </span>
                              <strong>{sk.current_score}/{sk.target_score}</strong>
                            </span>
                          </div>
                          <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                            <div className={`h-full rounded-full ${sk.gap > 20 ? 'bg-rose-500' : 'bg-blue-600'}`} style={{ width: `${Math.min(100, sk.current_score)}%` }}/>
                          </div>
                        </div>))}
                    </div>

                    {skillData.history?.length > 0 && (<div className="h-32 pt-2 border-t border-slate-100 dark:border-slate-800">
                        <ResponsiveContainer width="100%" height="100%">
                          <LineChart data={skillData.history}>
                            <XAxis dataKey="rec_date" tick={{ fontSize: 10 }}/>
                            <YAxis domain={[0, 100]} tick={{ fontSize: 10 }}/>
                            <Tooltip />
                            <Line type="monotone" dataKey="score_value" name="Skill Score" stroke="#16A34A" strokeWidth={2}/>
                          </LineChart>
                        </ResponsiveContainer>
                      </div>)}
                  </div>
                </div>

                <div className="lms-card p-6 space-y-4">
                  <h3 className="font-bold text-base">Recommended Free Courses to Close Your Skill Gaps</h3>
                  <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
                    {(skillData.recommended_courses || []).map((c) => (<Link key={c.course_id} to={`/courses/${c.slug}`} className="p-4 rounded-2xl border border-slate-200 dark:border-slate-800 hover:border-blue-500 transition space-y-2">
                        <div className="text-[11px] font-bold text-blue-600">{c.ml_match_score}% Match • {c.difficulty}</div>
                        <div className="font-bold text-sm">{c.title}</div>
                        <div className="text-xs text-slate-500 line-clamp-2">{c.skills_gained}</div>
                      </Link>))}
                  </div>
                </div>
              </div>)}

            {/* TAB 3: ADAPTIVE LEARNING DIFFICULTY */}
            {tab === 'adaptive' && adaptiveData && (<div className="grid lg:grid-cols-12 gap-6">
                <div className="lg:col-span-7 lms-card p-6 space-y-5">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <span className="text-xs font-bold uppercase text-amber-600">
                        Adaptive Level: {adaptiveData.adaptive_level} ({adaptiveData.target_difficulty})
                      </span>
                      <h2 className="text-xl font-extrabold mt-0.5">Adaptive Topic Drill</h2>
                    </div>
                    <select value={selectedTopic} onChange={(e) => {
                    setSelectedTopic(e.target.value);
                    loadAdaptive(e.target.value);
                }} className="lms-input text-sm max-w-[220px]">
                      {(adaptiveData.available_topics || []).map((tp) => (<option key={tp} value={tp}>{tp}</option>))}
                    </select>
                  </div>

                  {adaptiveData.question ? (<div className="space-y-4 p-5 rounded-2xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700">
                      <div className="text-xs font-bold text-blue-600 dark:text-sky-400">
                        Topic: {adaptiveData.question.topic_tag} • Difficulty: {adaptiveData.question.difficulty}
                      </div>
                      <p className="font-bold text-base">{adaptiveData.question.prompt_text}</p>
                      {adaptiveData.question.code_snippet && (<pre className="p-3 rounded-xl bg-slate-900 text-sky-200 text-xs overflow-x-auto">
                          {adaptiveData.question.code_snippet}
                        </pre>)}
                      {adaptiveData.question.options?.length > 0 ? (<div className="space-y-2">
                          {adaptiveData.question.options.map((opt) => (<label key={opt} className={`flex items-center gap-3 p-3 rounded-xl border cursor-pointer transition ${adaptiveAns === opt
                                ? 'border-blue-600 bg-blue-50 dark:bg-blue-950/40'
                                : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900'}`}>
                              <input type="radio" name="adaptOpt" checked={adaptiveAns === opt} onChange={() => setAdaptiveAns(opt)}/>
                              <span className="text-sm">{opt}</span>
                            </label>))}
                        </div>) : (<input value={adaptiveAns} onChange={(e) => setAdaptiveAns(e.target.value)} placeholder="Type your answer..." className="lms-input text-sm"/>)}

                      {adaptiveResult && (<div className={`p-3.5 rounded-xl text-xs space-y-1 ${adaptiveResult.is_correct
                            ? 'bg-green-50 text-green-800 border border-green-200'
                            : 'bg-rose-50 text-rose-800 border border-rose-200'}`}>
                          <div className="font-bold">
                            {adaptiveResult.is_correct
                            ? `Correct! Mastery: ${adaptiveResult.adaptive_state.mastery_score}% (${adaptiveResult.adaptive_state.current_level})`
                            : `Incorrect — added to Smart Revision queue. Answer: ${adaptiveResult.correct_answer}`}
                          </div>
                          <div>{adaptiveResult.explanation}</div>
                        </div>)}

                      <div className="flex justify-end gap-2">
                        <button onClick={() => loadAdaptive(selectedTopic)} className="px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold flex items-center gap-1.5">
                          <RefreshCw className="h-3.5 w-3.5"/> Next Question
                        </button>
                        <button onClick={submitAdaptive} disabled={!adaptiveAns} className="px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-xs font-bold">
                          Check Answer
                        </button>
                      </div>
                    </div>) : (<div className="p-8 text-center text-sm text-slate-500">Select another topic or generate questions in quizzes first.</div>)}
                </div>

                <div className="lg:col-span-5 lms-card p-6 space-y-4">
                  <h3 className="font-bold text-base">Topic Mastery & Practice Recommendations</h3>
                  {(adaptiveData.topic_stats || []).length === 0 ? (<p className="text-xs text-slate-500">Answer a few adaptive questions or quizzes to track per-topic mastery.</p>) : (<div className="space-y-3">
                      {adaptiveData.topic_stats.map((s) => (<div key={s.topic_tag} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 space-y-1.5">
                          <div className="flex justify-between items-center text-xs">
                            <span className="font-bold">{s.topic_tag}</span>
                            <span className="px-2 py-0.5 rounded bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-sky-300 font-bold text-[10px]">
                              {s.current_level} • {s.mastery_score}%
                            </span>
                          </div>
                          <div className="text-[11px] text-slate-500">
                            Streak: {s.correct_streak} • Attempts: {s.attempt_count} • Mistakes: {s.mistake_count}
                          </div>
                        </div>))}
                    </div>)}
                </div>
              </div>)}

            {/* TAB 4: SMART REVISION SYSTEM */}
            {tab === 'revision' && revData && (<div className="grid lg:grid-cols-12 gap-6">
                <div className="lg:col-span-7 space-y-4">
                  <div className="grid grid-cols-3 gap-4">
                    <div className="lms-card p-4 text-center">
                      <div className="text-2xl font-extrabold text-amber-500">{revData.summary.due_now}</div>
                      <div className="text-xs text-slate-500">Due Today</div>
                    </div>
                    <div className="lms-card p-4 text-center">
                      <div className="text-2xl font-extrabold text-green-600">{revData.summary.mastered}</div>
                      <div className="text-xs text-slate-500">Mastered</div>
                    </div>
                    <div className="lms-card p-4 text-center">
                      <div className="text-2xl font-extrabold text-blue-600">{revData.summary.retention_pct}%</div>
                      <div className="text-xs text-slate-500">Retention Rate</div>
                    </div>
                  </div>

                  <div className="lms-card p-6 space-y-4">
                    <h3 className="font-bold text-lg flex items-center gap-2">
                      <RotateCw className="h-5 w-5 text-blue-600"/> Spaced Repetition Flashcards & Mistake Queue
                    </h3>
                    <div className="space-y-3">
                      {(revData.queue || []).map((item) => {
                    const flipped = !!flippedMap[item.revision_id];
                    const front = item.source_type === 'WRONG_QUESTION' ? item.q_prompt : item.card_front;
                    const back = item.source_type === 'WRONG_QUESTION'
                        ? `Answer: ${item.q_answer} — ${item.q_explanation || ''}`
                        : item.card_back;
                    return (<div key={item.revision_id} className="p-4 rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-800/40 space-y-3">
                            <div className="flex justify-between items-center text-xs">
                              <span className="font-bold text-blue-600 dark:text-sky-400">
                                {item.topic_tag} • {item.source_type === 'WRONG_QUESTION' ? 'Past Mistake' : 'Flashcard'}
                              </span>
                              <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${item.status === 'MASTERED' ? 'bg-green-100 text-green-700' : 'bg-amber-100 text-amber-800'}`}>
                                {item.status} (Interval {item.interval_days}d)
                              </span>
                            </div>

                            <div className="text-sm font-semibold">{front}</div>

                            {flipped ? (<div className="p-3 rounded-xl bg-white dark:bg-slate-900 border border-blue-200 dark:border-blue-800 text-xs text-slate-700 dark:text-slate-200">
                                {back}
                              </div>) : null}

                            <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                              <button onClick={() => setFlippedMap((m) => ({ ...m, [item.revision_id]: !flipped }))} className="text-xs font-bold text-blue-600 hover:underline">
                                {flipped ? 'Hide Answer' : 'Reveal Answer'}
                              </button>
                              <div className="flex gap-1.5">
                                {[
                            { q: 1, lbl: 'Again (1d)', cls: 'bg-rose-100 text-rose-700' },
                            { q: 3, lbl: 'Hard', cls: 'bg-amber-100 text-amber-800' },
                            { q: 4, lbl: 'Good', cls: 'bg-blue-100 text-blue-700' },
                            { q: 5, lbl: 'Easy', cls: 'bg-green-100 text-green-700' },
                        ].map((btn) => (<button key={btn.q} onClick={() => rateRevision(item.revision_id, btn.q)} className={`px-2.5 py-1 rounded-lg text-[11px] font-bold ${btn.cls}`}>
                                    {btn.lbl}
                                  </button>))}
                              </div>
                            </div>
                          </div>);
                })}
                    </div>
                  </div>
                </div>

                <div className="lg:col-span-5 space-y-6">
                  <div className="lms-card p-6 space-y-4">
                    <h3 className="font-bold text-base flex items-center gap-2">
                      <AlertTriangle className="h-4 w-4 text-amber-500"/> Frequent Mistake Hotspots
                    </h3>
                    {(revData.mistake_topics || []).length === 0 ? (<p className="text-xs text-slate-500">No mistake hotspots yet.</p>) : (<div className="space-y-2.5">
                        {revData.mistake_topics.map((mt) => (<div key={mt.topic_tag} className="flex justify-between items-center p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/50 text-xs">
                            <span className="font-bold">{mt.topic_tag}</span>
                            <span className="text-slate-500">
                              {mt.total_mistakes} mistake(s) • {mt.due_items} due
                            </span>
                          </div>))}
                      </div>)}
                  </div>

                  <form onSubmit={createFlashcard} className="lms-card p-6 space-y-3">
                    <h3 className="font-bold text-base flex items-center gap-2">
                      <Plus className="h-4 w-4 text-blue-600"/> Create Study Flashcard
                    </h3>
                    <input value={newCard.topic_tag} onChange={(e) => setNewCard({ ...newCard, topic_tag: e.target.value })} placeholder="Topic Tag (e.g. Oracle SQL)" className="lms-input text-sm" required/>
                    <input value={newCard.front_text} onChange={(e) => setNewCard({ ...newCard, front_text: e.target.value })} placeholder="Question / Prompt on Front" className="lms-input text-sm" required/>
                    <textarea rows={3} value={newCard.back_text} onChange={(e) => setNewCard({ ...newCard, back_text: e.target.value })} placeholder="Concise Answer / Explanation on Back" className="lms-input text-sm" required/>
                    <button type="submit" className="w-full py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold">
                      Add to Spaced Repetition Deck
                    </button>
                  </form>
                </div>
              </div>)}
          </>)}

        {/* Initial Diagnostic Modal */}
        {diagOpen && (<div className="fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
            <form onSubmit={submitDiagnostic} className="lms-card max-w-2xl w-full p-6 space-y-4 my-8 max-h-[90vh] overflow-y-auto">
              <div className="flex justify-between items-center">
                <h2 className="text-xl font-extrabold">Initial Skill Assessment</h2>
                <button type="button" onClick={() => setDiagOpen(false)} className="text-xs font-bold text-slate-500">Close</button>
              </div>
              {diagQuestions.map((q, idx) => (<div key={q.id} className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 space-y-2">
                  <div className="text-xs font-bold text-blue-600">Q{idx + 1} • {q.skill}</div>
                  <div className="text-sm font-semibold">{q.prompt}</div>
                  <div className="grid sm:grid-cols-2 gap-2">
                    {q.options.map((opt) => (<label key={opt} className="flex items-center gap-2 text-xs p-2 rounded-lg border border-slate-200 dark:border-slate-700 cursor-pointer">
                        <input type="radio" name={q.id} checked={diagAnswers[q.id] === opt} onChange={() => setDiagAnswers((a) => ({ ...a, [q.id]: opt }))} required/>
                        <span>{opt}</span>
                      </label>))}
                  </div>
                </div>))}
              <button type="submit" className="w-full py-2.5 rounded-xl bg-blue-600 text-white text-sm font-bold">
                Score Assessment & Generate Roadmap
              </button>
            </form>
          </div>)}
      </div>
    </DashboardLayout>);
};

