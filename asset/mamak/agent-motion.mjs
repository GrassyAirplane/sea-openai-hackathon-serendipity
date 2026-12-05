// Scripted demo locomotion; waypoints are authored in clear floor areas.
export function makeWalker(points,startIndex=0){
 if(points.length<2)throw new Error('A walking route needs at least two points.');
 return {points,index:(startIndex+1)%points.length,wait:0,speed:.62,state:'walk'};
}
export function stepWalker(w,position,delta){
 if(!Number.isFinite(delta)||delta<0)throw new Error('Invalid timestep.');
 if(delta===0)return null;
 if(w.wait>0){w.wait=Math.max(0,w.wait-delta);w.state='talk';return null;}
 const target=w.points[w.index];const dx=target[0]-position.x,dy=target[1]-position.y,dz=target[2]-position.z,d=Math.hypot(dx,dy,dz);
 if(d<.015){position.x=target[0];position.y=target[1];position.z=target[2];w.index=(w.index+1)%w.points.length;w.wait=4;w.state='talk';return null;}
 const step=Math.min(w.speed*delta,d);position.x+=dx/d*step;position.y+=dy/d*step;position.z+=dz/d*step;w.state='walk';return Math.atan2(dx,dz);
}
