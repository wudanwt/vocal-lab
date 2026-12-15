// Manual timing, deterministic note/phrase observations; no automatic lyric alignment.
const finite=(x)=>typeof x==="number"&&Number.isFinite(x);
const median=a=>{const b=[...a].sort((x,y)=>x-y),i=b.length>>1;return b.length?b.length%2?b[i]:(b[i-1]+b[i])/2:null;};
const cent=(a,b)=>1200*Math.log2(a/b);
const round=n=>n===null?null:Math.round(n*10)/10;
export function hz(midi){if(!Number.isInteger(midi)||midi<0||midi>127)throw Error("Invalid MIDI");return 440*2**((midi-69)/12);}
export function name(midi){return ["C","C♯","D","D♯","E","F","F♯","G","G♯","A","A♯","B"][midi%12]+(Math.floor(midi/12)-1);}
export function parseSegments(text,limit=30){
 const rows=text.split(/\r?\n/).filter(x=>x.trim()).map((line,i)=>{
  const [a,b,...label]=line.split(",");
  const start=Number(a),end=Number(b),title=label.join(",").trim();
  if(!a?.trim()||!b?.trim()||!finite(start)||!finite(end)||start<0||end-start<.2||end>limit||!title||title.length>120)throw Error("第 "+(i+1)+" 行格式错误：起始秒,结束秒,歌词或片段名");
  return {start,end,title};
 });
 if(!rows.length||rows.length>100||rows.some((s,i)=>i&&s.start<rows[i-1].end))throw Error("片段需要按顺序排列、互不重叠，最多 100 段");
 return rows;
}
export function parseLrc(text,duration){
 const events=[];for(const line of text.split(/\r?\n/)){
  const tags=[...line.matchAll(/\[(\d{1,3}):(\d{2})(?:[.:](\d{1,3}))?\]/g)];
  const title=line.replace(/\[[^\]]*\]/g,"").trim();
  if(!title)continue;
  for(const tag of tags){if(+tag[2]>=60)throw Error("LRC 秒字段无效");const start=+tag[1]*60+ +tag[2]+Number("0."+(tag[3]||"0"));if(start<duration)events.push({start,title});}
 }
 events.sort((a,b)=>a.start-b.start);
 return parseSegments(events.map((e,i)=>[e.start,events[i+1]?.start??duration,e.title].join(",")).join("\n"),duration);
}
function samples(frames,start,end){
 return frames.filter(x=>finite(x.t)&&x.t>=start&&x.t<end);
}
function voiced(frames){return frames.filter(f=>finite(f.hz)&&f.hz>0&&finite(f.periodicity)&&f.periodicity>=.75);}
export function measureNotes(result,notes,offset=0){
 if(!finite(offset)||offset<0)throw Error("起始偏移无效");
 let t=offset;
 return notes.map((n,i)=>{
  const start=t,end=t+n.duration_s;t=end;
  const all=samples(result.frames,start+.07,end-.07),v=voiced(all);
  const errors=v.map(x=>cent(x.hz,n.hz));
  const coverage=v.length/Math.max(1,all.length);
  const valid=result.clipping_fraction<=.001&&all.length>=5&&v.length>=5&&coverage>=.5&&end<=result.duration_s+.01;
  return {index:i+1,midi:n.midi,start,end,coverage:round(coverage*100),error:valid?round(median(errors)):null,within:valid?round(errors.filter(e=>Math.abs(e)<=50).length/errors.length*100):null};
 });
}
export function comparePhrases(reference,user,segments,offset=0,transpose=0){
 if(!finite(offset)||Math.abs(offset)>30||!Number.isInteger(transpose)||Math.abs(transpose)>12)throw Error("偏移或移调参数无效");
 return segments.map(s=>{
  const r=samples(reference.frames,s.start,s.end),u=samples(user.frames,s.start+offset,s.end+offset);
  const validRef=voiced(r),validUser=voiced(u),ratio=2**(transpose/12);
  const pairs=[];let j=0;
  for(const a of validRef){
   const t=a.t+offset;
   while(j+1<validUser.length&&Math.abs(validUser[j+1].t-t)<Math.abs(validUser[j].t-t))j++;
   const b=validUser[j];if(b&&Math.abs(b.t-t)<=.025)pairs.push(cent(b.hz,a.hz*ratio));
  }
  const coverage=pairs.length/Math.max(1,r.length);
  const ok=reference.clipping_fraction<=.001&&user.clipping_fraction<=.001&&s.start+offset>=0&&s.end+offset<=user.duration_s+.01&&pairs.length>=5&&coverage>=.5;
  return {...s,coverage:round(coverage*100),medianAbsoluteError:ok?round(median(pairs.map(Math.abs))):null,signedError:ok?round(median(pairs)):null,referenceMedian:round(median(validRef.map(x=>x.hz))),userMedian:round(median(validUser.map(x=>x.hz)))};
 });
}
export function scale(root,pattern,low,high,seconds=1,transpose=0){
 const patterns={third:[0,2,4,2,0],five:[0,2,4,5,7,5,4,2,0],octave:[0,4,7,12,7,4,0],steady:[0]};
 if(!patterns[pattern]||![root,low,high,transpose].every(Number.isInteger)||low<36||high>84||low>high||!finite(seconds)||seconds<.5||seconds>3)throw Error("音阶参数无效");
 const notes=patterns[pattern].map(i=>root+i+transpose);
 if(notes.some(n=>n<low||n>high))throw Error("音阶超出已确认舒适范围");
 return notes.map(midi=>({midi,hz:hz(midi),duration_s:seconds}));
}
