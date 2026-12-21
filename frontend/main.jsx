import React, { useState, useRef, useEffect, useLayoutEffect } from "react";
import { createRoot } from "react-dom/client";
import mount from "/assets/workspace.js";
import "./main.css";

const randomID = () =>
  Array.from(crypto.getRandomValues(new Uint8Array(32)), (x) =>
    x.toString(16).padStart(2, "0"),
  ).join("");
const token = sessionStorage.getItem("lens.session") || randomID();
sessionStorage.setItem("lens.session", token);
let auth = "";
const deviceKey = "resume-matcher.saved.1";
const pct = (n) => (100 * n).toFixed(1) + "%";
const level = ["No evidence", "Listed", "Applied", "Detailed example"];
const titles = {
  audit: "Experience & checks",
  simulate: "What if?",
  feedback: "Reviewer feedback",
  rerank: "Second look",
  duplicates: "Similar resumes",
  compare: "Explain differences",
};
async function post(path, body) {
  const res = await fetch("/api/" + path, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Workspace": token,
      ...(auth ? { Authorization: "Bearer " + auth } : {}),
    },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok)
    throw Object.assign(
      new Error(data.detail || "Unable to reach the workspace."),
      { status: res.status },
    );
  return data;
}

function Metric({ label, children }) {
  return (
    <div className="metric">
      <b>{children}</b>
      <span>{label}</span>
    </div>
  );
}
function Audit({ report: r }) {
  const max = Math.max(...r.roles.map((x) => x.end)),
    min = Math.min(...r.roles.map((x) => x.start)),
    width = 1 + max - min;
  const duration = (n) =>
    r.roles.length
      ? (Math.floor(n / 12) ? Math.floor(n / 12) + "y " : "") + (n % 12) + "m"
      : "—";
  return (
    <>
      <div className="stats">
        <Metric label="Time in listed jobs">{duration(r.months)}</Metric>
        <Metric label="Time using job skills">{duration(r.relevant)}</Metric>
        <Metric label="Overlapping months">{r.overlap}</Metric>
      </div>
      <p>
        Overlapping months count once. A role counts as relevant when a work
        example uses a selected skill. These estimates depend on the dates and
        wording in the resume.
      </p>
      <h3>Career timeline</h3>
      {!r.roles.length ? (
        <p>No clear work date ranges found. Check the resume manually.</p>
      ) : (
        r.roles.map((v, i) => (
          <section className="entry" key={i}>
            <strong>{v.title}</strong>
            <small>
              {v.range} · p. {v.page}
              {v.approx ? " · Approximate dates" : ""}
            </small>
            <div className="track">
              <div
                style={{
                  marginLeft: pct((v.start - min) / width),
                  width: pct(v.months / width),
                }}
              />
            </div>
            {v.skills.length > 0 && (
              <div className="tags">
                {v.skills.map((s) => (
                  <span key={s}>{s}</span>
                ))}
              </div>
            )}
            {v.responsibility && <blockquote>{v.responsibility}</blockquote>}
          </section>
        ))
      )}
      <h3>Check with the candidate</h3>
      {r.flags.length ? (
        r.flags.map((t, i) => (
          <div className="notice" key={i}>
            {t}
          </div>
        ))
      ) : (
        <p>
          No review prompts were triggered. Verify important claims
          independently.
        </p>
      )}
      <p>
        These prompts do not change the score. Formatting, scanned pages and overlapping
        jobs can explain unusual patterns.
      </p>
    </>
  );
}

function Scenario({ report: r, run, loading, result }) {
  const [text, setText] = useState("");
  const [last, setLast] = useState("");
  const show = result && last === text;
  const delta = show ? 100 * (result.scenario - result.original) : 0;
  return (
    <>
      <p>
        Try adding a work example to see how the match might change. This leaves
        the resume and ranking untouched.
      </p>
      {!!r.missing.length && (
        <>
          <h3>Skills without evidence</h3>
          <div className="tags">
            {r.missing.map((s) => (
              <span key={s}>{s}</span>
            ))}
          </div>
        </>
      )}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          setLast(text);
          run("simulate", { example: text });
        }}
      >
        <label htmlFor="scenario">Example to try</label>
        <textarea
          maxLength="900"
          id="scenario"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Example only — I deployed a Python service using Docker for 12 stores."
        />
        <button
          className="primary"
          disabled={loading || text.trim().length < 6}
        >
          Recalculate match
        </button>
      </form>
      {show && (
        <section aria-live="polite">
          <h3>
            {result.mode === "Hybrid"
              ? "What would change"
              : "Skill count only"}
          </h3>
          <div className="stats">
            <Metric label="Original">{pct(result.original)}</Metric>
            <Metric label="With example">{pct(result.scenario)}</Metric>
            <Metric label="Score points">
              {delta > 0 ? "+" : ""}
              {delta.toFixed(1)}
            </Metric>
          </div>
          {result.changes.map((c) => (
            <div className="line" key={c.skill}>
              <b>{c.skill}</b>
              <span>
                {level[c.before]} → {level[c.after]}
              </span>
            </div>
          ))}
          {!result.changes.length && (
            <p>The same skills were found. Wording may affect the match.</p>
          )}
        </section>
      )}
    </>
  );
}

function Feedback({ info, run, loading }) {
  const [id, setId] = useState("");
  const v = info.history.find((v) => v.id === id) || info.history[0];
  return (
    <>
      <p>
        How relevant is this resume to the selected requirements? Base your
        review on job evidence. You can change your choice at any time.
      </p>
      <div className="actions">
        {["Relevant", "Not relevant", "Needs further review"].map((label) => (
          <button
            key={label}
            disabled={loading}
            aria-pressed={info.label === label}
            onClick={() => run("label", { label })}
          >
            {label}
          </button>
        ))}
      </div>
      <p aria-live="polite">
        {info.label && (
          <>
            Saved as <strong>{info.label}</strong> ·{" "}
          </>
        )}
        {info.count} reviewed · {info.deferred} to check later
      </p>
      <details className="feedbackPreview">
        <summary>Preview your team's preferences</summary>
        <p>
          After 20 clear decisions across at least two jobs, you can try a
          separate match based on your feedback. Include both relevant
          and unrelated resumes. Your current rankings stay the same. Past
          choices can carry bias.
        </p>
        <button
          disabled={loading || info.count < 20}
          className="primary"
          onClick={() => {
            setId("");
            run("train");
          }}
        >
          Create preview
        </button>
        {info.note && <p>{info.note}</p>}
        {v && (
          <>
            <label htmlFor="versions">Saved previews</label>
            <select
              id="versions"
              value={v.id}
              onChange={(e) => setId(e.target.value)}
            >
              {info.history.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.date} · {v.id.slice(-6)}
                </option>
              ))}
            </select>
            <p>
              Preview for this resume · <b>{pct(v.preview)}</b>
            </p>
          </>
        )}
      </details>
      <hr />
      <p>
        Your feedback, coded IDs, skill counts and saved previews are kept for
        up to {info.days} days. Deleting a saved screening will not delete these
        records.
      </p>
      <button
        disabled={loading}
        onClick={() => {
          if (
            confirm(
              "Delete all feedback and versions for this browser workspace?",
            )
          )
            run("erase");
        }}
      >
        Delete my feedback and versions
      </button>
    </>
  );
}
function Rerank({ rows }) {
  return (
    <>
      <p>
        See how the top {rows.length} change when we give more weight to work
        examples that fit the job. Your saved ranking stays the same.
      </p>
      {rows.map((v, i) => (
        <section className="entry" key={v.rank}>
          <div className="line">
            <b>
              № {i + 1} · {v.name}
            </b>
            <strong>{pct(v.preview)}</strong>
          </div>
          <small>
            Original position {v.rank} · {pct(v.score)} ·{" "}
            {v.rank === i + 1
              ? "No change"
              : v.rank > i + 1
                ? "Up " + (v.rank - i - 1)
                : "Down " + (i + 1 - v.rank)}
          </small>
          {v.example && <blockquote>{v.example}</blockquote>}
        </section>
      ))}
    </>
  );
}
function Comparison({ data }) {
  return (
    <>
      <p>
        Compare the evidence behind each match. These differences describe the
        resumes. They do not establish which candidate would perform better.
      </p>
      {data.candidates.map((c) => (
        <div className="line" key={c.name}>
          <b>{c.name}</b>
          <span>
            {pct(c.score)} · {c.applied} applied · {c.covered} found
          </span>
        </div>
      ))}
      {!data.differences.length && (
        <p>
          All skill levels match. Context and example wording can still affect
          the score.
        </p>
      )}
      {data.differences.map((d) => (
        <section key={d.skill}>
          <h3>{d.skill}</h3>
          {d.levels.map((n, i) => (
            <div className="entry" key={i}>
              <b>{data.candidates[i].name}</b> · {level[n]}
              {d.quotes[i] && <blockquote>{d.quotes[i]}</blockquote>}
            </div>
          ))}
        </section>
      ))}
    </>
  );
}
function Review({ kind, data, close, connect }) {
  const ref = useRef();
  const [loading, busy] = useState(false),
    [error, fail] = useState(""),
    [report, set] = useState(null),
    [result, save] = useState(null);
  const needs = kind === "feedback" && (!data.connected || data.demo);
  async function run(action, extra = {}) {
    busy(true);
    fail("");
    try {
      const value = await post("review", {
        action,
        id: data.selected,
        revision: data.revision,
        ...extra,
      });
      if (action === "simulate") save(value);
      else set(value);
    } catch (e) {
      fail(e.message);
    } finally {
      busy(false);
    }
  }
  useEffect(() => {
    ref.current.showModal();
  }, []);
  useEffect(() => {
    if (!needs) run(kind === "simulate" ? "audit" : kind);
  }, [needs]);
  const person = data.bundle.rows.find((r) => r.id === data.selected);
  return (
    <dialog
      className="lens"
      ref={ref}
      aria-labelledby="toolTitle"
      onCancel={close}
    >
      <header>
        <div>
          <small>
            {["audit", "feedback", "simulate"].includes(kind)
              ? person?.name
              : "HireLens · Candidate ranking"}
          </small>
          <h2 id="toolTitle">{titles[kind]}</h2>
        </div>
        <button onClick={close} aria-label="Close review">
          ✕
        </button>
      </header>
      <article>
        {needs &&
          (data.demo ? (
            <p>You can save feedback once you upload your own resumes.</p>
          ) : (
            <>
              <p>
                Connect this browser to save encrypted feedback for your
                workspace. Only use this option on a private device.
              </p>
              <button className="primary" onClick={connect}>
                Connect this browser
              </button>
            </>
          ))}
        {report && kind === "audit" && <Audit report={report} />}
        {report && kind === "simulate" && (
          <Scenario {...{ report, run, loading, result }} />
        )}
        {report && kind === "feedback" && (
          <Feedback info={report} {...{ run, loading }} />
        )}
        {report && kind === "rerank" && <Rerank rows={report} />}
        {report && kind === "compare" && <Comparison data={report} />}
        {report && kind === "duplicates" && (
          <>
            <p>
              These resumes share many of the same phrases. This can happen when
              people use the same template. Check both originals before
              deciding. Everyone stays in the ranking.
            </p>
            {report.pairs.map((v, i) => (
              <div className="line" key={i}>
                <div>
                  {v.left}
                  <small>{v.right}</small>
                </div>
                <strong>{pct(v.similarity)}</strong>
              </div>
            ))}
            {!report.pairs.length && (
              <p>No similar pairs found. Very short documents may be missed.</p>
            )}
            {report.truncated && <p>Showing the first 100 matches.</p>}
          </>
        )}
        {loading && (
          <div role="status">
            <progress />
            {kind === "rerank"
              ? "Reading work examples together with the job. The first download can take a few minutes."
              : "Working…"}
          </div>
        )}
        {error && (
          <p role="alert" className="notice">
            {error}
          </p>
        )}
      </article>
    </dialog>
  );
}

function App() {
  const host = useRef(),
    prev = useRef(),
    [data, set] = useState(),
    [tool, open] = useState(""),
    [error, fail] = useState(""),
    [locked, lock] = useState(false);
  async function send(command) {
    try {
      const d = await post("session", command);
      lock(false);
      fail("");
      set(d);
    } catch (e) {
      lock(e.status === 401);
      fail(e.message);
    }
  }
  function init() {
    let code = "";
    try {
      code = localStorage.getItem(deviceKey);
    } catch {}
    send({ action: "init", code });
  }
  useEffect(init, []);
  useLayoutEffect(() => {
    if (!data) return;
    const el = host.current,
      root = el.shadowRoot || el.attachShadow({ mode: "open" });
    if (!root.firstChild)
      root.innerHTML =
        '<link rel="stylesheet" href="/assets/workspace.css"><div id="studio"></div>';
    mount({
      parentElement: root,
      data,
      onReview: open,
      setTriggerValue: (_, cmd) => send(cmd),
    });
    if (prev.current !== data.page) window.scrollTo(0, 0);
    prev.current = data.page;
  }, [data]);
  function connect() {
    try {
      let code = localStorage.getItem(deviceKey);
      if (!code || !/^[0-9a-f]{64}$/.test(code)) {
        code = randomID();
        localStorage.setItem(deviceKey, code);
      }
      send({ action: "connect", code, eid: randomID() });
    } catch {
      alert("Allow local storage on a private device first.");
    }
  }
  return (
    <>
      <div ref={host} />
      {tool && (
        <Review
          kind={tool}
          data={data}
          close={() => open("")}
          connect={connect}
        />
      )}
      {!data && !error && <div className="start">Opening HireLens…</div>}
      {error && (
        <form
          className="login lens"
          onSubmit={(e) => {
            e.preventDefault();
            if (locked) auth = e.target.elements.token.value;
            init();
          }}
        >
          <h2>HireLens</h2>
          <p role="alert">{error}</p>
          {locked && (
            <input
              placeholder="Access key"
              type="password"
              name="token"
              aria-label="Access key"
              required
            />
          )}
          <button className="primary">
            {locked ? "Open workspace" : "Reconnect"}
          </button>
        </form>
      )}
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
