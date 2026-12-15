import {readProfile,writeProfile,emptyProfile,validateSettings,profileSummary,cancelTask} from "/profile.mjs";
const $=id=>document.getElementById(id);
let p=readProfile(localStorage);
function save(next){writeProfile(localStorage,next);p=next;}
function render(){
 const s=p.settings;
 for(const [id,k] of [["low","lowMidi"],["high","highMidi"],["device","device"],["vowel","vowel"],["effort","effort"]])$(id).value=s[k];
 $("confirm").checked=s.comfortableConfirmed;$("enabled").checked=s.enabled;
 const q=profileSummary(p),box=$("summary");box.replaceChildren();
 for(const [name,value] of [["累计记录",q.count],["有效舒适样本",q.validCount],["已观测低音",q.observedLow===null?"—":q.observedLow+" Hz"],["已观测高音",q.observedHigh===null?"—":q.observedHigh+" Hz"],["已完成复测",q.completed]]){const d=document.createElement("div"),a=document.createElement("small"),b=document.createElement("b");d.className="metric";a.textContent=name;b.textContent=value;d.append(a,b);box.append(d);}
 const g=$("groups");g.replaceChildren();
 for(const item of q.groups){const c=item.condition,b=item.baseline,d=document.createElement("div");d.className="history-item";d.textContent=[c.exercise,c.target===null?"无固定音高":c.target+" Hz",c.source,c.device,c.vowel,c.effort].join(" · ")+" | "+b.count+" 次 | "+(b.ready?"基线：绝对音准偏差 "+(b.absError??"—")+" cent，IQR "+(b.iqr??"—")+" cent":"基线积累中");g.append(d);}
 if(!g.children.length)g.textContent="暂无同条件有效记录。";
 const tasks=$("tasks");tasks.replaceChildren();
 for(const t of p.tasks){const d=document.createElement("div"),a=document.createElement("p");d.className="history-item";a.textContent=t.condition.exercise+" · "+t.status+" · "+t.cue+(t.status==="completed"?" | "+t.beforeValue+" → "+t.afterValue+" cent（变化 "+t.delta+"）":"");d.append(a);if(t.status==="open"){const b=document.createElement("button");b.textContent="取消任务";b.onclick=()=>{try{save(cancelTask(p,t.id));render();}catch(e){$("status").textContent=e.message;}};d.append(b);}tasks.append(d);}
 if(!tasks.children.length)tasks.textContent="暂无纠正任务。";
}
$("settings").onsubmit=e=>{e.preventDefault();try{const settings=validateSettings({enabled:$("enabled").checked,lowMidi:Number($("low").value),highMidi:Number($("high").value),device:$("device").value,vowel:$("vowel").value,effort:$("effort").value,comfortableConfirmed:$("confirm").checked});save({...p,settings});render();$("status").textContent="设置已保存。";}catch(err){$("status").textContent=err.message;}};
$("export").onclick=()=>{const u=URL.createObjectURL(new Blob([JSON.stringify(p,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=u;a.download="vocal-profile.json";a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);};
$("delete").onclick=()=>{if(!confirm("永久清除本浏览器的个人画像、条件和纠正任务？"))return;try{localStorage.removeItem("vocal-profile-v1");p=emptyProfile();render();$("status").textContent="个人档案已清除。";}catch(err){$("status").textContent=err.message;}};
render();
