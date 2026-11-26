const $ = id => document.getElementById(id);
let step = 0;
let reversed = false;
let revealed = false;
let timer = null;
function prior() {
  const events = CarolDemo.stories[$('scenario').value].events.slice();
  return reversed ? events.reverse() : events;
}
function stop() { clearInterval(timer); timer = null; $('play').textContent = 'Play story'; }
function reset() { stop(); step = 0; reversed = false; revealed = false; render(); }
function next() { if (step < 5) step++; if (step === 5) stop(); render(); }
function render() {
  const story = CarolDemo.stories[$('scenario').value];
  const events = prior();
  const active = step ? (step === 5 ? CarolDemo.target : events[step - 1]) : null;
  const result = CarolDemo.assess(events);
  $('customerName').textContent = story.name;
  $('avatar').textContent = story.avatar;
  $('sceneTitle').textContent = step === 5 ? 'One sign-in. Three perspectives.' : `${story.name} visits the shop`;
  $('narrative').textContent = story.description;
  $('progress').textContent = `${step} / 5 requests`;
  $('requestName').textContent = active ? active.name : 'Waiting for the customer';
  $('requestMeaning').textContent = active ? (step === 5 ? 'Assess this request using only information available when it arrives.' : `The ${active.service.toLowerCase()} service handles this message.`) : 'Press “Send next request” to start.';
  $('requestCode').textContent = active ? active.code : 'No request sent yet';
  $('packet').textContent = active ? active.service : 'Request';
  $('translation').textContent = step === 5 ? 'The outcome of this sign-in is still unknown. Earlier completed responses can supply context.' : active ? `${active.name} is now part of the recorded history.` : 'An API request is a message asking a service to do something.';
  document.querySelectorAll('[data-service]').forEach(el => el.classList.toggle('active', Boolean(active && el.dataset.service === active.service)));
  $('next').disabled = step === 5;
  $('play').disabled = step === 5;
  $('explain').disabled = step !== 5;
  $('explain').textContent = revealed ? 'Hide the illustrative decisions' : 'Reveal the illustrative decisions';
  $('reorder').disabled = step !== 5;
  $('reorder').textContent = reversed ? 'Restore earlier activity' : 'Reverse earlier activity';
  $('historyNote').textContent = reversed ? 'Hypothetical order change: the four earlier events are reversed. The final request stays fixed. This is an input illustration, not a validated experiment.' : 'Earlier completed events provide context. The final request stays the same across all three stories.';
  $('timeline').innerHTML = [...events, CarolDemo.target].map((e, i) => `<li class="${i < step ? 'seen' : ''} ${i === 4 ? 'target' : ''}"><span>${i === 4 ? 'CURRENT REQUEST' : `Earlier event ${i + 1}`}</span><strong>${i < step ? e.name : 'Waiting…'}</strong><small>${i < step ? (i === 4 ? 'Outcome unknown' : e.service) : 'Send the next request'}</small></li>`).join('');
  const visible = events.slice(0, Math.min(step, 4));
  const live = CarolDemo.assess(visible);
  const info = [
    { title: 'This request alone', model: 'RF-Current · Random Forest', input: step === 5 ? 'POST /login — a sign-in request' : 'Waiting for the target sign-in', explanation: 'A trained Random Forest combines votes from decision trees. In this demonstration, the current method and route look ordinary in every story.', decision: result.current, reason: 'The current request alone supplies no warning in this illustration.' },
    { title: 'A prepared activity summary', model: 'RF-History · Random Forest', input: `${live.failures} earlier failures · ${live.unresolved} unresolved after the last successful sign-in`, explanation: 'We prepare counts and event positions for a Random Forest. The prototype includes ordered lags, so this model can also use order.', decision: result.history, reason: `${result.unresolved} unresolved failures remain in the demonstration’s prepared history.` },
    { title: 'Read the activity in order', model: 'LSTM · Long Short-Term Memory', input: live.memory.length ? `Illustrative memory: ${live.memory.join(' → ')}` : 'Memory begins empty', explanation: 'An LSTM learns which information to retain as it reads events. These visible counts are a teaching aid. A trained LSTM has learned numerical states and gates.', decision: result.lstm, reason: `The illustrative state ends at ${result.unresolved} unresolved failures.` }
  ];
  $('models').innerHTML = info.map(m => `<article class="model"><p class="eyebrow">${m.model}</p><h3>${m.title}</h3><div class="input">${m.input}</div><details><summary>How does it work?</summary><p>${m.explanation}</p></details><div class="decision ${revealed ? (m.decision ? 'review' : 'ordinary') : ''}"><strong>${revealed ? (m.decision ? 'Flag for review' : 'No alert') : 'Decision hidden'}</strong><p>${revealed ? m.reason : 'Finish the story, then reveal the decisions.'}</p></div></article>`).join('');
  $('outcome').hidden = !revealed;
  if (revealed) $('outcome').innerHTML = `<div><p class="eyebrow">What the shop owner would receive</p><h2>${result.history ? 'An alert to investigate' : 'No alert in this illustration'}</h2><p>${result.history ? 'Accounts service · repeated unresolved sign-in failures before the current request. Review this activity and consider additional verification.' : 'The illustrated history rules leave this activity unflagged. Monitoring continues.'}</p></div><div><h3>What should the research measure?</h3><p>How many problems were caught? How many customers were flagged unnecessarily? How many problems were missed? How quickly was a decision produced?</p><p>${reversed ? 'Reversing the input does not establish a new ground-truth label.' : story.truth}</p><small>Demonstration rule: flag when at least two earlier failures remain after the last successful sign-in. Both history models use this rule here. Actual model predictions may differ.</small></div>`;
}
$('scenario').onchange = reset;
$('next').onclick = next;
$('reset').onclick = reset;
$('play').onclick = () => { if (timer) { stop(); return; } $('play').textContent = 'Pause'; next(); if (step < 5) timer = setInterval(next, 1600); };
$('explain').onclick = () => { revealed = !revealed; $('explain').textContent = revealed ? 'Hide the illustrative decisions' : 'Reveal the illustrative decisions'; render(); };
$('reorder').onclick = () => { reversed = !reversed; render(); };
$('guide').onclick = () => $('guideDialog').showModal();
$('closeGuide').onclick = () => $('guideDialog').close();
$('present').onclick = async () => { try { if (document.fullscreenElement) await document.exitFullscreen(); else await document.documentElement.requestFullscreen(); } catch { $('present').textContent = 'Use browser full screen'; } };
render();
