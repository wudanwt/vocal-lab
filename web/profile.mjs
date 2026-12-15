// Local-only, versioned voice profile. Never store raw audio or model diagnoses.
export const STORAGE_KEY="vocal-profile-v1";
export const EXERCISES=["sustain","chest","head","mix","hum","breath","glide","vowel"];
const fixed=new Set(["sustain","chest","head","hum","vowel"]);
export const DEFAULT_SETTINGS={enabled:false,lowMidi:48,highMidi:60,device:"",vowel:"",effort:"",comfortableConfirmed:false};
const finite=(v,lo,hi)=>typeof v==="number"&&Number.isFinite(v)&&v>=lo&&v<=hi;
const str=(v,max=80)=>typeof v==="string"&&v.trim().length>0&&v.length<=max;
const median=a=>{if(!a.length)return null;const s=[...a].sort((a,b)=>a-b),m=s.length>>1;return s.length%2?s[m]:(s[m-1]+s[m])/2;};
const round=v=>v===null?null:Math.round(v*10)/10;
export function emptyProfile(){return {version:1,settings:{...DEFAULT_SETTINGS},sessions:[],tasks:[]};}
export function validateSettings(s){
 if(typeof s.enabled!=="boolean"||typeof s.comfortableConfirmed!=="boolean"||!Number.isInteger(s.lowMidi)||!Number.isInteger(s.highMidi)||s.lowMidi<36||s.highMidi>84||s.lowMidi>s.highMidi)throw Error("舒适音域应为 MIDI 36–84 内的有效范围");
 if(![s.device,s.vowel,s.effort].every(x=>typeof x==="string"&&x.length<=80))throw Error("训练条件无效");
 if(s.enabled&&(!str(s.device)||!str(s.vowel)||!str(s.effort)||!s.comfortableConfirmed))throw Error("启用画像前请确认已知舒适音域及录音条件");
 return {enabled:s.enabled,lowMidi:s.lowMidi,highMidi:s.highMidi,device:s.device.trim(),vowel:s.vowel.trim(),effort:s.effort.trim(),comfortableConfirmed:s.comfortableConfirmed};
}
export function condition(s,exercise,target,source){
 if(!EXERCISES.includes(exercise)||!["mic","upload"].includes(source)||!s.enabled||!s.comfortableConfirmed)throw Error("画像未启用或训练条件无效");
 if(fixed.has(exercise)){if(!finite(target,65,1100))throw Error("目标频率无效");}
 else target=null;
 return {exercise,target,source,device:s.device,vowel:s.vowel,effort:s.effort,protocol:"acoustics-v1"};
}
export function key(c){return JSON.stringify([c.exercise,c.target,c.source,c.device,c.vowel,c.effort,c.protocol]);}
export function sessionFrom(result,c,discomfort,id,date=new Date().toISOString()){
 if(!str(id,100)||!Number.isFinite(Date.parse(date))||!["none","uncomfortable","pain","unknown"].includes(discomfort))throw Error("复测记录无效");
 const n=(x,lo,hi)=>finite(x,lo,hi)?x:null;
 const observed={medianHz:n(result.median_hz,40,2000),p10Hz:n(result.pitch_p10_hz,40,2000),p90Hz:n(result.pitch_p90_hz,40,2000),error:n(result.median_target_error_cents,-10000,10000),iqr:n(result.pitch_iqr_cents,0,10000),voiced:n(result.voiced_fraction,0,1),duration:n(result.duration_s,0,30)};
 const events=result.advanced?.events;
 const eventCount=Array.isArray(events)&&result.advanced?.status==="experimental"?Math.min(events.length,100):null;
 const quality=Array.isArray(result.warnings)&&result.warnings.length===0&&observed.voiced!==null&&observed.voiced>=.35&&observed.medianHz!==null;
 return {id,date,condition:{...c},discomfort,quality,observed,eventCount};
}
function eligible(s){return s.quality&&s.discomfort==="none";}
export function addSession(p,s){
 if(p.sessions.some(x=>x.id===s.id))throw Error("该录音已保存");
 return {...p,sessions:[s,...p.sessions].slice(0,500)};
}
export function baseline(p,c,excludeId=null){
 const rows=p.sessions.filter(s=>s.id!==excludeId&&eligible(s)&&key(s.condition)===key(c)).slice(0,20);
 const stat=name=>{const values=rows.map(s=>s.observed[name]).filter(Number.isFinite);return values.length>=3?round(median(values)):null;};
 return {count:rows.length,ready:rows.length>=3,medianHz:stat("medianHz"),absError:rows.filter(s=>Number.isFinite(s.observed.error)).length>=3?round(median(rows.map(s=>s.observed.error).filter(Number.isFinite).map(Math.abs))):null,iqr:stat("iqr"),voiced:stat("voiced"),latest:rows[0]?.date??null};
}
export function profileSummary(p){
 const groups=new Map();for(const s of p.sessions){if(eligible(s))groups.set(key(s.condition),s.condition);}
 const valid=p.sessions.filter(eligible),lo=valid.map(s=>s.observed.p10Hz).filter(Number.isFinite),hi=valid.map(s=>s.observed.p90Hz).filter(Number.isFinite);
 return {count:p.sessions.length,validCount:valid.length,observedLow:lo.length?round(Math.min(...lo)):null,observedHigh:hi.length?round(Math.max(...hi)):null,groups:[...groups.values()].map(c=>({condition:c,baseline:baseline(p,c)})),completed:p.tasks.filter(t=>t.status==="completed").length};
}
export function recommend(p,s){
 const b=baseline(p,s.condition,s.id),o=s.observed,c=s.condition;
 const common={baseline:b,sessionId:s.id,exercise:c.exercise,target:c.target};
 if(s.discomfort!=="none")return {...common,action:"stop",reason:s.discomfort==="unknown"?"先确认发声感受，再决定是否继续。":"停止本次训练；疼痛、持续嘶哑或明显疲劳时寻求专业指导。",metric:null};
 if(!s.quality)return {...common,action:"recheck",reason:"录音质量或有效音高不足；检查干声录音、增益和环境后再测。",metric:null};
 if(fixed.has(c.exercise)){
  if(!p.settings.comfortableConfirmed||c.target<440*2**((p.settings.lowMidi-69)/12)-.05||c.target>440*2**((p.settings.highMidi-69)/12)+.05)return {...common,action:"range",reason:"目标音超出已确认的舒适音域。请自行选择舒适目标，不自动升降音域。",metric:null};
  if(o.error===null||o.iqr===null)return {...common,action:"recheck",reason:"缺少可比较的音高数据。",metric:null};
  if(Math.abs(o.error)>50)return {...common,action:"retest",reason:"先听参考音，再用相同元音和舒适力度短唱；休息后同条件复测。",metric:"absError"};
  if(o.iqr>50&&c.exercise==="sustain")return {...common,action:"retest",reason:"直声长音的音高波动较宽；缩短单次持续时间，轻声复唱，不刻意压制自然颤音。",metric:"iqr"};
  return {...common,action:"observe",reason:"继续积累同条件样本。无需提高音高或音量来追求分数。",metric:null};
 }
 if(["mix","glide"].includes(c.exercise)&&s.eventCount>0)return {...common,action:"listen",reason:"回听候选突变；若并非有意换音，可缩小滑音范围并放慢速度。事件数不能直接评价换声质量。",metric:null};
 return {...common,action:"observe",reason:"回听本次录音并记录舒适感；当前指标不足以评价该技巧正误。",metric:null};
}
export function createTask(p,s,id){
 if(!p.sessions.some(x=>x.id===s.id)||!str(id,100))throw Error("必须从已保存的训练创建任务");
 if(p.tasks.some(t=>t.id===id||t.beforeId===s.id))throw Error("该录音已有纠正任务");
 const r=recommend(p,s);
 if(r.action!=="retest")throw Error("当前没有可量化的纠正任务");
 if(p.tasks.some(t=>t.status==="open"&&key(t.condition)===key(s.condition)))throw Error("相同条件已有待复测任务");
 return {...p,tasks:[{id,beforeId:s.id,condition:s.condition,metric:r.metric,cue:r.reason,created:s.date,status:"open"},...p.tasks].slice(0,300)};
}
export function completeTask(p,taskId,s){
 const t=p.tasks.find(x=>x.id===taskId);
 const before=p.sessions.find(x=>x.id===t?.beforeId);
 if(!t||t.status!=="open"||!before||!p.sessions.some(x=>x.id===s.id)||s.id===before.id||Date.parse(s.date)<=Date.parse(before.date)||key(s.condition)!==key(t.condition)||!eligible(s)||!eligible(before))throw Error("需要较晚、同条件且有效的舒适复测");
 const value=x=>t.metric==="absError"?Math.abs(x.observed.error??NaN):x.observed.iqr;
 const a=value(before),b=value(s);if(!Number.isFinite(a)||!Number.isFinite(b))throw Error("指标不足");
 return {...p,tasks:p.tasks.map(x=>x.id===taskId?{...x,status:"completed",afterId:s.id,beforeValue:round(a),afterValue:round(b),delta:round(b-a)}:x)};
}
export function cancelTask(p,id){return {...p,tasks:p.tasks.map(t=>t.id===id&&t.status==="open"?{...t,status:"cancelled"}:t)};}
export function readProfile(store){try{const raw=store.getItem(STORAGE_KEY);if(!raw)return emptyProfile();const p=JSON.parse(raw);if(p.version!==1||!Array.isArray(p.sessions)||!Array.isArray(p.tasks))return emptyProfile();return {...p,settings:validateSettings(p.settings)};}catch{return emptyProfile();}}
export function writeProfile(store,p){store.setItem(STORAGE_KEY,JSON.stringify(p));}
