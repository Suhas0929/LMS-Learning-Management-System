# 🚀 LMS – Learning Management System

An enterprise-grade, gamified, completely free **Learning Management System & Practical Developer Training Platform** built with React.js, Django REST Framework, Scikit-learn, and Oracle Database.

**LMS** helps students start from zero knowledge and progress to industry-ready engineering skills through structured theory courses, interactive coding playgrounds, randomized assessments, real-world projects, AI-powered learning roadmaps, coding competitions, peer code reviews, and verifiable digital certificates.

---

## 📌 Project Overview

Self-paced technical learning often feels fragmented and lacks structure, hands-on practice, and motivation. **LMS – Learning Management System** unifies everything into a completely free, gamified SaaS platform—with zero paid subscriptions or paywalls.

Learners can explore courses from beginner to advanced levels, study complete theory notes with code examples and expected outputs, practice directly inside an isolated multi-language Monaco IDE, build real-world portfolio projects, compete on global leaderboards, maintain daily learning streaks, and prepare for technical interviews.

---

## ✨ Key Features

### 👤 Authentication & User Management
- Secure student registration with unique `LMS-YYYY-NNNNN` student ID generation.
- Login via Student ID, Email, or Mobile Number with **Remember Me** support.
- Email OTP verification, Forgot/Reset Password flow, and optional Google OAuth 2.0 login.
- `bcrypt` (cost 12) password/OTP hashing and JWT session management.
- Customizable LinkedIn/LeetCode-style developer showcase profiles with strict privacy controls.

### 📚 Course Management & Structured Theory Learning
- Free courses across Beginner, Intermediate, Advanced, and Industry-Ready tracks (including **SQL & Database Development – Zero to Hero** and **Python Programming**).
- Search, category/difficulty filters, wishlists, bookmarks, and up to 5 active ongoing courses.
- Three-column lesson workspace with definitions, detailed explanations, syntax, code examples, expected outputs, YouTube embeds, PDF notes downloads, practice exercises, and topic interview Q&A.
- Only QA-approved and published lessons appear to students.

### 🧠 Smart Learning System (AI & ML)
- **AI-Based Learning Roadmap**: Personalized step-by-step career roadmaps and initial skill diagnostics.
- **Skill Gap Analyzer**: Compares student skills against target job-role benchmarks.
- **Adaptive Learning Difficulty**: Automatically adjusts practice difficulty based on topic accuracy.
- **Smart Revision System**: Spaced-repetition flashcards and mistake tracking for targeted revision.

### 💻 Practical Developer Training
- **Built-in Coding Playground**: Monaco Editor supporting Python, JavaScript, Java, C, C++, read-only Oracle SQL, and sandboxed HTML/CSS live preview with automated test cases.
- **Real-World Project Lab**: Industry-inspired projects with milestones, GitHub submission tracking, rubric evaluation, and portfolio integration.
- **Peer Code Review**: Public peer pool, friend reviews, or private assigned code reviews with line-level feedback.
- **Technical Interview Simulator**: Role-based, timed mock interviews with evaluation reports.

### 🏆 Gamification, Competitions & Social
- Server-verified XP points, student levels, daily learning streaks, achievement badges, and daily coding challenges.
- Interactive Monthly Activity Calendar, Circular Learning Efficiency analytics, and Global/Weekly Leaderboards.
- Timed coding/quiz/debugging competitions, randomized course tests, practical assignments, verifiable `reportlab` PDF certificates (`/verify-certificate`), friend connections, real-time WebSocket notifications, direct messaging, and study groups.

### 🛠️ Enterprise Admin Dashboard & RBAC
- Strictly server-verified **7-Role RBAC** backed by Oracle Database (`SUPER_ADMIN`, `COURSE_ADMIN`, `ASSESSMENT_ADMIN`, `COMPETITION_ADMIN`, `PROJECT_ADMIN`, `COMMUNITY_MOD`, `SUPPORT_ADMIN`).
- Command Center with 11 KPI cards, 6 Recharts analytics graphs, and 6 live activity feeds.
- Content Quality & Approval Queue (`LMS_LESSON_REVISIONS`), Student Dossiers & CSV exports, Question Bank & Assignment grading, Coding/Competition/Project oversight, Community Moderation, Certificate Revocation Audit, WebSocket Broadcast Center, 10 CSV-exportable Reports, and Admin Audit/Login Logs.

---

## 🧰 Technologies Used

| Category | Technologies |
| :--- | :--- |
| **Frontend** | React.js 18, JavaScript (JSX), Vite |
| **Styling & UI** | Tailwind CSS, Lucide React, Recharts, Light & Dark Themes |
| **Code Editor** | Monaco Editor (`@monaco-editor/react`) |
| **Backend** | Python, Django 6.1, Django REST Framework (DRF) |
| **Real-Time & Async** | Django Channels, Daphne (ASGI/WebSockets), Celery, Redis (with local fallback) |
| **Database** | Oracle Database (21c XE / 11g), Oracle SQL, Python `oracledb` |
| **Machine Learning** | Scikit-learn (`TfidfVectorizer`, `cosine_similarity`, `KMeans`), NumPy |
| **Security & Auth** | `PyJWT`, `bcrypt`, Scoped Rate Throttling, CSP & Security Headers |
| **Document Export** | ReportLab (Verifiable PDF Certificates & Lesson Notes) |

---

## 🏗️ Project Architecture

```text
Learning Management System/
├── .gitignore
├── README.md
│
├── backend/
│   ├── .env.example
│   ├── manage.py
│   ├── requirements.txt
│   ├── lms_backend/
│   │   ├── asgi.py
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   └── lms_api/
│       ├── auth_utils.py
│       ├── consumers.py
│       ├── gamification.py
│       ├── ml_engine.py
│       ├── oracle_db.py
│       ├── pdf_cert.py
│       ├── routing.py
│       ├── sandbox_runner.py
│       ├── security_utils.py
│       ├── tasks.py
│       ├── test_lms_core.py
│       ├── urls.py
│       ├── views_admin.py
│       ├── views_admin_ops.py
│       ├── views_assess.py
│       ├── views_auth.py
│       ├── views_compete.py
│       ├── views_courses.py
│       ├── views_devlab.py
│       ├── views_public.py
│       ├── views_smart.py
│       ├── views_social.py
│       ├── views_student.py
│       └── management/commands/
│           ├── init_lms_db.py
│           ├── seed_sql_zero_to_hero.py
│           ├── upgrade_admin_suite.py
│           ├── upgrade_courses_schema.py
│           └── upgrade_smart_lms.py
│
├── database/
│   ├── schema.sql
│   ├── seed.sql
│   ├── drop_schema.sql
│   └── migrate_k360_to_lms.sql
│
└── frontend/
    ├── index.html
    ├── package.json
    ├── tailwind.config.js
    ├── vite.config.js
    └── src/
        ├── App.jsx
        ├── main.jsx
        ├── components/
        │   ├── BrandLogo.jsx
        │   ├── GoogleLoginButton.jsx
        │   ├── PublicNavbar.jsx
        │   └── admin/
        │       ├── adminTypes.js
        │       ├── AdminOverviewTab.jsx
        │       ├── AdminCurriculumTabs.jsx
        │       ├── AdminStudentsAssessTab.jsx
        │       ├── AdminPracticeLabTabs.jsx
        │       └── AdminPlatformTabs.jsx
        ├── context/
        │   └── AuthContext.jsx
        ├── layouts/
        │   └── DashboardLayout.jsx
        ├── pages/
        │   ├── AdminDashboardPage.jsx
        │   ├── AuthPages.jsx
        │   ├── CodingPlaygroundPage.jsx
        │   ├── CompetitionsCertsPage.jsx
        │   ├── CourseDetailPage.jsx
        │   ├── CourseLearnPage.jsx
        │   ├── HomePage.jsx
        │   ├── InterviewSimulatorPage.jsx
        │   ├── MyLearningPage.jsx
        │   ├── PeerReviewPage.jsx
        │   ├── ProfileShowcasePage.jsx
        │   ├── ProjectsLabPage.jsx
        │   ├── PublicCoursesPage.jsx
        │   ├── PublicInfoPages.jsx
        │   ├── QuizzesAssignmentsPage.jsx
        │   ├── SmartLearningPage.jsx
        │   ├── SocialProfilePage.jsx
        │   └── StudentDashboardPage.jsx
        └── services/
            └── api.js
```

---

## ⚙️ Installation and Setup

Follow these steps to run **LMS** locally with Oracle Database.

### 1. Navigate to the Project Folder
```powershell
cd "Learning Management System"
```

### 2. Backend Setup (Python + Django + OracleDB)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `backend\.env.example` to `backend\.env` and configure your secrets and Oracle database connection:
```env
DJANGO_SECRET_KEY=<generate_a_strong_96_char_hex_secret>
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
FRONTEND_URL=http://localhost:5173

ORACLE_USER=lms_admin
ORACLE_PASSWORD=your_oracle_password
ORACLE_HOST=localhost
ORACLE_PORT=1522
ORACLE_SERVICE=xepdb1
ORACLE_CONNECT_STRING=localhost:1522/xepdb1
ORACLE_CLIENT_LIB_DIR=

JWT_SECRET=<generate_a_strong_96_char_hex_secret>
JWT_EXPIRES_HOURS=168
```
> **Note:** Never commit `.env`, database passwords, or secret keys to GitHub.

### 4. Initialize & Seed Oracle Database
```powershell
python manage.py init_lms_db
python manage.py upgrade_courses_schema
python manage.py upgrade_smart_lms
python manage.py upgrade_admin_suite
python manage.py seed_sql_zero_to_hero
```

### 5. Start the Backend Server
```powershell
python manage.py runserver 0.0.0.0:5000
```

### 6. Frontend Setup & Run (React + JavaScript JSX + Vite)
Open a second terminal:
```powershell
cd frontend
npm install
npm run dev
```
Open your browser and visit:
```text
http://localhost:5173/
```
*(Vite automatically proxies `/api/*` and `/ws/*` WebSockets to `http://127.0.0.1:5000`.)*

### Demo Credentials
- **Student**: `arjun@lms.edu` / `Student@123` (`LMS-2026-10001`)
- **Super Admin**: `admin@lms.edu` / `Admin@123` (`LMS-2026-00001`)

---

## 🧠 Recommendation & Smart Learning Approach

LMS combines statistical NLP and rule-based telemetry to personalize learning:
- **TF-IDF (`TfidfVectorizer`)**: Converts course titles, categories, difficulty, and skill tags into weighted feature vectors.
- **Cosine Similarity**: Ranks courses against each student's career goals, strengths, and skill gaps.
- **K-Means & Adaptive Scoring**: Adjusts assessment difficulty dynamically and schedules spaced-repetition revision flashcards based on topic error frequency.

---

## 🔮 Future Enhancements
- Docker Compose & CI/CD deployment pipeline for backend, frontend, and Oracle XE.
- External isolated container runner (Piston/Judge0) integration for untrusted multi-user workloads.
- Expanded course tracks with downloadable starter datasets and live mentor office hours.
- Automated resume PDF parsing and job-board skill alignment feeds.

---

## 🔐 Security Considerations
- **Secrets Management**: Fails fast when `DEBUG=False` if strong `DJANGO_SECRET_KEY` or `JWT_SECRET` values are missing; protected via [.gitignore](.gitignore).
- **Access Control & RBAC**: Fail-closed `IsAuthenticatedLMS` default permission, ownership-verified PDF certificate downloads, WebSocket group membership validation, and 7-role Oracle-backed Admin RBAC.
- **Password & OTP Security**: `bcrypt` cost-12 hashing for passwords and OTPs, strong password complexity validation, anti-enumeration responses, and scoped rate throttling on auth/OTP/sandbox endpoints.
- **XSS, Injection & Header Protection**: Server-side URL scheme sanitization (`http`/`https` only), frontend `safeHref` guards, CSV Excel formula neutralization, Python AST & read-only SQL sandbox checks, strict CORS origins, and CSP / `X-Frame-Options: DENY` / `nosniff` security headers.

---

## 🧪 Verification & Tests

```powershell
# Backend Django checks & security/RBAC/sandbox unit tests
cd backend
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe -m unittest lms_api.test_lms_core -v

# Frontend dependency audit & Vite JSX production build
cd ..\frontend
npm audit
npm run build
```

---

## 🎯 Project Objectives
- Keep high-quality technical education 100% free and accessible to every learner.
- Guide students from zero fundamentals to industry-ready engineering skills.
- Reinforce consistency through gamified streaks, XP, challenges, and competitions.
- Provide practical, hands-on training through built-in coding labs, projects, peer reviews, and mock interviews.

---

## 👨‍💻 Developer

**Suhas H.**  
GitHub: [@Suhas0929](https://github.com/Suhas0929)

---

## ⭐ Support

If you find this project useful, consider giving the repository a ⭐ on GitHub.

*LMS – Learning Management System — Learn. Practice. Achieve.*
