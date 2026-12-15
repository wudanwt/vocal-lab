import {readProfile,baseline} from "/profile.mjs";
const $=id=>document.getElementById(id);
const goal=new URLSearchParams(location.search).get("goal");if([...$("goal").options].some(o=>o.value===goal))$("goal").value=goal;
$("agentExplain").onclick=async()=>{try{
 if(!$("agentConsent").checked)throw Error("请先确认数据发送范围");const p=readProfile(localStorage),s=p.sessions[0];if(!p.settings.enabled||!s)throw Error("请先保存一条个人画像记录");
 const b=baseline(p,s.condition,s.id),o=s.observed;
 $("agentExplain").disabled=true;$("agentAnswer").textContent="正在请求配置的本地运行时…";
 const res=await fetch("/api/coach/explain",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({consent:true,evidence:{exercise:s.condition.exercise,target_hz:s.condition.target,quality:s.quality,comfort:s.discomfort,error_cents:o.error,iqr_cents:o.iqr,voiced_fraction:o.voiced,prior_count:b.count,prior_abs_error:b.absError,prior_iqr:b.iqr,event_count:s.eventCount}})});
 const d=await res.json();if(!res.ok)throw Error("智能体请求失败");$("agentAnswer").textContent=d.decision.message+"\n"+d.reason+(d.answer?"\n实验性解释："+d.answer:"");
 }catch(e){$("agentAnswer").textContent=e.message;}finally{$("agentExplain").disabled=false;$("agentConsent").checked=false;}};
