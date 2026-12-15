// Local 4-week curriculum, no automatic pitch-range progression.
export const KEY="vocal-curriculum-v1";
const goals=["pitch","steady","resonance_explore","transition_explore","vowel_explore"];
const weekly=[["pitch","steady","resonance_explore"],["pitch","vowel_explore","transition_explore"],["steady","resonance_explore","vowel_explore"],["pitch","transition_explore","steady"]];
const names={pitch:"音准",steady:"稳定长音",resonance_explore:"哼鸣共鸣体验",transition_explore:"舒适滑音",vowel_explore:"元音体验"};
export function newCurriculum(date=new Date().toISOString()){
 return {version:1,created:date,lessons:weekly.flatMap((week,w)=>week.map((goal,i)=>({id:"w"+(w+1)+"-"+(i+1),week:w+1,goal,title:names[goal],status:"planned",sessionIds:[]})))};
}
export function attach(c,id,profile,ids){
 const lesson=c.lessons.find(l=>l.id===id);if(!lesson||lesson.status!=="planned"||ids.length!==2||ids[0]===ids[1])throw Error("需两次不同的同条件记录");
 const [a,b]=ids.map(x=>profile.sessions.find(s=>s.id===x));
 const expected={pitch:"sustain",steady:"sustain",resonance_explore:"hum",transition_explore:"glide",vowel_explore:"vowel"}[lesson.goal];
 if(!a||!b||a.condition.exercise!==expected||!a.quality||!b.quality||a.discomfort!=="none"||b.discomfort!=="none"||JSON.stringify(a.condition)!==JSON.stringify(b.condition)||Date.parse(a.date)<Date.parse(c.created)||Date.parse(b.date)<=Date.parse(a.date))throw Error("需要计划建立后同任务、同条件且舒适有效的前后记录");
 if(c.lessons.some(l=>l.sessionIds.some(x=>ids.includes(x))))throw Error("记录已用于其他课程");
 return {...c,lessons:c.lessons.map(l=>l.id===id?{...l,status:"recorded",sessionIds:ids,completedAt:b.date}:l)};
}
export function load(store){try{const c=JSON.parse(store.getItem(KEY)||"null");if(c?.version===1&&Array.isArray(c.lessons)&&c.lessons.length===12&&c.lessons.every(l=>goals.includes(l.goal)))return c;}catch{}return null;}
