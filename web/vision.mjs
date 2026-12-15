export function mouthRatio(points){
 if(!Array.isArray(points)||points.length!==4||points.some(p=>!Number.isFinite(p.x)||!Number.isFinite(p.y)))throw Error("请标记四点");
 const dist=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y),width=dist(points[0],points[1]),height=dist(points[2],points[3]);
 if(width<5||height<1)throw Error("标点距离过小");
 return {width:Math.round(width*10)/10,height:Math.round(height*10)/10,ratio:Math.round(height/width*1000)/1000};
}