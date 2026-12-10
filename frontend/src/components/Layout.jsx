import { useState } from 'react';
import { useAuth } from '../auth.jsx';
import { useRouter, Link } from '../router.jsx';
import { useAsync } from '../hooks.js';
import { api } from '../api.js';

function NavItem({ to, children, exact }) {
  const { path } = useRouter();
  const active = exact ? path === to : path === to || path.startsWith(to + '/');
  return <li className="nav-item"><Link to={to} className={`nav-link ${active ? 'active' : ''}`} aria-current={active ? 'page' : undefined}>{children}</Link></li>;
}

export default function Layout({ children }) {
  const { user, isAdmin, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const { path } = useRouter();
  const unread = useAsync(() => (user ? api.notifications({ unread_only: true, page_size: 1 }) : Promise.resolve(null)), [user?.id, path]);
  const count = unread.data?.unread ?? 0;
  return (
    <>
      <a className="lf-skip" href="#main" onClick={(e) => { e.preventDefault(); document.getElementById('main')?.focus(); }}>Skip to content</a>
      <header className="lf-navbar navbar navbar-expand-lg">
        <div className="container">
          <Link to="/" className="navbar-brand">Lost &amp; Found</Link>
          <button className="navbar-toggler" type="button" aria-label="Toggle navigation" aria-expanded={open} aria-controls="lf-nav" onClick={() => setOpen(!open)}><span className="navbar-toggler-icon" /></button>
          <nav className={`collapse navbar-collapse ${open ? 'show' : ''}`} id="lf-nav" aria-label="Main" onClick={() => setOpen(false)}>
            <ul className="navbar-nav me-auto">
              {user && <>
                <NavItem to="/" exact>Browse</NavItem>
                <NavItem to="/reports/new">Report item</NavItem>
                <NavItem to="/dashboard">My dashboard</NavItem>
                <NavItem to="/claims">My claims</NavItem>
                <NavItem to="/feedback">Feedback</NavItem>
                {isAdmin && <NavItem to="/admin">Admin</NavItem>}
              </>}
            </ul>
            <ul className="navbar-nav align-items-lg-center">
              {user && <NavItem to="/notifications">Notifications{count > 0 && <span className="lf-count" aria-label={`${count} unread`}>{count}</span>}</NavItem>}
              <NavItem to="/appearance">Appearance</NavItem>
              {user
                ? <li className="nav-item"><button className="btn btn-sm btn-secondary ms-lg-2 my-1" onClick={logout}>Sign out ({user.full_name.split(' ')[0]})</button></li>
                : <><NavItem to="/login">Sign in</NavItem><NavItem to="/register">Register</NavItem></>}
            </ul>
          </nav>
        </div>
      </header>
      <main id="main" tabIndex={-1} className="container lf-main">{children}</main>
      <footer className="lf-footer"><div className="container">Islamia University of Bahawalpur · Lost &amp; Found Portal</div></footer>
    </>
  );
}
