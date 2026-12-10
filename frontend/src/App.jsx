import { useEffect } from 'react';
import { useAuth } from './auth.jsx';
import { useRouter, match } from './router.jsx';
import Layout from './components/Layout.jsx';
import { Loading, Alert } from './components/ui.jsx';
import { Login, Register } from './pages/Auth.jsx';
import Browse from './pages/Browse.jsx';
import { NewReport, EditReport, ReportDetail } from './pages/Reports.jsx';
import { Dashboard, MyClaims, Notifications, Feedback } from './pages/Student.jsx';
import Appearance from './pages/Appearance.jsx';
import { AdminShell, AdminOverview, AdminClaims, AdminReports, AdminUsers, AdminFeedback, AdminActivity } from './pages/Admin.jsx';

const PUBLIC = ['/login', '/register', '/appearance'];

export default function App() {
  const { user, loading, isAdmin } = useAuth();
  const { path, navigate } = useRouter();
  const needsLogin = !user && !PUBLIC.includes(path);
  useEffect(() => { if (!loading && needsLogin) navigate('/login'); }, [loading, needsLogin, navigate]);
  useEffect(() => { if (user && (path === '/login' || path === '/register')) navigate('/'); }, [user, path, navigate]);
  if (loading) return <Layout><Loading /></Layout>;
  if (needsLogin) return <Layout><Loading /></Layout>;

  let page = null, m;
  if (path === '/') page = <Browse />;
  else if (path === '/login') page = <Login />;
  else if (path === '/register') page = <Register />;
  else if (path === '/appearance') page = <Appearance />;
  else if (path === '/reports/new') page = <NewReport />;
  else if ((m = match('/reports/:id/edit', path))) page = <EditReport id={m.id} />;
  else if ((m = match('/reports/:id', path))) page = <ReportDetail id={m.id} />;
  else if (path === '/dashboard') page = <Dashboard />;
  else if (path === '/claims') page = <MyClaims />;
  else if (path === '/notifications') page = <Notifications />;
  else if (path === '/feedback') page = <Feedback />;
  else if (path.startsWith('/admin')) {
    const sub = { '/admin': AdminOverview, '/admin/claims': AdminClaims, '/admin/reports': AdminReports, '/admin/users': AdminUsers, '/admin/feedback': AdminFeedback, '/admin/activity': AdminActivity }[path];
    page = !isAdmin ? <Alert kind="warning">Administrators only.</Alert> : sub ? <AdminShell>{(() => { const C = sub; return <C />; })()}</AdminShell> : null;
  }
  if (!page) page = <><h1>Page not found</h1><p><a href="#/">Go to browse</a></p></>;
  return <Layout>{page}</Layout>;
}
