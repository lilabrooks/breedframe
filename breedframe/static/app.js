'use strict';
const $ = id => document.getElementById(id);
let current = null, selectedFile = null, polling = null, lastVersion = '', pending = false;
let savedCases = [], displayedView = null;
let runtime = runtimeReadiness(null), healthCheck = null;
let requestPending = false, connectionLost = false;
const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; };
for (const link of document.querySelectorAll('.agent-jump')) link.addEventListener('click', event => {
  event.preventDefault();
  $('agent-workspace').scrollIntoView({ block: 'start' });
  $('agent-workspace').focus({ preventScroll: true });
});
const labels = { inspect_image: 'Inspect image quality', classify_breed: 'Run the breed classifier', classify_region: 'Classify your selected region', request_another_photo: 'Request another photo', finish_assessment: 'Finish the assessment' };
function error(message) { $('error').textContent = message; $('error').hidden = !message; }
async function api(url, options = {}) {
  const response = await fetch(url, options);
  if (!response.ok) { const body = await response.json().catch(() => ({})); throw new Error(typeof body.detail === 'string' ? body.detail : 'The request could not be processed.'); }
  return response.json();
}
function active() { return pending || (current && (['ready','running'].includes(current.status) || current.baseline?.status === 'running')); }
function resumable() { return current && ['awaiting_photo','incomplete','complete'].includes(current.status) && current.photos.length < 3; }
function renderAgentState(caseData) {
  const state = agentFlow(caseData, { requestPending, connectionLost, runtime });
  $('agent-workspace').dataset.tone = state.tone;
  $('agent-workspace').dataset.busy = String(!!state.busy);
  $('agent-workspace').dataset.disconnected = String(!!state.disconnected);
  document.documentElement.classList.toggle('has-live-progress', !!state.busy);
  $('live-progress').hidden = !state.busy;
  $('live-progress').dataset.tone = state.tone;
  $('live-progress').dataset.disconnected = String(!!state.disconnected);
  $('live-title').textContent = state.title || '';
  $('live-badge').textContent = state.badge || '';
  const photo = caseData?.photos.at(-1);
  const attempts = photo && caseData.attempts[photo.id];
  $('live-meta').textContent = [state.disconnected ? 'Waiting for live updates' : 'Working on this Mac', !requestPending && photo ? photo.id.replace('-', ' ') : '', !requestPending && caseData?.baseline?.status !== 'running' && attempts ? `Action ${attempts}` : ''].filter(Boolean).join(' · ');
  $('current-step-label').hidden = !state.busy;
  const stepLabel = state.disconnected ? 'LIVE UPDATES UNAVAILABLE' : state.badge || 'CURRENT ACTIVITY';
  if ($('current-step-label').textContent !== stepLabel) $('current-step-label').textContent = stepLabel;
  const statuses = { ready: 'QUEUED', running: 'INVESTIGATING', awaiting_photo: 'WAITING FOR YOU', incomplete: 'INCOMPLETE', complete: 'ASSESSMENT RECORDED' };
  $('status').textContent = state.badge || statuses[caseData?.status] || 'READY';
  for (const phase of ['choose', 'execute', 'review']) {
    const step = $('flow-' + phase);
    step.classList.toggle('is-active', state.phase === phase);
    step.classList.toggle('is-done', state.completedPhase === phase);
    $('flow-' + phase + '-state').hidden = !state.phase;
    $('flow-' + phase + '-state').textContent = state.phase === phase ? '● NOW' : state.completedPhase === phase ? (phase === 'review' ? '✓ RECEIVED' : '✓ CHOSEN') : 'WAITING';
    if (state.phase === phase) step.setAttribute('aria-current', 'step');
    else step.removeAttribute('aria-current');
  }
  if (state.title && $('status-title').textContent !== state.title) $('status-title').textContent = state.title;
  if (state.detail && $('status-detail').textContent !== state.detail) $('status-detail').textContent = state.detail;
  $('status-dot').classList.toggle('working', state.tone === 'running');
  const latest = caseData?.events.findLast(event => event.kind === 'tool' && event.status === 'ok' && event.photo_id === photo?.id);
  $('latest-evidence').hidden = !state.busy || !latest;
  $('latest-evidence-text').textContent = latest ? `Recorded: ${labels[latest.tool] || 'Tool result'} · event ${latest.id}` : '';
}
function controls() {
  $('case-management').hidden = !current;
  renderAgentState(current);
  for (const id of ['demo-clear','demo-small','demo-resume','baseline-button','new-case','clear-all','region-save','retry-case','finish-partial','delete-case']) $(id).disabled = !!active();
  $('reset-note').textContent = active() ? 'Wait for the current run to stop before clearing the workspace.' : 'Start over with an empty workspace. Previous results stay in Saved cases.';
  $('clear-cases').disabled = !!active() || !savedCases.length || savedCases.some(c => ['ready','running'].includes(c.status));
  for (const button of document.querySelectorAll('#case-list button')) {
    button.disabled = !!active();
    if (button.dataset.caseId === current?.id) button.setAttribute('aria-current', 'true');
    else button.removeAttribute('aria-current');
  }
  for (const id of ['demo-clear','demo-small','demo-resume','baseline-button','region-save','retry-case','focus-upload','photo-input']) $(id).disabled = !!active() || !runtime.ready;
  $('drop-zone').classList.toggle('unavailable', !runtime.ready);
  $('upload-button').disabled = !selectedFile || !!active() || !runtime.ready;
  $('upload-button').replaceChildren(document.createTextNode(selectedFile ? (resumable() ? 'Add photo & resume case' : 'Start local investigation') : 'Choose a photo first'), el('span', '', '↗'));
  if (current) {
    const p = current.photos.at(-1);
    $('region-editor').hidden = !!active() || !!p.regions?.length || (current.attempts[p.id] || 0) > 4;
    $('select-subject').hidden = current.assessment.action !== 'select' || $('region-editor').hidden;
    $('retake').hidden = !current.assessment.action || !resumable();
    $('select-subject').disabled = $('retake').disabled = !!active() || !runtime.ready;
    $('review-subject').disabled = !!active();
    $('cancel-case').hidden = !['ready','running'].includes(current.status);
    $('cancel-case').disabled = !!current.cancel_pending;
    $('cancel-note').hidden = !current.cancel_pending;
    $('retry-case').hidden = current.status !== 'incomplete' || current.attempts[p.id] >= 6;
    $('finish-partial').hidden = !['awaiting_photo','incomplete'].includes(current.status);
    $('delete-case').hidden = false;
    $('report-export').hidden = false; $('report-export').href = `/api/cases/${current.id}/report`;
  }
  $('upload-label').textContent = selectedFile ? selectedFile.name : resumable() ? 'Add another view of the same dog.' : 'Choose a photo to investigate';
}
function renderRuntime(health, hadSetupFocus = false) {
  const restoreFocus = runtime.ready && (hadSetupFocus || $('model-readiness').contains(document.activeElement));
  $('model-readiness').hidden = runtime.ready;
  if ($('runtime').textContent !== runtime.badge) $('runtime').textContent = runtime.badge;
  for (const [id, value] of [['readiness-title', runtime.title], ['readiness-detail', runtime.detail]]) {
    if ($(id).textContent !== (value || '')) $(id).textContent = value || '';
  }
  $('controller-status').textContent = health ? `${health.controller || 'Local controller'} · ${health.controller_ready ? 'Available' : health.controller_status === 'offline' ? 'Ollama is not running or reachable' : 'Model missing or version does not match'}` : 'Availability not yet confirmed';
  $('classifier-status').textContent = health ? `ViT + ResNet-50 + SigLIP 2 + RT-DETRv2 · ${health.classifier_detail || (health.classifier_ready ? 'Files available' : 'Check model files')}` : 'Availability not yet confirmed';
  if (health?.controller) $('controller-name').textContent = health.controller;
  controls();
  if (restoreFocus) $('agent-workspace').focus({ preventScroll: true });
}
function checkRuntime() {
  if (healthCheck) return healthCheck;
  const hadSetupFocus = $('model-readiness').contains(document.activeElement);
  $('check-models').disabled = true;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 5000);
  healthCheck = (async () => {
    let health;
    try { health = await api('/api/health', { signal: controller.signal }); runtime = runtimeReadiness(health); }
    catch { runtime = runtimeReadiness(null, { unreachable: true }); }
    finally { clearTimeout(timeout); $('check-models').disabled = false; healthCheck = null; }
    renderRuntime(health, hadSetupFocus);
    return runtime.ready;
  })();
  return healthCheck;
}
$('check-models').onclick = checkRuntime;
window.addEventListener('focus', checkRuntime);
async function startRequest(url, options = {}, needsModels = true) {
  if (active()) return false;
  pending = true; connectionLost = false; controls(); error('');
  try {
    if (needsModels && !await checkRuntime()) return false;
    requestPending = true; controls();
    current = await api(url, { method: 'POST', ...options });
    history.replaceState(null, '', '#'+current.id);
    lastVersion = ''; render(current); poll();
    return true;
  } catch (e) { error(e.message); if (needsModels) await checkRuntime(); return false; }
  finally { pending = false; requestPending = false; controls(); }
}
function chooseFile(file) {
  if (!file || active() || !runtime.ready) return;
  if (file.size > 12*1024*1024) return error('Choose a photo smaller than 12 MiB.');
  selectedFile = file; error(''); controls();
}
$('photo-input').addEventListener('change', e => chooseFile(e.target.files[0]));
$('upload-form').addEventListener('submit', async e => {
  e.preventDefault(); if (!selectedFile) return;
  const data = new FormData(); data.append('photo', selectedFile);
  const url = resumable() ? `/api/cases/${current.id}/photos` : '/api/cases';
  if (await startRequest(url, { body:data })) { selectedFile = null; $('photo-input').value = ''; }
  controls();
});
for (const name of ['dragenter','dragover']) $('drop-zone').addEventListener(name, e => { e.preventDefault(); $('drop-zone').classList.add('drag'); });
for (const name of ['dragleave','drop']) $('drop-zone').addEventListener(name, e => { e.preventDefault(); $('drop-zone').classList.remove('drag'); });
$('drop-zone').addEventListener('drop', e => { if (!active()) chooseFile(e.dataTransfer.files[0]); });
$('demo-clear').onclick = () => startRequest('/api/demo/clear');
$('demo-small').onclick = () => startRequest('/api/demo/small');
$('demo-resume').onclick = () => startRequest(`/api/cases/${current.id}/demo-resume`);
$('focus-upload').onclick = $('retake').onclick = () => {
  $('upload-form').scrollIntoView({block:'center'});
  $('photo-input').click();
};
$('select-subject').onclick = () => {
  $('region-editor').open = true;
  $('region-editor').scrollIntoView({block:'center'});
  $('region-editor').querySelector('summary').focus({preventScroll:true});
};
$('review-subject').onclick = async () => {
  const review = {
    photo_id: current.photos.at(-1).id,
    result_id: current.assessment.review_result_id,
    clear: !current.assessment.subject_confirmed
  };
  if (await startRequest(`/api/cases/${current.id}/subject`, {
    headers: {'Content-Type':'application/json'}, body: JSON.stringify(review)
  }, false)) $('match-title').focus();
};
$('baseline-button').onclick = () => startRequest(`/api/cases/${current.id}/baseline`);
function resetWorkspace() {
  if (active()) return;
  $('upload-form').reset();
  // Reload without the case hash to discard all view state and pending callbacks.
  location.href = '/';
}
$('new-case').onclick = resetWorkspace;
$('clear-all').onclick = resetWorkspace;
function showPhoto(caseData, photo) {
  const image = el('img'); image.src = `/api/cases/${caseData.id}/photos/${photo.id}`; image.alt = `Case evidence ${photo.id}, ${photo.width} by ${photo.height} pixels`;
  $('photo-stage').replaceChildren(image, el('span','image-caption',`${photo.id.toUpperCase()} · ${photo.width} × ${photo.height} · LOCAL`));
}
function summarize(event) {
  const o = event.output || {};
  if (event.status === 'running') return 'Executing locally…';
  if (event.status === 'error') return o.error || 'The action failed validation or execution.';
  if (event.tool === 'inspect_image') {
    const finding = o.quality_flags.length ? o.quality_flags.join(', ').replaceAll('_',' ') : o.detection?.status === 'checked' ? 'one possible dog, no quality flags' : 'no pixel-quality flags, dog presence unchecked';
    return `${o.width} × ${o.height} pixels · ${finding}.`;
  }
  if (o.withheld_reason) return 'The models could not support a reliable breed list.';
  if (event.tool === 'classify_breed') return 'Whole-photo ranking recorded. See the assessment for the result.';
  if (event.tool === 'request_another_photo') return `${o.why} Case paused.`;
  if (event.kind === 'user_region') return 'You selected a region on this photo. Its bounds and source are recorded.';
  if (event.kind === 'user_action' && o.action === 'review_subject') return o.clear
    ? `You confirmed one clear dog for event ${o.result_id}. No new classification ran.`
    : `You undid the confirmation for event ${o.result_id}.`;
  if (event.kind === 'user_action') return o.action === 'finish_partial' ? 'You saved a partial assessment with the available evidence.' : 'You retried the case with its remaining action budget.';
  if (event.tool === 'classify_region') return o.quality_flags?.length ? 'Selection unsuitable. No breeds ranked.' : 'Ranking recorded for your selection. It shares its parent photo’s vote.';
  if (event.tool === 'finish_assessment' && o.version === 2) return o.comparison.summary;
  if (event.tool === 'finish_assessment') return o.outcome === 'inconclusive' ? 'The agent concluded that the evidence is insufficient.' : `The agent selected classifier event ${o.selected_result_id}. Scores copied from that result.`;
  return 'Recorded application event.';
}
function renderCandidates(host, candidates) {
  host.replaceChildren();
  candidates.forEach((candidate,i) => {
    const row = el('div','candidate'), body = el('div');
    body.append(el('div','candidate-name',candidate.display_label));
    const bar = el('div','bar'), fill = el('div','bar-fill'); fill.style.width = `${candidate.score*100}%`; bar.append(fill); body.append(bar);
    row.append(el('span','rank',String(i+1).padStart(2,'0')),body,el('span','score',candidate.score_text)); host.append(row);
  });
}
function render(caseData) {
  const version = JSON.stringify(caseData);
  if (version === lastVersion) return;
  lastVersion = version;
  const photo = caseData.photos.at(-1);
  const view = [caseData.id, photo.id, photo.regions?.at(-1)?.id, caseData.runs.length, caseData.assessment.subject_confirmed].join('/');
  if (displayedView !== view) {
    displayedView = view;
    for (const id of ['region-editor','model-guesses','comparison','assessment-notes','baseline-area']) $(id).open = false;
    for (const detail of document.querySelectorAll('[data-event][open]')) detail.open = false;
  }
  const openDetails = new Set([...document.querySelectorAll('[data-event][open]')].map(x => x.dataset.event));
  const scroll = $('trace').scrollTop;
  const followLatest = $('trace').scrollHeight - scroll - $('trace').clientHeight < 48;
  $('photo-count').textContent = `${caseData.photos.length} ${caseData.photos.length === 1 ? 'photo' : 'photos'} added`;
  showPhoto(caseData, caseData.photos.at(-1));
  $('thumbnails').replaceChildren();
  if (caseData.photos.length > 1) for (const p of caseData.photos) {
    const b = el('button','thumb'); const im = el('img'); im.src = `/api/cases/${caseData.id}/photos/${p.id}`; im.alt = p.id;
    b.append(im, el('span','',`${p.width}×${p.height}`)); b.onclick = () => showPhoto(caseData,p); $('thumbnails').append(b);
  }
  const statuses = { ready: 'QUEUED', running: 'INVESTIGATING', awaiting_photo: 'WAITING FOR YOU', incomplete: 'INCOMPLETE', complete: 'ASSESSMENT RECORDED' };
  $('status').textContent = statuses[caseData.status] || 'READY';
  renderAgentState(caseData);
  $('activity-count').textContent = `${caseData.events.length} recorded ${caseData.events.length === 1 ? 'event' : 'events'}`;
  const controllerName = caseData.controller || caseData.events.findLast(event => event.controller?.model)?.controller.model || 'Local controller';
  $('controller-name').textContent = controllerName;
  $('trace').replaceChildren();
  for (const event of caseData.events) {
    const block = el('div','event'+(event.status === 'error' ? ' error-event' : event.status === 'running' ? ' running-event' : ''));
    const head = el('div','event-header');
    head.append(el('h3','',`${String(event.id).padStart(2,'0')}  ${labels[event.tool] || (event.kind === 'user_region' ? 'Region selected by you' : event.kind === 'user_action' ? 'Your case action' : 'Controller response rejected')}`), el('span','event-time',event.status === 'running' ? 'RUNNING' : `${event.status === 'error' ? 'FAILED · ' : ''}${((event.controller_seconds || 0)+(event.seconds || 0)).toFixed(1)}s`));
    const origin = el('div', 'event-origin');
    origin.append(el('span', 'actor', actionOrigin(event)));
    if (event.photo_id) origin.append(el('span', '', event.photo_id.replaceAll('-', ' ')));
    origin.append(el('span', '', event.status === 'running' ? 'In progress' : event.status === 'error' ? 'Failed' : 'Recorded'));
    block.append(el('span','event-dot'), head, origin, el('p','event-summary',summarize(event)));
    const detail = el('details'); detail.dataset.event = String(event.id); detail.open = openDetails.has(String(event.id));
    detail.append(el('summary','','Inspect input & result'), el('pre','',JSON.stringify({input:event.input,output:event.output,controller:event.controller},null,2)));
    block.append(detail); $('trace').append(block);
  }
  if (!caseData.events.length) $('trace').append(el('p','subtle','Waiting for the local controller’s first decision…'));
  $('trace').scrollTop = followLatest ? $('trace').scrollHeight : scroll;
  $('budget').textContent = `${caseData.attempts[photo.id] || 0} / 6 attempts · ${photo.id}`;
  $('duration').textContent = caseData.runs.length ? `${caseData.runs.reduce((s,r)=>s+r.seconds,0).toFixed(1)}s recorded locally` : 'Scout + vision model · local';
  $('request-panel').hidden = caseData.status !== 'awaiting_photo';
  if (caseData.request) { $('request-text').textContent = caseData.request.message; $('request-why').textContent = caseData.request.why; }
  $('demo-resume').hidden = !caseData.demo || !resumable() || caseData.photos[0].width !== 48 || caseData.photos.length > 1;
  const { report, comparison, assessment } = caseData;
  const { candidates, possible_matches, guesses, source, score_note } = assessment;
  const hasMatches = candidates.length || possible_matches.length;
  $('result-tag').textContent = assessment.tag;
  $('report-intro').hidden = true;
  $('match-summary').hidden = false;
  $('match-title').textContent = assessment.title;
  $('retake').textContent = assessment.photo_rejected ? 'Choose a clearer photo' : 'Try another photo';
  $('possible-matches').hidden = !possible_matches.length;
  $('possible-matches').replaceChildren(...possible_matches.map(label => el('li', '', label)));
  $('match-score').textContent = assessment.detail;
  $('match-score').classList.toggle('match-score', !!candidates.length);
  $('match-context').textContent = assessment.context;
  $('match-source').textContent = hasMatches ? source : '';
  $('score-note').textContent = candidates.length ? score_note : '';
  const needsReview = assessment.review_result_id !== null;
  $('review-subject').hidden = !needsReview;
  $('review-subject').textContent = assessment.subject_confirmed ? 'Undo dog confirmation' : 'Yes, I see one clear dog';
  $('review-subject').className = assessment.subject_confirmed ? 'text-button' : 'button small-button';
  $('review-image').hidden = !needsReview || assessment.subject_confirmed;
  $('review-image').replaceChildren();
  if (!$('review-image').hidden) {
    const image = el('img'), region = photo.regions?.at(-1);
    const url = `/api/cases/${caseData.id}/photos/${photo.id}`;
    image.src = region ? `${url}/regions/${region.id}` : url;
    image.alt = region ? 'Selected area to check' : 'Current photo to check';
    $('review-image').append(image);
  }
  renderCandidates($('candidates'), candidates);
  $('model-guesses').hidden = !guesses.length;
  $('guess-toggle').textContent = hasMatches ? 'See breed rankings and model scores' : 'See model guesses';
  $('guess-note').textContent = score_note;
  $('guess-source').textContent = source || '';
  renderCandidates($('guess-list'), guesses);
  $('guess-export').href = $('comparison-export').href = `/api/cases/${caseData.id}/report?include_guesses=true`;
  const hasHistory = comparison.views.length > 1 || photo.regions?.length || comparison.views[0].rankings.length > 1;
  $('comparison').hidden = !hasHistory || ['ready','running'].includes(caseData.status);
  $('comparison-export').hidden = !!guesses.length || !comparison.views.some(v => v.rankings.some(r => r.candidates.length));
  renderComparison(caseData, comparison);
  $('assessment-notes').hidden = ['ready','running'].includes(caseData.status);
  $('uncertainty').hidden = false;
  $('uncertainty').replaceChildren();
  if (report) $('uncertainty').append(el('p','',`Recorded outcome · ${report.outcome.replaceAll('_',' ')}.`));
  if (report && !report.version) $('uncertainty').append(el('p','','This report predates the current comparison policy.'));
  for (const message of comparison.blockers) $('uncertainty').append(el('p','',message));
  $('uncertainty').append(el('p','',`ViT evidence · ${comparison.policy_note}`), el('p','','The detector can miss dogs and mistake objects for them. The text controller cannot independently check visible features.'));
  $('baseline-area').hidden = !caseData.allow_direct_comparison;
  const baseline = caseData.baseline;
  $('baseline-result').replaceChildren();
  if (caseData.direct_guesses.length) {
    const guesses = el('div');
    renderCandidates(guesses, caseData.direct_guesses);
    $('baseline-result').append(el('p','',`${photo.id} · whole photo · ViT · ${baseline.seconds.toFixed(2)}s. Raw scores are uncalibrated.`), guesses);
  } else if (baseline?.status === 'running' || baseline?.status === 'failed') {
    $('baseline-result').textContent = baseline.status === 'running' ? 'Running one direct classifier pass…' : baseline.error;
  }
  $('export').hidden = false; $('export').href = `/api/cases/${caseData.id}`; $('export').target = '_blank';
  controls();
}
function poll() {
  clearTimeout(polling);
  polling = setTimeout(async () => {
    if (!current) return;
    try { current = await api(`/api/cases/${current.id}`); if (connectionLost) error(''); connectionLost = false; renderAgentState(current); render(current); if (active()) poll(); else loadCases(); }
    catch (e) { connectionLost = true; renderAgentState(current); error('Progress connection interrupted. '+e.message); poll(); }
  },1000);
}
async function loadCases() {
  try {
    const cases = await api('/api/cases'); savedCases = cases; $('case-list').replaceChildren();
    const statuses = { new: 'Ready to start', ready: 'Queued', running: 'Investigation in progress', awaiting_photo: 'Waiting for another photo', incomplete: 'Stopped early · can be reopened', complete: 'Results ready' };
    if (!cases.length) $('case-list').append(el('p','small','No saved cases yet. Upload a photo or try a demo to get started.'));
    for (const c of cases) {
      const b = el('button','saved-case'); b.type = 'button'; b.dataset.caseId = c.id;
      const photo = c.photos.at(-1);
      if (photo) {
        const preview = el('img'); preview.src = `/api/cases/${c.id}/photos/${photo.id}`; preview.alt = ''; preview.loading = 'lazy'; preview.width = 60; preview.height = 48;
        b.append(preview);
      }
      const label = el('span','saved-case-label');
      label.append(el('strong','',`${c.photos.length} ${c.photos.length === 1 ? 'photo' : 'photos'}`), el('span','',statuses[c.status] || 'Saved assessment'));
      const arrow = el('span','saved-case-arrow','↗'); arrow.setAttribute('aria-hidden','true');
      b.append(label, arrow);
      b.onclick = async () => {
        if (active()) return;
        pending = true; controls(); error('');
        try {
          current = await api(`/api/cases/${c.id}`); history.replaceState(null,'','#'+c.id); lastVersion=''; render(current);
        } catch(e) { error(e.message); }
        finally { pending = false; controls(); if(active()) poll(); }
      };
      $('case-list').append(b);
    }
    controls();
  } catch(e) { error(e.message); }
}
function renderComparison(caseData, comparison) {
  const host = $('comparison-views'); host.replaceChildren();
  if (!comparison) return;
  for (const view of comparison.views) {
    const card = el('section','evidence-view');
    const image = el('img'); image.src = `/api/cases/${caseData.id}/photos/${view.photo_id}`; image.alt = view.photo_id;
    card.append(image, el('h3','',view.photo_id.replace('-',' ').toUpperCase()));
    card.append(el('p','small',view.quality_flags.length ? 'Quality concerns: '+view.quality_flags.join(', ').replaceAll('_',' ') : view.inspection_event_id ? `Inspection event ${view.inspection_event_id}: no quality flag.` : 'Not yet inspected.'));
    for (const ranking of view.rankings) {
      if (ranking.region_id) {
        const crop = el('img'); crop.src = `/api/cases/${caseData.id}/photos/${view.photo_id}/regions/${ranking.region_id}`; crop.alt = 'Your selected region'; card.append(crop);
      }
      card.append(el('p','small',`Event ${ranking.event_id} · ${ranking.region_id ? 'your region' : 'whole photo'}${ranking.weak_scores ? ' · weak scores' : ''}`));
      if (ranking.quality_flags.length) card.append(el('p','small','Excluded from comparison · '+ranking.quality_flags.join(', ').replaceAll('_',' ')));
      if (!ranking.candidates.length) continue;
      if (ranking.needs_confirmation) card.append(el('p','small','Excluded from comparison · unconfirmed subject'));
      if (ranking.subject_confirmed) card.append(el('p','small','You confirmed one clear dog.'));
      if (ranking.suggestions?.candidates?.length) {
        card.append(el('p','small','ResNet-50 · breed suggestions'));
        for (const c of ranking.suggestions.candidates) card.append(el('p','view-rank',`${c.label} · ${(c.score*100).toFixed(1)}% model score · overall rank ${c.native_rank}`));
      }
      card.append(el('p','small','ViT · breed evidence'));
      for (const c of ranking.candidates) card.append(el('p','view-rank',`${c.label.replaceAll('_',' ')} · ${(c.score*100).toFixed(1)}% model score${c.unresolved_label ? ' · label incomplete' : ''}`));
    }
    if (!view.rankings.length) card.append(el('p','small','No classification recorded.'));
    host.append(card);
  }
}
$('finish-partial').onclick = () => startRequest(`/api/cases/${current.id}/finish-partial`, {}, false);
$('retry-case').onclick = () => startRequest(`/api/cases/${current.id}/retry`);
$('cancel-case').onclick = async () => {
  try { await api(`/api/cases/${current.id}/cancel`, {method:'POST'}); current.cancel_pending = true; controls(); poll(); }
  catch(e) { error(e.message); }
};
$('clear-cases').onclick = async () => {
  if ($('clear-cases').disabled) return;
  if (!confirm('Permanently delete ALL saved cases, including their photos and reports? This also deletes any case currently open. This cannot be undone.')) return;
  pending = true; controls(); error(''); $('clear-cases-status').hidden = true;
  try {
    await api('/api/cases', {method:'DELETE',headers:{'Content-Type':'application/json'},body:'{}'});
    if (current) { location.href = '/#saved-cases'; return; }
    await loadCases();
    $('clear-cases-status').textContent = 'Saved cases cleared.'; $('clear-cases-status').hidden = false;
  } catch(e) { error(e.message); await loadCases(); }
  finally { pending = false; controls(); }
};
$('delete-case').onclick = async () => {
  if (!confirm('Delete this case and all of its local photos and reports?')) return;
  try { await api(`/api/cases/${current.id}`, {method:'DELETE',headers:{'Content-Type':'application/json'},body:'{}'}); location.href='/'; }
  catch(e) { error(e.message); }
};
let regionImage = null, regionPhotoId = null, regionCaseId = null, box = null, dragStart = null;
const canvas = $('region-canvas');
function drawRegion() {
  if (!regionImage?.naturalWidth) return;
  const ctx = canvas.getContext('2d'); ctx.drawImage(regionImage,0,0,canvas.width,canvas.height);
  if (!box) return;
  const x = box.left * canvas.width, y = box.top * canvas.height;
  const width = (box.right - box.left) * canvas.width, height = (box.bottom - box.top) * canvas.height;
  ctx.beginPath();
  ctx.rect(0, 0, canvas.width, canvas.height);
  ctx.rect(x, y, width, height);
  ctx.fillStyle = 'rgba(15, 24, 52, .48)';
  ctx.fill('evenodd');
  ctx.strokeStyle = '#e2fb8b';
  ctx.lineWidth = 3;
  ctx.strokeRect(x, y, width, height);
}
$('region-editor').addEventListener('toggle', () => {
  if (!$('region-editor').open || !current) return;
  const p = current.photos.at(-1);
  regionPhotoId = p.id; regionCaseId = current.id; dragStart = null;
  box = suggestedRegion(current.comparison.views.at(-1).detection);
  $('region-hint').textContent = box
    ? 'Keep one dog in the box from ears to paws. Leave every part of other dogs outside. Drag to redraw or edit the percentages.'
    : 'Draw a box around one dog’s face and body or enter the bounds below. Leave every part of other dogs outside.';
  for (const k of ['left','top','right','bottom']) $('region-'+k).value = box ? (box[k]*100).toFixed(1) : ['left','top'].includes(k) ? '0' : '100';
  const image = new Image();
  regionImage = image;
  canvas.width = 0;
  image.onload = () => {
    if (image !== regionImage) return;
    canvas.width = Math.min(800,image.naturalWidth);
    canvas.height = Math.max(1, Math.round(canvas.width*image.naturalHeight/image.naturalWidth));
    drawRegion();
  };
  image.src=`/api/cases/${current.id}/photos/${p.id}`;
});
function point(e) { const r=canvas.getBoundingClientRect(); return {x:Math.max(0,Math.min(1,(e.clientX-r.left)/r.width)),y:Math.max(0,Math.min(1,(e.clientY-r.top)/r.height))}; }
canvas.addEventListener('pointerdown',e=>{dragStart=point(e);canvas.setPointerCapture(e.pointerId);});
canvas.addEventListener('pointermove',e=>{
  if(!dragStart)return; const p=point(e);
  box={left:Math.min(p.x,dragStart.x),top:Math.min(p.y,dragStart.y),right:Math.max(p.x,dragStart.x),bottom:Math.max(p.y,dragStart.y)};
  for(const k of ['left','top','right','bottom']) $('region-'+k).value=(box[k]*100).toFixed(1); drawRegion();
});
canvas.addEventListener('pointerup',()=>{dragStart=null;});
canvas.addEventListener('pointercancel',()=>{dragStart=null;});
for(const k of ['left','top','right','bottom']) $('region-'+k).oninput=()=>{
  box=Object.fromEntries(['left','top','right','bottom'].map(key=>[key,Number($('region-'+key).value)/100])); drawRegion();
};
$('region-save').onclick=async()=>{
  if (!regionPhotoId || regionPhotoId !== current.photos.at(-1).id || regionCaseId !== current.id) return error('Reopen region selection for the current photo.');
  if (!box) return error('Draw a box or enter the bounds for one dog first.');
  for (const field of document.querySelectorAll('.region-fields input')) if (!field.reportValidity()) return;
  const bounds=Object.fromEntries(['left','top','right','bottom'].map(key=>[key,Number($('region-'+key).value)/100]));
  if (await startRequest(`/api/cases/${current.id}/regions`,{headers:{'Content-Type':'application/json'},body:JSON.stringify({photo_id:regionPhotoId,...bounds})})) $('region-editor').open=false;
};
async function initialize() {
  controls();
  checkRuntime();
  setInterval(checkRuntime, 10000);
  if (location.hash === '#saved-cases') $('saved-cases').open = true;
  try {
    const id = location.hash.slice(1);
    if (/^[a-f0-9]{32}$/.test(id)) { current = await api(`/api/cases/${id}`); render(current); if(active()) poll(); }
    await loadCases();
  } catch(e) { error(e.message); }
}
initialize();
