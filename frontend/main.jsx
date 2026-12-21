import React, { useState, useRef, useEffect, useLayoutEffect } from "react";
import { createRoot } from "react-dom/client";
import mount from "/assets/workspace.js";
import "./main.css";
import Review from "./Review.jsx";

const randomID = () =>
  Array.from(crypto.getRandomValues(new Uint8Array(32)), (x) =>
    x.toString(16).padStart(2, "0"),
  ).join("");
const token = sessionStorage.getItem("lens.session") || randomID();
sessionStorage.setItem("lens.session", token);
let auth = "";
const deviceKey = "resume-matcher.saved.1";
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
          post={post}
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
