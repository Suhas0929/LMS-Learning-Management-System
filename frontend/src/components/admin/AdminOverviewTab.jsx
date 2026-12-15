import React from 'react';
import { Activity, Award, BookOpen, CheckCircle2, ClipboardList, FileText, GraduationCap, Layers, ShieldAlert, TrendingUp, Trophy, Users, } from 'lucide-react';
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis, } from 'recharts';

export const AdminOverviewTab = ({ data, onNavigateTab }) => {
    const counts = data?.counts || {};

    const kpis = [
        { label: 'Total Students', val: counts.total_students ?? 0, icon: Users, color: 'text-blue-600 bg-blue-50 dark:bg-blue-950/50', tab: 'students' },
        { label: 'Active Students', val: counts.active_students ?? 0, icon: Activity, color: 'text-emerald-600 bg-emerald-50 dark:bg-emerald-950/50', tab: 'students' },
        { label: 'Total Courses', val: counts.total_courses ?? 0, icon: BookOpen, color: 'text-indigo-600 bg-indigo-50 dark:bg-indigo-950/50', tab: 'courses' },
        { label: 'Published Courses', val: counts.published_courses ?? 0, icon: CheckCircle2, color: 'text-teal-600 bg-teal-50 dark:bg-teal-950/50', tab: 'courses' },
        { label: 'Total Modules', val: counts.total_modules ?? 0, icon: Layers, color: 'text-sky-600 bg-sky-50 dark:bg-sky-950/50', tab: 'lessons' },
        { label: 'Total Lessons', val: counts.total_lessons ?? 0, icon: FileText, color: 'text-violet-600 bg-violet-50 dark:bg-violet-950/50', tab: 'lessons' },
        { label: 'Total Enrollments', val: counts.total_enrollments ?? 0, icon: GraduationCap, color: 'text-orange-600 bg-orange-50 dark:bg-orange-950/50', tab: 'reports' },
        { label: 'Completed Courses', val: counts.completed_courses ?? 0, icon: TrendingUp, color: 'text-green-600 bg-green-50 dark:bg-green-950/50', tab: 'reports' },
        { label: 'Pending Assignments', val: counts.pending_assignments ?? 0, icon: ClipboardList, color: 'text-amber-600 bg-amber-50 dark:bg-amber-950/50', tab: 'assessments' },
        { label: 'Active Competitions', val: counts.active_competitions ?? 0, icon: Trophy, color: 'text-rose-600 bg-rose-50 dark:bg-rose-950/50', tab: 'competitions' },
        { label: 'Certificates Issued', val: counts.issued_certificates ?? 0, icon: Award, color: 'text-yellow-600 bg-yellow-50 dark:bg-yellow-950/50', tab: 'certificates' },
    ];

    const completionData = (data?.enrollments_chart || []).map((c) => ({
        name: c.course_title?.length > 16 ? `${c.course_title.slice(0, 15)}…` : c.course_title,
        enrolled: Number(c.enrollments || 0),
        completed: Number(c.completions || 0),
    }));

    return (<div className="space-y-6">
      {(counts.open_reports > 0 || counts.pending_qa_lessons > 0) && (<div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-300 dark:border-amber-800 bg-amber-50 dark:bg-amber-950/30 px-4 py-3 text-sm">
          <div className="flex items-center gap-2 text-amber-800 dark:text-amber-200 font-semibold">
            <ShieldAlert className="w-4 h-4 shrink-0"/>
            <span>
              Attention Needed: {counts.pending_qa_lessons || 0} lesson(s) awaiting Content QA review • {counts.open_reports || 0} open report(s)/complaint(s)
            </span>
          </div>
          <div className="flex gap-2">
            {counts.pending_qa_lessons > 0 && (<button onClick={() => onNavigateTab('quality')} className="px-3 py-1 rounded-lg bg-amber-600 text-white text-xs font-bold hover:bg-amber-700">
                Review Content QA
              </button>)}
            {counts.open_reports > 0 && (<button onClick={() => onNavigateTab('community')} className="px-3 py-1 rounded-lg bg-slate-900 text-white text-xs font-bold hover:bg-slate-800">
                Inspect Reports
              </button>)}
          </div>
        </div>)}

      {/* 11 Statistics Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6 gap-3.5">
        {kpis.map((k) => {
            const Icon = k.icon;
            return (<button key={k.label} onClick={() => onNavigateTab(k.tab)} className="text-left rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm hover:shadow-md hover:border-blue-400 transition group">
              <div className={`w-9 h-9 rounded-xl flex items-center justify-center mb-2.5 ${k.color}`}>
                <Icon className="w-4 h-4"/>
              </div>
              <p className="text-2xl font-black text-slate-900 dark:text-white tracking-tight">{k.val}</p>
              <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 group-hover:text-blue-600 truncate">{k.label}</p>
            </button>);
        })}
      </div>

      {/* 6 Analytics Charts */}
      <div className="grid lg:grid-cols-2 xl:grid-cols-3 gap-4">
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white mb-3">1. Student Registrations Trend</h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data?.registrations_chart || []}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2}/>
                <XAxis dataKey="reg_date" tick={{ fontSize: 11 }}/>
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }}/>
                <Tooltip />
                <Area type="monotone" dataKey="registrations" stroke="#2563EB" fill="#38BDF8" fillOpacity={0.28}/>
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white mb-3">2. Enrollments by Course</h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={completionData}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2}/>
                <XAxis dataKey="name" tick={{ fontSize: 10 }}/>
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }}/>
                <Tooltip />
                <Bar dataKey="enrolled" name="Enrolled" fill="#2563EB" radius={[6, 6, 0, 0]}/>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white mb-3">3. Course Completion Count</h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={completionData}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2}/>
                <XAxis dataKey="name" tick={{ fontSize: 10 }}/>
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }}/>
                <Tooltip />
                <Bar dataKey="completed" name="Completed" fill="#16A34A" radius={[6, 6, 0, 0]}/>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white mb-3">4. Daily Learning Activity</h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data?.daily_engagement || []}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2}/>
                <XAxis dataKey="act_date" tick={{ fontSize: 11 }}/>
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }}/>
                <Tooltip />
                <Line type="monotone" dataKey="active_users" name="Active Learners" stroke="#F59E0B" strokeWidth={2.5}/>
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white mb-3">5. Assessment Performance (%)</h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.assessment_analytics || []}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2}/>
                <XAxis dataKey="difficulty" tick={{ fontSize: 11 }}/>
                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }}/>
                <Tooltip />
                <Bar dataKey="avg_score" name="Avg Score %" fill="#8B5CF6" radius={[6, 6, 0, 0]}/>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white mb-3">6. Competition Participation</h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.competition_analytics || []}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2}/>
                <XAxis dataKey="title" tick={{ fontSize: 10 }}/>
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }}/>
                <Tooltip />
                <Bar dataKey="participants" name="Participants" fill="#EC4899" radius={[6, 6, 0, 0]}/>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* 6 Recent Activity Feeds */}
      <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-4">
        <FeedCard title="Recent Students" empty="No student registrations yet" items={(data?.recent_students || []).map((s) => ({
            id: s.user_id,
            primary: `${s.first_name} ${s.last_name} (${s.student_code})`,
            secondary: s.email,
            badge: s.status,
        }))}/>
        <FeedCard title="Recent Courses" empty="No courses created yet" items={(data?.recent_courses || []).map((c) => ({
            id: c.course_id,
            primary: c.title,
            secondary: `Difficulty: ${c.difficulty}`,
            badge: c.is_published ? 'PUBLISHED' : 'DRAFT',
        }))}/>
        <FeedCard title="Recent Lesson Publications" empty="No lessons yet" items={(data?.recent_lessons || []).map((l) => ({
            id: l.lesson_id,
            primary: l.title,
            secondary: l.is_published ? 'Live to Students' : 'Hidden / Draft',
            badge: l.review_status || 'APPROVED',
        }))}/>
        <FeedCard title="Recent Assessment Submissions" empty="No test submissions yet" items={(data?.recent_tests || []).map((a) => ({
            id: a.attempt_id,
            primary: `${a.student_name} • ${a.course_title}`,
            secondary: 'Completed Assessment',
            badge: `${Math.round(Number(a.score_pct || 0))}%`,
        }))}/>
        <FeedCard title="Recent Project Submissions" empty="No project submissions yet" items={(data?.recent_projects || []).map((p) => ({
            id: p.proj_sub_id,
            primary: `${p.student_name} — ${p.project_title}`,
            secondary: p.score != null ? `Score: ${p.score}/100` : 'Awaiting Mentor Review',
            badge: p.status,
        }))}/>
        <FeedCard title="Recent Reports & Complaints" empty="No reports filed" items={(data?.recent_reports || []).map((r) => ({
            id: r.report_id,
            primary: r.subject,
            secondary: `${r.reporter_name} • ${r.category}`,
            badge: r.status,
        }))}/>
      </div>
    </div>);
};

const FeedCard = ({ title, empty, items, }) => (<div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm">
    <h3 className="text-sm font-bold text-slate-900 dark:text-white mb-3">{title}</h3>
    {items.length === 0 ? (<p className="text-xs text-slate-400 py-6 text-center">{empty}</p>) : (<div className="space-y-2 max-h-56 overflow-y-auto pr-1">
        {items.map((it) => (<div key={it.id} className="flex items-center justify-between gap-2 p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/50 text-xs">
            <div className="min-w-0">
              <p className="font-semibold text-slate-900 dark:text-white truncate">{it.primary}</p>
              <p className="text-slate-500 truncate">{it.secondary}</p>
            </div>
            <span className="shrink-0 px-2 py-0.5 rounded-md bg-blue-100 dark:bg-blue-950/60 text-blue-700 dark:text-blue-300 font-bold text-[10px]">
              {it.badge}
            </span>
          </div>))}
      </div>)}
  </div>);

