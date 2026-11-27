(function(root){
const e=(title,kind,service,route)=>({title,kind,service,route,method:route==='/login'?'POST':'GET'});
const browse=()=>e('Browse products','ordinary','Products','/products');
const basket=()=>e('Open basket','ordinary','Products','/basket');
const fail=()=>e('Sign-in failed','failure','Accounts','/login');
const success=()=>e('Sign-in succeeded','recovery','Accounts','/login');
const stories={
 normal:{name:'Amina',initial:'A',role:'A shopper choosing a bag',narrative:'Amina browses, compares products and checks her basket. She returns to sign in.',truth:'legitimate',events:[browse(),basket(),browse(),success(),browse(),basket(),browse(),basket()]},
 retry:{name:'Brian',initial:'B',role:'A customer who forgot his password',narrative:'Brian makes two failed attempts, then successfully signs in and checks his basket. He returns to the sign-in page.',truth:'legitimate',events:[browse(),basket(),browse(),basket(),fail(),fail(),success(),basket()]},
 suspicious:{name:'Automated visitor',initial:'?',role:'Scripted abusive activity',narrative:'In this fictional scenario, an automated visitor repeats unsuccessful sign-ins and submits another attempt.',truth:'abuse',events:[browse(),basket(),fail(),fail(),fail(),fail(),fail(),fail()]}
};
const target=Object.freeze({title:'Sign in',method:'POST',route:'/login',service:'Accounts',kind:'unknown'});
function history(scenario,length,reverse){const selected=stories[scenario].events.slice(-length);return reverse?selected.reverse():selected;}
function assess(events){let unresolved=0;const states=events.map(event=>{if(event.kind==='failure')unresolved++;if(event.kind==='recovery')unresolved=0;return unresolved;});return {failures:events.filter(e=>e.kind==='failure').length,unresolved,states,current:false,history:unresolved>=2,lstm:unresolved>=2};}
function outcome(truth,flag){return truth==='abuse'?(flag?'Correct alert':'Missed problem'):(flag?'False alarm':'Correct non-alert');}
const api={stories,target,history,assess,outcome};root.ShopEngine=api;if(typeof module!=='undefined')module.exports=api;
})(typeof globalThis!=='undefined'?globalThis:this);
