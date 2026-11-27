const $=id=>document.getElementById(id);
let phase=0, revealed=0, memoryStep=0, reversed=false, basket=0, vote='', timer=null, guided=false;
let packetAnimation=null, soundContext=null;
const chapters=['Explore the shop','Make your decision','Reveal the history','Compare the approaches','Understand the result'];
const titles=['Every click starts a conversation.','Would you investigate this sign-in?','A request has a past.','Same evidence. Three approaches.','What would the shop owner receive?'];
const subtitles=['You’re the customer. Choose a bag and watch the shop’s services respond.','The current request looks identical in every story. Decide before revealing the history.','Watch earlier completed events arrive, oldest first.','Follow the inputs. Then reveal the illustrative decisions.','An alert is a prompt to investigate. Compare the consequences of getting it right or wrong.'];
const icons={ordinary:'▤',failure:'!',recovery:'✓',unknown:'?'};
function events(){return ShopEngine.history($('scenario').value,Number($('length').value),reversed);}
function stop(){clearInterval(timer);timer=null;$('play').textContent='Play';}
function speed(){return Number($('speed').value);}
function reduced(){return $('motion').checked;}
function beep(){if(!$('sound').checked)return;try{soundContext ||= new (window.AudioContext||window.webkitAudioContext)();soundContext.resume();const oscillator=soundContext.createOscillator(),gain=soundContext.createGain();oscillator.connect(gain);gain.connect(soundContext.destination);oscillator.frequency.value=520;gain.gain.setValueAtTime(.035,soundContext.currentTime);gain.gain.exponentialRampToValueAtTime(.001,soundContext.currentTime+.12);oscillator.start();oscillator.stop(soundContext.currentTime+.12);}catch{$('sound').checked=false;}}
function send(event){
 const packet=$('packet'),network=$('network');packetAnimation?.cancel();
 document.querySelectorAll('.service').forEach(el=>el.classList.remove('active'));
 const service=$('service'+event.service);service.classList.add('active');
 $('requestCode').textContent=`${event.method} ${event.route}`;
 $('requestCaption').textContent=event.kind==='unknown'?'The current sign-in has arrived. Its outcome is unknown.':`${event.title}: a message handled by ${event.service}.`;
 $('networkStatus').textContent=event.kind==='unknown'?'Assessment pending':event.kind==='failure'?'Earlier failed response':'Earlier completed request';
 packet.className='packet '+event.kind;packet.textContent=event.kind==='unknown'?'SIGN IN':event.kind==='failure'?'ATTEMPT':'REQUEST';
 const origin=network.getBoundingClientRect();
 const center=el=>{const r=el.getBoundingClientRect();return {x:r.left-origin.left+r.width/2-35,y:r.top-origin.top+r.height/2-13};};
 const points=[$('browserNode'),$('gatewayNode'),service].map(center);
 packet.hidden=false;
 if(reduced()){packet.hidden=true;return;}
 packetAnimation=packet.animate(points.map(p=>({transform:`translate(${p.x}px,${p.y}px)`,opacity:1})),{duration:Math.min(speed()*.8,1500),easing:'ease-in-out',fill:'forwards'});
 packetAnimation.onfinish=()=>{packet.hidden=true;service.classList.remove('pulse');void service.offsetWidth;service.classList.add('pulse');};beep();
}
function reset(toVote=false){stop();packetAnimation?.cancel();$('packet').hidden=true;phase=toVote?1:0;revealed=0;memoryStep=0;reversed=false;basket=0;vote='';$('shopFeedback').textContent='Click “View bag” to send your first API request.';document.querySelectorAll('.service').forEach(el=>el.classList.remove('active','pulse'));render();if(toVote)send(ShopEngine.target);}
function next(){
 if(phase===0){phase=1;stop();render();send(ShopEngine.target);return;}
 if(phase===1){stop();$('voteMessage').textContent='Choose an audience response above to reveal the history.';return;}
 if(phase===2){if(revealed<events().length){revealed++;render();send(events()[revealed-1]);return;}phase=3;memoryStep=0;render();return;}
 if(phase===3){if(memoryStep<events().length){memoryStep++;render();beep();return;}phase=4;stop();render();return;}
}
function chooseVote(value){vote=value;phase=2;revealed=0;stop();render();}
function togglePlay(){if(timer){stop();render();return;}if(phase===1){next();return;}if(phase===4)return;next();if(phase!==1&&phase!==4){timer=setInterval(next,speed());$('play').textContent='Pause';}render();}
function render(){
 const story=ShopEngine.stories[$('scenario').value],history=events(),result=ShopEngine.assess(history);
 $('chapter').textContent=(guided?'GUIDED PRESENTATION · ':'')+chapters[phase];$('headline').textContent=titles[phase];$('subtitle').textContent=subtitles[phase];
 $('customer').textContent=story.name;$('customerRole').textContent=story.role;$('avatar').textContent=story.initial;$('basketCount').textContent=basket;
 $('votePanel').hidden=phase!==1;$('historyPanel').hidden=phase<2;$('modelPanel').hidden=phase<3;$('outcomePanel').hidden=phase<4;
 for(const id of ['browse','add','basketButton','signIn'])$(id).disabled=phase!==0;
 $('reverse').disabled=phase<3;$('reverse').textContent=reversed?'Restore original order':'Reverse earlier events';
 $('orderNote').textContent=reversed?'Hypothetical rearrangement: the same earlier events have a new order. The current sign-in stays fixed. A real altered workflow would need its labels checked.':`Showing ${history.length} earlier events. ${vote?'Audience choice: '+vote+'. ':''}The current sign-in stays fixed.`;
 $('timeline').innerHTML=history.map((e,i)=>`<div class="event ${i<revealed?'visible '+e.kind:''} ${i===revealed-1&&phase===2?'just-arrived':''}"><span class="event-icon">${i<revealed?icons[e.kind]:'·'}</span><div><small>Earlier ${i+1}</small><strong>${i<revealed?e.title:'Hidden event'}</strong><span>${i<revealed?e.service:'Waiting for context'}</span></div></div>`).join('');
 $('featureTiles').innerHTML=`<div><strong>${result.failures}</strong><span>Earlier failures</span></div><div><strong>${result.unresolved}</strong><span>Unresolved after recovery</span></div><div class="lags"><span>Ordered positions</span><b>${history.map(e=>icons[e.kind]).join('  ')}</b></div>`;
 $('memoryTokens').innerHTML=history.map((e,i)=>`<span class="${i<memoryStep?'read':''} ${i===memoryStep-1?'reading':''}" title="${e.title}" aria-label="${e.title}">${icons[e.kind]}</span>`).join('');
 const count=memoryStep?result.states[memoryStep-1]:0;
 $('memoryCount').textContent=count;$('memoryMeter').style.width=`${count/8*100}%`;
 $('memoryCaption').textContent=memoryStep?`${history[memoryStep-1].title} · ${history[memoryStep-1].kind==='recovery'?'reset the teaching counter':history[memoryStep-1].kind==='failure'?'retain another failure':'keep the context'}`:'Ready to read an event';
 for(const [id,flag] of [['currentDecision',result.current],['historyDecision',result.history],['lstmDecision',result.lstm]]){$(id).className='decision '+(phase===4?(flag?'alert':'clear'):'');$(id).textContent=phase===4?(flag?'Flag for review':'No alert'):'Decision not revealed yet';}
 $('next').textContent=['Assess a sign-in','Choose an audience response',revealed<history.length?'Reveal next event':'Compare the models',memoryStep<history.length?'Read next event':'Reveal decisions','Story complete'][phase];
 $('next').disabled=phase===1||phase===4;$('play').disabled=phase===1||phase===4;$('play').textContent=timer?'Pause':'Play';
 $('stepLabel').textContent=chapters[phase];$('playState').textContent=phase===1?'Waiting for your audience':phase===4?'Try another customer or open measured results':timer?'Playing at your selected speed':'Paused · advance at your own pace';
 if(phase===4){$('alertTitle').textContent=result.history?'Review this sign-in activity':'Continue monitoring';$('alertText').textContent=result.history?`The illustrative history models retain ${result.unresolved} unresolved failed sign-ins. An administrator could review this account activity and request additional verification.`:'The illustrative history models leave this request unflagged. Ordinary-looking activity can continue while monitoring remains active.';$('alertAction').textContent=result.history?'Investigate':'Monitor';
 $('modelOutcomes').innerHTML=[['RF-Current',result.current],['RF-History',result.history],['LSTM',result.lstm]].map(([m,flag])=>`<p><strong>${m}</strong><span>${reversed?'Hypothetical input · outcome label unverified':ShopEngine.outcome(story.truth,flag)}</span></p>`).join('');
 $('truth').textContent=reversed?'Rearranging events changes the input. We do not claim a verified security label for the altered workflow.':`Narrator’s fictional ground truth: ${story.truth==='abuse'?'automated abuse':'legitimate customer'}. This information is withheld from the model inputs.`;
 if(!$('consequenceText').textContent)showExample('caught');}
}
function showExample(which){const examples={caught:{symbol:'✓',title:'A real problem is flagged',text:'An abusive request is flagged. An administrator can investigate and take an appropriate action.',style:'caught'},false:{symbol:'!',title:'A legitimate customer is interrupted',text:'A legitimate customer receives a warning or extra verification. This is a false alarm, even if the activity looked unusual.',style:'false'},missed:{symbol:'…',title:'A problem goes unflagged',text:'An abusive request receives no alert. This is a missed problem. An alerting model alone does not determine whether the application permits the action.',style:'missed'}};
 const e=examples[which];$('consequenceScene').innerHTML=`<div class="consequence-actor">${e.symbol}</div><strong>${e.title}</strong>`;$('consequenceScene').className='consequence-scene '+e.style;$('consequenceText').textContent=e.text;document.querySelectorAll('[data-example]').forEach(b=>b.classList.toggle('chosen',b.dataset.example===which));}
function evidence(){const rows=MEASURED_RESULTS.filter(r=>r.history===Number($('evidenceLength').value));$('evidenceBars').innerHTML=rows.map(r=>`<div><strong>${r.model}</strong><div class="evidence-track"><i style="width:${r.f1*100}%"></i></div><b>F1 ${r.f1.toFixed(3)}</b></div>`).join('');$('evidenceTable').innerHTML=rows.map(r=>`<tr><td>${r.model}</td><td>${(r.precision*100).toFixed(1)}%</td><td>${(r.recall*100).toFixed(1)}%</td><td>${r.f1.toFixed(3)}</td><td>${(r.fpr*100).toFixed(2)}%</td></tr>`).join('');$('evidenceConclusion').textContent=Number($('evidenceLength').value)===8?'At eight earlier requests, all three mean F1 scores are within 0.002. These pilot results do not establish an overall winner.':'The LSTM catches more failures at this history length and raises more false alarms. F1 reflects that trade-off.';}
function viewEvidence(show){stop();$('storyView').hidden=show;$('evidenceView').hidden=!show;$('storyTab').classList.toggle('selected',!show);$('evidenceTab').classList.toggle('selected',show);if(show)evidence();else render();}
$('browse').onclick=()=>{send({title:'View the Kampala tote',method:'GET',route:'/products/tote',service:'Products',kind:'ordinary'});$('shopFeedback').textContent='The Products service returns the bag details.';};
$('add').onclick=()=>{basket++;render();send({title:'Add bag to basket',method:'POST',route:'/basket',service:'Products',kind:'ordinary'});$('shopFeedback').textContent=`${basket} ${basket===1?'bag':'bags'} in your basket. One click sent one request.`;document.querySelector('.bag').classList.remove('added');void document.querySelector('.bag').offsetWidth;document.querySelector('.bag').classList.add('added');};
$('basketButton').onclick=()=>{send({title:'Open basket',method:'GET',route:'/basket',service:'Products',kind:'ordinary'});$('shopFeedback').textContent=`Your basket contains ${basket} ${basket===1?'bag':'bags'}.`;};
$('signIn').onclick=next;$('next').onclick=next;$('play').onclick=togglePlay;$('restart').onclick=()=>reset();$('scenario').onchange=()=>{reset(true);};
$('length').onchange=()=>{stop();revealed=0;memoryStep=0;reversed=false;phase=2;render();};
$('reverse').onclick=()=>{stop();reversed=!reversed;revealed=events().length;memoryStep=0;phase=3;render();};
$('readMemory').onclick=()=>{stop();phase=3;memoryStep=0;render();};
$('speed').onchange=()=>{if(timer){stop();timer=setInterval(next,speed());render();}};
$('motion').checked=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
$('motion').onchange=()=>{document.body.classList.toggle('reduce-motion',reduced());if(reduced()){packetAnimation?.cancel();$('packet').hidden=true;}};$('motion').onchange();
$('voteContinue').onclick=()=>chooseVote('Continue monitoring');$('voteInvestigate').onclick=()=>chooseVote('Investigate');$('voteContext').onclick=()=>chooseVote('Need more context');
document.querySelectorAll('[data-example]').forEach(b=>b.onclick=()=>showExample(b.dataset.example));
$('storyTab').onclick=()=>viewEvidence(false);$('evidenceTab').onclick=()=>viewEvidence(true);$('returnStory').onclick=()=>viewEvidence(false);$('evidenceLength').onchange=evidence;
$('guide').onclick=()=>{stop();$('guideDialog').showModal();};$('closeGuide').onclick=()=>$('guideDialog').close();$('guidedStart').onclick=()=>{guided=true;$('guideDialog').close();viewEvidence(false);$('scenario').value='normal';reset();};
$('fullscreen').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen();}catch{$('fullscreen').textContent='Use browser full screen';}};
document.addEventListener('visibilitychange',()=>{if(document.hidden){stop();render();}});
render();
