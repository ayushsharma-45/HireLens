const tip = (msg) => `<p class="fine">${msg}</p>`;
const panel = (title, body, tool = '') =>
  `<section class="panel studioPanel"><div class="row between wrap"><h2>${title}</h2>${tool}</div>${body}</section>`;
const strip = (ratio) =>
  `<div class="bar"><i style="width:${Math.max(0, Math.min(100, 100 * ratio))}%"></i></div>`;
function dashboard() {
  return `<div class="screenHead"><h1>${job || d.docCount ? 'Review your inputs' : 'New screening'}</h1><div class="trail">
    ${[
      ['Job skills', skills.length],
      ['Resumes', d.docCount],
      ['Review', batch ? d.batch : d.singleReady],
    ]
      .map(
        ([title, done], i) =>
          `<span class="${done ? 'checked' : ''}"><i>${done ? icon('check', 12) : '0' + (i + 1)}</i>${title}</span>`,
      )
      .join('')}</div></div>`;
}
function evidenceMark(e) {
  return e.denied
    ? badge('Stated gap', 'orange')
    : e.conflict
      ? badge('Conflicting text', 'orange')
      : e.intro
        ? badge('Basic knowledge', 'listed')
        : mark(e.level);
}
function sourcePanel() {
  const x = d.preview;
  return `<div class="shade"><section class="panel sourcePanel" role="dialog" aria-modal="true" aria-label="Resume source">
      <div class="row between"><h2>${h(x.skill)} · Page ${x.page}</h2>${button('cancelModal', 'Close', 'small', 'close')}</div>
      ${x.marked ? '' : tip('Exact text location unavailable. Check the source page.')}
      <img alt="Resume page ${x.page} with matching text highlighted when located" src="data:image/png;base64,${x.image}"></section></div>`;
}
const storageKey = 'resume-matcher.saved.1';
function runsView() {
  const saved = d.saved || [];
  const list = saved
    .map((r) => {
      const action = (verb, name) =>
        `<button data-saved="${verb}" data-run="${r.id}" class="btn small">${name}</button>`;
      return `<article class="runCard"><div class="row between wrap"><b>${h(r.title)}</b>${badge(r.state, r.state === 'complete' ? 'positive' : 'orange')}</div>
        ${strip(r.done / r.total)}
        <div class="row between wrap"><small>${fmt(r.done)} / ${fmt(r.total)} · Expires ${h(new Date(r.expires * 1000).toLocaleString())} ${r.coverage ? '· Skill count only' : ''}</small>
        <div class="row">${r.state === 'complete' ? action('open', 'Open ranking') : ['failed', 'stopped'].includes(r.state) ? action('resume', 'Resume') : action('cancel', 'Stop')}${action('delete', 'Delete')}</div></div></article>`;
    })
    .join('');
  return (
    heading('Saved screenings', badge('Kept for ' + d.retention + ' hours')) +
    `<div class="splitRail"><div>${panel(
      'Background screening',
      d.connected
        ? `<div class="fields"><input maxlength="72" type="text" id="runTitle" placeholder="Run name" aria-label="Run name" value="${h(job?.name || '')}">
        <small>${fmt(d.pool)} ranking resumes · ${skills.length} skills</small>
        ${d.pool && skills.length ? button('enqueue', 'Queue screening', 'primary', 'runs') : go('batch', 'Add job and resumes', 'small')}</div>`
        : tip(
            'Connect this browser to save and reopen runs. Anyone using this browser profile can access them. Clearing site data removes your key.',
          ) + button('connect', 'Connect this browser', 'primary', 'lock'),
    )}
        ${tip('Saved screenings include encrypted resume text, filenames, skills and results. Reopen any resume as text or attach the original PDF to see its layout.')}
        ${tip('Screening continues while the server is running, even if you close the tab.')}
        ${d.connected && !d.oidc ? button('disconnect', 'Forget this browser', 'link') : ''}
      </div>
      ${panel('Run history', list || `<div class="emptyRuns">${icon('runs', 32)}<p>${d.connected ? 'No saved runs yet.' : 'Connect to see your runs.'}</p></div>`, d.connected ? button('refresh', 'Refresh', 'small', 'reset') : '')}</div>`
  );
}
const resumeButton = (r, style = 'small') => {
  const action = 'View resume';
  return `<button class="btn resumeBtn ${style}" data-resume="${h(r.id)}" aria-label="${h(action + ' · ' + r.candidate)}">${icon('file', 15)}${h(action)}</button>`;
};
function showDialog(html, label, dismiss) {
  $('#overlay').innerHTML = `<dialog class="cvDialog" aria-label="${h(label)}">${html}</dialog>`;
  const dialog = $('dialog.cvDialog');
  dialog.oncancel = (e) => {
    e.preventDefault();
    if ($('#busy').hidden) dismiss();
  };
  dialog.showModal();
  return dialog;
}
function closeDialog() {
  $('dialog.cvDialog')?.close();
  $('#overlay').replaceChildren();
}
function restoreResumeFocus() {
  const el = all('[data-resume]').find((b) => b.dataset.resume === pipeline.returnTo && b.offsetWidth);
  el?.focus({ preventScroll: true });
  pipeline.returnTo = null;
}
function closeResume() {
  closeDialog();
  pipeline.viewer = null;
  send('closeResume');
}
async function loadResume(id, file) {
  if (!id) return;
  const key = fileKey(id);
  pipeline.returnTo = id;
  pipeline.viewer = { zoom: 100, text: false };
  let data = null;
  closeDialog();
  if (file) {
    wait('Opening the selected resume…');
    try {
      if (file.size > d.mb * 1048576) throw Error();
      data = await readFile(file);
      pipeline.recheck = { key, file };
    } catch {
      pipeline.files.delete(key);
    }
  }
  send('resume', { id, file: data });
}
function requestResume(id) {
  const person = rows.find((r) => r.id === id);
  if (!person) return;
  loadResume(id, person.word ? null : pipeline.files.get(fileKey(id)));
}
function openReader(x) {
  const view = (pipeline.viewer ??= { zoom: 100, text: false });
  const dialog = showDialog(
    `<div class="cvShell">
 <div class="cvHead"><div><div class="cvEyebrow">${icon('file', 15)}${h(x.candidate)}</div>
 <h2 title="${h(x.filename)}">${h(x.filename)}</h2></div>
 <button class="btn small" data-close-resume autofocus>${icon('close', 16)} Close</button></div>
 <div class="cvTools">
 <div class="row" ${x.word ? 'hidden' : ''}>
 <button class="btn cvStep previous" aria-label="Previous page" data-page-move="-1" ${x.number <= 1 ? 'disabled' : ''}>${icon('arrow', 16)}</button>
 <span class="cvPage">Page ${x.number} of ${x.total}</span>
 <button class="btn cvStep" aria-label="Next page" data-page-move="1" ${x.number >= x.total ? 'disabled' : ''}>${icon('arrow', 16)}</button></div>
 ${
   x.image
     ? `<div class="row zoomTools"><button class="btn cvStep" aria-label="Zoom out" data-zoom="-25">−</button>
 <button class="zoomFit" aria-label="Fit width" title="Fit width" data-zoom="0"></button>
 <button class="btn cvStep" aria-label="Zoom in" data-zoom="25">+</button></div>`
     : ''
 }
 ${
   x.image
     ? `<button class="btn link" data-toggle-text></button>`
     : x.word
       ? badge('DOCX')
       : d.demo
         ? badge('Sample text')
         : `<button class="btn link" data-attach-original>${icon('upload', 14)} Attach original PDF</button>
 <input type="file" hidden accept=".pdf,application/pdf" id="readerFile">`
 }
 </div>
 <div class="cvPaper" tabindex="0" aria-label="Resume content">
 ${x.image ? `<img src="data:image/png;base64,${x.image}" alt="Original resume, page ${x.number}">` : ''}
 <article><small>${x.word ? 'Word resume · Extracted text' : x.image ? 'Extracted text' : d.demo ? 'Fictional sample · Text only' : x.renderError ? 'Page preview unavailable · Extracted text' : 'Saved text · Attach the original PDF to see its layout.'}</small>
 <pre>${h(x.text || 'No selectable text on this page.')}</pre></article>
 </div></div>`,
    'Resume viewer',
    closeResume,
  );
  const content = dialog.querySelector('.cvPaper');
  function update() {
    if (!x.image) return;
    const image = content.querySelector('img');
    image.hidden = view.text;
    content.querySelector('article').hidden = !view.text;
    image.style.width = view.zoom + '%';
    dialog.querySelector('.zoomTools').hidden = view.text;
    dialog.querySelector('[data-zoom="0"]').textContent = view.zoom + '%';
    dialog.querySelector('[data-zoom="-25"]').disabled = view.zoom <= 100;
    dialog.querySelector('[data-zoom="25"]').disabled = view.zoom >= 300;
    dialog.querySelector('[data-toggle-text]').textContent = view.text ? 'View PDF' : 'Read text';
  }
  function turnPage(delta) {
    const number = x.number + delta;
    if (number < 1 || number > x.total || !$('#busy').hidden) return;
    closeDialog();
    send('resumePage', { id: x.id, number });
  }
  dialog.querySelector('[data-close-resume]').onclick = closeResume;
  dialog
    .querySelectorAll('[data-page-move]')
    .forEach((b) => (b.onclick = () => turnPage(+b.dataset.pageMove)));
  dialog.querySelectorAll('[data-zoom]').forEach(
    (b) =>
      (b.onclick = () => {
        view.zoom = +b.dataset.zoom ? Math.min(300, Math.max(100, view.zoom + +b.dataset.zoom)) : 100;
        update();
      }),
  );
  dialog.onkeydown = (e) => {
    if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
      if (view.zoom > 100 && !view.text) return;
      e.preventDefault();
      turnPage(e.key === 'ArrowRight' ? 1 : -1);
    }
  };
  const toggle = dialog.querySelector('[data-toggle-text]');
  if (toggle)
    toggle.onclick = () => {
      view.text = !view.text;
      update();
      content.scrollTo(0, 0);
    };
  const picker = dialog.querySelector('#readerFile');
  if (picker) {
    dialog.querySelector('[data-attach-original]').onclick = () => picker.click();
    picker.onchange = () => {
      if (picker.files[0]) loadResume(x.id, picker.files[0]);
    };
  }
  update();
}

function proofButton(e, i) {
  if (!e.page || d.demo) return '';
  return pipeline.files.has(fileKey(selected.id))
    ? `<button class="btn link source" data-source="${i}">${icon('file', 14)} View page</button>`
    : `<label class="btn link source">Attach PDF to view<input hidden type="file" accept=".pdf" data-reattach="${i}"></label>`;
}
async function showSource(i, file) {
  if (!file) return;
  if (file.size > d.mb * 1048576) return warn('This PDF is too large.');
  wait('Locating the passage…');
  try {
    const data = await readFile(file);
    pipeline.recheck = { key: fileKey(selected.id), file };
    send('source', { skill: +i, file: data });
  } catch (e) {
    pipeline.files.delete(fileKey(selected.id));
    $('#busy').hidden = true;
    $('#proofs').innerHTML = evidenceRows();
    warn('Please reattach the original PDF.');
  }
}
function dispatchStudio(t) {
  if (t.resume) {
    pipeline.proofFilter = evidenceFilter;
    requestResume(t.resume);
    return true;
  }
  if (t.focusSkill != null) {
    pipeline.jump = t.focusSkill;
    send('go', { dest: 'evidence', pick: t.person });
    return true;
  }
  if (['matrixMode', 'listMode', 'matrixOrder'].includes(t.action)) {
    if (t.action === 'matrixOrder') matrixOrder = matrixOrder === 'jd' ? 'rare' : 'jd';
    else matrixMode = t.action === 'matrixMode';
    $('[data-action=matrixMode]').classList.toggle('on', matrixMode);
    $('[data-action=listMode]').classList.toggle('on', !matrixMode);
    $('#ranktable').innerHTML = rankTable();
    return true;
  }
  if (t.source != null) {
    showSource(t.source, pipeline.files.get(fileKey(selected.id)));
    return true;
  }
  if (t.saved) {
    if (t.saved === 'open') {
      if (window.confirm('Open this saved run? Your current screening will be replaced.'))
        send('openRun', { id: t.run });
    } else if (t.saved !== 'delete' || window.confirm('Permanently delete this run?'))
      send('saved', { id: t.run, verb: t.saved });
    return true;
  }
  switch (t.action) {
    case 'logout':
    case 'refresh':
      send(t.action);
      break;
    case 'enqueue':
      send('enqueue', { title: $('#runTitle').value });
      break;
    case 'connect': {
      try {
        let code = localStorage.getItem(storageKey);
        if (!code || !/^[a-f0-9]{64}$/.test(code)) {
          code = Array.from(crypto.getRandomValues(new Uint8Array(32)), (b) =>
            b.toString(16).padStart(2, '0'),
          ).join('');
          localStorage.setItem(storageKey, code);
        }
        send('connect', { code });
      } catch (e) {
        warn('Allow local storage or sign in with your organization.');
      }
      break;
    }
    case 'disconnect':
      if (
        window.confirm(
          'Forget your local key? You will lose access to saved runs. Delete them first if needed.',
        )
      ) {
        localStorage.removeItem(storageKey);
        send('disconnect');
      }
      break;
    default:
      return false;
  }
  return true;
}
function afterStudio() {
  if (page === 'evidence' && pipeline.jump != null) {
    const target = $(`[data-skill="${pipeline.jump}"]`);
    if (target) {
      target.classList.add('jumpTo');
      requestAnimationFrame(() => target.scrollIntoView({ block: 'center' }));
    }
    pipeline.jump = null;
  }
  if (pipeline.recheck) {
    const { key, file } = pipeline.recheck;
    if (d.preview || d.reader?.image) pipeline.files.set(key, file);
    else if (d.error) pipeline.files.delete(key);
  }
  if (d.reader) openReader(d.reader);
  else if (pipeline.returnTo) restoreResumeFocus();
  if (d.preview) {
    $('#overlay').innerHTML = sourcePanel();
    $('[data-action=cancelModal]').focus();
  }
  pipeline.recheck = null;
  clearTimeout(pipeline.historyPoll);
  if (
    page === 'runs' &&
    d.connected &&
    !d.error &&
    d.saved.some((r) => ['waiting', 'working'].includes(r.state))
  ) {
    const refresh = () => {
      if (!host.isConnected || !$('#busy')?.hidden || !$('#runTitle')) return;
      if (
        document.hidden ||
        $('#runTitle').matches(':focus') ||
        $('#runTitle').value !== $('#runTitle').defaultValue
      )
        pipeline.historyPoll = setTimeout(refresh, 3200);
      else setTriggerValue('command', { action: 'refresh', eid: Date.now() + '-history' });
    };
    pipeline.historyPoll = setTimeout(refresh, 3500);
  }
  if (page === 'runs' && !d.oidc && !d.connected && !d.error) {
    try {
      const code = localStorage.getItem(storageKey);
      if (code && /^[a-f0-9]{64}$/.test(code)) send('connect', { code });
    } catch (e) {}
  }
}

// Each column represents one JD skill. Stick to the same order and pages as the ranking.
let matrixMode = !!pipeline.rank?.matrixMode;
let matrixOrder = pipeline.rank?.matrixOrder || 'jd';
let tallies;
function matrixView(items) {
  if (!tallies)
    tallies = skills.map((name, i) => {
      let used = 0,
        listed = 0;
      for (const r of rows) {
        if (+r.levels[i] >= 2) used++;
        else if (r.levels[i] === '1') listed++;
      }
      return { name, i, used, listed };
    });
  const columns = [...tallies];
  if (matrixOrder === 'rare') columns.sort((a, b) => a.used - b.used || a.listed - b.listed);
  const few = tallies.reduce((a, b) => (a.used <= b.used ? a : b));
  const indicator = (l) => `<span class="level l${l}">${['–', '•', '✓', '✓✓'][l]}</span>`;
  return `<div class="poolCaption row between wrap">
        <div><b>${h(few.name)}</b> · ${fmt(few.used)} of ${fmt(rows.length)} resumes show an example.</div>
        <button class="btn link" data-action="matrixOrder">${matrixOrder === 'jd' ? 'Show rare skills first' : 'Show job order'}</button>
      </div>
      <div class="hScroll evidenceGrid"><table><thead><tr><th>Candidate<small>Rank · Score</small></th>
        ${columns
          .map(
            (c) => `<th title="${h(c.name)} · ${c.used} applied · ${c.listed} listed">${h(c.name)}
          <div class="distribution"><i style="width:${(c.used * 100) / rows.length}%"></i><i style="width:${(c.listed * 100) / rows.length}%"></i></div><small>${fmt(c.used)} applied</small></th>`,
          )
          .join('')}</tr></thead>
      <tbody>${items
        .map(
          (
            r,
          ) => `<tr><td><button class="person" data-go="evidence" data-pick="${r.id}">${h(fileTitle(r.name))}</button><small>#${r.position} · ${pct(r.score)}</small></td>
        ${columns
          .map(({ i }) => {
            const l = +r.levels[i];
            const hint = h(fileTitle(r.name) + ' · ' + skills[i] + ' · ' + label(l));
            return `<td><button class="proofCell" aria-label="${hint}" title="${hint}" data-person="${r.id}" data-focus-skill="${i}">${indicator(l)}</button></td>`;
          })
          .join('')}</tr>`,
        )
        .join('')}</tbody></table></div>
      <div class="mapLegend row wrap">${[0, 1, 2, 3].map((l) => `<span>${indicator(l)} ${label(l)}</span>`).join('')}</div>
      ${tip('Select a cell to open the supporting passage. Column counts cover the whole pool, including candidates outside the current search.')}`;
}
