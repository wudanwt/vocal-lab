import {readProfile} from "/profile.mjs";
import {packet,validate,review} from "/teacher.mjs";
import {table} from "/audio-tools.mjs";
const $=id=>document.getElementById(id);let selected=null;
function save(name,obj){const url=URL.createObjectURL(new Blob([JSON.stringify(obj,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
const p=readProfile(localStorage);
for(const s of p.sessions.filter(s=>s.quality&&s.discomfort==="none")){const o=document.createElement("option");o.value=s.id;o.textContent=s.condition.exercise+" · "+new Date(s.date).toLocaleString();$("sessions").append(o);}
$("export").onclick=()=>{try{if(!$("consent").checked)throw Error("需明确同意导出");save("vocal-assignment.json",packet(readProfile(localStorage),$("sessions").value,$("alias").value.trim()));$("consent").checked=false;$("status").textContent="已生成本地作业文件。";}catch(e){$("status").textContent=e.message;}};
$("import").onchange=async()=>{selected=null;$("review").disabled=true;$("metrics").replaceChildren();try{const f=$("import").files[0];if(!f||f.size>100000)throw Error("作业文件无效");selected=validate(JSON.parse(await f.text()));table($("metrics"),["匿名编号","练习","目标 Hz","中位 Hz","误差 cent","IQR cent","周期性比例"],[[selected.alias,selected.exercise,selected.target,selected.metrics.medianHz,selected.metrics.error,selected.metrics.iqr,selected.metrics.voiced]]);$("review").disabled=false;}catch(e){$("status").textContent=e.message;}};
$("review").onclick=()=>{try{save("vocal-review.json",review(selected,$("note").value));$("status").textContent="已生成教师评语文件。";}catch(e){$("status").textContent=e.message;}};
