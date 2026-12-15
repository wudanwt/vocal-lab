import {readProfile,writeProfile,condition,key,sessionFrom,addSession,baseline,recommend,createTask,completeTask} from "/profile.mjs";
const $=id=>document.getElementById(id);
let pending=null;
export function clearPending(){pending=null;$("conditionsMatch").checked=false;$("discomfort").value="unknown";$("saveProfile").disabled=true;$("profileAction").replaceChildren();$("profileStatus").textContent="";}
export function initProfile(){
 const p=readProfile(localStorage);
 if(p.settings.enabled&&p.settings.comfortableConfirmed){$("lowMidi").value=p.settings.lowMidi;$("highMidi").value=p.settings.highMidi;$("rootMidi").value=p.settings.lowMidi;}
 $("profileConditions").textContent=p.settings.enabled?"当前画像条件："+[p.settings.device,p.settings.vowel,p.settings.effort].join(" · ")+"；如果实际条件不同，请先修改画像设置。":"画像未启用；可在个人画像中设置。";
 clearPending();
}
export function stageProfile(result,id,hz,source){
 clearPending();const p=readProfile(localStorage);
 if(!p.settings.enabled)return;
 try{pending={result,condition:condition(p.settings,id,hz,source),id:crypto.randomUUID(),date:new Date().toISOString()};$("saveProfile").disabled=false;$("discomfort").value="unknown";$("profileStatus").textContent="请确认本次条件一致及发声感受，再主动保存摘要。";}catch(e){$("profileStatus").textContent=e.message;}
}
$("saveProfile").onclick=()=>{
 if(!pending)return;
 const p=readProfile(localStorage);
 try{
 if(!p.settings.enabled||key(condition(p.settings,pending.condition.exercise,pending.condition.target,pending.condition.source))!==key(pending.condition))throw Error("训练条件已变化，请重新录制");
 if(!$("conditionsMatch").checked)throw Error("请确认设备、元音、力度与目标一致");
 const d=$("discomfort").value;
 if(d==="unknown")throw Error("请选择本次发声感受");
 const s=sessionFrom(pending.result,pending.condition,d,pending.id,pending.date);
 let next=addSession(p,s);writeProfile(localStorage,next);pending=null;$("saveProfile").disabled=true;$("conditionsMatch").checked=false;
 const b=baseline(next,s.condition,s.id),r=recommend(next,s);
 $("profileStatus").textContent="已保存 · "+(b.ready?"此前同条件基线 "+b.count+" 次":"此前有效样本 "+b.count+" 次，基线积累中")+"。"+r.reason;
 const actions=$("profileAction");actions.replaceChildren();
 const open=next.tasks.find(t=>t.status==="open"&&key(t.condition)===key(s.condition));
 if(open&&s.quality&&s.discomfort==="none"){
 const btn=document.createElement("button");btn.textContent="作为纠正任务复测";btn.onclick=()=>{try{next=completeTask(readProfile(localStorage),open.id,s);writeProfile(localStorage,next);const t=next.tasks.find(x=>x.id===open.id);$("profileStatus").textContent="复测已记录："+t.beforeValue+" → "+t.afterValue+" cent（变化 "+t.delta+"）。单次变化不证明纠正成功。";actions.replaceChildren();}catch(e){$("profileStatus").textContent=e.message;}};actions.append(btn);
 }else if(r.action==="retest"&&!open){const btn=document.createElement("button");btn.textContent="建立纠正任务";btn.onclick=()=>{try{writeProfile(localStorage,createTask(readProfile(localStorage),s,crypto.randomUUID()));$("profileStatus").textContent="任务已建立。先休息至少 20 秒，按提示同条件复测；若不适则停止。";actions.replaceChildren();}catch(e){$("profileStatus").textContent=e.message;}};actions.append(btn);}
 }catch(e){$("profileStatus").textContent=e.message;}
};
