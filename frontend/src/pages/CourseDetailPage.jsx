import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowRight, BookOpen, Bookmark, CheckCircle2, Clock, Eye, FolderGit2, Heart, MessageSquare, PlayCircle, Sparkles, Star, UserCheck, Users, Wrench, } from 'lucide-react';
import api from '../services/api';
import { Footer, PublicNavbar } from '../components/PublicNavbar';
import { useAuth } from '../context/AuthContext';

export const CourseDetailPage = () => {
    const { courseKey } = useParams();
    const { user } = useAuth();
    const navigate = useNavigate();
    const [data, setData] = useState(null);
    const [discussions, setDiscussions] = useState([]);
    const [loading, setLoading] = useState(true);
    const [message, setMessage] = useState(null);

    // Review & Discussion forms
    const [rating, setRating] = useState(5);
    const [feedbackTag, setFeedbackTag] = useState('Clear Theory Notes');
    const [reviewText, setReviewText] = useState('');
    const [discTitle, setDiscTitle] = useState('');
    const [discBody, setDiscBody] = useState('');

    const loadDetail = () => {
        setLoading(true);
        api
            .get(`/public/courses/${courseKey}/`)
            .then((res) => {
            setData(res.data);
            if (user && res.data.course?.course_id) {
                api
                    .get(`/student/courses/${res.data.course.course_id}/discussions/`)
                    .then((d) => setDiscussions(d.data.discussions || []))
                    .catch(() => { });
            }
        })
            .finally(() => setLoading(false));
    };

    useEffect(() => {
        loadDetail();
    }, [courseKey, user]);

    const course = data?.course;
    const modules = data?.modules || [];
    const previewLesson = data?.preview_lesson;
    const reviews = data?.reviews || [];
    const relatedCourses = data?.related_courses || [];
    const nextCourse = data?.next_course;

    const handleEnroll = async () => {
        if (!user) {
            navigate('/login');
            return;
        }
        try {
            const res = await api.post(`/student/courses/${course.course_id}/enroll/`);
            setMessage(res.data.message);
            setTimeout(() => navigate(`/learn/${course.course_id}`), 600);
        }
        catch (err) {
            setMessage(err.response?.data?.error || 'Enrollment error');
        }
    };

    const handleSave = async () => {
        if (!user)
            return navigate('/login');
        const res = await api.post(`/student/courses/${course.course_id}/save/`);
        setMessage(res.data.message);
    };

    const handleWishlist = async () => {
        if (!user)
            return navigate('/login');
        const res = await api.post(`/student/courses/${course.course_id}/wishlist/`);
        setMessage(res.data.message);
    };

    const submitReview = async (e) => {
        e.preventDefault();
        const res = await api.post(`/student/courses/${course.course_id}/reviews/`, {
            rating,
            feedback_tag: feedbackTag,
            review_text: reviewText,
        });
        setMessage(res.data.message);
        setReviewText('');
        loadDetail();
    };

    const submitQuestion = async (e) => {
        e.preventDefault();
        const res = await api.post(`/student/courses/${course.course_id}/discussions/`, {
            title: discTitle,
            body: discBody,
        });
        setMessage(res.data.message);
        setDiscTitle('');
        setDiscBody('');
        loadDetail();
    };

    const outcomes = String(course?.learning_outcomes || '')
        .split('|')
        .map((s) => s.trim())
        .filter(Boolean);
    const skills = String(course?.skills_gained || '')
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);
    const tools = String(course?.tools_tech || '')
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);

    let realProjects = [];
    try {
        realProjects = JSON.parse(course?.real_projects || '[]');
    }
    catch {
        realProjects = [];
    }

    return (<div className="min-h-screen flex flex-col">
      <PublicNavbar />
      <main className="max-w-6xl mx-auto px-4 sm:px-6 py-10 w-full flex-1">
        {loading ? (<div className="lms-card h-64 animate-pulse"/>) : !course ? (<div className="lms-card p-8 text-center">Course not found.</div>) : (<div className="space-y-8">
            {/* Hero / Quality Info Header */}
            <div className="lms-card overflow-hidden grid md:grid-cols-3">
              <img src={course.thumbnail_url || 'https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&w=800&q=80'} alt={course.title} className="h-60 md:h-full w-full object-cover"/>
              <div className="md:col-span-2 p-6 sm:p-8 space-y-4">
                <div className="flex flex-wrap items-center gap-2 text-xs font-bold">
                  <span className="px-2.5 py-1 rounded-full bg-green-100 text-green-700 dark:bg-green-950 dark:text-green-300">
                    100% Free
                  </span>
                  <span className="px-2.5 py-1 rounded-full bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-sky-300">
                    {course.category_name}
                  </span>
                  <span className="px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800">
                    {course.difficulty}
                  </span>
                  <span className="px-2.5 py-1 rounded-full bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300 flex items-center gap-1">
                    <Sparkles className="h-3.5 w-3.5"/> +{course.xp_reward} XP
                  </span>
                  <span className="flex items-center gap-1 text-amber-500">
                    <Star className="h-3.5 w-3.5 fill-amber-400"/> {course.avg_rating} ({course.review_count || 0} reviews)
                  </span>
                </div>

                <h1 className="text-2xl sm:text-3xl font-extrabold">{course.title}</h1>
                <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
                  {course.full_desc || course.short_desc}
                </p>

                <div className="grid sm:grid-cols-3 gap-3 text-xs text-slate-500 pt-1">
                  <div className="flex items-center gap-1.5">
                    <UserCheck className="h-4 w-4 text-blue-600"/>
                    <span><strong>{course.instructor_name}</strong> ({course.instructor_role})</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Clock className="h-4 w-4 text-blue-600"/>
                    <span>{course.estimated_hours} Hours • Updated {String(course.updated_at).slice(0, 10)}</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Users className="h-4 w-4 text-blue-600"/>
                    <span>{course.enrolled_count || 0} Students Enrolled</span>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2.5 pt-2">
                  <button onClick={handleEnroll} className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold shadow-sm">
                    <PlayCircle className="h-4 w-4"/>
                    Enroll Free & Start Learning
                  </button>
                  <button onClick={handleSave} className="px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold flex items-center gap-1.5 hover:bg-slate-50 dark:hover:bg-slate-800">
                    <Bookmark className="h-4 w-4"/> Bookmark
                  </button>
                  <button onClick={handleWishlist} className="px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold flex items-center gap-1.5 hover:bg-rose-50 dark:hover:bg-rose-950/30 text-rose-600">
                    <Heart className="h-4 w-4"/> Wishlist
                  </button>
                </div>
                {message && <p className="text-sm font-medium text-blue-600">{message}</p>}
              </div>
            </div>

            {/* Quality Info: Outcomes, Skills, Prerequisites, Tools */}
            <div className="grid md:grid-cols-2 gap-6">
              <div className="lms-card p-6 space-y-3">
                <h2 className="font-bold text-base">Course Learning Outcomes</h2>
                <ul className="space-y-2 text-sm text-slate-600 dark:text-slate-300">
                  {outcomes.map((o) => (<li key={o} className="flex items-start gap-2">
                      <CheckCircle2 className="h-4 w-4 text-green-600 shrink-0 mt-0.5"/>
                      <span>{o}</span>
                    </li>))}
                </ul>
                {course.prerequisites && (<div className="pt-3 border-t border-slate-100 dark:border-slate-800 text-xs text-slate-500">
                    <strong>Prerequisites:</strong> {course.prerequisites}
                  </div>)}
              </div>

              <div className="lms-card p-6 space-y-4">
                <div>
                  <h2 className="font-bold text-base mb-2">Skills You Will Gain</h2>
                  <div className="flex flex-wrap gap-1.5">
                    {skills.map((s) => (<span key={s} className="px-3 py-1 rounded-full bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-sky-300 text-xs font-semibold">
                        {s}
                      </span>))}
                  </div>
                </div>
                <div>
                  <h3 className="font-bold text-sm flex items-center gap-1.5 mb-2">
                    <Wrench className="h-4 w-4 text-blue-600"/> Technologies & Tools
                  </h3>
                  <div className="flex flex-wrap gap-1.5">
                    {tools.map((t) => (<span key={t} className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-xs font-medium">
                        {t}
                      </span>))}
                  </div>
                </div>
              </div>
            </div>

            {/* Real-World & Mini Projects */}
            {realProjects.length > 0 && (<div className="space-y-3">
                <h2 className="text-xl font-bold flex items-center gap-2">
                  <FolderGit2 className="h-5 w-5 text-blue-600"/> Practical Mini & Real-World Projects
                </h2>
                <div className="grid md:grid-cols-2 gap-4">
                  {realProjects.map((p, i) => (<div key={i} className="lms-card p-5 space-y-1.5">
                      <span className="text-[11px] font-bold uppercase text-amber-600">{p.level}</span>
                      <h3 className="font-bold text-base">{p.title}</h3>
                      <p className="text-xs text-slate-500 dark:text-slate-400">{p.desc}</p>
                    </div>))}
                </div>
              </div>)}

            {/* Free Lesson Preview */}
            {previewLesson && (<div className="lms-card p-6 space-y-3 border-l-4 border-l-blue-600">
                <div className="flex items-center justify-between">
                  <h2 className="font-bold text-base flex items-center gap-2">
                    <Eye className="h-4 w-4 text-blue-600"/> Free Lesson Preview: {previewLesson.title}
                  </h2>
                  <span className="text-xs font-bold text-green-600">Open Preview</span>
                </div>
                <p className="text-sm text-slate-600 dark:text-slate-300">{previewLesson.definition_txt}</p>
                {previewLesson.code_snippet && (<pre className="p-3.5 rounded-xl bg-slate-900 text-sky-200 text-xs font-mono overflow-x-auto">
                    {previewLesson.code_snippet}
                  </pre>)}
              </div>)}

            {/* Syllabus */}
            <div className="space-y-4">
              <h2 className="text-xl font-bold flex items-center gap-2">
                <BookOpen className="h-5 w-5 text-blue-600"/> Structured Curriculum
              </h2>
              <div className="space-y-3">
                {modules.map((m) => (<div key={m.module_id} className="lms-card p-5 space-y-3">
                    <div>
                      <span className="text-[11px] font-bold uppercase text-blue-600 dark:text-sky-400">
                        {m.level_stage}
                      </span>
                      <h3 className="font-bold text-base">{m.title}</h3>
                      <p className="text-xs text-slate-500 dark:text-slate-400">{m.description}</p>
                    </div>
                    <div className="space-y-1.5 pt-2 border-t border-slate-100 dark:border-slate-800">
                      {(m.lessons || []).map((l) => (<div key={l.lesson_id} className="flex items-center justify-between text-sm py-1.5 px-3 rounded-lg bg-slate-50 dark:bg-slate-800/50">
                          <span>{l.title}</span>
                          <span className="text-xs text-slate-500">{l.duration_min} min • +{l.xp_reward} XP</span>
                        </div>))}
                    </div>
                  </div>))}
              </div>
            </div>

            {/* Next Course & Related Courses */}
            {(nextCourse || relatedCourses.length > 0) && (<div className="grid md:grid-cols-2 gap-6">
                {nextCourse && (<div className="lms-card p-5 space-y-2 border-t-4 border-t-amber-500">
                    <div className="text-xs font-bold uppercase text-amber-600">Suggested Next-Level Course</div>
                    <h3 className="font-bold text-base">{nextCourse.title}</h3>
                    <div className="text-xs text-slate-500">{nextCourse.difficulty} • {nextCourse.estimated_hours}h</div>
                    <Link to={`/courses/${nextCourse.slug}`} className="inline-flex items-center gap-1 text-xs font-bold text-blue-600 hover:underline pt-1">
                      View Next Step <ArrowRight className="h-3.5 w-3.5"/>
                    </Link>
                  </div>)}
                {relatedCourses.length > 0 && (<div className="lms-card p-5 space-y-2">
                    <div className="text-xs font-bold uppercase text-blue-600">Related Free Courses</div>
                    <div className="space-y-2">
                      {relatedCourses.map((rc) => (<Link key={rc.course_id} to={`/courses/${rc.slug}`} className="block p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 hover:text-blue-600 text-xs font-bold">
                          {rc.title} <span className="text-slate-400 font-normal">({rc.difficulty})</span>
                        </Link>))}
                    </div>
                  </div>)}
              </div>)}

            {/* Ratings, Reviews & Discussion Forum */}
            <div className="grid lg:grid-cols-2 gap-6">
              {/* Ratings & Reviews */}
              <div className="lms-card p-6 space-y-4">
                <h2 className="font-bold text-lg flex items-center gap-2">
                  <Star className="h-5 w-5 text-amber-500"/> Ratings & Student Reviews
                </h2>
                {user && (<form onSubmit={submitReview} className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 space-y-2.5">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-bold">Your Rating:</span>
                      <div className="flex gap-1">
                        {[1, 2, 3, 4, 5].map((n) => (<button key={n} type="button" onClick={() => setRating(n)}>
                            <Star className={`h-4 w-4 ${n <= rating ? 'text-amber-500 fill-amber-400' : 'text-slate-300'}`}/>
                          </button>))}
                      </div>
                    </div>
                    <input placeholder="Feedback Highlight (e.g. Clear Notes, Great Examples)" value={feedbackTag} onChange={(e) => setFeedbackTag(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-transparent text-xs"/>
                    <textarea rows={2} required placeholder="Share your feedback on this course..." value={reviewText} onChange={(e) => setReviewText(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-transparent text-xs"/>
                    <button className="px-4 py-1.5 rounded-lg bg-blue-600 text-white text-xs font-bold">
                      Submit Review
                    </button>
                  </form>)}
                <div className="space-y-2.5 max-h-72 overflow-y-auto">
                  {reviews.length === 0 ? (<p className="text-xs text-slate-400">No reviews yet.</p>) : (reviews.map((r) => (<div key={r.review_id} className="p-3 rounded-xl border border-slate-100 dark:border-slate-800 text-xs space-y-1">
                        <div className="flex items-center justify-between">
                          <strong>{r.first_name} {r.last_name}</strong>
                          <span className="text-amber-500 font-bold">★ {r.rating}/5</span>
                        </div>
                        {r.feedback_tag && <span className="inline-block px-2 py-0.5 rounded bg-blue-50 dark:bg-blue-950 text-blue-600 text-[10px] font-semibold">{r.feedback_tag}</span>}
                        <p className="text-slate-600 dark:text-slate-300">{r.review_text}</p>
                      </div>)))}
                </div>
              </div>

              {/* Course Discussion Forum */}
              <div className="lms-card p-6 space-y-4">
                <h2 className="font-bold text-lg flex items-center gap-2">
                  <MessageSquare className="h-5 w-5 text-blue-600"/> Course Discussion & Q&A
                </h2>
                {user ? (<>
                    <form onSubmit={submitQuestion} className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 space-y-2.5">
                      <input required placeholder="Ask a question about this course..." value={discTitle} onChange={(e) => setDiscTitle(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-transparent text-xs"/>
                      <textarea rows={2} required placeholder="Describe what you're working on..." value={discBody} onChange={(e) => setDiscBody(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-transparent text-xs"/>
                      <button className="px-4 py-1.5 rounded-lg bg-blue-600 text-white text-xs font-bold">
                        Post Question
                      </button>
                    </form>
                    <div className="space-y-2.5 max-h-72 overflow-y-auto">
                      {discussions.length === 0 ? (<p className="text-xs text-slate-400">No forum questions yet—start a discussion!</p>) : (discussions.map((d) => (<div key={d.discussion_id} className="p-3 rounded-xl border border-slate-100 dark:border-slate-800 text-xs space-y-1">
                            <div className="font-bold text-slate-900 dark:text-white">{d.title}</div>
                            <p className="text-slate-600 dark:text-slate-300">{d.body}</p>
                            <div className="text-[10px] text-slate-400">
                              Asked by {d.first_name} {d.last_name} • {String(d.created_at).slice(0, 10)}
                            </div>
                          </div>)))}
                    </div>
                  </>) : (<p className="text-xs text-slate-500">Sign in to ask questions and participate in the course forum.</p>)}
              </div>
            </div>
          </div>)}
      </main>
      <Footer />
    </div>);
};

