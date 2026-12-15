import {KEY,newCurriculum,attach,load} from "/curriculum.mjs";
import {readProfile} from "/profile.mjs";
const $=id=>document.getElementById(id);
function save(c){localStorage.setItem(KEY,JSON.stringify(c));render();}
function render(){const c=load(localStorage),p=readProfile(localStorage),box=$("lessons");box.replaceChildren();if(!c){box.textContent="暂无长期计划";return;}
 const header=document.createElement("h2");header.textContent="已记录 "+c.lessons.filter(l=>l.status==="recorded").length+" / 12";box.append(header);
 for(const l of c.lessons){const d=document.createElement("div"),h=document.createElement("h3");d.className="history-item";h.textContent="第 "+l.week+" 周 · "+l.title+" · "+(l.status==="recorded"?"已记录":"待训练");d.append(h);
 if(l.status==="planned"){const link=document.createElement("a");link.href="/coach.html?goal="+l.goal;link.textContent="打开对应短时课程";d.append(link);const expected={pitch:"sustain",steady:"sustain",resonance_explore:"hum",transition_explore:"glide",vowel_explore:"vowel"}[l.goal];const rows=p.sessions.filter(s=>s.quality&&s.discomfort==="none"&&s.condition.exercise===expected&&Date.parse(s.date)>=Date.parse(c.created));const selects=[];
 for(const label of ["训练前","训练后"]){const sel=document.createElement("select"),prompt=document.createElement("option");prompt.value="";prompt.textContent=label;sel.append(prompt);for(const s of rows){const o=document.createElement("option");o.value=s.id;o.textContent=new Date(s.date).toLocaleString()+" · "+(s.condition.target??"滑音");sel.append(o);}selects.push(sel);d.append(sel);}
 const b=document.createElement("button");b.textContent="关联前后记录";b.onclick=()=>{try{save(attach(load(localStorage),l.id,readProfile(localStorage),selects.map(s=>s.value)));$("status").textContent="已关联实际记录。";}catch(e){$("status").textContent=e.message;}};d.append(b);}
 box.append(d);}
}
$("new").onclick=()=>{if(load(localStorage)){ $("status").textContent="已有计划，请先清除再新建。";return;}if(!readProfile(localStorage).settings.enabled){$("status").textContent="请先启用个人声音画像。";return;}save(newCurriculum());};
$("reset").onclick=()=>{if(confirm("清除本地四周计划？不删除画像训练记录。")){localStorage.removeItem(KEY);render();}};render();
