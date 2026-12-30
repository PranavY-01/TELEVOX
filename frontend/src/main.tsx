import { createRoot } from "react-dom/client";
import { useState } from "react";
import {
  BrowserRouter,
  Link,
  Routes,
  Route,
  useParams,
  useSearchParams,
} from "react-router-dom";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
  useMutation,
} from "@tanstack/react-query";
import "./style.css";
type User = { login: string; csrf: string; role: string };
type Case = {
  id: string;
  rule: string;
  state: string;
  host: string;
  revision: number;
  priority: string;
  assessment: {
    reason: string;
    missing: string[];
    recommendation: string;
    authority: string;
    observed_impact: string;
    potential_impact: string;
    threat_confidence: string;
    evidence_completeness: string;
  };
};
type Detail = Case & {
  events: {
    id: string;
    occurred: string;
    upstream: string;
    payload: { address: string; actor: string; outcome: string };
  }[];
  history: { recorded: string; actor: string; message: string }[];
};
const client = new QueryClient({
  defaultOptions: { queries: { retry: false, refetchInterval: 10000 } },
});
async function call<T>(
  path: string,
  body?: unknown,
  user?: User,
  signal?: AbortSignal,
): Promise<T> {
  const r = await fetch("/api/v1/" + path, {
    signal,
    method: body ? (path.startsWith("incidents") ? "PATCH" : "POST") : "GET",
    headers: {
      "Content-Type": "application/json",
      "X-CSRF": user?.csrf || "",
      "Idempotency-Key": crypto.randomUUID(),
    },
    body: JSON.stringify(body),
  });
  if (r.status === 401 && path !== "auth/me" && path !== "auth/login")
    location.reload();
  if (!r.ok)
    throw Error(
      r.status === 401
        ? "Sign in required"
        : r.status === 409
          ? "Case changed. Refresh before recording."
          : "Request failed · " + r.status,
    );
  return r.json();
}
function App() {
  const me = useQuery({
    queryKey: ["me"],
    queryFn: ({ signal }) =>
      call<User>("auth/me", undefined, undefined, signal),
  });
  const login = useMutation({
    mutationFn: (form: FormData) =>
      call("auth/login", Object.fromEntries(form)),
    onSuccess: () => me.refetch(),
  });
  if (me.isPending) return <p>Connecting…</p>;
  if (!me.data || me.error)
    return (
      <main className="login">
        <small>TELEVOX / LOCAL REPLAY</small>
        <h1>Operator sign in</h1>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            login.mutate(new FormData(e.currentTarget));
          }}
        >
          <label>
            Username
            <input name="login" required />
          </label>
          <label>
            Password
            <input type="password" name="password" required />
          </label>
          <button disabled={login.isPending}>Sign in</button>
          <p role="alert">{login.error?.message || me.error?.message}</p>
        </form>
      </main>
    );
  const user = me.data;
  return (
    <>
      <header>
        <strong>◈ TELEVOX</strong>
        <span>Replay · Enforcement off</span>
        <button
          onClick={() =>
            call("auth/logout", {}, user).finally(() => location.reload())
          }
        >
          Sign out
        </button>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<Queue />} />
          <Route
            path="/case/:id"
            element={<Workspace key={location.pathname} user={user} />}
          />
        </Routes>
      </main>
    </>
  );
}
export function Queue() {
  const [params, set] = useSearchParams();
  const host = params.get("host") || "";
  const q = useQuery({
    queryKey: ["queue"],
    queryFn: ({ signal }) =>
      call<Case[]>("incidents", undefined, undefined, signal),
  });
  if (q.isPending) return <p>Loading cases…</p>;
  if (q.error) return <p role="alert">Queue unavailable · {q.error.message}</p>;
  const list = q.data.filter((x) => !host || x.host === host);
  return (
    <>
      <small>OPERATIONS / INCIDENTS</small>
      <h1>Investigation queue</h1>
      <section>
        <label>
          Source{" "}
          <select value={host} onChange={(e) => set({ host: e.target.value })}>
            <option value="">All hosts</option>
            <option>jump01</option>
            <option>noc01</option>
          </select>
        </label>
        <span>
          Updated {new Date(q.dataUpdatedAt).toISOString().slice(11, 19)} UTC
        </span>
      </section>
      {list.map((x) => (
        <Link className="row" key={x.id} to={"/case/" + x.id + "?" + params}>
          <b>{x.priority}</b>
          <strong>{x.rule}</strong>
          <code>{x.host}</code>
          <span>{x.state} ›</span>
        </Link>
      ))}
      {!list.length && <p>No matching cases</p>}
    </>
  );
}
function Workspace({ user }: { user: User }) {
  const path = "incidents/" + useParams().id;
  const q = useQuery({
    queryKey: [path],
    queryFn: ({ signal }) => call<Detail>(path, undefined, undefined, signal),
  });
  const [revision, set] = useState<number>();
  const save = useMutation({
    mutationFn: (body: unknown) => call(path, body, user),
    onSuccess: () => {
      set(undefined);
      return q.refetch();
    },
  });
  if (q.isPending) return <p>Loading evidence…</p>;
  if (q.error) return <p role="alert">{q.error.message}</p>;
  const x = q.data,
    a = x.assessment;
  return (
    <>
      <Link to={"/" + location.search}>‹ All incidents</Link>
      <h1>{x.rule}</h1>
      <section>
        <b>{x.priority}</b>
        <code>{x.host}</code>
        {x.state} · v{x.revision}
      </section>
      <div className="grid">
        <article>
          <h2>Evidence timeline</h2>
          <p>{a.reason}</p>
          {x.events.map((e) => (
            <div className="fact" key={e.id}>
              <code>
                {e.occurred.slice(0, 19)} UTC · {e.upstream}
              </code>
              <p>
                {e.payload.actor} · {e.payload.address} · {e.payload.outcome}
              </p>
            </div>
          ))}
          <h2>Decision history</h2>
          {x.history.map((h, i) => (
            <p key={i}>
              {h.recorded} · {h.actor} — {h.message}
            </p>
          ))}
        </article>
        <article>
          <h2>Assessment</h2>
          {Object.entries(a)
            .filter(([k]) => !["reason", "missing"].includes(k))
            .map(([k, v]) => (
              <section key={k}>
                {k.replaceAll("_", " ")}
                <strong>{v}</strong>
              </section>
            ))}
          <p>Missing · {a.missing.join(", ")}</p>
          {user.role === "analyst" && x.state !== "resolved" && (
            <form
              onChange={() => set(revision ?? x.revision)}
              onSubmit={(e) => {
                e.preventDefault();
                save.mutate({
                  ...Object.fromEntries(new FormData(e.currentTarget)),
                  revision: revision ?? x.revision,
                });
              }}
            >
              <label>
                Disposition
                <select name="state">
                  <option>investigating</option>
                  <option>monitoring</option>
                  <option>resolved</option>
                </select>
              </label>
              <label>
                Reason
                <textarea
                  required
                  minLength={5}
                  maxLength={500}
                  name="reason"
                />
              </label>
              <button disabled={save.isPending}>Record decision</button>
              <p role="status">
                {save.error?.message ||
                  (save.isSuccess ? "Decision recorded" : "")}
              </p>
            </form>
          )}
        </article>
      </div>
    </>
  );
}
if (document.getElementById("root"))
  createRoot(document.getElementById("root")!).render(
    <QueryClientProvider client={client}>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </QueryClientProvider>,
  );
