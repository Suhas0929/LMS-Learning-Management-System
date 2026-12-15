import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Award, Bookmark, CheckCircle2, Compass, Heart, PlayCircle, Sparkles, Target, Trash2, } from 'lucide-react';
import api from '../services/api';
import { DashboardLayout } from '../layouts/DashboardLayout';

export const MyLearningPage = () => {
    const [data, setData] = useState({ ongoing: [], completed: [], saved: [], wishlist: [], learning_goal: null });
    const [recs, setRecs] = useState(null);
    const [recTab, setRecTab] = useState('personalized');
    const [courseTab, setCourseTab] = useState('ongoing');
    const [weeklyHours, setWeeklyHours] = useState(6);
    const [interestTags, setInterestTags] = useState('');
    const [feedback, setFeedback] = useState(null);
    const [loading, setLoading] = useState(true);

    const loadAll = () => {
        setLoading(true);
        Promise.all([api.get('/student/my-learning/'), api.get('/student/recommendations/')])
            .then(([mlRes, recRes]) => {
            setData(mlRes.data);
            setRecs(recRes.data);
            setWeeklyHours(mlRes.data.learning_goal?.weekly_hours || recRes.data.weekly_hours || 6);
            setInterestTags(mlRes.data.learning_goal?.interest_tags || recRes.data.user_interests || '');
        })
            .finally(() => setLoading(false));
    };

    useEffect(() => {
        loadAll();
    }, []);

    const saveGoals = async (e) => {
        e.preventDefault();
        const res = await api.post('/student/learning-goals/', {
            weekly_hours: weeklyHours,
            interest_tags: interestTags,
        });
        setFeedback(res.data.message);
        loadAll();
    };

    const unenroll = async (courseId) => {
        const res = await api.delete(`/student/courses/${courseId}/enroll/`);
        setFeedback(res.data.message);
        loadAll();
    };

    const toggleSave = async (courseId) => {
        const res = await api.post(`/student/courses/${courseId}/save/`);
        setFeedback(res.data.message);
        loadAll();
    };

    const toggleWishlist = async (courseId) => {
        const res = await api.post(`/student/courses/${courseId}/wishlist/`);
        setFeedback(res.data.message);
        loadAll();
    };

    const activeRecs = recs?.[recTab] || [];

    return (<DashboardLayout>
      <div className="space-y-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold">My Learning & Personalized Path</h1>
            <p className="text-sm text-slate-500">
              Track progress, resume from your last lesson, set learning goals, and explore tailored recommendations.
            </p>
          </div>
          <Link to="/courses" className="px-4 py-2 rounded-xl bg-blue-600 text-white text-xs font-semibold">
            + Browse All Free Courses
          </Link>
        </div>

        {feedback && (<div className="p-3 rounded-xl bg-blue-50 dark:bg-blue-950/40 border border-blue-200 text-blue-700 dark:text-sky-300 text-xs font-semibold">
            {feedback}
          </div>)}

        {loading ? (<div className="lms-card h-48 animate-pulse"/>) : (<>
            {/* My Courses Tabs */}
            <section className="space-y-4">
              <div className="flex flex-wrap gap-2">
                {[
                { id: 'ongoing', label: `Ongoing (${data.ongoing.length}/5)` },
                { id: 'completed', label: `Completed (${data.completed.length})` },
                { id: 'saved', label: `Saved / Bookmarked (${data.saved.length})` },
                { id: 'wishlist', label: `Wishlist (${data.wishlist.length})` },
            ].map((t) => (<button key={t.id} onClick={() => setCourseTab(t.id)} className={`px-4 py-2 rounded-xl text-xs font-bold transition ${courseTab === t.id
                    ? 'bg-blue-600 text-white'
                    : 'bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300'}`}>
                    {t.label}
                  </button>))}
              </div>

              {courseTab === 'ongoing' && (data.ongoing.length === 0 ? (<div className="lms-card p-6 text-sm text-slate-500">No ongoing courses yet. Enroll in a free course below!</div>) : (<div className="grid md:grid-cols-2 gap-4">
                    {data.ongoing.map((c) => (<div key={c.course_id} className="lms-card p-5 space-y-3">
                        <div className="flex gap-4 items-center">
                          <img src={c.thumbnail_url || 'https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&w=400&q=80'} alt={c.title} className="h-20 w-28 rounded-xl object-cover shrink-0"/>
                          <div className="flex-1 min-w-0 space-y-1">
                            <div className="text-[11px] font-bold text-blue-600">{c.category_name} • {c.difficulty}</div>
                            <h3 className="font-bold text-sm truncate">{c.title}</h3>
                            <div className="text-[11px] text-slate-500">
                              {c.completed_lessons}/{c.total_lessons} Lessons • {c.remaining_lessons} left (~{c.estimated_remaining_hours}h remaining)
                            </div>
                          </div>
                        </div>

                        <div className="flex items-center gap-2 text-xs">
                          <div className="flex-1 h-2 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
                            <div className="h-full bg-blue-600" style={{ width: `${c.progress_pct || 0}%` }}/>
                          </div>
                          <span className="font-bold text-blue-600">{Math.round(Number(c.progress_pct || 0))}%</span>
                        </div>

                        <div className="flex items-center justify-between pt-1">
                          <Link to={`/learn/${c.course_id}`} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-blue-600 text-white text-xs font-semibold">
                            <PlayCircle className="h-3.5 w-3.5"/> Resume Last Lesson
                          </Link>
                          <button onClick={() => unenroll(c.course_id)} className="px-3 py-2 rounded-xl text-xs font-semibold text-red-600 hover:bg-red-50 dark:hover:bg-red-950/30 flex items-center gap-1">
                            <Trash2 className="h-3.5 w-3.5"/> Unenroll
                          </button>
                        </div>
                      </div>))}
                  </div>))}

              {courseTab === 'completed' && (data.completed.length === 0 ? (<div className="lms-card p-6 text-sm text-slate-500">Complete 100% of any course to earn a verified certificate.</div>) : (<div className="grid md:grid-cols-2 gap-4">
                    {data.completed.map((c) => (<div key={c.course_id} className="lms-card p-5 flex items-center justify-between gap-4 border-l-4 border-l-green-600">
                        <div>
                          <div className="text-xs font-bold text-green-600 flex items-center gap-1">
                            <CheckCircle2 className="h-4 w-4"/> Completed • 100%
                          </div>
                          <h3 className="font-bold text-base mt-1">{c.title}</h3>
                          <div className="flex gap-3 pt-2 text-xs font-semibold">
                            <Link to={`/learn/${c.course_id}`} className="text-blue-600 hover:underline">Review Notes</Link>
                            <Link to="/certifications" className="text-amber-600 hover:underline flex items-center gap-1">
                              <Award className="h-3.5 w-3.5"/> View Certificate
                            </Link>
                          </div>
                        </div>
                      </div>))}
                  </div>))}

              {(courseTab === 'saved' || courseTab === 'wishlist') && ((courseTab === 'saved' ? data.saved : data.wishlist).length === 0 ? (<div className="lms-card p-6 text-sm text-slate-500">
                    No {courseTab === 'saved' ? 'saved courses' : 'wishlist courses'} yet.
                  </div>) : (<div className="grid md:grid-cols-2 gap-4">
                    {(courseTab === 'saved' ? data.saved : data.wishlist).map((c) => (<div key={c.course_id} className="lms-card p-4 flex items-center justify-between gap-4">
                        <div>
                          <div className="text-[11px] font-bold text-blue-600">{c.category_name} • {c.difficulty}</div>
                          <Link to={`/courses/${c.slug}`} className="font-bold text-sm hover:text-blue-600">{c.title}</Link>
                        </div>
                        <div className="flex items-center gap-2 shrink-0">
                          <Link to={`/courses/${c.slug}`} className="px-3 py-1.5 rounded-xl bg-blue-600 text-white text-xs font-semibold">
                            Open
                          </Link>
                          <button onClick={() => (courseTab === 'saved' ? toggleSave(c.course_id) : toggleWishlist(c.course_id))} className="p-2 rounded-xl border border-slate-200 dark:border-slate-700 text-slate-500">
                            {courseTab === 'saved' ? <Bookmark className="h-4 w-4"/> : <Heart className="h-4 w-4 text-rose-500"/>}
                          </button>
                        </div>
                      </div>))}
                  </div>))}
            </section>

            {/* Learning Goals & Personalized Learning Path */}
            <div className="grid lg:grid-cols-12 gap-6">
              <form onSubmit={saveGoals} className="lg:col-span-4 lms-card p-5 space-y-4">
                <h2 className="font-bold text-base flex items-center gap-2">
                  <Target className="h-5 w-5 text-blue-600"/> Learning Goals & Interests
                </h2>
                <div className="space-y-1.5 text-xs">
                  <label className="font-semibold text-slate-500">Weekly Study Goal (Hours)</label>
                  <input type="number" min={1} max={60} value={weeklyHours} onChange={(e) => setWeeklyHours(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent"/>
                </div>
                <div className="space-y-1.5 text-xs">
                  <label className="font-semibold text-slate-500">Your Interests (comma-separated)</label>
                  <input placeholder="e.g. Python, Oracle SQL, React, System Design" value={interestTags} onChange={(e) => setInterestTags(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent"/>
                </div>
                <button className="w-full py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold">
                  Save Goals & Refresh Recommendations
                </button>
              </form>

              <div className="lg:col-span-8 lms-card p-5 space-y-4">
                <h2 className="font-bold text-base flex items-center gap-2">
                  <Compass className="h-5 w-5 text-blue-600"/> Step-by-Step Learning Path
                </h2>
                <div className="space-y-2.5">
                  {(recs?.learning_path || []).map((step) => (<div key={step.course_id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 flex flex-wrap items-center justify-between gap-3 text-xs">
                      <div className="flex items-center gap-3">
                        <span className={`h-7 w-7 rounded-full font-extrabold flex items-center justify-center ${step.status === 'COMPLETED'
                    ? 'bg-green-600 text-white'
                    : step.status === 'ONGOING'
                        ? 'bg-blue-600 text-white'
                        : step.status === 'NEXT_SUGGESTED'
                            ? 'bg-amber-500 text-white'
                            : 'bg-slate-200 dark:bg-slate-700 text-slate-700 dark:text-slate-200'}`}>
                          {step.step}
                        </span>
                        <div>
                          <Link to={`/courses/${step.slug}`} className="font-bold hover:text-blue-600">{step.title}</Link>
                          <div className="text-[11px] text-slate-400">{step.difficulty} • {step.estimated_hours}h • +{step.xp_reward} XP</div>
                        </div>
                      </div>
                      <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700">
                        {step.status}
                      </span>
                    </div>))}
                </div>
              </div>
            </div>

            {/* Course Recommendations Explorer */}
            <section className="lms-card p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="font-bold text-lg flex items-center gap-2">
                  <Sparkles className="h-5 w-5 text-amber-500"/> Smart Course Recommendations
                </h2>
                <div className="flex flex-wrap gap-1.5 text-xs">
                  {[
                { id: 'personalized', label: 'Personalized' },
                { id: 'skill_based', label: 'Skill-Based' },
                { id: 'interest_based', label: 'Interest-Based' },
                { id: 'based_on_completed', label: 'Next Level' },
                { id: 'popular', label: 'Popular' },
            ].map((t) => (<button key={t.id} onClick={() => setRecTab(t.id)} className={`px-3 py-1.5 rounded-xl font-semibold ${recTab === t.id ? 'bg-blue-600 text-white' : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300'}`}>
                      {t.label}
                    </button>))}
                </div>
              </div>

              {activeRecs.length === 0 ? (<p className="text-xs text-slate-500">
                  Add skills to your Profile or interests in Learning Goals above to refine this recommendation category!
                </p>) : (<div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
                  {activeRecs.map((c) => (<Link key={c.course_id} to={`/courses/${c.slug}`} className="p-4 rounded-2xl border border-slate-200/80 dark:border-slate-800 hover:border-blue-400 transition space-y-2">
                      <div className="text-[10px] font-bold uppercase text-blue-600">{c.category_name}</div>
                      <div className="font-bold text-sm line-clamp-2">{c.title}</div>
                      <div className="text-[11px] text-slate-500">{c.difficulty} • ★ {c.avg_rating}</div>
                    </Link>))}
                </div>)}
            </section>
          </>)}
      </div>
    </DashboardLayout>);
};

