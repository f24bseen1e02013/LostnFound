import { useState } from 'react';
import { useAuth } from '../auth.jsx';
import { api } from '../api.js';
import { useRouter, Link } from '../router.jsx';
import { Field, Alert } from '../components/ui.jsx';

export function Login() {
  const { login } = useAuth(); const { navigate } = useRouter();
  const [f, setF] = useState({ username: '', password: '' }); const [err, setErr] = useState(''); const [busy, setBusy] = useState(false);
  async function submit(e) {
    e.preventDefault(); setErr(''); setBusy(true);
    try { await login(f.username.trim(), f.password); navigate('/'); } catch (x) { setErr(x.status === 401 ? 'Wrong email/registration number or password.' : x.message); } finally { setBusy(false); }
  }
  return (
    <div className="row justify-content-center"><div className="col-md-6 col-lg-5">
      <h1 className="lf-page-title">Sign in</h1>
      <form className="card card-body" onSubmit={submit}>
        <Alert kind="danger">{err}</Alert>
        <Field label="Email or registration number" id="username"><input id="username" className="form-control" autoComplete="username" required value={f.username} onChange={(e) => setF({ ...f, username: e.target.value })} /></Field>
        <Field label="Password" id="password"><input id="password" type="password" className="form-control" autoComplete="current-password" required value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} /></Field>
        <button className="btn btn-primary" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
        <p className="mt-3 mb-0 small">No account? <Link to="/register">Register</Link></p>
      </form>
    </div></div>
  );
}

export function Register() {
  const { login } = useAuth(); const { navigate } = useRouter();
  const [f, setF] = useState({ full_name: '', email: '', registration_number: '', password: '' });
  const [errs, setErrs] = useState({}); const [top, setTop] = useState(''); const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  async function submit(e) {
    e.preventDefault(); setTop('');
    const v = {};
    if (f.full_name.trim().length < 2) v.full_name = 'Enter your full name.';
    if (!/^\S+@\S+\.\S+$/.test(f.email)) v.email = 'Enter a valid email address.';
    if (!/^[A-Za-z0-9][A-Za-z0-9\-/]{2,29}$/.test(f.registration_number)) v.registration_number = 'Use 3–30 letters, digits, - or /.';
    if (f.password.length < 8) v.password = 'Use at least 8 characters.';
    setErrs(v); if (Object.keys(v).length) return;
    setBusy(true);
    try { await api.register({ ...f, full_name: f.full_name.trim() }); await login(f.email, f.password); navigate('/'); }
    catch (x) { setTop(x.message); } finally { setBusy(false); }
  }
  const bad = (k) => (errs[k] ? 'is-invalid' : '');
  return (
    <div className="row justify-content-center"><div className="col-md-7 col-lg-6">
      <h1 className="lf-page-title">Create account</h1>
      <form className="card card-body" onSubmit={submit} noValidate>
        <Alert kind="danger">{top}</Alert>
        <Field label="Full name" id="full_name" error={errs.full_name}><input id="full_name" className={`form-control ${bad('full_name')}`} value={f.full_name} onChange={set('full_name')} autoComplete="name" /></Field>
        <Field label="Email" id="email" error={errs.email}><input id="email" type="email" className={`form-control ${bad('email')}`} value={f.email} onChange={set('email')} autoComplete="email" /></Field>
        <Field label="Registration number" id="registration_number" error={errs.registration_number} hint="For example F24BSEEN1E02013"><input id="registration_number" className={`form-control ${bad('registration_number')}`} value={f.registration_number} onChange={set('registration_number')} /></Field>
        <Field label="Password" id="password" error={errs.password} hint="At least 8 characters."><input id="password" type="password" className={`form-control ${bad('password')}`} value={f.password} onChange={set('password')} autoComplete="new-password" /></Field>
        <button className="btn btn-primary" disabled={busy}>{busy ? 'Creating…' : 'Create account'}</button>
        <p className="mt-3 mb-0 small">Already registered? <Link to="/login">Sign in</Link></p>
      </form>
    </div></div>
  );
}
