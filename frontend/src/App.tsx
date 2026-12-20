import { useEffect } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuthStore } from './stores/auth'
import { Loading } from './components/ui'
import { AppShell } from './layouts/AppShell'
import { AuthPage, LandingPage, OnboardingPage } from './pages/public'
import { AchievementsPage, AnalyticsPage, ConversationPage, CoursesPage, DashboardPage, KnowledgeGraphPage, LessonPage, MistakesPage, PracticePage, PronunciationPage, RevisionPage, SettingsPage } from './pages/app-pages'
import { TutorPage } from './pages/tutor'
import { PasswordResetPage } from './pages/password-reset'

function Protected({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuthStore()
  if (loading) return <main className="boot"><Loading /></main>
  return user ? <>{children}</> : <Navigate to="/login" replace />
}

function OnboardingGuard() {
  const user = useAuthStore((state) => state.user)
  return user?.onboarding_complete ? <Navigate to="/app" replace /> : <OnboardingPage />
}

function AppRoutes() {
  const { load } = useAuthStore()
  useEffect(() => { void load() }, [load])
  return <Routes>
    <Route path="/" element={<LandingPage />} />
    <Route path="/login" element={<AuthPage mode="login" />} />
    <Route path="/register" element={<AuthPage mode="register" />} />
    <Route path="/reset-password" element={<PasswordResetPage />} />
    <Route path="/onboarding" element={<Protected><OnboardingGuard /></Protected>} />
    <Route path="/app" element={<Protected><AppShell /></Protected>}>
      <Route index element={<DashboardPage />} />
      <Route path="path" element={<CoursesPage detailed />} />
      <Route path="courses" element={<CoursesPage />} />
      <Route path="lesson/:lessonId" element={<LessonPage />} />
      <Route path="practice" element={<PracticePage />} />
      <Route path="pronunciation" element={<PronunciationPage />} />
      <Route path="conversation" element={<ConversationPage />} />
      <Route path="tutor" element={<TutorPage />} />
      <Route path="mistakes" element={<MistakesPage />} />
      <Route path="graph" element={<KnowledgeGraphPage />} />
      <Route path="revision" element={<RevisionPage />} />
      <Route path="analytics" element={<AnalyticsPage />} />
      <Route path="achievements" element={<AchievementsPage />} />
      <Route path="settings" element={<SettingsPage />} />
    </Route>
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes>
}

export function App() { return <AppRoutes /> }
