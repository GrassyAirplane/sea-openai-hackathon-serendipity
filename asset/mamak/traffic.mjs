// Shared low-poly batches; no per-car scene graph, textures or render loops.
export function makeTrafficRoutes(roads, laneOffset=1.35) {
  return (roads||[]).flatMap(points=>[1,-1].map(direction=>{
    const source=direction===1?points:[...points].reverse();
    const p=source.map(([x,y])=>({x,z:-y}));
    const shifted=p.map((v,i)=>{
      const a=p[Math.max(0,i-1)],b=p[Math.min(p.length-1,i+1)];
      const dx=b.x-a.x,dz=b.z-a.z,l=Math.hypot(dx,dz)||1;
      // Malaysia drives on the left.
      return {x:v.x+dz/l*laneOffset,z:v.z-dx/l*laneOffset};
    });
    const segments=[];let length=0;
    for(let i=1;i<shifted.length;i++){
      const a=shifted[i-1],b=shifted[i],size=Math.hypot(b.x-a.x,b.z-a.z);
      if(size>.001){segments.push({a,b,start:length,length:size});length+=size;}
    }
    return {segments,length};
  })).filter(r=>r.length>8);
}
export function sampleTrafficRoute(route,distance){
  const d=((distance%route.length)+route.length)%route.length;
  const s=route.segments.find(s=>d<s.start+s.length)||route.segments.at(-1);
  const t=(d-s.start)/s.length,dx=s.b.x-s.a.x,dz=s.b.z-s.a.z;
  return {x:s.a.x+dx*t,z:s.a.z+dz*t,rotation:Math.atan2(-dx,-dz),distance:d};
}
export async function createTraffic({THREE,scene,plan,loader,count=10}){
  const routes=makeTrafficRoutes(plan.roads);if(!routes.length)return {update(){},dispose(){}};
  const names=['Kompak_Hatchback','Bandar_Sedan','Teksi_Merah'];
  const assets=await Promise.all(names.map(n=>loader.loadAsync('/outdoor/traffic/'+n+'.glb')));
  const batches=[],cars=[],dummy=new THREE.Object3D();let disposed=false,sharedMaterial;
  count=Math.max(0,Math.min(12,count));
  assets.forEach((asset,type)=>{
    let source;asset.scene.updateMatrixWorld(true);asset.scene.traverse(o=>{if(o.isMesh&&!source)source=o;});
    if(!source)return;
    const geometry=source.geometry.clone();geometry.applyMatrix4(source.matrixWorld);
    if(!sharedMaterial)sharedMaterial=source.material;
    else if(source.material!==sharedMaterial){source.material.map?.dispose();source.material.dispose();}
    const material=sharedMaterial;
    if(material.map){material.map.magFilter=THREE.NearestFilter;material.map.minFilter=THREE.NearestMipmapNearestFilter;}
    const occupants=Array.from({length:count},(_,i)=>i).filter(i=>i%3===type);
    const mesh=new THREE.InstancedMesh(geometry,material,occupants.length);
    mesh.name='Malaysian street traffic '+names[type];mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    mesh.frustumCulled=false;mesh.castShadow=false;mesh.receiveShadow=true;scene.add(mesh);batches.push(mesh);
    occupants.forEach((id,slot)=>cars.push({mesh,slot,route:routes[id%routes.length],distance:(id*.271%1)*routes[id%routes.length].length,speed:5.2+(id%3)*.45}));
  });
  function update(dt){
    if(disposed)return;
    for(const c of cars){
      c.distance+=Math.max(0,Math.min(.1,dt))*c.speed;
      const p=sampleTrafficRoute(c.route,c.distance);
      // Shrink into the road endpoint instead of visibly teleporting across town.
      const scale=Math.min(1,p.distance/3,(c.route.length-p.distance)/3);
      dummy.position.set(p.x,.035,p.z);dummy.rotation.set(0,p.rotation,0);dummy.scale.setScalar(Math.max(.001,scale));dummy.updateMatrix();c.mesh.setMatrixAt(c.slot,dummy.matrix);
    }
    batches.forEach(m=>m.instanceMatrix.needsUpdate=true);
  }
  update(0);
  return {update,dispose(){disposed=true;batches.forEach(m=>{scene.remove(m);m.geometry.dispose();});sharedMaterial?.map?.dispose();sharedMaterial?.dispose();},count:cars.length};
}
