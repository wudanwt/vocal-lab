import {mouthRatio} from "/vision.mjs";
const $=id=>document.getElementById(id);
const topics=[["larynx","声源与声带","呼气与声带振动参与有声发音；不能凭气声或频谱单独判断闭合程度。","在舒适音区短唱，避免憋气和刻意挤压。"],["oral","口腔与元音","舌、唇、下颌位置会改变声道形状和共振峰；共振峰还受音高与个人差异影响。","选择单个元音轻声练习，比较声音变化。"],["nasal","鼻腔与哼鸣","软腭状态影响口鼻声道耦合；鼻化本身也可能是有意的演唱表达。","轻柔 M 或 NG，不追求固定振动位置。"],["pharynx","咽部与声道","声道整体形状影响频谱，无法由音频唯一反演咽部形态。","自然、舒适发声，不强行撑开或收紧咽部。"]];
function choose(i){const [id,title,desc,cue]=topics[i];for(const [x] of topics)$(x).style.opacity=x===id?"1":".28";$("topic").textContent=title;$("explain").textContent=desc;$("cue").textContent=cue;}
for(const [i,t] of topics.entries()){const b=document.createElement("button");b.textContent=t[1];b.onclick=()=>choose(i);$("topics").append(b);}choose(0);
let stream=null,still=null,points=[];
const cv=$("frame"),ctx=cv.getContext("2d");
function close(){stream?.getTracks().forEach(t=>t.stop());stream=null;$("video").srcObject=null;$("snapshot").disabled=true;still=null;points=[];cv.hidden=true;ctx.clearRect(0,0,cv.width,cv.height);$("clear").disabled=true;$("vision").textContent="摄像头关闭，冻结画面已清除。";}
$("camera").onclick=async()=>{try{close();stream=await navigator.mediaDevices.getUserMedia({video:{width:{ideal:640},height:{ideal:480}},audio:false});$("video").srcObject=stream;$("snapshot").disabled=false;$("vision").textContent="摄像头已开启。";}catch(e){$("vision").textContent=e.message;}};
function redraw(){if(!still)return;ctx.putImageData(still,0,0);ctx.fillStyle="#75e4d1";for(const [i,p] of points.entries()){ctx.beginPath();ctx.arc(p.x,p.y,4,0,Math.PI*2);ctx.fill();ctx.fillText(String(i+1),p.x+7,p.y-7);}const labels=["左嘴角","右嘴角","上唇中心","下唇中心"];if(points.length===4){try{const m=mouthRatio(points);$("vision").textContent="宽 "+m.width+" px · 高 "+m.height+" px · 高宽比 "+m.ratio+"。仅为该画面二维人工观测。";}catch(e){$("vision").textContent=e.message;}}else $("vision").textContent="请点击"+labels[points.length];}
$("snapshot").onclick=()=>{const v=$("video");if(!v.videoWidth)return;cv.width=Math.min(960,v.videoWidth);cv.height=Math.round(cv.width*v.videoHeight/v.videoWidth);ctx.drawImage(v,0,0,cv.width,cv.height);still=ctx.getImageData(0,0,cv.width,cv.height);points=[];cv.hidden=false;$("clear").disabled=false;redraw();};
cv.onclick=e=>{if(!still||points.length>=4)return;const b=cv.getBoundingClientRect();points.push({x:(e.clientX-b.left)*cv.width/b.width,y:(e.clientY-b.top)*cv.height/b.height});redraw();};
$("clear").onclick=()=>{points=[];redraw();};$("stop").onclick=close;window.addEventListener("pagehide",close);
