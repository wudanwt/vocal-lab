// Local exchange packet: no identity, device identifier, recording or raw profile.
const finite=(v)=>typeof v==="number"&&Number.isFinite(v);
export function packet(profile,sessionId,alias){
 const s=profile.sessions.find(s=>s.id===sessionId);
 if(!profile.settings.enabled||!s||!s.quality||s.discomfort!=="none"||!/^[-_a-zA-Z0-9]{1,40}$/.test(alias))throw Error("需匿名编号和有效舒适训练记录");
 const o=s.observed;
 return {version:1,kind:"vocal-assignment",alias,sessionId:s.id,exercise:s.condition.exercise,target:s.condition.target,metrics:{medianHz:o.medianHz,error:o.error,iqr:o.iqr,voiced:o.voiced}};
}
export function validate(p){
 if(p?.version!==1||p.kind!=="vocal-assignment"||typeof p.alias!=="string"||!/^[-_a-zA-Z0-9]{1,40}$/.test(p.alias)||typeof p.sessionId!=="string"||p.sessionId.length>100||!["sustain","chest","head","mix","hum","breath","glide","vowel"].includes(p.exercise))throw Error("作业格式不正确");
 const ranges={medianHz:[40,2000],error:[-10000,10000],iqr:[0,10000],voiced:[0,1]};
 const metrics={};for(const [k,[lo,hi]] of Object.entries(ranges)){const v=p.metrics?.[k];if(v!==null&&(!finite(v)||v<lo||v>hi))throw Error("指标超界");metrics[k]=v;}
 if(p.target!==null&&(!finite(p.target)||p.target<65||p.target>1100))throw Error("目标无效");
 return {version:1,kind:p.kind,alias:p.alias,sessionId:p.sessionId,exercise:p.exercise,target:p.target,metrics};
}
export function review(p,note){
 p=validate(p);if(typeof note!=="string"||!note.trim()||note.length>2000)throw Error("请填写教师评语");
 return {version:1,kind:"vocal-review",alias:p.alias,sessionId:p.sessionId,exercise:p.exercise,note:note.trim()};
}
