import { Link } from "react-router";
import { ErrorText, Field } from "../components/ui";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { readForm, useAction } from "../lib/hooks";

export function SignIn() {
  const { signIn } = useAuth();
  const { busy, error, run } = useAction();
  return (
    <AuthPage title="Sign in">
      <form className="stack" onSubmit={(event) => {
        const { email = "", password = "" } = readForm(event);
        run(() => signIn(email, password));
      }}>
        <Field label="Email"><input name="email" type="email" autoComplete="username" required /></Field>
        <Field label="Password">
          <input name="password" type="password" autoComplete="current-password" required />
        </Field>
        <ErrorText>{error}</ErrorText>
        <button disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
      </form>
      <p>New student? <Link to="/register">Create an account</Link></p>
    </AuthPage>
  );
}

export function Register() {
  const { signIn } = useAuth();
  const { busy, error, run } = useAction();
  return (
    <AuthPage title="Create a student account">
      <form className="stack" onSubmit={(event) => {
        const form = readForm(event);
        run(async () => {
          await api.post("/auth/register", form);
          await signIn(form.email ?? "", form.password ?? "");
        });
      }}>
        <Field label="Full name"><input name="full_name" autoComplete="name" minLength={2} required /></Field>
        <Field label="Student ID">
          <input name="student_no" inputMode="numeric" pattern="[0-9]{4,10}" title="4 to 10 digits" required />
        </Field>
        <Field label="Program"><input name="program" defaultValue="BS Computer Science" required /></Field>
        <Field label="Email"><input name="email" type="email" autoComplete="username" required /></Field>
        <Field label="Password" hint="At least 10 characters.">
          <input name="password" type="password" autoComplete="new-password" minLength={10} required />
        </Field>
        <ErrorText>{error}</ErrorText>
        <button disabled={busy}>{busy ? "Creating account…" : "Create account"}</button>
      </form>
      <p>Already registered? <Link to="/">Sign in</Link></p>
    </AuthPage>
  );
}

function AuthPage({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="auth">
      <title>{`${title} | FYP Desk`}</title>
      <aside>
        <span className="brand"><img src="/icon.svg" alt="" width="32" height="32" />FYP Desk</span>
        <p className="pitch">One official record of every final year project, from group to final marks.</p>
      </aside>
      <main>
        <h1>{title}</h1>
        {children}
      </main>
    </div>
  );
}
