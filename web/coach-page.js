import {readProfile,baseline} from "/profile.mjs";
import {startPlan,advance,stopPlan} from "/coach-state.mjs";
const $=id=>document.getElementById(id);
const p=readProfile(localStorage);
$("low").value=p.settings.lowMidi;$("high").value=p.settings.highMidi;$("root").value=p.settings.lowMidi;
let state=null,playing=false,context=null;
async function post(path,body){
 const r=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
 const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"请求参数不符合训练条件");return d;
}
$("review").onclick=async()=>{try{
 const p=readProfile(localStorage),s=p.sessions[0];if(!p.settings.enabled||!s)throw Error("请先启用画像并保存一条训练记录");
 const b=baseline(p,s.condition,s.id),o=s.observed;
 // Only numeric summary and task type sent to the local service, no device IDs or raw audio.
 const d=await post("/api/coach/decision",{exercise:s.condition.exercise,target_hz:s.condition.target,quality:s.quality,comfort:s.discomfort,error_cents:o.error,iqr_cents:o.iqr,voiced_fraction:o.voiced,prior_count:b.count,prior_abs_error:b.absError,prior_iqr:b.iqr,event_count:s.eventCount});
 $("decision").textContent=d.message+" "+d.limits;
 $("evidence").replaceChildren();for(const item of d.evidence){const el=document.createElement("div");el.className="history-item";el.textContent=item.id+" · "+item.metric+" = "+JSON.stringify(item.value);$("evidence").append(el);}
 }catch(e){$("decision").textContent=e.message;$("evidence").replaceChildren();}};
function render(){
 const active=state?.status==="active",step=active?state.plan.steps[state.index]:null;
 $("steps").replaceChildren();
 if(state)for(const [i,s] of state.plan.steps.entries()){const el=document.createElement("div");el.className="history-item";el.textContent=(i<state.index?"✓ ":i===state.index?"→ ":"")+s.title;$("steps").append(el);}
 $("current").textContent=step?step.title+"："+step.instruction:state?.status==="completed"?"课程步骤已手动确认完成；请在画像中检查真实复测记录。":state?.status==="stopped"?"本轮已停止。":"";
 $("hear").disabled=!active||step.kind!=="listen"||playing;$("next").disabled=!active||playing;$("stop").disabled=!active;
}
$("planForm").onsubmit=async e=>{e.preventDefault();if(playing)return;try{
 const d=await post("/api/coach/lesson",{goal:$("goal").value,low_midi:Number($("low").value),high_midi:Number($("high").value),root_midi:Number($("root").value),confirmed:$("confirmed").checked,comfort:$("comfort").value});
 state=d.status==="ready"?startPlan(d):null;$("status").textContent=d.reason||d.limits;render();
 }catch(err){$("status").textContent=err.message;}};
$("next").onclick=()=>{try{state=advance(state,$("comfort").value);$("status").textContent="";$("comfort").value="unknown";render();}catch(e){$("status").textContent=e.message;}};
$("stop").onclick=()=>{state=stopPlan(state);if(context)context.close().catch(()=>{});render();};
$("hear").onclick=async()=>{if(!state||state.status!=="active"||playing)return;if($("comfort").value!=="none"){ $("status").textContent="请先确认舒适感";return;}
 let ctx;playing=true;render();try{ctx=new AudioContext();context=ctx;await ctx.resume();let t=ctx.currentTime+.05;
 for(const n of state.plan.steps[state.index].notes){const o=ctx.createOscillator(),g=ctx.createGain();o.frequency.value=n.hz;g.gain.setValueAtTime(.0001,t);g.gain.exponentialRampToValueAtTime(.12,t+.03);g.gain.exponentialRampToValueAtTime(.0001,t+n.duration_s-.03);o.connect(g).connect(ctx.destination);o.start(t);o.stop(t+n.duration_s);t+=n.duration_s+.1;}
 await new Promise(r=>setTimeout(r,Math.max(0,(t-ctx.currentTime)*1000)));
 }catch(e){$("status").textContent=e.message;}finally{if(ctx&&ctx.state!=="closed")await ctx.close().catch(()=>{});context=null;playing=false;render();}};
render();
