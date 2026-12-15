import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { HomePage } from './pages/HomePage';
import { PublicCoursesPage } from './pages/PublicCoursesPage';
import { CourseDetailPage } from './pages/CourseDetailPage';
import { AboutPage, AnnouncementsPage, ContactPage, PublicLeaderboardPage, VerifyCertificatePage, } from './pages/PublicInfoPages';
import { ForgotPasswordPage, LoginPage, RegisterPage } from './pages/AuthPages';
import { StudentDashboardPage } from './pages/StudentDashboardPage';
import { MyLearningPage } from './pages/MyLearningPage';
import { CourseLearnPage } from './pages/CourseLearnPage';
import { AssignmentsPage, QuizzesPage } from './pages/QuizzesAssignmentsPage';
import { AchievementsPage, CareerGuidancePage, CertificationsPage, CompetitionsPage, } from './pages/CompetitionsCertsPage';
import { FriendsPage, SettingsPage } from './pages/SocialProfilePage';
import { PeerProfilePage, ProfilePage } from './pages/ProfileShowcasePage';
import { AdminDashboardPage } from './pages/AdminDashboardPage';
import { SmartLearningPage } from './pages/SmartLearningPage';
import { CodingPlaygroundPage } from './pages/CodingPlaygroundPage';
import { ProjectsLabPage } from './pages/ProjectsLabPage';
import { PeerReviewPage } from './pages/PeerReviewPage';
import { InterviewSimulatorPage } from './pages/InterviewSimulatorPage';

const ProtectedRoute = ({ children }) => {
    const { user, loading } = useAuth();
    if (loading)
        return <div className="p-10 text-center text-sm">Loading LMS session...</div>;
    if (!user)
        return <Navigate to="/login" replace/>;
    return <>{children}</>;
};

const AdminRoute = ({ children }) => {
    const { user, loading } = useAuth();
    if (loading)
        return <div className="p-10 text-center text-sm">Verifying Admin access...</div>;
    if (!user)
        return <Navigate to="/login" replace/>;
    if (user.role !== 'ADMIN')
        return <Navigate to="/dashboard" replace/>;
    return <>{children}</>;
};

export const App = () => {
    return (<AuthProvider>
      <BrowserRouter>
        <Routes>
          {/* Public Pages */}
          <Route path="/" element={<HomePage />}/>
          <Route path="/about" element={<AboutPage />}/>
          <Route path="/courses" element={<PublicCoursesPage />}/>
          <Route path="/courses/:courseKey" element={<CourseDetailPage />}/>
          <Route path="/announcements" element={<AnnouncementsPage />}/>
          <Route path="/contact" element={<ContactPage />}/>
          <Route path="/leaderboard" element={<PublicLeaderboardPage />}/>
          <Route path="/verify-certificate" element={<VerifyCertificatePage />}/>

          {/* Auth */}
          <Route path="/register" element={<RegisterPage />}/>
          <Route path="/login" element={<LoginPage />}/>
          <Route path="/forgot-password" element={<ForgotPasswordPage />}/>

          {/* Student Portal */}
          <Route path="/dashboard" element={<ProtectedRoute><StudentDashboardPage /></ProtectedRoute>}/>
          <Route path="/my-learning" element={<ProtectedRoute><MyLearningPage /></ProtectedRoute>}/>
          <Route path="/learn/:courseId" element={<ProtectedRoute><CourseLearnPage /></ProtectedRoute>}/>
          <Route path="/quizzes" element={<ProtectedRoute><QuizzesPage /></ProtectedRoute>}/>
          <Route path="/assignments" element={<ProtectedRoute><AssignmentsPage /></ProtectedRoute>}/>
          <Route path="/competitions" element={<ProtectedRoute><CompetitionsPage /></ProtectedRoute>}/>
          <Route path="/achievements" element={<ProtectedRoute><AchievementsPage /></ProtectedRoute>}/>
          <Route path="/certifications" element={<ProtectedRoute><CertificationsPage /></ProtectedRoute>}/>
          <Route path="/career" element={<ProtectedRoute><CareerGuidancePage /></ProtectedRoute>}/>
          <Route path="/smart-learning" element={<ProtectedRoute><SmartLearningPage /></ProtectedRoute>}/>
          <Route path="/playground" element={<ProtectedRoute><CodingPlaygroundPage /></ProtectedRoute>}/>
          <Route path="/projects" element={<ProtectedRoute><ProjectsLabPage /></ProtectedRoute>}/>
          <Route path="/peer-review" element={<ProtectedRoute><PeerReviewPage /></ProtectedRoute>}/>
          <Route path="/interviews" element={<ProtectedRoute><InterviewSimulatorPage /></ProtectedRoute>}/>
          <Route path="/friends" element={<ProtectedRoute><FriendsPage /></ProtectedRoute>}/>
          <Route path="/profile" element={<ProtectedRoute><ProfilePage /></ProtectedRoute>}/>
          <Route path="/u/:studentCode" element={<ProtectedRoute><PeerProfilePage /></ProtectedRoute>}/>
          <Route path="/settings" element={<ProtectedRoute><SettingsPage /></ProtectedRoute>}/>

          {/* Separate Admin Dashboard */}
          <Route path="/admin" element={<AdminRoute><AdminDashboardPage /></AdminRoute>}/>

          <Route path="*" element={<Navigate to="/" replace/>}/>
        </Routes>
      </BrowserRouter>
    </AuthProvider>);
};

export default App;

