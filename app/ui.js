export default function ({ parentElement, data: d, setTriggerValue, onReview }) {
  const host = parentElement.querySelector('#studio');
  if (!host || !d) return;
  const { page, job, docs, mode, titles, bundle } = d,
    batch = mode === 'batch',
    setup = ['single', 'batch'].includes(page);
  const skills = job?.skills || [],
    rows = bundle.rows || [],
    selected = rows.find((r) => r.id === d.selected) || rows[0];
  const $ = (s) => host.querySelector(s),
    all = (s) => [...host.querySelectorAll(s)];
  const h = (value) =>
    String(value ?? '').replace(
      /[&<>"']/g,
      (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
    );
  const pct = (x) => (x * 100).toFixed(1) + '%',
    fileTitle = (n) => n.replace(/\.(pdf|docx)$/i, '').replace(/[_-]+/g, ' ');
  const must = job?.priorities || [];
  const paths = {
    star: 'M12 2l3 6.6 7 .9-5.2 5 1.4 7L12 18l-6.2 3.5 1.4-7L2 9.5l7-.9z',
    skillmap: 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
    runs: 'M3 10a9 9 0 1 1 1 7M3 5v5h5M12 7v5l3 2',
    desk: 'M3 3h18v18H3z M3 9h18 M9 9v12',
    single: 'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M9 11a4 4 0 1 0 0-8 4 4 0 1 0 0 8 M17 11l2 2 4-5',
    brief: 'M8 6V4q0-2 2-2h4q2 0 2 2v2M4 6h16q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V8q0-2 2-2M2 11q10 5 20 0M12 12v3',
    evidence: 'M10 20a8 8 0 1 0 0-16 8 8 0 0 0 0 16M16 18l5 4M6.5 12l2.5 2.5 5-5',
    ranking: 'M3 20v-9h6v9M9 20V4h6v16M15 20V8h6v12M2 20h20',
    compare: 'M3 5h7v14H3zM14 5h7v14h-7z M12 2v1m0 18v1',
    interview: 'M5 4h14q2 0 2 2v10q0 2-2 2H9l-6 4V6q0-2 2-2M8 9h8M8 13h5',
    github:
      'M9 22v-3.8c-3 .8-4.4-1.2-5-2.4M15 22v-4a3 3 0 0 0-1-2.5c3.6-.4 7-1.7 7-7a6 6 0 0 0-1.6-4.1A5 5 0 0 0 19 1.5c-1.2-.2-3 .7-4.5 1.8a13 13 0 0 0-5 0C8 2.2 6.2 1.3 5 1.5a5 5 0 0 0-.4 2.9A6 6 0 0 0 3 8.5c0 5.3 3.4 6.6 7 7A3 3 0 0 0 9 18v4',
    file: 'M6 2h8l5 5v15H5V2zM13 2v6h6M9 12h6M9 16h4',
    upload: 'M12 16V3m-5 5 5-5 5 5M4 14v5a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5',
    text: 'M4 5h16M4 10h12M4 15h16M4 20h8',
    next: 'M5 12h14m-6-6 6 6-6 6',
    down: 'M12 3v13m-5-5 5 5 5-5M4 20h16',
    plus: 'M12 5v14M5 12h14',
    close: 'M6 6l12 12M6 18 18 6',
    check: 'M4 12l5 5 11-11',
    arrow: 'M9 6l6 6-6 6',
    play: 'M7 4v16l13-8z',
    help: 'M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M9 9a3 3 0 1 1 5 2c-1 .8-2 1-2 3M12 17h.01',
    reset: 'M3 4v6h6M3 10a9 9 0 1 1 2 8',
    lock: 'M6 10h12q2 0 2 2v7q0 2-2 2H6q-2 0-2-2v-7q0-2 2-2M7 10V7a5 5 0 0 1 10 0v3M12 14v3',
    external: 'M13 4h7v7M20 4 9 15M10 5H4v15h15v-6',
    tag: 'M3 3h9l10 10-9 9L3 12zM8 8h.1',
    people: 'M15 21v-2q0-4-4-4H6q-4 0-4 4v2M8 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8M17 4q5 3 0 7M18 15q4 1 4 6',
  };
  const icon = (name, size = 18) =>
    `<svg aria-hidden="true" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.75" viewBox="0 0 24 24"><path d="${paths[name] || paths.file}"/></svg>`;
  const logo = `<svg width="31" height="32" viewBox="0 0 32 32" aria-hidden="true"><path fill="#ff6b35" d="M1 7 15 1l15 6-15 6zM1 13l14 6 15-6v5l-15 6-14-6z"/><path fill="#ff996b" d="m1 23 14 6 15-6v3L15 32 1 26z"/></svg>`;
  const art = (
    m,
  ) => `<svg class="art" aria-hidden="true" viewBox="0 0 156 112" fill="none" xmlns="http://www.w3.org/2000/svg">
 <defs><linearGradient id="a${m}" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#713521"/><stop offset="1" stop-color="#251916"/></linearGradient><linearGradient id="b${m}" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ffad78"/><stop offset="1" stop-color="#ff5b24"/></linearGradient></defs>
 <g stroke="#ff8751" opacity=".29" stroke-width=".8"><path d="M6 79 76 100 151 69M9 88l65 20 74-30M15 63l60 18 72-30M48 31 145 62M12 56l105 35M32 98l113-49M6 79l110-47"/><path stroke-dasharray="2 4" d="M15 72V29l67-19 60 23v35M135 75V27M32 83V40"/></g>
 ${
   m === 'single'
     ? `<g stroke-linejoin="round" transform="rotate(-10 75 58)"><rect x="44" y="15" width="60" height="79" rx="7" fill="#221915" stroke="#934927"/><rect x="51" y="11" width="60" height="79" rx="6" fill="url(#a${m})" stroke="#ff985f" stroke-width="1.4"/><circle cx="68" cy="28" r="5" fill="#ffac7d"/><path d="M59 42q0-10 9-8 9-2 9 8" fill="#ff8851"/><path d="M83 28h18M83 35h13M61 52h38M61 60h34M61 68h23M61 76h28" stroke="#f49767" stroke-width="2.5" stroke-linecap="round"/></g><circle cx="106" cy="70" r="17" fill="url(#b${m})" stroke="#ffd0a4"/><path d="m98 70 6 6 11-12" stroke="#38180b" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>`
     : `<g stroke-linejoin="round" stroke="#ff965d"><path d="m22 62 18-8 18 6v23l-18 8-18-6z" fill="url(#a${m})"/><path d="m22 62 18 6 18-8m-18 8v23"/><path d="m96 48 18-8 18 6v30l-18 8-18-6z" fill="url(#a${m})"/><path d="m96 48 18 6 18-8m-18 8v30"/><path d="m56 34 21-9 21 7v57l-21 9-21-7z" fill="url(#b${m})"/><path d="m77 41 21-9v57l-21 9z" fill="#c65024"/><path d="m56 34 21-9 21 7-21 9z" fill="#ffbe92"/><path d="M77 4l3.1 6 7 .9-5.1 5 1.2 7-6.2-3.3-6.2 3.3 1.2-7-5.1-5 7-.9z" fill="#ff8d52"/></g>`
 }</svg>`;
  const button = (a, label, cls = '', sym = '') =>
    `<button class="btn ${cls}" data-action="${a}">${sym ? icon(sym, 16) : ''}${label}</button>`;
  const go = (dest, label, cls = '', pick = '') =>
    `<button class="btn ${cls}" data-go="${dest}" data-pick="${h(pick)}">${label}</button>`;
  const heading = (title, tool = '') => `<div class="heading"><h1>${title}</h1>${tool}</div>`;
  const badge = (text, cls = '') => `<span class="badge ${cls}">${h(text)}</span>`;
  function toolsBar(items) {
    if (!onReview) return '';
    return `<div class="lensTools"><span>${icon('evidence', 17)} Review tools</span>
      ${items.map(([id, title]) => `<button class="btn small" data-review="${id}">${title}${icon('arrow', 14)}</button>`).join('')}</div>`;
  }
  function shell(content) {
    const singleResult = d.singleReady && (!batch || !d.batch);
    const tab = (dest, name, sym, current, available = true) =>
      `<button class="nav ${current ? 'active' : ''}" ${current ? 'aria-current="page"' : ''} data-go="${dest}" ${!available ? 'disabled title="Complete a screening to see results"' : ''} ${dest === 'evidence' && singleResult ? 'data-single="yes"' : ''}>${icon(sym, 16)} ${name}</button>`;
    const back =
      page === 'compare' || (page === 'evidence' && batch)
        ? go('ranking', '← Back to rankings', 'link')
        : ['github', 'interview'].includes(page)
          ? go('evidence', '← Back to candidate', 'link', selected?.id || '')
          : '';
    return `<div class="app">
    <div class="snowLayer" aria-hidden="true"></div>
    <aside class="rail">
      <div class="brand">${logo}<b>Hire<span>Lens</span></b></div>
      <nav aria-label="Workspace">
        <small>Workspace</small>
        ${tab(mode, 'Screening', 'desk', setup)}
        ${tab('ranking', 'Rankings', 'ranking', page === 'ranking', d.batch)}
        ${tab('runs', 'Saved screenings', 'runs', page === 'runs')}
        <small>Review</small>
        ${tab('evidence', 'Candidate details', 'single', page === 'evidence', d.batch || d.singleReady)}
        ${tab('compare', 'Compare', 'compare', page === 'compare', d.batch > 1)}
        ${tab('interview', 'Interview guide', 'interview', page === 'interview', d.batch || d.singleReady)}
        ${tab('github', 'GitHub check', 'github', page === 'github', d.batch || d.singleReady)}
      </nav>
      <div class="railEnd">
        ${job && (skills.length || d.docCount) ? `<div class="roleSide"><small>Current screening</small><b>${h(job.name)}</b><small>${skills.length} skills · ${d.docCount} resume${d.docCount === 1 ? '' : 's'}</small></div>` : ''}
        <button class="nav" data-action="help">${icon('help', 17)} How to use HireLens</button>
      </div>
    </aside>
    <div class="workbody">
    <header class="deskTop"><div class="crumb"><span>Hiring desk</span>${icon('arrow', 13)}<strong>${setup ? 'Screening' : page === 'runs' ? 'Saved screenings' : h(titles[page])}</strong></div>
      <div class="row deskTools">
<button class="snowToggle" type="button" aria-label="Snowfall"><svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><g id="snowAxis"><path d="M12 1v22M9 4l3 3 3-3M9 20l3-3 3 3"/></g><path transform="rotate(60 12 12)" d="M12 1v22M9 4l3 3 3-3M9 20l3-3 3 3"/><path transform="rotate(120 12 12)" d="M12 1v22M9 4l3 3 3-3M9 20l3-3 3 3"/></svg></button>
        ${d.hasInputs ? button('reset', 'Start over', 'link', 'reset') : button('sample', 'Try sample', 'small', 'play')}
        ${d.oidc ? button('logout', 'Sign out', 'link') : ''}
        <button class="plain" data-action="help" aria-label="Help">${icon('help', 18)}</button></div>
    </header>
 <main>${d.error && !(page === 'batch' && d.receipt) ? `<div role="alert" class="warn">${h(d.error)}</div>` : ''}<div id="local" role="alert"></div>${back ? `<div class="crumbback">${back}</div>` : ''}${content}</main></div>
 <div id="overlay"></div><div id="busy" hidden><div><span class="spinner"></span><span id="progress"></span></div></div></div>`;
  }
  function modeCard(m, title, line) {
    return `<button data-go="${m}" aria-pressed="${mode === m}" class="mode ${mode === m ? 'chosen' : ''}"><span class="choice"></span><div><b>${title}</b><small>${line}</small></div>${art(m)}</button>`;
  }
  const panelTitle = (i, title, extra = '') =>
    `<div class="panel-head"><h2>${icon(i, 19)}${title}</h2>${extra}</div>`;
  const drop = (isJD) => `<label class="drop" tabindex="0" role="button" data-drop="${isJD ? 'jd' : 'cv'}">
 <input hidden type="file" accept="application/pdf,.pdf,.docx" ${!isJD && batch ? 'multiple' : ''}>
 <span class="dropico">${icon(isJD ? 'brief' : batch ? 'people' : 'single', 23)}</span>
 <strong>Drop ${isJD ? 'a job description' : batch ? 'resumes' : 'a resume'} here</strong>
 <small>PDF or DOCX · ${d.mb} MB max${!isJD && batch ? ' each · Select any number' : ''}</small>
 <span class="browse">${isJD ? 'Choose job file' : batch ? 'Choose resumes' : 'Choose resume'}</span></label>`;
  const file = (name, detail, remove, id = '') =>
    `<div class="upload"><span class="pdf">${/\.docx(?:$| ·)/i.test(name) ? 'DOCX' : 'PDF'}</span><div class="fname"><b title="${h(name)}">${h(name)}</b><small>${h(detail)}</small></div><button class="plain" data-action="${remove}" data-id="${id}" aria-label="Remove ${h(name)}">${icon('close', 17)}</button></div>`;
  const sourceTabs = () =>
    `<div class="segments"><button data-action="usepdf" class="${inputType === 'pdf' ? 'on' : ''}">${icon('file', 14)}Upload</button><button data-action="usetext" class="${inputType === 'text' ? 'on' : ''}">${icon('text', 14)}Paste text</button></div>`;
  let draft = d.draft,
    inputType = draft != null ? 'text' : 'pdf',
    editing = !!job && draft != null,
    filterSkill = -1,
    rankPage = 0,
    searchText = '',
    displayRows = [],
    compareIDs = d.choices || rows.slice(0, Math.min(2, rows.length)).map((r) => r.id),
    evidenceFilter = 'All';
  function setupView() {
    const active = job && !editing;
    const jcontent = active
      ? `${['pdf', 'docx'].includes(job.kind) ? file(job.name, 'Skills extracted', 'clearJob') : `<div class="row between"><b>${h(job.name)}</b>${button('clearJob', 'Clear', 'small')}</div>`}
 ${job.warning ? `<p class="warn">${h(job.warning)}</p>` : ''}
 <div class="row between pad">${button('replace', job.kind === 'text' ? 'Edit text' : 'Replace job file', 'link')}</div>
 <div class="mini-note">Check the skills below. Choose a star to mark a must-have.</div>`
      : inputType === 'pdf'
        ? drop(true) + (job ? button('cancel', 'Cancel', 'link') : '')
        : `<textarea id="text" maxlength="50000" placeholder="Paste the job description here…" aria-label="Job description">${h(draft ?? job?.text ?? '')}</textarea><div class="row between">${job ? button('cancel', 'Cancel', 'link') : '<span></span>'}${button('extract', 'Extract skills', 'small orange', 'tag')}</div>`;
    const ccontent = docs.length
      ? `${d.docCount > d.docSize ? `<div class="row between filepage">${button('previousFiles', 'Previous', 'link')}<small>${d.docStart + 1}–${d.docStart + docs.length} of ${d.docCount}</small>${button('nextFiles', 'Next', 'link')}</div>` : ''}<div class="filelist">${docs.map((f) => file(f.name, f.warning || f.count + ' page' + (f.count === 1 ? '' : 's'), 'remove', f.id)).join('')}</div>
 ${batch ? `<label class="browse more" tabindex="0" role="button" data-drop="cv">${icon('plus', 16)}Add resumes<input hidden type="file" accept="application/pdf,.pdf,.docx" multiple></label>` : ''}`
      : drop(false);
    return (
      dashboard() +
      `<div class="modes">${modeCard('single', 'Single resume', 'Check one resume against a job')}${modeCard('batch', 'Candidate ranking', 'Compare resumes for one job')}</div>
 <div class="panels"><section class="panel">${panelTitle('brief', 'Job description', active ? '' : sourceTabs())}${jcontent}</section>
 <section class="panel">${panelTitle(batch ? 'people' : 'single', batch ? 'Candidate resumes' : 'Candidate resume', badge(batch ? (d.docCount ? d.docCount.toLocaleString() + ' loaded' : 'Multiple files') : 'Single file'))}${ccontent}</section></div>
 <section class="panel skills">${panelTitle('tag', 'Job skills', skills.length ? badge(must.length + ' must-have' + (must.length === 1 ? '' : 's'), 'orange') : '')}
 ${skills.length ? `<p class="skillGuide">Star the skills that matter most. We give these more weight and keep every candidate in the list.</p>` : ''}
 <div class="tags">${skills.map((t, i) => `<span class="skillPair ${must.includes(t) ? 'must' : ''}"><button data-priority="${h(t)}" aria-pressed="${must.includes(t)}" aria-label="${h(t)} must-have" title="Mark or unmark as a must-have">${icon('star', 15)}${h(t)}</button><button data-remove="${i}" aria-label="Remove ${h(t)}">${icon('close', 14)}</button></span>`).join('')}
 ${!skills.length ? `<span class="muted">${job ? 'No skills selected. Add a requirement below.' : 'Add a job description or enter skills yourself.'}</span>` : ''}
 ${button('add', 'Add skill', 'dashed', 'plus')}</div><div id="addbox"></div>
 ${job?.pending.length ? `<div class="pending"><small>Other possible skills · Select to add</small><div class="tags">${job.pending.map((v, i) => `<button class="tag pendingtag" data-include="${i}">${icon('plus', 14)}${h(v)}</button>`).join('')}</div></div>` : ''}</section>
 ${
   job?.context?.length
     ? `<details class="info workWords"><summary>Other job words (${job.context.length})</summary>
 <p>We also look for work related to these words. Remove any that don't belong to this job.</p>
 <button class="btn link" data-context="">Use skills only</button>
 <div class="tags">${job.context.map((t) => `<button class="tag" data-context="${h(t)}" aria-label="Remove job word ${h(t)}">${h(t)} ${icon('close', 13)}</button>`).join('')}</div></details>`
     : ''
 }
 <div class="runrow"><div class="summary">${icon('tag', 15)}${skills.length} skill${skills.length !== 1 ? 's' : ''}<i></i>${icon('file', 15)}${d.docCount} resume${d.docCount !== 1 ? 's' : ''}</div>
 ${batch && d.docCount && skills.length && !editing ? go('runs', 'Run in background', 'small') : ''}
 ${button('run', (batch ? 'Rank candidates' : 'Analyze resume') + icon('next', 18), 'primary')}</div>`
    );
  }
  const chooser = () =>
    rows.length < 2
      ? ''
      : `<select aria-label="Choose candidate" id="chooser">${rows.map((r) => `<option value="${r.id}" ${r === selected ? 'selected' : ''}>${h(fileTitle(r.name))}</option>`).join('')}</select>`;
  const label = (n) => ['Not found', 'Listed only', 'Has an example', 'Detailed example'][n];
  const mark = (n) => badge(label(n), ['none', 'listed', 'orange', 'positive'][n]);
  const noResult = (needBatch = false) =>
    `${heading(titles[page])}<section class="empty">${icon(page, 34)}<h2>${needBatch ? 'Rank candidates first' : 'Start with a resume'}</h2><p>${needBatch ? 'Add at least two resumes and run candidate ranking.' : 'Choose the role skills and analyze a resume to open this tool.'}</p>${go(needBatch ? 'batch' : mode, 'Go to screening ' + icon('next', 16), 'primary')}</section>`;
  const alert = () => (bundle.message ? `<div class="warn">${h(bundle.message)}</div>` : '');
  const scoreInfo = () =>
    `<details class="info"><summary>How matching works</summary><p>${bundle.label === 'Hybrid' ? 'We check the skills you chose and look for related work. Examples count more than lists, and stars give extra weight to must-haves. Related work alone can score up to 5%. It never counts as a skill match.' : 'Only the share of selected skills found in the resume is available for this run.'} Verify gaps with the candidate. Use this score to guide your review. You make the hiring decision.</p></details>`;
  function evidenceRows() {
    return (
      selected.evidence
        .map((e, i) => {
          if (
            (evidenceFilter === 'Applied' && e.level < 2) ||
            (evidenceFilter === 'Listed' && e.level !== 1) ||
            (evidenceFilter === 'Gaps' && e.level !== 0)
          )
            return '';
          return `<div class="proof" data-skill="${i}"><b>${must.includes(skills[i]) ? '<span class="starred" title="Must-have">★ </span>' : ''}${h(skills[i])}</b><span>${evidenceMark(e)}</span><div>${h(e.quote) || 'Ask about experience with this skill.'}${e.page ? `<small>${selected.word ? 'Word document' : `Page ${e.page} ${proofButton(e, i)}`}</small>` : ''}</div></div>`;
        })
        .join('') || '<p>No skills in this group.</p>'
    );
  }
  function evidenceView() {
    if (!selected) return noResult();
    let r = selected;
    const gaps = skills.length - r.covered;
    const needed = skills.filter((s, i) => must.includes(s) && r.evidence[i].level < 2);
    const priority = must.length
      ? `<div class="keynote">${icon('star', 18)}<div><b>${must.length - needed.length} of ${must.length} must-haves have examples</b>${needed.length ? `<p>Ask for examples of ${h(needed.join(', '))}.</p>` : ''}</div></div>`
      : '';
    return `${heading('Candidate review', chooser())}${alert()}
    <section class="panel totals">
      <div class="score"><div class="ring" style="--arc:${r.score * 360}deg"><b>${pct(r.score)}</b></div>
        <div><small>${bundle.label === 'Hybrid' ? 'Overall match' : 'Skill coverage'}</small><h2>${h(fileTitle(r.name))}</h2>${batch ? `<small class="cvId">${h(r.candidate)}</small>` : ''}
        ${r.flags?.length ? `<div class="tags">${r.flags.map((f) => badge(f === 'Explicit exclusion' ? 'Stated skill gap' : f, 'orange')).join('')}</div>` : ''}</div>
      </div>
      <div class="counts">
        <div><b>${r.applied}</b><small>With examples</small></div>
        <div><b>${r.covered - r.applied}</b><small>Listed only</small></div>
        <div><b>${gaps}</b><small>Not found</small></div>
      </div>
    </section>
    ${priority}${toolsBar([
      ['audit', 'Experience & checks'],
      ['simulate', 'What if?'],
      ['feedback', 'Reviewer feedback'],
    ])}
    ${bundle.label === 'Hybrid' && r.work_areas?.length ? `<div class="keynote">${icon('evidence', 18)}<div><b>Related areas</b><p>${h(r.work_areas.join(' · '))}</p>${r.covered === 0 ? '<p>We found no direct match for your selected skills. Check the resume before giving credit.</p>' : ''}</div></div>` : ''}
    ${r.context_hits?.length ? `<details class="info"><summary>Related work mentioned in this resume</summary><p>${h(r.context_hits.join(', '))}</p></details>` : ''}
    <div class="row between wrap toolrow"><div class="segments">${['All', 'Applied', 'Listed', 'Gaps'].map((t) => `<button class="${t === evidenceFilter ? 'on' : ''}" data-filter="${t}">${{ Applied: 'Examples', Listed: 'Listed only', Gaps: 'Not found' }[t] || t}</button>`).join('')}</div>
      <div class="row wrap">${resumeButton(r)}${go('github', icon('github', 16) + 'GitHub check', 'link')}${go('interview', icon('interview', 16) + 'Interview questions', 'small')}</div>
    </div>
    <section class="panel"><div id="proofs">${evidenceRows()}</div></section>
    <p class="fine">Confirm the candidate’s contribution in the interview.</p>${scoreInfo()}`;
  }
  function rankTable() {
    const ranked = rows.map((r, i) => ({ ...r, position: i + 1 }));
    const query = searchText.trim().toLowerCase();
    displayRows = query
      ? ranked.filter(
          (item) =>
            fileTitle(item.name).toLowerCase().includes(query) ||
            item.name.toLowerCase().includes(query) ||
            item.candidate.toLowerCase().includes(query),
        )
      : ranked;
    if (filterSkill >= 0) displayRows = displayRows.filter((r) => Number(r.levels[filterSkill]) >= 2);
    const count = displayRows.length;
    rankPage = Math.max(0, Math.min(rankPage, Math.ceil(count / 25) - 1));
    const start = rankPage * 25;
    pipeline.rank = { searchText, filterSkill, rankPage, matrixMode, matrixOrder };
    const visible = displayRows.slice(start, start + 25);
    const ranking = matrixMode
      ? matrixView(visible)
      : `<div class="tablewrap rankwrap"><table><thead><tr><th>Rank</th><th>Candidate</th><th>Match</th><th>Skills</th><th>${must.length ? 'Must-haves' : 'Examples'}</th><th>Ask about</th><th></th></tr></thead>
      <tbody>${visible
        .map((r) => {
          const gaps = skills
            .filter((s, i) => r.levels[i] === '0' || (must.includes(s) && r.levels[i] === '1'))
            .sort((a, b) => Number(must.includes(b)) - Number(must.includes(a)));
          const label = gaps.length
            ? gaps.slice(0, 2).join(', ') + (gaps.length > 2 ? ' +' + (gaps.length - 2) : '')
            : '—';
          return `<tr><td class="num">${String(r.position).padStart(2, '0')}</td>
        <td><div class="who"><span aria-hidden="true" class="initial">${h(
          fileTitle(r.name)
            .trim()
            .split(/\s+/)
            .slice(0, 2)
            .map((x) => x[0])
            .join('')
            .toUpperCase(),
        )}</span><div><button class="person" data-go="evidence" data-pick="${r.id}">${h(fileTitle(r.name))}</button><small class="cvId">${h(r.candidate)}</small></div></div><div class="mobileResume">${resumeButton(r, 'link')}</div></td>
        <td><b class="number">${pct(r.score)}</b><div class="rMeter"><span style="width:${pct(r.score)}"></span></div></td>
        <td>${r.covered} / ${skills.length}${!r.covered && r.score > 0 ? '<small> · Related work only</small>' : ''}</td><td>${must.length ? `${skills.filter((s, i) => must.includes(s) && r.levels[i] !== '0').length} / ${must.length}` : r.applied}</td>
        <td class="gaps" title="${h(gaps.join(', '))}">${h(label)}</td>
        <td><div class="row cvActions">${resumeButton(r)}${go('evidence', 'Review ' + icon('arrow', 14), 'link', r.id)}</div></td></tr>`;
        })
        .join(
          '',
        )}</tbody></table>${count ? '' : '<p class="fine">No matches. Change the skill filter or search.</p>'}</div>`;
    return (
      ranking +
      `${count > 25 ? `<div class="row between filepage"><button class="btn link" data-action="prevRows" ${rankPage === 0 ? 'disabled' : ''}>Previous</button><small>${count ? `${start + 1}–${start + visible.length} of ${count}` : 'No results'}</small><button class="btn link" data-action="nextRows" ${start + 25 >= count ? 'disabled' : ''}>Next</button></div>` : ''}
 <p class="fine">${matrixMode ? '' : 'Ask about missing skills and must-haves without examples. Equal scores keep the upload order.'}</p>`
    );
  }
  function rankingView() {
    if (!rows.length) return noResult(true);
    const amount = fmt(rows.length) + ' candidate' + (rows.length === 1 ? '' : 's');
    return `${heading('Candidate ranking', rows.length > 1 ? go('compare', icon('compare', 16) + 'Compare candidates', 'small') : '')}${alert()}
    ${tallyView()}${toolsBar([
      ['rerank', 'Second look'],
      ['duplicates', 'Similar resumes'],
    ])}
    <section class="panel tablepanel">
      <div class="rankbar row between wrap">
        <div class="segments mapSwitch"><button class="${matrixMode ? '' : 'on'}" data-action="listMode">${icon('ranking', 15)}Ranking</button><button class="${matrixMode ? 'on' : ''}" data-action="matrixMode">${icon('skillmap', 15)}Skill map</button></div>
        <div class="row searchExport"><select aria-label="Show resumes with a work example" id="filterSkill"><option value="-1">All candidates</option>${skills.map((t, i) => `<option value="${i}" ${filterSkill === i ? 'selected' : ''}>Used ${h(t)}</option>`).join('')}</select><input type="text" id="findCandidate" placeholder="Find a candidate" aria-label="Find a candidate" value="${h(searchText)}">${button('saveRank', 'Export list', 'small', 'down')}</div>
      </div>
      <div id="ranktable" aria-label="${amount}">${rankTable()}</div>
    </section>${scoreInfo()}`;
  }
  function comparison() {
    const picked = compareIDs.map((id) => rows.find((r) => r.id === id));
    return `<div class="tablewrap"><table class="matrix"><thead><tr><th>Candidate</th>${picked.map((r, i) => `<th><select aria-label="Candidate ${i + 1}" data-index="${i}">${rows.map((opt) => `<option value="${opt.id}" ${opt === r ? 'selected' : compareIDs.includes(opt.id) ? 'disabled' : ''}>${h(fileTitle(opt.name))}</option>`).join('')}</select></th>`).join('')}</tr></thead>
 <tbody>${[
   ['Match score', (r) => pct(r.score)],
   ['Skill coverage', (r) => pct(r.coverage)],
   ['Applied skills', (r) => r.applied],
 ]
   .map(
     ([title, get]) =>
       `<tr><td>${title}</td>${picked.map((r) => `<td><b class="number">${get(r)}</b></td>`).join('')}</tr>`,
   )
   .join('')}
 ${skills.map((s, i) => `<tr><td>${h(s)}</td>${picked.map((r) => `<td>${evidenceMark(r.evidence[i])}${r.evidence[i].quote ? `<details><summary>Evidence</summary><p>${h(r.evidence[i].quote)}${r.word ? '' : ` · p. ${r.evidence[i].page}`}</p></details>` : ''}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
  }
  function compareView() {
    if (rows.length < 2) return noResult(true);
    return `${heading('Compare candidates', rows.length > 2 ? button('toggleThird', compareIDs.length === 3 ? 'Remove third' : 'Add third', 'small', compareIDs.length === 3 ? 'close' : 'plus') : '')}${alert()}
 ${toolsBar([['compare', 'Explain differences']])}<section class="panel tablepanel">${comparison()}</section>${scoreInfo()}`;
  }
  function interviewView() {
    if (!selected) return noResult();
    return `${heading('Interview questions', chooser())}
 <div class="row between wrap toolrow"><p>${skills.length} questions for ${h(fileTitle(selected.name))} · Adapt the follow-ups to the conversation.</p>${button('export', 'Save as text', 'small', 'down')}</div>
 ${d.questions
   .map(
     (
       q,
       i,
     ) => `<details class="panel question" ${i === 0 ? 'open' : ''}><summary><span class="num">${String(i + 1).padStart(2, '0')}</span>${h(q.skill)} ${evidenceMark(q)}</summary>
 ${q.quote ? `<blockquote>${h(q.quote)} <small>${selected.word ? 'Word document' : `Resume · Page ${q.page}`}</small></blockquote>` : ''}
 <h3>${h(q.question)}</h3><p><b>Follow-up</b> ${h(q.follow)}</p><p><b>Listen for</b> ${h(q.listen)}</p></details>`,
   )
   .join('')}`;
  }
  function githubView() {
    if (!selected) return noResult();
    const g = d.git,
      checked = g?.repos.flatMap((r) => r.hits.map((x) => x.skill)) || [];
    const claims = skills.filter((s, i) => selected.evidence[i].level > 0);
    return `${heading('GitHub check', chooser())}
 <section class="panel">${panelTitle('github', 'Public profile')}
 <form id="gh"><input type="text" aria-label="GitHub username" id="username" required placeholder="Username or github.com/username" value="${h(g?.user || d.suggested || '')}">${button('lookup', 'Check profile', 'primary')}</form>
 <div class="row between gh-alt"><span id="profileLink">${profileLink(g?.user || d.suggested || '')}</span>${button('serverLookup', 'Use server only', 'link', 'external')}</div>
 <p class="fine">Check the spelling, including hyphens. Check profile tries your browser first, then the server if the connection fails. GitHub receives the username. Your resume stays in this app. We check up to ${d.ghPage} recent public repositories and exclude forks.</p>
 <details class="info offline"><summary>Network blocked? Import public repository data</summary>
 <p>Confirm the username above. Save the public API response as JSON on a connected device and open it here. Imported results are unverified.</p>
 <div class="row wrap between"><span id="githubExport">${repoLink(g?.user || d.suggested || '')}</span>
 <label class="btn small">Import JSON<input id="repoFile" type="file" accept=".json,application/json" hidden></label></div></details></section>
 ${
   g
     ? `<section class="panel gap">${panelTitle('evidence', 'Skills mentioned on the resume', badge(g.repos.length + ' original repos · ' + g.source))}
 <div class="tags">${claims.map((s) => badge(s + (checked.includes(s) ? ' · found' : ' · no public signal'), checked.includes(s) ? 'positive' : 'none')).join('') || '<p>No claimed role skills detected.</p>'}</div><p class="fine">These are repository signals only. They cannot establish authorship or proficiency and never change a match score.</p></section>
 <section class="panel gap">${panelTitle('github', 'Repository signals')}
 ${g.repos.map((r) => `<div class="repo"><a href="${h(r.url)}" target="_blank" rel="noopener noreferrer">${h(r.name)} ${icon('external', 13)}</a>${r.language ? badge(r.language) : ''}<p>${h(r.description)}</p><div class="tags">${r.hits.map((x) => badge(x.skill + ' · ' + x.source, 'orange')).join('')}</div></div>`).join('') || `<p class="noRepos">${g.checked === 0 ? 'GitHub returned no public repositories for @' + h(g.user) + '. Check the spelling or confirm the profile with the candidate.' : 'No original public repositories in this sample for @' + h(g.user) + '. Forks are excluded.'}</p>`}</section>`
     : ''
 }`;
  }
  function mountSnow() {
    const key = 'resume-matcher.snow';
    const toggle = $('.snowToggle');
    const layer = $('.snowLayer');
    let enabled = true;
    try {
      enabled = localStorage.getItem(key) !== 'off';
    } catch {}
    function update() {
      toggle.setAttribute('aria-pressed', String(enabled));
      toggle.title = enabled ? 'Turn snowfall off' : 'Turn snowfall on';
      layer.hidden = !enabled;
      if (!enabled || layer.childElementCount || matchMedia('(prefers-reduced-motion: reduce)').matches)
        return;
      // Repeatable positions and negative delays keep the sky populated on first paint.
      let seed = 2137;
      const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
      const count = Math.min(165, Math.max(30, Math.round((innerWidth * innerHeight) / 11000)));
      for (let i = 0; i < count; i++) {
        const dot = document.createElement('i');
        const near = random() < 0.13;
        const size = near ? 5 + random() * 7 : 1 + random() * 1.6;
        const duration = (innerHeight + 44) / (near ? 42 + random() * 18 : 15 + random() * 22);
        dot.style.left = random() * 105 - 4 + '%';
        dot.style.width = size + 'px';
        dot.style.opacity = near ? 0.07 + random() * 0.11 : 0.24 + random() * 0.47;
        dot.style.animationDuration = duration + 's';
        dot.style.animationDelay = -random() * duration + 's';
        dot.style.setProperty('--drift', random() * 95 - 24 + 'px');
        if (near) dot.className = 'soft';
        layer.appendChild(dot);
      }
    }
    toggle.onclick = () => {
      enabled = !enabled;
      try {
        localStorage.setItem(key, enabled ? 'on' : 'off');
      } catch {}
      update();
    };
    update();
  }
  function draw() {
    const views = {
      runs: runsView,
      evidence: evidenceView,
      ranking: rankingView,
      compare: compareView,
      github: githubView,
      interview: interviewView,
    };
    host.innerHTML = shell(setup ? setupView() : views[page]());
    mountSnow();
    const menu = $('.rail nav'),
      active = menu?.querySelector('.nav.active');
    if (menu && active && menu.scrollWidth > menu.clientWidth)
      menu.scrollLeft = Math.max(0, active.offsetLeft - 50);
  }
  function warn(message) {
    let box = $('#local');
    box.innerHTML = `<div class="warn">${h(message)}</div>`;
    box.scrollIntoView({ block: 'nearest' });
  }
  function wait(text) {
    if (pipeline.active) {
      progress(pipeline.active);
      return;
    }
    $('#busy').hidden = false;
    $('#progress').textContent = text;
  }
  function send(action, body = {}) {
    wait(
      {
        run: 'Matching resumes… The first screening can take a moment.',
        check: body.browserUnavailable ? 'Trying GitHub from the server…' : 'Reading public repositories…',
        files: 'Reading resumes…',
        job: 'Finding role skills…',
      }[action] || 'Updating workspace…',
    );
    if ($('#text')?.value && ['files', 'remove', 'go'].includes(action)) body.draft = $('#text').value;
    const eid = Date.now() + '-' + Math.random();
    setTriggerValue('command', { action, ...body, eid });
    return eid;
  }
  const saveSkills = (values) => send('skills', { values });
  function prompt(kind) {
    const help = kind === 'help',
      sample = kind === 'sample';
    const msg = help
      ? 'Upload a PDF or DOCX job description or paste the text. Check the skills. Star the must-haves and remove any you do not need. Choose single resume or candidate ranking, upload resumes and run the match. Open Rankings or Candidate details to review candidates. Use Saved screenings to keep a screening. Start over clears the current job and resumes.'
      : sample
        ? 'This will replace the current job and resumes with a fictional role and four sample candidates.'
        : 'Clear this job, resumes and results? Saved screenings and feedback will remain available.';
    $('#overlay').innerHTML =
      `<div class="shade"><section role="dialog" aria-modal="true" class="panel modal"><h2>${help ? 'How to screen a role' : sample ? 'Load sample data?' : 'Reset this workspace?'}</h2><p>${msg}</p><div class="row">${button('cancelModal', help ? 'Got it' : 'Cancel', 'small')}${help ? '' : button(sample ? 'doSample' : 'doReset', sample ? 'Load sample' : 'Reset', 'primary')}</div></section></div>`;
    $('[data-action=cancelModal]').focus();
  }
  function addSkill() {
    const values = $('#addskill')
      .value.split(/[,;\n]/)
      .map((t) => t.trim())
      .filter(Boolean);
    if (values.length) saveSkills([...skills, ...values]);
  }
  function exportKit() {
    const text = [
      'Interview questions — ' + fileTitle(selected.name),
      ...d.questions.map((q, i) =>
        [
          `${i + 1}. ${q.skill} · ${q.denied ? 'Stated skill gap' : q.conflict ? 'Conflicting text' : label(q.level)}`,
          q.quote ? (selected.word ? q.quote : `Page ${q.page} — ${q.quote}`) : '',
          q.question,
          q.follow,
          'Listen for — ' + q.listen,
        ]
          .filter(Boolean)
          .join('\n'),
      ),
    ].join('\n\n');
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([text], { type: 'text/plain;charset=utf-8' }));
    link.download = 'interview-questions.txt';
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 3000);
  }
  function click(e) {
    const el = e.target.closest('button');
    if (!el || !$('#busy').hidden) return;
    const t = el.dataset;
    if (t.review && onReview) return onReview(t.review);
    if (dispatchStudio(t)) return;
    if (t.go) {
      if (t.go === page) {
        return;
      }
      return send('go', { dest: t.go, pick: t.pick, single: t.single === 'yes' });
    }
    if (t.priority !== undefined) return send('priority', { skill: t.priority });
    if (t.showSkill !== undefined) {
      const i = Number(t.showSkill);
      setSkillFilter(filterSkill === i ? -1 : i);
      return;
    }
    if (t.context !== undefined) return send('removeContext', { term: t.context });
    if (t.remove !== undefined) return saveSkills(skills.filter((_, i) => i != t.remove));
    if (t.include !== undefined) return saveSkills([...skills, job.pending[+t.include]]);
    if (t.filter) {
      evidenceFilter = t.filter;
      all('[data-filter]').forEach((x) => x.classList.toggle('on', x === el));
      $('#proofs').innerHTML = evidenceRows();
      return;
    }
    switch (t.action) {
      case 'sample':
        return job || docs.length || d.batch ? prompt('sample') : send('sample');
      case 'help':
      case 'reset':
        return prompt(t.action);
      case 'cancelModal':
        $('#overlay').innerHTML = '';
        break;
      case 'doSample':
        return send('sample');
      case 'doReset':
        return send('reset');
      case 'clearJob':
        return send('clearJob');
      case 'remove':
        pipeline.files.delete(fileKey(t.id));
        return send('remove', { id: t.id });
      case 'usepdf':
      case 'usetext':
        if ($('#text')) draft = $('#text').value;
        inputType = t.action === 'usepdf' ? 'pdf' : 'text';
        draw();
        $('#text')?.focus();
        break;
      case 'replace':
        editing = true;
        draft = null;
        inputType = job.kind === 'text' ? 'text' : 'pdf';
        draw();
        $('#text')?.focus();
        break;
      case 'cancel':
        editing = false;
        draft = null;
        send('cancelEdit');
        break;
      case 'extract':
        if (!$('#text').value.trim()) return warn('Paste a job description first.');
        return send('job', { text: $('#text').value });
      case 'add':
        if ($('#text')?.value.trim()) return warn('Extract the skills first. You can add more after that.');
        $('#addbox').innerHTML =
          `<form id="manual"><input id="addskill" type="text" aria-label="New skills" placeholder="Add skills separated by commas" maxlength="500" required>${button('save', 'Add', 'small orange')}</form>`;
        $('#addskill').focus();
        break;
      case 'previousFiles':
        return send('docPage', { start: Math.max(0, d.docStart - d.docSize) });
      case 'nextFiles':
        return send('docPage', {
          start: d.docStart + d.docSize < d.docCount ? d.docStart + d.docSize : d.docStart,
        });
      case 'prevRows':
      case 'nextRows':
        rankPage += t.action === 'prevRows' ? -1 : 1;
        $('#ranktable').innerHTML = rankTable();
        return;
      case 'saveRank': {
        const safe = (v) => {
          let s = String(v);
          if (/^[\s]*[=+@-]/.test(s)) s = "'" + s;
          return '"' + s.replaceAll('"', '""') + '"';
        };
        const csv = [
          [
            'Rank',
            'Candidate ID',
            'Resume',
            'Match (%)',
            'Skills matched',
            'Skills selected',
            'Applied skills',
            'Gaps to check',
            'Must-haves found',
            'Ask for examples of',
            'Scoring',
          ]
            .map(safe)
            .join(','),
          ...displayRows.map((r) =>
            [
              r.position,
              r.candidate,
              r.name,
              (r.score * 100).toFixed(2),
              r.covered,
              skills.length,
              r.applied,
              skills.filter((_, i) => r.levels[i] === '0').join(', '),
              must.filter((s) => r.levels[skills.indexOf(s)] !== '0').join(', '),
              must.filter((s) => Number(r.levels[skills.indexOf(s)]) < 2).join(', '),
              bundle.label === 'Hybrid' ? 'Full match' : 'Skill count only',
            ]
              .map(safe)
              .join(','),
          ),
        ].join('\r\n');
        return downloadText('candidate-ranking.csv', '\ufeff' + csv, 'text/csv;charset=utf-8');
      }
      case 'serverLookup':
        return send('check', { username: $('#username').value });
      case 'run':
        if (editing || $('#text')?.value.trim())
          return warn('Extract the new skills before running a match.');
        if (!skills.length || !docs.length)
          return warn(
            !skills.length
              ? 'Add a job description or enter job skills first.'
              : 'Upload at least one candidate resume.',
          );
        return advance(
          (pipeline.active = {
            kind: 'score',
            page,
            total: d.docCount,
            done: 0,
            skipped: [],
            prepared: false,
          }),
        );
      case 'toggleThird':
        if (compareIDs.length < 3) compareIDs.push(rows.find((r) => !compareIDs.includes(r.id)).id);
        else compareIDs.pop();
        send('comparePick', { values: compareIDs });
        break;
      case 'export':
        exportKit();
        break;
    }
  }
  function readFile(f) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onerror = () => reject(Error('Could not read ' + f.name));
      reader.onload = () => resolve({ name: f.name, payload: String(reader.result).split(',')[1] });
      reader.readAsDataURL(f);
    });
  }
  const fileKey = (id) => mode + '/' + id;
  const bridge = Symbol.for('resume-matcher.upload.v2');
  if (!window[bridge] || window[bridge].session !== d.session) window[bridge] = { session: d.session };
  const pipeline = window[bridge];
  if (!d.batch || setup || page === 'runs') pipeline.rank = null;
  if (page === 'ranking' && pipeline.rank) {
    searchText = pipeline.rank.searchText;
    rankPage = pipeline.rank.rankPage;
    filterSkill = pipeline.rank.filterSkill < skills.length ? pipeline.rank.filterSkill : -1;
  }
  pipeline.files ??= new Map();
  if (page === 'single' && pipeline.pendingFile) {
    if (d.receipt?.ids?.[0]) pipeline.files.set(fileKey(d.receipt.ids[0]), pipeline.pendingFile);
    pipeline.pendingFile = null;
  }
  const fmt = (n) => Number(n).toLocaleString();
  function duration(seconds) {
    const whole = Math.max(0, Math.floor(seconds));
    return [Math.floor(whole / 60), whole % 60].map((n) => String(n).padStart(2, '0')).join(':');
  }
  function setSkillFilter(i) {
    filterSkill = i;
    rankPage = 0;
    $('#filterSkill').value = String(i);
    all('[data-show-skill]').forEach((x) =>
      x.setAttribute('aria-pressed', String(Number(x.dataset.showSkill) === i)),
    );
    $('#ranktable').innerHTML = rankTable();
  }
  function tallyView() {
    const stats = skills
      .map((t, i) => ({ t, i, n: rows.filter((r) => Number(r.levels[i]) >= 2).length }))
      .sort((a, b) => Number(must.includes(b.t)) - Number(must.includes(a.t)) || b.n - a.n);
    const target = must.length ? must : skills;
    const ids = target.map((t) => skills.indexOf(t));
    const full = rows.filter((r) => ids.every((i) => Number(r.levels[i]) > 0)).length;
    const withExamples = rows.filter((r) => ids.every((i) => Number(r.levels[i]) >= 2)).length;
    return `<section class="snapshot" aria-label="Screening summary">
       <div class="miniCounts"><div><small>Resumes checked</small><b>${fmt(rows.length)}</b></div>
       <div><small>All ${must.length ? 'must-haves' : 'skills'} found</small><b>${fmt(full)}</b></div>
       <div><small>Examples for each</small><b>${fmt(withExamples)}</b></div></div>
       <div class="breakdown"><b>Work examples</b><small>Choose a skill to filter</small>
       <div class="skillBars">${stats
         .slice(0, 4)
         .map(
           ({ i, n, t }) =>
             `<button data-show-skill="${i}" aria-pressed="${i === filterSkill}" title="${h(t)} examples"><span>${must.includes(t) ? '★ ' : ''}${h(t)}</span><i><em style="width:${(100 * n) / rows.length}%"></em></i><strong>${fmt(n)}</strong></button>`,
         )
         .join('')}</div></div>
     </section>`;
  }
  function startupGraphic(done, total) {
    const ticks = Array.from({ length: 40 }, (_, i) => {
      const group = Math.floor((i * total) / 40);
      const fill = group < done ? '#ff7846' : group === done ? '#99563a' : '#393735';
      return `<path transform="rotate(${i * 9 + 4.5} 50 50)" d="M50 4V${i % 8 === 0 ? 12 : 10}" stroke="${fill}" stroke-width="3.4" stroke-linecap="round"/>`;
    }).join('');
    return `<svg class="startupDial" aria-hidden="true" viewBox="0 0 100 100" fill="none">
      ${ticks}<circle cx="50" cy="50" r="33" stroke="#413934" fill="#201b18"/>
      <g class="dialSweep"><path d="M50 17a33 33 0 0 1 29 17" stroke="#ff915b" stroke-width="2.1" stroke-linecap="round"/><circle cx="79" cy="34" r="2.7" fill="#ffbb8b"/></g>
      <g stroke="#ff945c" stroke-width="1.6" stroke-linejoin="round"><path d="M34 58l16 8 16-8-16-8z" fill="#773115"/><path d="M34 51l16 8 16-8-16-8z" fill="#b24c21"/><path d="M34 44l16 8 16-8-16-8z" fill="#ff8448"/></g>
    </svg>`;
  }
  function modelView(q) {
    const steps = d.stages,
      n = steps.length,
      ready = q.model?.done || 0;
    const percent = Math.floor((100 * ready) / n);
    return `<div class="bootMain"><div> <h2>Getting ready</h2>
       <div class="bootValue">${percent}<span>%</span><small>${ready} of ${n} steps ready</small></div></div>
       ${startupGraphic(ready, n)}</div>
       <div role="progressbar" class="checkpoints" aria-label="Starting HireLens steps" aria-valuenow="${ready}" aria-valuemin="0" aria-valuemax="${n}" aria-valuetext="${ready} of ${n} steps ready">
       ${steps.map(([label], i) => `<div class="${i < ready ? 'passed' : i === ready ? 'live' : ''}"><i></i><span>${h(label)}</span></div>`).join('')}</div>
       <div class="warmNote" role="status"><div class="row"><i class="led"></i><b>${h(steps[ready]?.[1] || 'Ready to screen')}</b></div>
       <small>${ready === 3 ? 'The first download can take a few minutes.' : ready === 4 ? 'Checking a short example.' : 'Later screenings usually start faster.'}</small></div>`;
  }
  function screeningView(q) {
    const percent = Math.floor((q.done * 100) / Math.max(1, q.total));
    const single = page === 'single';
    const detail = single ? h(docs[0]?.name) : `${fmt(q.done)} <span>of ${fmt(q.total)} analyzed</span>`;
    const intro = single ? 'Analyzing resume' : 'Matching resumes';
    const metrics = single
      ? `<div class="oneName">${icon('file', 17)}<b>${detail}</b></div>`
      : `<div class="runNumbers" role="status"><div><b>${fmt(q.some || 0)}</b><small>At least one skill</small></div>
          <div><b>${fmt(q.all || 0)}</b><small>All ${skills.length} skills</small></div>
          <div><b>${fmt(q.total - q.done)}</b><small>Remaining</small></div></div>`;
    const points = Array.from(
      { length: 56 },
      (_, i) =>
        `<i style="height:${[16, 22, 17, 30, 22, 14, 18, 24, 32, 26, 21, 16, 28, 21][i % 14]}px"></i>`,
    ).join('');
    const phase = q.coverage
      ? 'Skill count only'
      : `${d.stages.length}/${d.stages.length} startup steps complete`;
    return `<div class="screenHeading"><div><h2>${intro}</h2>
        <div class="runCount">${single ? `${skills.length} <span>selected skills</span>` : detail}</div></div>
        ${single ? startupGraphic(5, 5) : `<div class="matchValue">${percent}<span>%</span></div>`}</div>
        <div class="wave${single ? ' reading' : ''}" role="progressbar" aria-label="Resumes analyzed" aria-valuemin="0" aria-valuemax="${q.total}" aria-valuenow="${q.done}" style="--portion:${(q.done * 100) / q.total}%">
          <div aria-hidden="true">${points}</div><div class="lit" aria-hidden="true">${points}</div><em></em>
        </div>${metrics}
        <div class="runNote row">${icon(q.coverage ? 'tag' : 'check', 15)}${phase}</div>`;
  }
  function queueButtons(q) {
    return `<div class="queueControls row">${q.kind === 'score' && page === 'single' ? '' : `<button type="button" class="btn small" id="pauseQ">${q.paused ? 'Resume' : q.pause ? 'Pausing…' : 'Pause'}</button>`}
      <button type="button" class="btn link" id="stopQ" ${q.stop ? 'disabled' : ''}>${q.stop ? 'Stopping…' : 'Stop'}</button></div>`;
  }
  function progress(q) {
    const busy = $('#busy');
    busy.hidden = false;
    q.started ??= Date.now();
    const clock = () => duration((Date.now() - q.started) / 1000);
    const run = q.kind === 'score';
    const boot = run && !q.prepared;
    const label = boot ? 'Starting HireLens' : page === 'single' ? 'Single resume' : 'Candidate ranking';
    const fraction = Math.floor((q.done * 100) / Math.max(1, q.total));
    if (run) {
      busy.innerHTML = `<div class="monitor ${q.paused ? 'onHold' : ''}" role="dialog" aria-label="${label}" aria-modal="true" style="--elapsed:-${Date.now() - q.started}ms">
        <div class="runCap row between"><span>${icon(boot ? 'desk' : page === 'single' ? 'single' : 'ranking', 16)}${label}</span><time>${clock()}</time></div>
        ${boot ? modelView(q) : screeningView(q)}
        <div class="runFooter row between"><small>${q.stop ? 'Stopping after this step' : q.paused ? 'Screening paused' : q.pause ? 'Pausing after this step' : boot ? 'First run can take longer' : page === 'single' ? 'Checking skill evidence' : 'Compared with your JD'}</small>${queueButtons(q)}</div>
        </div>`;
      const time = $('.monitor time');
      const tick = setInterval(() => {
        if (!time.isConnected || pipeline.active !== q) clearInterval(tick);
        else time.textContent = clock();
      }, 1000);
    } else {
      busy.innerHTML = `<div class="workbox"><div class="between row"><b>${q.paused ? 'Paused' : 'Uploading resumes'}</b><span>${fraction}%</span></div>
        <progress aria-label="Files processed" max="${q.total}" value="${q.done}"></progress>
        <div role="status">${fmt(q.done)} of ${fmt(q.total)} processed</div>
        <small>${fmt(q.added)} added · ${fmt(q.skipped.length)} skipped</small>${queueButtons(q)}</div>`;
    }
    const pause = $('#pauseQ');
    if (pause)
      pause.onclick = () => {
        if (q.stop) return;
        if (q.paused) {
          q.paused = false;
          q.pause = false;
          advance(q);
        } else {
          q.pause = !q.pause;
          progress(q);
        }
      };
    $('#stopQ').onclick = () => {
      q.stop = true;
      if (q.waiting || q.reading) progress(q);
      else finish(q);
    };
  }

  function finish(q) {
    if (pipeline.active !== q) return;
    pipeline.active = null;
    q.files = null;
    draw();
    if (q.kind === 'score') {
      if (d.progress != null || d.startup) send('cancelRank');
      return;
    }
    const unprocessed = q.total - q.done;
    const report = `<section class="uploadReport" aria-live="polite"><div class="row between">
      <b>${q.added.toLocaleString()} added · ${q.skipped.length} skipped${unprocessed ? ' · ' + unprocessed + ' remaining' : ''}</b>
      ${q.skipped.length ? '<button type="button" class="btn link" id="skipLog">Save skipped list</button>' : ''}
      </div>${q.skipped.length ? '<small>' + q.skipped.slice(0, 3).map(h).join('<br>') + '</small>' : ''}</section>`;
    $('#local').innerHTML = report;
    if ($('#skipLog'))
      $('#skipLog').onclick = () => downloadText('skipped-resumes.txt', q.skipped.join('\n'));
  }
  function nextItem(q) {
    if (q !== pipeline.active) return;
    if (q.stop || q.done >= q.total) return finish(q);
    if (q.pause) {
      q.paused = true;
      progress(q);
      return;
    }
    advance(q);
  }
  async function advance(q) {
    if (q !== pipeline.active || q.waiting || q.reading || q.paused) return;
    if (q.kind === 'score') {
      if (!q.prepared) {
        q.waiting = send('prepare', { start: !q.model });
        return;
      }
      q.waiting = send(q.done ? 'scoreMore' : 'run', { offset: q.done });
      return;
    }
    q.reading = true;
    progress(q);
    const group = [];
    let bytes = 0;
    for (let i = q.done; i < q.total && group.length < 24; i++) {
      const f = q.files[i];
      if (group.length && bytes + f.size > 8 * 1048576) break;
      bytes += f.size;
      group.push(f);
    }
    const files = await Promise.all(
      group.map(async (f) => {
        if (!/\.(pdf|docx)$/i.test(f.name)) return { name: f.name, skip: 'Choose a PDF or DOCX resume.' };
        if (f.size > d.mb * 1048576) return { name: f.name, skip: 'Exceeds ' + d.mb + ' MB per file.' };
        try {
          return await readFile(f);
        } catch (err) {
          return { name: f.name, skip: 'The browser could not read this file.' };
        }
      }),
    );
    q.reading = false;
    if (q.stop || q !== pipeline.active) return finish(q);
    q.sent = group.length;
    q.waiting = send('files', { files });
  }
  function resumeQueue() {
    if (!setup || (pipeline.active?.page && pipeline.active.page !== page)) {
      pipeline.active = null;
      return;
    }
    let q = pipeline.active;
    if (!q && d.progress != null) {
      q = pipeline.active = {
        kind: 'score',
        page,
        prepared: true,
        ...d.progress,
        total: d.docCount,
        paused: true,
        pause: true,
        skipped: [],
      };
    }
    if (!q) return;
    if (q.waiting && d.ack === q.waiting) {
      q.waiting = null;
      if (q.kind === 'score') {
        if (!q.prepared && d.startup) {
          q.model = d.startup;
          q.prepared = !!(q.model.ready || q.model.failure);
          q.coverage = !!q.model.failure;
        } else if (q.prepared && d.progress != null) {
          Object.assign(q, d.progress);
        } else {
          pipeline.active = null;
          return;
        }
      } else {
        if (!d.receipt) {
          q.stop = true;
          return finish(q);
        }
        q.added += d.receipt.added;
        q.skipped.push(...d.receipt.skipped);
        d.receipt.ids?.forEach((id, i) => {
          if (id) pipeline.files.set(fileKey(id), q.files[q.done + i]);
        });
        q.files.fill(null, q.done, q.done + q.sent);
        q.done += q.sent;
      }
    }
    if (q.waiting || q.reading || q.paused) {
      progress(q);
      return;
    }
    progress(q);
    setTimeout(
      () => {
        if (host.isConnected) nextItem(q);
      },
      q.kind === 'score' && !q.prepared ? 310 : 50,
    );
  }
  async function upload(list, kind) {
    if (!list.length || pipeline.active) return;
    if (kind === 'cv' && batch) {
      const q = (pipeline.active = {
        kind: 'upload',
        files: list,
        total: list.length,
        done: 0,
        added: 0,
        skipped: [],
      });
      return advance(q);
    }
    if (list.length !== 1) return warn('Choose one file for this field.');
    const f = list[0];
    if (!/\.(pdf|docx)$/i.test(f.name) || f.size > d.mb * 1048576)
      return warn('Choose a PDF or DOCX of up to ' + d.mb + ' MB.');
    wait('Reading file…');
    try {
      const file = await readFile(f);
      if (kind === 'cv') pipeline.pendingFile = f;
      kind === 'jd' ? send('job', { file }) : send('files', { files: [file] });
    } catch (err) {
      $('#busy').hidden = true;
      warn(err.message);
    }
  }
  function downloadText(name, text, type = 'text/plain;charset=utf-8') {
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([text], { type }));
    link.download = name;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 3000);
  }
  function publicHandle(raw) {
    const m = raw
      .trim()
      .match(
        /^(?:(?:https?:\/\/)?(?:www\.)?github\.com\/|@)?([A-Za-z0-9][A-Za-z0-9-]{0,38})\/?(?:[?#].*)?$/i,
      );
    return !m || m[1].endsWith('-') || m[1].includes('--') ? '' : m[1];
  }
  function profileLink(raw) {
    const username = publicHandle(raw);
    return username
      ? `<a target="_blank" rel="noopener noreferrer" href="https://github.com/${username}">github.com/${username} ${icon('external', 13)}</a>`
      : '<small>Confirm the candidate’s GitHub account first.</small>';
  }
  function repoLink(raw) {
    const handle = publicHandle(raw);
    return handle
      ? `<a class="btn link" href="https://api.github.com/users/${handle}/repos?type=owner&amp;sort=pushed&amp;per_page=${d.ghPage}" rel="noreferrer" target="_blank">Open public JSON ${icon('external', 14)}</a>`
      : tip('Enter the profile first.');
  }
  async function repoImport(file) {
    const username = publicHandle($('#username').value);
    if (!username) return warn('Confirm the GitHub profile first.');
    if (!file || file.size > 4 * 1024 * 1024) return warn('Choose a public repository JSON file up to 4 MB.');
    try {
      const data = JSON.parse((await file.text()).replace(/^\uFEFF/, ''));
      if (
        !Array.isArray(data) ||
        data.length > d.ghPage ||
        data.some(
          (r) => r.private !== false || r.owner?.login?.toLowerCase() !== username.toLowerCase() || !r.name,
        )
      )
        throw Error();
      const repos = data.map(({ name, private: isPrivate, fork, language, topics, description, owner }) => ({
        name,
        private: isPrivate,
        fork,
        language,
        topics,
        description,
        owner: { login: owner.login },
      }));
      send('browserCheck', { username, repos, imported: true });
    } catch (e) {
      warn('Choose a GitHub public repository list matching this username.');
    }
  }
  async function browserLookup() {
    const username = publicHandle($('#username').value);
    if (!username) return warn('Enter a GitHub username or profile URL without a repository name.');
    const fallback = () => {
      if (!host.isConnected || !$('#username') || publicHandle($('#username').value) !== username) return;
      send('check', { username, browserUnavailable: true });
    };
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 10000);
    wait('Checking public repositories from this browser…');
    try {
      const response = await fetch(
        'https://api.github.com/users/' +
          encodeURIComponent(username) +
          '/repos?type=owner&sort=pushed&per_page=' +
          d.ghPage,
        {
          signal: controller.signal,
          credentials: 'omit',
          referrerPolicy: 'no-referrer',
          redirect: 'error',
          headers: { Accept: 'application/vnd.github+json' },
        },
      );
      if (!response.ok) {
        if (response.status >= 500 || [403, 408, 429].includes(response.status)) return fallback();
        const note =
          response.status === 404
            ? 'GitHub profile not found. Check the username.'
            : 'GitHub returned HTTP ' + response.status + '. Please retry later.';
        $('#busy').hidden = true;
        return warn(note);
      }
      const result = await response.json();
      if (!Array.isArray(result)) throw Error('Unexpected GitHub response');
      const repos = result.map(
        ({ name, private: isPrivate, fork, language, topics, description, owner }) => ({
          name,
          private: isPrivate,
          fork,
          language,
          topics,
          description,
          owner: { login: owner?.login },
        }),
      );
      if (host.isConnected && $('#username') && publicHandle($('#username').value) === username)
        send('browserCheck', { username, repos });
    } catch {
      fallback();
    } finally {
      clearTimeout(timer);
    }
  }

  /* STREAMLIT_REVIEWS */
  /* STUDIO */
  if (pipeline.returnTo && page === 'evidence') evidenceFilter = pipeline.proofFilter || 'All';
  draw();
  resumeQueue();
  afterStudio();
  host.onclick = click;
  host.onsubmit = (e) => {
    e.preventDefault();
    if (e.target.id === 'manual') addSkill();
    if (e.target.id === 'gh' && $('#busy').hidden) browserLookup();
  };
  host.onchange = (e) => {
    const el = e.target;
    if (el.id === 'filterSkill') return setSkillFilter(Number(el.value));
    if (el.id === 'chooser') send('select', { id: el.value });
    if (el.dataset.index !== undefined) {
      compareIDs[+el.dataset.index] = el.value;
      send('comparePick', { values: compareIDs });
    }
    if (el.id === 'repoFile') return repoImport(el.files[0]);
    if (el.dataset.reattach != null) return showSource(el.dataset.reattach, el.files[0]);
    if (el.type === 'file' && el.closest('[data-drop]'))
      upload([...el.files], el.closest('[data-drop]').dataset.drop);
  };
  host.oninput = (e) => {
    const el = e.target;
    if (el.id === 'username') {
      $('#profileLink').innerHTML = profileLink(el.value);
      $('#githubExport').innerHTML = repoLink(el.value);
      $('main > .warn')?.remove();
      $('#local').innerHTML = '';
      all('main .panel.gap').forEach((element) => element.remove());
    }
    if (el.id === 'findCandidate') {
      searchText = el.value;
      rankPage = 0;
      $('#ranktable').innerHTML = rankTable();
      return;
    }
  };
  host.onkeydown = (e) => {
    if (e.key === 'Escape' && !$('dialog.cvDialog')) {
      $('#overlay').innerHTML = '';
    }
    if ((e.key === 'Enter' || e.key === ' ') && e.target.dataset.drop) {
      e.preventDefault();
      e.target.querySelector('input').click();
    }
  };
  host.ondragover = (e) => {
    e.preventDefault();
    e.target.closest('[data-drop]')?.classList.add('drag');
  };
  host.ondragleave = (e) => e.target.closest('[data-drop]')?.classList.remove('drag');
  host.ondrop = (e) => {
    e.preventDefault();
    const el = e.target.closest('[data-drop]');
    if (el) {
      el.classList.remove('drag');
      upload([...e.dataTransfer.files], el.dataset.drop);
    }
  };
}
