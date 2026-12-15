import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Bookmark, Clock, Eye, Flame, Heart, Search, Sparkles, Star, TrendingUp, UserCheck, Users, X, } from 'lucide-react';
import api from '../services/api';
import { Footer, PublicNavbar } from '../components/PublicNavbar';
import { useAuth } from '../context/AuthContext';

const DIFF_LABELS = {
    BEGINNER: 'Beginner / Fundamentals',
    INTERMEDIATE: 'Intermediate',
    ADVANCED: 'Advanced',
    INDUSTRY_READY: 'Industry-Ready',
};

export const PublicCoursesPage = () => {
    const { user } = useAuth();
    const navigate = useNavigate();
    const [courses, setCourses] = useState([]);
    const [categories, setCategories] = useState([]);
    const [recs, setRecs] = useState(null);
    const [q, setQ] = useState('');
    const [category, setCategory] = useState('ALL');
    const [difficulty, setDifficulty] = useState('ALL');
    const [sort, setSort] = useState('featured');
    const [loading, setLoading] = useState(true);
    const [feedback, setFeedback] = useState(null);
    const [previewData, setPreviewData] = useState(null);

    const loadCourses = () => {
        setLoading(true);
        api
            .get('/public/courses/', { params: { q, category, difficulty, sort } })
            .then((res) => {
            setCourses(res.data.courses || []);
            setCategories(res.data.categories || []);
        })
            .finally(() => setLoading(false));
    };

    useEffect(() => {
        loadCourses();
    }, [category, difficulty, sort]);

    useEffect(() => {
        if (user) {
            api
                .get('/student/recommendations/')
                .then((res) => setRecs(res.data))
                .catch(() => { });
        }
    }, [user]);

    const handleEnroll = async (courseId) => {
        if (!user) {
            navigate('/login');
            return;
        }
        try {
            const res = await api.post(`/student/courses/${courseId}/enroll/`);
            setFeedback(res.data.message);
            setTimeout(() => navigate(`/learn/${courseId}`), 600);
        }
        catch (err) {
            setFeedback(err.response?.data?.error || 'Could not enroll.');
        }
    };

    const handleSave = async (courseId) => {
        if (!user) {
            navigate('/login');
            return;
        }
        const res = await api.post(`/student/courses/${courseId}/save/`);
        setFeedback(res.data.message);
    };

    const handleWishlist = async (courseId) => {
        if (!user) {
            navigate('/login');
            return;
        }
        const res = await api.post(`/student/courses/${courseId}/wishlist/`);
        setFeedback(res.data.message);
    };

    const openPreview = async (slug) => {
        const res = await api.get(`/public/courses/${slug}/`);
        setPreviewData(res.data);
    };

    return (<div className="min-h-screen flex flex-col">
      <PublicNavbar />
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 w-full flex-1 space-y-8">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-green-100 text-green-700 dark:bg-green-950 dark:text-green-300 text-xs font-bold mb-2">
              <Sparkles className="h-3.5 w-3.5"/> 100% Free Forever — Zero Subscriptions or Paid Tiers
            </div>
            <h1 className="text-3xl font-extrabold">Explore LMS Courses</h1>
            <p className="text-slate-500 dark:text-slate-400 mt-1">
              Beginner → Intermediate → Advanced → Industry-Ready tracks with projects, PDF notes & certificates.
            </p>
          </div>
          {feedback && (<div className="px-4 py-2 rounded-xl bg-blue-50 dark:bg-blue-950 text-blue-700 dark:text-sky-300 text-sm font-medium border border-blue-200 dark:border-blue-800">
              {feedback}
            </div>)}
        </div>

        {/* Personalized Recommendations Strip when Logged In */}
        {user && recs?.personalized?.length > 0 && (<section className="lms-card p-5 space-y-4 bg-gradient-to-r from-blue-50/80 to-sky-50/70 dark:from-blue-950/30 dark:to-slate-900 border-blue-200/70 dark:border-blue-800/50">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="font-extrabold text-base flex items-center gap-2 text-blue-700 dark:text-sky-300">
                  <Sparkles className="h-4 w-4 text-amber-500"/> Recommended For You
                </h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Personalized based on your skills, interests, and completed courses.
                </p>
              </div>
              <Link to="/my-learning" className="text-xs font-bold text-blue-600 hover:underline">
                View Learning Path & Goals →
              </Link>
            </div>
            <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {recs.personalized.map((c) => (<div key={c.course_id} className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 space-y-2">
                  <div className="text-[10px] font-bold uppercase text-amber-600">
                    {c.match_reasons?.[0]}
                  </div>
                  <Link to={`/courses/${c.slug}`} className="font-bold text-sm hover:text-blue-600 line-clamp-2 block">
                    {c.title}
                  </Link>
                  <div className="text-[11px] text-slate-500 flex items-center justify-between">
                    <span>{DIFF_LABELS[c.difficulty] || c.difficulty}</span>
                    <span>★ {c.avg_rating}</span>
                  </div>
                </div>))}
            </div>
          </section>)}

        {/* Discovery Sort Tabs */}
        <div className="flex flex-wrap items-center gap-2">
          {[
            { id: 'featured', label: 'Featured Courses', icon: Sparkles },
            { id: 'top_rated', label: 'Top-Rated', icon: Star },
            { id: 'most_enrolled', label: 'Most Enrolled', icon: Users },
            { id: 'trending', label: 'Trending', icon: Flame },
            { id: 'recent', label: 'Recently Added', icon: TrendingUp },
        ].map((tab) => {
            const Icon = tab.icon;
            return (<button key={tab.id} onClick={() => setSort(tab.id)} className={`px-3.5 py-2 rounded-xl text-xs font-semibold flex items-center gap-1.5 transition ${sort === tab.id
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800'}`}>
                <Icon className="h-3.5 w-3.5"/> {tab.label}
              </button>);
        })}
        </div>

        {/* Search & Filters */}
        <div className="lms-card p-4 grid md:grid-cols-4 gap-3">
          <div className="md:col-span-2 flex items-center gap-2 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
            <Search className="h-4 w-4 text-slate-400"/>
            <input value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && loadCourses()} placeholder="Search courses, skills (Python, Oracle SQL, React, System Design)..." className="bg-transparent w-full text-sm focus:outline-none"/>
            <button onClick={loadCourses} className="px-3 py-1 rounded-lg bg-blue-600 text-white text-xs font-semibold">
              Search
            </button>
          </div>

          <select value={category} onChange={(e) => setCategory(e.target.value)} className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-sm">
            <option value="ALL">All Categories</option>
            {categories.map((cat) => (<option key={cat.category_id} value={cat.slug}>
                {cat.name}
              </option>))}
          </select>

          <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-sm">
            <option value="ALL">All Course Levels</option>
            <option value="BEGINNER">Beginner / Fundamentals</option>
            <option value="INTERMEDIATE">Intermediate</option>
            <option value="ADVANCED">Advanced</option>
            <option value="INDUSTRY_READY">Industry-Ready</option>
          </select>
        </div>

        {loading ? (<div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {[1, 2, 3].map((i) => (<div key={i} className="lms-card h-80 animate-pulse bg-slate-200/50 dark:bg-slate-800/50"/>))}
          </div>) : courses.length === 0 ? (<div className="lms-card p-10 text-center text-slate-500">
            No courses matched your search criteria.
          </div>) : (<div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {courses.map((c) => (<div key={c.course_id} className="lms-card lms-card-hover overflow-hidden flex flex-col">
                <div className="relative">
                  <img src={c.thumbnail_url || 'https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&w=600&q=80'} alt={c.title} className="h-44 w-full object-cover"/>
                  <div className="absolute top-3 left-3 flex gap-1.5">
                    <span className="px-2.5 py-0.5 rounded-full bg-green-600 text-white text-[10px] font-bold shadow">
                      FREE
                    </span>
                    {c.is_trending === 1 && (<span className="px-2.5 py-0.5 rounded-full bg-amber-500 text-white text-[10px] font-bold shadow">
                        TRENDING
                      </span>)}
                  </div>
                  <button onClick={() => openPreview(c.slug)} className="absolute bottom-3 right-3 px-2.5 py-1 rounded-lg bg-slate-900/80 hover:bg-slate-900 text-white text-[11px] font-semibold flex items-center gap-1 backdrop-blur">
                    <Eye className="h-3 w-3"/> Preview
                  </button>
                </div>

                <div className="p-5 flex-1 flex flex-col justify-between space-y-4">
                  <div className="space-y-2">
                    <div className="flex items-center justify-between text-xs font-bold">
                      <span className="text-blue-600 dark:text-sky-400">{c.category_name}</span>
                      <span className="flex items-center gap-1 text-amber-500">
                        <Star className="h-3.5 w-3.5 fill-amber-400"/> {c.avg_rating} ({c.review_count || 0})
                      </span>
                    </div>
                    <Link to={`/courses/${c.slug}`} className="block font-bold text-lg hover:text-blue-600 leading-snug">
                      {c.title}
                    </Link>
                    <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-2">{c.short_desc}</p>
                    <div className="text-[11px] text-slate-500 flex items-center gap-1.5">
                      <UserCheck className="h-3.5 w-3.5 text-blue-600"/>
                      <span>{c.instructor_name || 'LMS Academic Team'}</span>
                    </div>
                  </div>

                  <div className="space-y-3 pt-2 border-t border-slate-100 dark:border-slate-800">
                    <div className="flex items-center justify-between text-[11px] text-slate-500">
                      <span className="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 font-semibold">
                        {DIFF_LABELS[c.difficulty] || c.difficulty}
                      </span>
                      <span className="flex items-center gap-1">
                        <Clock className="h-3.5 w-3.5"/> {c.estimated_hours}h • {c.lesson_count} lessons
                      </span>
                    </div>
                    <div className="flex gap-2">
                      <button onClick={() => handleEnroll(c.course_id)} className="flex-1 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold transition">
                        Enroll Free
                      </button>
                      <Link to={`/courses/${c.slug}`} className="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold hover:bg-slate-50 dark:hover:bg-slate-800">
                        Details
                      </Link>
                      <button onClick={() => handleSave(c.course_id)} title="Bookmark / Save Course" className="p-2 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800">
                        <Bookmark className="h-4 w-4 text-slate-500"/>
                      </button>
                      <button onClick={() => handleWishlist(c.course_id)} title="Add to Wishlist" className="p-2 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-rose-50 dark:hover:bg-rose-950/30">
                        <Heart className="h-4 w-4 text-rose-500"/>
                      </button>
                    </div>
                  </div>
                </div>
              </div>))}
          </div>)}
      </div>

      {/* Course Preview Modal */}
      {previewData && (<div className="fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="lms-card max-w-2xl w-full max-h-[85vh] flex flex-col overflow-hidden">
            <div className="p-5 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
              <div>
                <span className="text-[11px] font-bold uppercase text-blue-600">Free Course Preview</span>
                <h2 className="text-lg font-extrabold">{previewData.course?.title}</h2>
              </div>
              <button onClick={() => setPreviewData(null)} className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800">
                <X className="h-5 w-5"/>
              </button>
            </div>
            <div className="p-5 overflow-y-auto space-y-4 text-sm">
              <p className="text-slate-600 dark:text-slate-300">{previewData.course?.full_desc}</p>
              {previewData.preview_lesson && (<div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/60 space-y-2 border border-slate-200 dark:border-slate-700">
                  <div className="text-xs font-bold text-blue-600">
                    Sample Lesson: {previewData.preview_lesson.title}
                  </div>
                  <p className="text-xs text-slate-600 dark:text-slate-300">
                    {previewData.preview_lesson.definition_txt}
                  </p>
                  {previewData.preview_lesson.code_snippet && (<pre className="p-3 rounded-xl bg-slate-900 text-sky-200 text-xs font-mono overflow-x-auto">
                      {previewData.preview_lesson.code_snippet}
                    </pre>)}
                </div>)}
              <div className="text-xs text-slate-500">
                Includes {previewData.modules?.length || 0} modules • Free PDF notes • Practice exercises • Completion certificate
              </div>
            </div>
            <div className="p-4 border-t border-slate-100 dark:border-slate-800 flex justify-end gap-2">
              <Link to={`/courses/${previewData.course?.slug}`} className="px-4 py-2 rounded-xl border text-xs font-semibold">
                Full Syllabus & Reviews
              </Link>
              <button onClick={() => handleEnroll(previewData.course?.course_id)} className="px-5 py-2 rounded-xl bg-blue-600 text-white text-xs font-bold">
                Enroll Free Now
              </button>
            </div>
          </div>
        </div>)}

      <Footer />
    </div>);
};

