// The page and the review sheet share one Streamlit session. No HTTP server,
// external widget, CDN, or session token is needed by this client.
import React from "react";
import { createRoot } from "react-dom/client";
import Review from "./Review.jsx";
import css from "./main.css";

function createBridge(el) {
  const shadow = el.attachShadow({ mode: "open" });
  const style = document.createElement("style");
  style.textContent =
    css +
    "\n:host { color-scheme: dark; font: 15px/1.55 'Segoe UI',system-ui,sans-serif; } .lens { font: inherit; overscroll-behavior: contain; }";
  const mount = document.createElement("div");
  shadow.append(style, mount);
  const root = createRoot(mount);
  const bridge = { kind: "", pending: null };
  function close() {
    bridge.kind = "";
    root.render(null);
    bridge.pending?.reject(new Error("Review closed."));
    bridge.pending = null;
  }
  function post(path, request) {
    return new Promise((resolve, reject) => {
      if (bridge.pending || path !== "review") {
        reject(new Error("Please wait for the current review."));
        return;
      }
      const eid = crypto.randomUUID();
      bridge.pending = { eid, resolve, reject };
      bridge.send("command", { action: "review", eid, request });
    });
  }
  function render() {
    if (!bridge.kind) return;
    root.render(
      <Review
        key={bridge.kind}
        kind={bridge.kind}
        data={bridge.data}
        close={close}
        post={post}
        connect={bridge.connect}
      />,
    );
  }
  bridge.update = (data, send, connect) => {
    if (
      bridge.data &&
      ["session", "page", "selected"].some((k) => bridge.data[k] !== data[k])
    )
      close();
    Object.assign(bridge, { data, send, connect });
    const reply = data.reviewReply;
    if (bridge.pending && reply?.eid === bridge.pending.eid) {
      const { resolve, reject } = bridge.pending;
      bridge.pending = null;
      if (reply.error) reject(new Error(reply.error));
      else resolve(reply.value);
    }
    render();
  };
  bridge.open = (kind) => {
    bridge.kind = kind;
    render();
  };
  return bridge;
}

// Keep the dialog and any in-progress edits alive across Streamlit reruns.
// Scope the bridge to this widget, never to a global user or workspace.
export function attach(parent, data, send, connect) {
  const el = parent.querySelector("#reviewMount");
  const bridge = (el.hireLens ??= createBridge(el));
  bridge.update(data, send, connect);
  return bridge.open;
}
