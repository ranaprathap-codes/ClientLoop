import { useEffect, useState, useRef } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  api,
  start,
  login,
  loginWithGitHub,
  logout,
  loadData,
} from "../services/api";
import { Workspace } from "../hooks/workspace";
import { Pending } from "../components/common";
import Shell, { Brand } from "../layouts/Shell";
import Router from "./router";
export default function App() {
  const [auth, setAuth] = useState(null),
    [data, setData] = useState(null),
    [error, fail] = useState(""),
    [busy, setBusy] = useState(false),
    [notice, note] = useState(""),
    [revision, tick] = useState(0);
  const navigate = useNavigate();
  const latestRequest = useRef(0);
  async function refresh(openWorkspace = false) {
    const request = ++latestRequest.current;
    try {
      const d = await loadData(openWorkspace);
      if (request !== latestRequest.current) return;
      setData(d);
      tick((x) => x + 1);
    } catch (error) {
      if (request === latestRequest.current) throw error;
    }
  }
  useEffect(() => {
    start()
      .then(async (state) => {
        setAuth(state);
        if (state.error) fail(state.error);
        if (state.authenticated) {
          if (state.returnPath) navigate(state.returnPath, { replace: true });
          await refresh(state.openWorkspace);
        }
      })
      .catch((e) => fail(e.message));
    const expire = () => {
      latestRequest.current++;
      setData(null);
      setAuth((x) => ({ ...x, authenticated: false }));
      fail("Your session expired. Sign in again.");
    };
    window.addEventListener("sessionExpired", expire);
    return () => window.removeEventListener("sessionExpired", expire);
  }, []);
  useEffect(() => {
    if (!notice) return;
    const id = setTimeout(() => note(""), 3500);
    return () => clearTimeout(id);
  }, [notice]);
  async function act(fn, message = "Saved") {
    if (busy) return;
    setBusy(true);
    fail("");
    note("");
    try {
      await fn();
      await refresh();
      note(message);
    } catch (e) {
      fail(e.message);
    } finally {
      setBusy(false);
    }
  }
  if (!auth && !error) return <Pending />;
  if (!auth?.authenticated)
    return (
      <main className="signin">
        <div>
          <Brand />
          <h1>Sign in</h1>
          {error && <p role="alert">{error}</p>}
          {auth?.githubSignup && (
            <p className="signin-hint">
              GitHub opens your workspace or creates one on your first visit.
            </p>
          )}
          {auth?.github && (
            <button
              disabled={busy}
              className="primary github-login"
              onClick={async () => {
                setBusy(true);
                fail("");
                try {
                  await loginWithGitHub();
                } catch (err) {
                  fail(err.message);
                  setBusy(false);
                }
              }}
            >
              Continue with GitHub
            </button>
          )}
          <Link to="/demo" className="btn demo-link">
            Explore demo
          </Link>
          <p className="demo-caption">Read-only sample · No sign-in required</p>
          {auth?.mode === "local" && (
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                setBusy(true);
                fail("");
                try {
                  await login(new FormData(e.currentTarget).get("password"));
                  setAuth({ ...auth, authenticated: true });
                  await refresh();
                } catch (err) {
                  fail(err.message);
                } finally {
                  setBusy(false);
                }
              }}
            >
              <label>
                Local demo password
                <input
                  name="password"
                  autoComplete="current-password"
                  type="password"
                  required
                />
              </label>
              <button disabled={busy} className={auth.github ? "" : "primary"}>
                Open workspace
              </button>
            </form>
          )}
        </div>
      </main>
    );
  if (!data)
    return (
      <div className="empty">
        <Pending error={error} />
        {error && <button onClick={logout}>Sign out</button>}
      </div>
    );
  return (
    <Workspace.Provider
      value={{
        ...data,
        runs: data["agent-runs"],
        act,
        api,
        refresh,
        busy,
        revision,
        navigate,
      }}
    >
      <Shell>
        <Router />
        {(error || notice) && (
          <button
            role={error ? "alert" : "status"}
            className="toast"
            onClick={() => {
              fail("");
              note("");
            }}
          >
            {error || notice}
          </button>
        )}
      </Shell>
    </Workspace.Provider>
  );
}
