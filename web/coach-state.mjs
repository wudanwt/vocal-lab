// In-memory plan state; a rest gate and explicit comfort confirmation.
export function startPlan(plan,now=Date.now()){
 if(plan.status!=="ready"||!Array.isArray(plan.steps)||!plan.steps.length)throw Error("没有可执行计划");
 return {plan,index:0,entered:now,status:"active"};
}
export function advance(s,comfort,now=Date.now()){
 if(s.status!=="active")throw Error("计划已结束");
 if(comfort!=="none")return {...s,status:"stopped"};
 const step=s.plan.steps[s.index];
 if(step.kind==="rest"&&now-s.entered<step.seconds*1000)throw Error("休息时间尚未完成");
 if(s.index===s.plan.steps.length-1)return {...s,status:"completed"};
 return {...s,index:s.index+1,entered:now};
}
export function stopPlan(s){return s?{...s,status:"stopped"}:null;}
