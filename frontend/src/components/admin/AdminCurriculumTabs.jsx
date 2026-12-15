import React, { useEffect, useState } from 'react';
import { ArrowDown, ArrowUp, CheckCircle2, Edit3, Eye, FileWarning, FolderPlus, History, Search, Trash2, X, } from 'lucide-react';
import api from '../../services/api';

export const AdminCoursesTab = ({ courses, categories, onRefresh, onToast, onConfirm, }) => {
    const [search, setSearch] = useState('');
    const [catName, setCatName] = useState('');
    const [editingId, setEditingId] = useState(null);
    const [form, setForm] = useState({
        category_id: String(categories[0]?.category_id || 1),
        title: '',
        subtitle: '',
        description: '',
        difficulty: 'BEGINNER',
        duration_hours: '25',
        instructor_name: 'LMS Faculty Team',
        prerequisites: 'None (Beginner Friendly)',
        skills_gained: 'Core Engineering, Problem Solving',
        learning_outcomes: 'Build real production software systems',
        xp_reward: '500',
        is_published: '1',
        is_featured: '0',
    });

    useEffect(() => {
        if (categories.length && !form.category_id) {
            setForm((f) => ({ ...f, category_id: String(categories[0].category_id) }));
        }
    }, [categories]);

    const filtered = courses.filter((c) => c.title?.toLowerCase().includes(search.toLowerCase()) ||
        c.difficulty?.toLowerCase().includes(search.toLowerCase()) ||
        c.category_name?.toLowerCase().includes(search.toLowerCase()));

    const handleSaveCourse = async (e) => {
        e.preventDefault();
        try {
            const payload = {
                ...form,
                category_id: Number(form.category_id),
                duration_hours: Number(form.duration_hours),
                xp_reward: Number(form.xp_reward),
                is_published: Number(form.is_published),
                is_featured: Number(form.is_featured),
            };
            if (editingId) {
                await api.put(`/admin/courses/${editingId}/`, payload);
                onToast('Course updated cleanly.');
            }
            else {
                await api.post('/admin/courses/', payload);
                onToast('New free course created.');
            }
            setEditingId(null);
            setForm((f) => ({ ...f, title: '', subtitle: '', description: '' }));
            await onRefresh();
        }
        catch (err) {
            onToast(err?.response?.data?.error || 'Failed to save course', true);
        }
    };

    const handleAddCategory = async (e) => {
        e.preventDefault();
        if (!catName.trim())
            return;
        try {
            await api.post('/admin/categories/', { name: catName.trim() });
            setCatName('');
            onToast('Category added.');
            await onRefresh();
        }
        catch (err) {
            onToast(err?.response?.data?.error || 'Failed to add category', true);
        }
    };

    const togglePublish = async (course) => {
        try {
            const next = Number(course.is_published) === 1 ? 0 : 1;
            await api.put(`/admin/courses/${course.course_id}/`, { is_published: next });
            onToast(next ? 'Course published.' : 'Course unpublished.');
            await onRefresh();
        }
        catch {
            onToast('Failed to change publish status', true);
        }
    };

    return (<div className="space-y-6">
      {/* Categories bar */}
      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <FolderPlus className="w-4 h-4 text-blue-600"/> Course Categories
          </h3>
          <form onSubmit={handleAddCategory} className="flex gap-2">
            <input value={catName} onChange={(e) => setCatName(e.target.value)} placeholder="New category name..." className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-1.5 text-xs"/>
            <button className="px-3 py-1.5 rounded-xl bg-blue-600 text-white text-xs font-bold hover:bg-blue-700">
              Add Category
            </button>
          </form>
        </div>
        <div className="flex flex-wrap gap-2">
          {categories.map((cat) => (<div key={cat.category_id} className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-xs font-semibold">
              <span>{cat.name}</span>
              <span className="text-slate-400">({cat.course_count ?? 0})</span>
              <button onClick={() => onConfirm({
                title: 'Delete Category',
                message: `Remove category "${cat.name}"? Courses inside must be reassigned first.`,
                danger: true,
                onConfirm: async () => {
                    await api.delete(`/admin/categories/${cat.category_id}/`);
                    onToast('Category deleted.');
                    await onRefresh();
                },
            })} className="text-rose-500 hover:text-rose-700" title="Delete category">
                <X className="w-3 h-3"/>
              </button>
            </div>))}
        </div>
      </div>

      {/* Create / Edit Course + List */}
      <div className="grid xl:grid-cols-12 gap-5">
        <form onSubmit={handleSaveCourse} className="xl:col-span-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-slate-900 dark:text-white">
              {editingId ? `Edit Course #${editingId}` : 'Create Free LMS Course'}
            </h3>
            {editingId && (<button type="button" onClick={() => setEditingId(null)} className="text-xs text-blue-600 font-semibold">
                Cancel Edit
              </button>)}
          </div>
          <div className="grid sm:grid-cols-2 gap-3">
            <div>
              <label className="text-[11px] font-bold text-slate-500 uppercase">Category</label>
              <select value={form.category_id} onChange={(e) => setForm({ ...form, category_id: e.target.value })} className="w-full mt-1 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-2 text-sm">
                {categories.map((c) => (<option key={c.category_id} value={c.category_id}>
                    {c.name}
                  </option>))}
              </select>
            </div>
            <div>
              <label className="text-[11px] font-bold text-slate-500 uppercase">Difficulty</label>
              <select value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })} className="w-full mt-1 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-2 text-sm">
                <option value="BEGINNER">Beginner</option>
                <option value="INTERMEDIATE">Intermediate</option>
                <option value="ADVANCED">Advanced</option>
                <option value="INDUSTRY_READY">Industry Ready</option>
              </select>
            </div>
          </div>
          <input required placeholder="Course Title (e.g. Oracle SQL & PL/SQL Mastery)" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-2 text-sm"/>
          <input placeholder="Subtitle / Tagline" value={form.subtitle} onChange={(e) => setForm({ ...form, subtitle: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-2 text-sm"/>
          <textarea required rows={3} placeholder="Course Description..." value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-2 text-sm"/>
          <div className="grid grid-cols-3 gap-2">
            <div>
              <label className="text-[10px] font-bold text-slate-500">Duration (hrs)</label>
              <input type="number" value={form.duration_hours} onChange={(e) => setForm({ ...form, duration_hours: e.target.value })} className="w-full mt-1 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2.5 py-1.5 text-sm"/>
            </div>
            <div>
              <label className="text-[10px] font-bold text-slate-500">XP Reward</label>
              <input type="number" value={form.xp_reward} onChange={(e) => setForm({ ...form, xp_reward: e.target.value })} className="w-full mt-1 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2.5 py-1.5 text-sm"/>
            </div>
            <div>
              <label className="text-[10px] font-bold text-slate-500">Status</label>
              <select value={form.is_published} onChange={(e) => setForm({ ...form, is_published: e.target.value })} className="w-full mt-1 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2 py-1.5 text-sm">
                <option value="1">Published</option>
                <option value="0">Draft</option>
              </select>
            </div>
          </div>
          <input placeholder="Prerequisites" value={form.prerequisites} onChange={(e) => setForm({ ...form, prerequisites: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-2 text-sm"/>
          <input placeholder="Skills Gained (comma separated)" value={form.skills_gained} onChange={(e) => setForm({ ...form, skills_gained: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-2 text-sm"/>
          <button className="w-full py-2.5 rounded-xl bg-blue-600 text-white text-sm font-bold hover:bg-blue-700">
            {editingId ? 'Save Course Updates' : 'Publish Free Course'}
          </button>
        </form>

        <div className="xl:col-span-7 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
            <h3 className="text-base font-bold text-slate-900 dark:text-white">
              All Courses ({filtered.length}) — 100% Free
            </h3>
            <div className="relative">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5"/>
              <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search courses..." className="pl-9 pr-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs"/>
            </div>
          </div>
          <div className="space-y-2.5 max-h-[600px] overflow-y-auto pr-1">
            {filtered.map((c) => (<div key={c.course_id} className="p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 flex flex-wrap items-center justify-between gap-3">
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2 flex-wrap">
                    <p className="font-bold text-sm text-slate-900 dark:text-white">{c.title}</p>
                    <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300">
                      {c.difficulty}
                    </span>
                    <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${c.is_published
                ? 'bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300'
                : 'bg-amber-100 dark:bg-amber-950 text-amber-700 dark:text-amber-300'}`}>
                      {c.is_published ? 'PUBLISHED' : 'DRAFT'}
                    </span>
                  </div>
                  <p className="text-xs text-slate-500 mt-1">
                    {c.category_name || 'General'} • {c.module_count ?? 0} Modules • {c.lesson_count ?? 0} Lessons • {c.enrollment_count ?? 0} Enrolled • +{c.xp_reward} XP
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <button onClick={() => togglePublish(c)} className="px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-semibold hover:bg-slate-50 dark:hover:bg-slate-800">
                    {c.is_published ? 'Unpublish' : 'Publish'}
                  </button>
                  <button onClick={() => {
                setEditingId(c.course_id);
                setForm({
                    category_id: String(c.category_id || 1),
                    title: c.title || '',
                    subtitle: c.short_desc || '',
                    description: c.full_desc || c.short_desc || '',
                    difficulty: c.difficulty || 'BEGINNER',
                    duration_hours: String(c.estimated_hours || 20),
                    instructor_name: c.instructor_name || 'LMS Faculty Team',
                    prerequisites: c.prerequisites || '',
                    skills_gained: c.skills_gained || '',
                    learning_outcomes: c.learning_outcomes || '',
                    xp_reward: String(c.xp_reward || 500),
                    is_published: String(c.is_published ?? 1),
                    is_featured: String(c.is_featured ?? 0),
                });
            }} className="p-2 rounded-lg text-blue-600 hover:bg-blue-50 dark:hover:bg-blue-950/40" title="Edit course">
                    <Edit3 className="w-4 h-4"/>
                  </button>
                  <button onClick={() => onConfirm({
                title: 'Delete Course',
                message: `Permanently delete "${c.title}" and all its modules & lessons?`,
                danger: true,
                confirmLabel: 'Delete Course',
                onConfirm: async () => {
                    await api.delete(`/admin/courses/${c.course_id}/`);
                    onToast('Course deleted.');
                    await onRefresh();
                },
            })} className="p-2 rounded-lg text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40" title="Delete course">
                    <Trash2 className="w-4 h-4"/>
                  </button>
                </div>
              </div>))}
          </div>
        </div>
      </div>
    </div>);
};

const EMPTY_LESSON = {
    module_id: '',
    title: '',
    lesson_order: '1',
    duration_min: '25',
    xp_reward: '50',
    definition_txt: '',
    explanation_txt: '',
    features_txt: '',
    advantages_txt: '',
    disadv_txt: '',
    types_txt: '',
    examples_txt: '',
    code_snippet: '',
    expected_output: '',
    important_pts: '',
    interview_qs: '',
    practice_ex: '',
    youtube_url: '',
    is_published: '1',
    review_status: 'PENDING_REVIEW',
};

export const AdminLessonsTab = ({ courses, onToast, onConfirm }) => {
    const [courseId, setCourseId] = useState(courses[0]?.course_id || 1);
    const [modules, setModules] = useState([]);
    const [lessons, setLessons] = useState([]);
    const [modForm, setModForm] = useState({ title: '', level_stage: 'BEGINNER', description: '' });
    const [editingLessonId, setEditingLessonId] = useState(null);
    const [lessonForm, setLessonForm] = useState({ ...EMPTY_LESSON });
    const [previewLesson, setPreviewLesson] = useState(null);

    const loadCurriculum = async (cid) => {
        if (!cid)
            return;
        try {
            const res = await api.get(`/admin/courses/${cid}/modules/`);
            setModules(res.data.modules || []);
            setLessons(res.data.lessons || []);
            if (res.data.modules?.length && !lessonForm.module_id) {
                setLessonForm((f) => ({ ...f, module_id: String(res.data.modules[0].module_id) }));
            }
        }
        catch {
            onToast('Could not load modules & lessons', true);
        }
    };

    useEffect(() => {
        if (courses.length && !courseId)
            setCourseId(courses[0].course_id);
    }, [courses]);

    useEffect(() => {
        if (courseId)
            loadCurriculum(courseId);
    }, [courseId]);

    const createModule = async (e) => {
        e.preventDefault();
        try {
            await api.post(`/admin/courses/${courseId}/modules/`, {
                ...modForm,
                module_order: modules.length + 1,
            });
            setModForm({ title: '', level_stage: 'BEGINNER', description: '' });
            onToast('Module created.');
            loadCurriculum(courseId);
        }
        catch (err) {
            onToast(err?.response?.data?.error || 'Failed to add module', true);
        }
    };

    const moveItem = async (kind, list, idx, dir) => {
        const target = idx + dir;
        if (target < 0 || target >= list.length)
            return;
        const copy = [...list];
        const [moved] = copy.splice(idx, 1);
        copy.splice(target, 0, moved);
        const ordered_ids = copy.map((x) => (kind === 'module' ? x.module_id : x.lesson_id));
        await api.put(`/admin/courses/${courseId}/reorder/`, { kind, ordered_ids });
        onToast(`${kind} reordered.`);
        loadCurriculum(courseId);
    };

    const openEditLesson = async (lid) => {
        try {
            const res = await api.get(`/admin/lessons/${lid}/`);
            const l = res.data.lesson;
            setEditingLessonId(lid);
            setLessonForm({
                module_id: String(l.module_id),
                title: l.title || '',
                lesson_order: String(l.lesson_order || 1),
                duration_min: String(l.duration_min || 25),
                xp_reward: String(l.xp_reward || 50),
                definition_txt: l.definition_txt || '',
                explanation_txt: l.explanation_txt || '',
                features_txt: l.features_txt || '',
                advantages_txt: l.advantages_txt || '',
                disadv_txt: l.disadv_txt || '',
                types_txt: l.types_txt || '',
                examples_txt: l.examples_txt || '',
                code_snippet: l.code_snippet || '',
                expected_output: l.expected_output || '',
                important_pts: l.important_pts || '',
                interview_qs: l.interview_qs || '',
                practice_ex: l.practice_ex || '',
                youtube_url: l.youtube_url || '',
                is_published: String(l.is_published ?? 1),
                review_status: l.review_status || 'APPROVED',
            });
        }
        catch {
            onToast('Failed to load lesson details', true);
        }
    };

    const saveLesson = async (e, asDraft = false) => {
        e.preventDefault();
        try {
            const payload = {
                ...lessonForm,
                course_id: courseId,
                module_id: Number(lessonForm.module_id || modules[0]?.module_id),
                lesson_order: Number(lessonForm.lesson_order || lessons.length + 1),
                duration_min: Number(lessonForm.duration_min || 25),
                xp_reward: Number(lessonForm.xp_reward || 50),
                is_published: asDraft ? 0 : Number(lessonForm.is_published),
                review_status: asDraft ? 'DRAFT' : lessonForm.review_status,
            };
            if (editingLessonId) {
                await api.put(`/admin/lessons/${editingLessonId}/`, payload);
                onToast('Lesson theory notes updated.');
            }
            else {
                await api.post('/admin/lessons/', payload);
                onToast(asDraft ? 'Lesson saved as Draft.' : 'Structured lesson created.');
            }
            setEditingLessonId(null);
            setLessonForm({ ...EMPTY_LESSON, module_id: String(modules[0]?.module_id || '') });
            loadCurriculum(courseId);
        }
        catch (err) {
            onToast(err?.response?.data?.error || 'Failed to save lesson', true);
        }
    };

    return (<div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
        <div className="flex items-center gap-3">
          <label className="text-xs font-bold uppercase text-slate-500">Course:</label>
          <select value={courseId} onChange={(e) => setCourseId(Number(e.target.value))} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-2 text-sm font-semibold">
            {courses.map((c) => (<option key={c.course_id} value={c.course_id}>
                {c.title}
              </option>))}
          </select>
        </div>
        <span className="text-xs text-slate-500">
          {modules.length} Module(s) • {lessons.length} Topic Lesson(s)
        </span>
      </div>

      <div className="grid xl:grid-cols-12 gap-5">
        {/* Modules & Existing Lessons */}
        <div className="xl:col-span-5 space-y-4">
          <form onSubmit={createModule} className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2.5">
            <h3 className="text-sm font-bold">Add Module</h3>
            <div className="flex gap-2">
              <input required placeholder="Module Title" value={modForm.title} onChange={(e) => setModForm({ ...modForm, title: e.target.value })} className="flex-1 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-2 text-xs"/>
              <select value={modForm.level_stage} onChange={(e) => setModForm({ ...modForm, level_stage: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2 py-2 text-xs">
                <option value="BEGINNER">Beginner</option>
                <option value="INTERMEDIATE">Intermediate</option>
                <option value="ADVANCED">Advanced</option>
              </select>
            </div>
            <button className="w-full py-2 rounded-xl bg-slate-900 dark:bg-blue-600 text-white text-xs font-bold">
              + Add Module
            </button>
          </form>

          <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3 max-h-[600px] overflow-y-auto">
            <h3 className="text-sm font-bold">Curriculum Sequence (Reorder / Edit / Preview)</h3>
            {modules.map((m, idx) => (<div key={m.module_id} className="rounded-xl border border-slate-200 dark:border-slate-800 p-3 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <div>
                    <p className="text-xs font-bold text-slate-900 dark:text-white">
                      M{m.module_order}: {m.title}
                    </p>
                    <span className="text-[10px] text-slate-500">{m.level_stage}</span>
                  </div>
                  <div className="flex items-center gap-1">
                    <button onClick={() => moveItem('module', modules, idx, -1)} className="p-1 hover:bg-slate-100 dark:hover:bg-slate-800 rounded">
                      <ArrowUp className="w-3.5 h-3.5"/>
                    </button>
                    <button onClick={() => moveItem('module', modules, idx, 1)} className="p-1 hover:bg-slate-100 dark:hover:bg-slate-800 rounded">
                      <ArrowDown className="w-3.5 h-3.5"/>
                    </button>
                    <button onClick={() => onConfirm({
                title: 'Delete Module',
                message: `Delete module "${m.title}" and all lessons inside it?`,
                danger: true,
                onConfirm: async () => {
                    await api.delete(`/admin/modules/${m.module_id}/`);
                    onToast('Module deleted.');
                    loadCurriculum(courseId);
                },
            })} className="p-1 text-rose-500 hover:bg-rose-50 rounded">
                      <Trash2 className="w-3.5 h-3.5"/>
                    </button>
                  </div>
                </div>
                <div className="space-y-1 pl-2 border-l-2 border-blue-200 dark:border-blue-900">
                  {lessons
                .filter((l) => l.module_id === m.module_id)
                .map((l, lIdx, arr) => (<div key={l.lesson_id} className="flex items-center justify-between gap-2 text-xs py-1">
                        <div className="truncate">
                          <span className="font-semibold">{l.lesson_order}. {l.title}</span>
                          <span className="ml-1.5 text-[10px] px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800">
                            {l.review_status || 'APPROVED'}
                          </span>
                        </div>
                        <div className="flex items-center gap-1 shrink-0">
                          <button onClick={() => moveItem('lesson', arr, lIdx, -1)} className="p-1 hover:bg-slate-100 rounded">
                            <ArrowUp className="w-3 h-3"/>
                          </button>
                          <button onClick={() => moveItem('lesson', arr, lIdx, 1)} className="p-1 hover:bg-slate-100 rounded">
                            <ArrowDown className="w-3 h-3"/>
                          </button>
                          <button onClick={() => openEditLesson(l.lesson_id)} className="p-1 text-blue-600 hover:bg-blue-50 rounded" title="Edit lesson">
                            <Edit3 className="w-3.5 h-3.5"/>
                          </button>
                          <button onClick={async () => {
                    const r = await api.get(`/admin/lessons/${l.lesson_id}/`);
                    setPreviewLesson(r.data.lesson);
                }} className="p-1 text-emerald-600 hover:bg-emerald-50 rounded" title="Preview lesson">
                            <Eye className="w-3.5 h-3.5"/>
                          </button>
                        </div>
                      </div>))}
                </div>
              </div>))}
          </div>
        </div>

        {/* Rich Theory Editor */}
        <form onSubmit={(e) => saveLesson(e, false)} className="xl:col-span-7 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold">
              {editingLessonId ? `Edit Structured Topic #${editingLessonId}` : 'Create Structured Topic Lesson'}
            </h3>
            {editingLessonId && (<button type="button" onClick={() => {
                setEditingLessonId(null);
                setLessonForm({ ...EMPTY_LESSON, module_id: String(modules[0]?.module_id || '') });
            }} className="text-xs text-blue-600 font-semibold">
                + New Topic Instead
              </button>)}
          </div>
          <div className="grid sm:grid-cols-3 gap-2.5">
            <select value={lessonForm.module_id} onChange={(e) => setLessonForm({ ...lessonForm, module_id: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-2 text-xs">
              {modules.map((m) => (<option key={m.module_id} value={m.module_id}>
                  {m.title}
                </option>))}
            </select>
            <input required placeholder="Topic Title" value={lessonForm.title} onChange={(e) => setLessonForm({ ...lessonForm, title: e.target.value })} className="sm:col-span-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-2 text-xs"/>
          </div>

          <div className="grid sm:grid-cols-2 gap-2.5">
            <textarea required rows={3} placeholder="Definition..." value={lessonForm.definition_txt} onChange={(e) => setLessonForm({ ...lessonForm, definition_txt: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2.5 text-xs"/>
            <textarea required rows={3} placeholder="Detailed Theory Explanation..." value={lessonForm.explanation_txt} onChange={(e) => setLessonForm({ ...lessonForm, explanation_txt: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2.5 text-xs"/>
            <textarea rows={2} placeholder="Key Features & Properties..." value={lessonForm.features_txt} onChange={(e) => setLessonForm({ ...lessonForm, features_txt: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2.5 text-xs"/>
            <textarea rows={2} placeholder="Types / Classification..." value={lessonForm.types_txt} onChange={(e) => setLessonForm({ ...lessonForm, types_txt: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2.5 text-xs"/>
            <textarea rows={2} placeholder="Advantages..." value={lessonForm.advantages_txt} onChange={(e) => setLessonForm({ ...lessonForm, advantages_txt: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2.5 text-xs"/>
            <textarea rows={2} placeholder="Disadvantages / Common Mistakes..." value={lessonForm.disadv_txt} onChange={(e) => setLessonForm({ ...lessonForm, disadv_txt: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2.5 text-xs"/>
            <textarea rows={3} placeholder="Code Examples / Syntax..." value={lessonForm.code_snippet} onChange={(e) => setLessonForm({ ...lessonForm, code_snippet: e.target.value })} className="font-mono rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2.5 text-xs"/>
            <textarea rows={3} placeholder="Expected Output..." value={lessonForm.expected_output} onChange={(e) => setLessonForm({ ...lessonForm, expected_output: e.target.value })} className="font-mono rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2.5 text-xs"/>
            <textarea rows={2} placeholder="Important Points..." value={lessonForm.important_pts} onChange={(e) => setLessonForm({ ...lessonForm, important_pts: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2.5 text-xs"/>
            <textarea rows={2} placeholder="Practice Exercises..." value={lessonForm.practice_ex} onChange={(e) => setLessonForm({ ...lessonForm, practice_ex: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2.5 text-xs"/>
          </div>
          <textarea rows={2} placeholder="Interview Questions & Answers..." value={lessonForm.interview_qs} onChange={(e) => setLessonForm({ ...lessonForm, interview_qs: e.target.value })} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2.5 text-xs"/>

          <div className="grid sm:grid-cols-3 gap-2.5">
            <input placeholder="YouTube Video URL (https://www.youtube.com/watch?v=...)" value={lessonForm.youtube_url} onChange={(e) => setLessonForm({ ...lessonForm, youtube_url: e.target.value })} className="sm:col-span-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-2 text-xs"/>
            <select value={lessonForm.review_status} onChange={(e) => setLessonForm({ ...lessonForm, review_status: e.target.value })} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2.5 py-2 text-xs">
              <option value="PENDING_REVIEW">Submit for QA Review</option>
              <option value="APPROVED">Approved (Live)</option>
              <option value="DRAFT">Draft</option>
            </select>
          </div>

          <div className="flex flex-wrap gap-2 pt-1">
            <button type="button" onClick={(e) => saveLesson(e, true)} className="px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-xs font-bold">
              Save as Draft
            </button>
            <button type="submit" className="flex-1 py-2 rounded-xl bg-blue-600 text-white text-xs font-bold hover:bg-blue-700">
              {editingLessonId ? 'Save & Update Lesson' : 'Save & Submit Lesson'}
            </button>
            {editingLessonId && (<button type="button" onClick={() => onConfirm({
                title: 'Delete Lesson',
                message: 'Permanently delete this lesson?',
                danger: true,
                onConfirm: async () => {
                    await api.delete(`/admin/lessons/${editingLessonId}/`);
                    setEditingLessonId(null);
                    setLessonForm({ ...EMPTY_LESSON });
                    onToast('Lesson deleted.');
                    loadCurriculum(courseId);
                },
            })} className="px-4 py-2 rounded-xl bg-rose-600 text-white text-xs font-bold">
                Delete
              </button>)}
          </div>
        </form>
      </div>

      {/* Lesson Preview Modal */}
      {previewLesson && (<div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 rounded-2xl max-w-3xl w-full max-h-[85vh] overflow-y-auto p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-black">{previewLesson.title} — Student View Preview</h3>
              <button onClick={() => setPreviewLesson(null)} className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800">
                <X className="w-5 h-5"/>
              </button>
            </div>
            <div className="space-y-3 text-sm">
              <div><strong className="text-blue-600">Definition:</strong><p className="mt-1 whitespace-pre-line">{previewLesson.definition_txt}</p></div>
              <div><strong className="text-blue-600">Detailed Explanation:</strong><p className="mt-1 whitespace-pre-line">{previewLesson.explanation_txt}</p></div>
              {previewLesson.code_snippet && (<div><strong className="text-blue-600">Code Example:</strong><pre className="mt-1 p-3 rounded-xl bg-slate-950 text-emerald-300 text-xs overflow-x-auto">{previewLesson.code_snippet}</pre></div>)}
              {previewLesson.expected_output && (<div><strong className="text-blue-600">Expected Output:</strong><pre className="mt-1 p-3 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs overflow-x-auto">{previewLesson.expected_output}</pre></div>)}
              {previewLesson.interview_qs && (<div><strong className="text-blue-600">Interview Q&A:</strong><p className="mt-1 whitespace-pre-line">{previewLesson.interview_qs}</p></div>)}
            </div>
          </div>
        </div>)}
    </div>);
};

export const AdminQualityTab = ({ onToast }) => {
    const [items, setItems] = useState([]);
    const [revisions, setRevisions] = useState([]);
    const [filter, setFilter] = useState('ALL');
    const [notes, setNotes] = useState({});

    const load = async () => {
        try {
            const res = await api.get('/admin/content-quality/');
            setItems(res.data.items || []);
            setRevisions(res.data.revisions || []);
        }
        catch {
            onToast('Failed to load Content QA queue', true);
        }
    };

    useEffect(() => {
        load();
    }, []);

    const decide = async (lesson_id, decision) => {
        try {
            await api.post('/admin/content-quality/', {
                lesson_id,
                decision,
                review_notes: notes[lesson_id] || `Marked ${decision} via QA Review`,
            });
            onToast(`Lesson ${decision.toLowerCase().replace('_', ' ')}!`);
            load();
        }
        catch (err) {
            onToast(err?.response?.data?.error || 'QA action failed', true);
        }
    };

    const visible = items.filter((i) => filter === 'ALL' || i.review_status === filter);

    return (<div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
        <div>
          <h3 className="text-base font-bold">Content Quality & Publishing Approval Queue</h3>
          <p className="text-xs text-slate-500">Only APPROVED & PUBLISHED lessons appear to students.</p>
        </div>
        <select value={filter} onChange={(e) => setFilter(e.target.value)} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-2 text-xs font-semibold">
          <option value="ALL">All Lessons ({items.length})</option>
          <option value="PENDING_REVIEW">Pending Review</option>
          <option value="CHANGES_REQUESTED">Changes Requested</option>
          <option value="REJECTED">Rejected</option>
          <option value="APPROVED">Approved</option>
        </select>
      </div>

      <div className="grid xl:grid-cols-12 gap-5">
        <div className="xl:col-span-8 space-y-3 max-h-[650px] overflow-y-auto pr-1">
          {visible.map((item) => (<div key={item.lesson_id} className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="font-bold text-sm">{item.title}</p>
                  <p className="text-xs text-slate-500">{item.course_title} → {item.module_title}</p>
                </div>
                <div className="flex items-center gap-2">
                  <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold ${item.quality_score >= 85 ? 'bg-emerald-100 text-emerald-700' : 'bg-amber-100 text-amber-700'}`}>
                    Quality {item.quality_score}%
                  </span>
                  <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300">
                    {item.review_status}
                  </span>
                </div>
              </div>
              {item.missing_sections?.length > 0 ? (<div className="flex flex-wrap items-center gap-1.5 text-xs text-amber-700 dark:text-amber-300">
                  <FileWarning className="w-3.5 h-3.5"/>
                  <span>Missing: {item.missing_sections.join(', ')}</span>
                </div>) : (<div className="flex items-center gap-1.5 text-xs text-emerald-600">
                  <CheckCircle2 className="w-3.5 h-3.5"/> All theory, code, output, Q&A & YouTube checks passed.
                </div>)}
              <div className="flex flex-wrap items-center gap-2">
                <input placeholder="Reviewer feedback / correction instructions..." value={notes[item.lesson_id] || ''} onChange={(e) => setNotes({ ...notes, [item.lesson_id]: e.target.value })} className="flex-1 min-w-[200px] rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-1.5 text-xs"/>
                <button onClick={() => decide(item.lesson_id, 'APPROVED')} className="px-3 py-1.5 rounded-xl bg-emerald-600 text-white text-xs font-bold hover:bg-emerald-700">
                  Approve & Publish
                </button>
                <button onClick={() => decide(item.lesson_id, 'CHANGES_REQUESTED')} className="px-3 py-1.5 rounded-xl bg-amber-500 text-white text-xs font-bold hover:bg-amber-600">
                  Return
                </button>
                <button onClick={() => decide(item.lesson_id, 'REJECTED')} className="px-3 py-1.5 rounded-xl bg-rose-600 text-white text-xs font-bold hover:bg-rose-700">
                  Reject
                </button>
              </div>
            </div>))}
        </div>

        <div className="xl:col-span-4 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3">
          <h3 className="text-sm font-bold flex items-center gap-2">
            <History className="w-4 h-4 text-blue-600"/> Content Revision History
          </h3>
          <div className="space-y-2 max-h-[580px] overflow-y-auto">
            {revisions.map((r) => (<div key={r.rev_id} className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 text-xs">
                <div className="flex justify-between font-bold">
                  <span>{r.lesson_title}</span>
                  <span className="text-blue-600">{r.action}</span>
                </div>
                <p className="text-slate-500 mt-0.5">{r.summary}</p>
                <p className="text-[10px] text-slate-400 mt-1">By {r.editor_name || 'System'}</p>
              </div>))}
          </div>
        </div>
      </div>
    </div>);
};

