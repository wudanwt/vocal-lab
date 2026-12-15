export async function analysis(file){
 if(!file||file.size>12*1024**2)throw Error("请选择 12 MiB 内、30 秒内的单/双声道 PCM WAV");
 const res=await fetch("/api/analyze?exercise_id=glide",{method:"POST",headers:{"Content-Type":"audio/wav"},body:file});
 const d=await res.json();if(!res.ok)throw Error(typeof d.detail==="string"?d.detail:"音频分析失败");return d;
}
export function tone(ctx,hz,start,duration,volume=.12){
 const g=ctx.createGain();g.connect(ctx.destination);g.gain.setValueAtTime(.0001,start);g.gain.exponentialRampToValueAtTime(volume,start+.025);g.gain.exponentialRampToValueAtTime(.0001,start+duration-.02);
 for(const [m,a] of [[1,1],[2,.2],[3,.07]]){const o=ctx.createOscillator(),v=ctx.createGain();o.frequency.value=hz*m;v.gain.value=a;o.connect(v).connect(g);o.start(start);o.stop(start+duration);}
}
export function table(el,headers,rows){el.replaceChildren();const t=document.createElement("table"),head=document.createElement("thead"),tr=document.createElement("tr");for(const h of headers){const cell=document.createElement("th");cell.textContent=h;tr.append(cell);}head.append(tr);t.append(head);const body=document.createElement("tbody");for(const row of rows){const line=document.createElement("tr");for(const value of row){const td=document.createElement("td");if(value instanceof Node)td.append(value);else td.textContent=value??"—";line.append(td);}body.append(line);}t.append(body);el.append(t);}
