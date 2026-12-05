// The asset builder and simulation use x east, y up, z south, in metres.
export class RailFrame {
  constructor(plan) {
    this.plan=plan;
    const angle=(plan.rail.angle||0)*Math.PI/180;
    const d=plan.rail.direction||[Math.cos(angle),Math.sin(angle)];
    const n=Math.hypot(...d);this.dx=d[0]/n;this.dz=d[1]/n;
    this.y=plan.rail.y??.85;this.yaw=-Math.atan2(this.dz,this.dx);
  }
  stopU(stop){return stop.u??stop.x;}
  world(u,v=0,y=this.y){return [this.dx*u-this.dz*v,y,this.dz*u+this.dx*v];}
  local(p,origin=0){return [p[0]*this.dx+p[2]*this.dz-origin,p[1]-this.y,-p[0]*this.dz+p[2]*this.dx];}
}
