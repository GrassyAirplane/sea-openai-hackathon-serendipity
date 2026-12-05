// Schematic blocks sit along a shared street grid. Coordinates are in map pixels.
const KL_WIDTH=800;
let KL_HEIGHT=475;
const streetX=i=>Math.round(79+i*159);
const rowY=[31,191,345,495], railY=155, busY=314;
function klParcels(layout){
  KL_HEIGHT=layout.blocks.court?625:475;
  return Object.fromEntries(Object.values(layout.blocks).map(b=>[b.id,{
    ...b,x:10+b.col*159,y:rowY[b.row],w:137,h:100
  }]))
}
function paintKL(layout,blocks){
  const canvas=document.querySelector('#terrain');canvas.width=KL_WIDTH;canvas.height=KL_HEIGHT;
  const g=canvas.getContext('2d');g.imageSmoothingEnabled=false;
  const r=(x,y,w,h,c)=>{g.fillStyle=c;g.fillRect(Math.round(x),Math.round(y),w,h)};
  const poly=(pts,c)=>{g.beginPath();pts.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath();g.fillStyle=c;g.fill()};
  function text(str,x,y,color,size=8){g.font='bold '+size+'px monospace';g.textAlign='center';g.fillStyle=color;g.fillText(str,x,y)}
  let seed=381;const rand=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return Math.floor(seed/4294967296*n)};
  function tree(x,y,small=false){
    g.save();g.translate(x,y);if(small)g.scale(.72,.72);
    r(1,3,13,4,'#67856a');r(3,-4,3,11,'#725a42');r(-4,-14,17,9,'#396d55');r(-6,-10,20,8,'#396d55');r(-2,-18,12,12,'#56895b');r(-5,-13,13,8,'#65995e');r(0,-16,6,3,'#83ae70');g.restore()
  }
  function house(x,y,w,h,front,side,roof){
    poly([[x+3,y+1],[x+w,y+1],[x+w+15,y-6],[x+w+4,y-9]],'#526d6266');
    r(x,y-h,w,h,front);poly([[x+w,y-h],[x+w+8,y-h-5],[x+w+8,y-5],[x+w,y]],side);
    poly([[x,y-h],[x+8,y-h-5],[x+w+8,y-h-5],[x+w,y-h]],roof);
  }
  function windows(x,y,cols,rows,gap,dy,col){
    for(let i=0;i<cols;i++)for(let j=0;j<rows;j++){
      r(x+i*gap,y+j*dy,4,4,col);r(x+i*gap,y+j*dy,1,4,'#e2d9ac88')
    }
  }
  function shop(x,y,w,color,accent){
    house(x,y,w,25,color,'#716851','#e6cda1');
    r(x+2,y-22,w-4,5,accent);r(x+4,y-13,w-8,11,'#415c59');
    for(let i=0;i<w-2;i+=6)r(x+i,y-16,6,4,i%12?'#f5e2b5':accent);
    r(x+w-10,y-12,5,12,'#75614b')
  }
  function tower(x,y,w,h,front,glass){
    house(x,y,w,h,front,'#526f77','#bbd4cb');
    for(let j=5;j<h-3;j+=8){r(x+2,y-h+j,w-4,4,glass);r(x+w-5,y-h+j,2,4,'#bfd7cc')}
    r(x+2,y-h-3,w-5,2,'#c6d3c3')
  }
  function car(x,y,c){r(x,y,9,4,c);r(x+3,y,3,2,'#bfd7d1');r(x+1,y+3,2,2,'#42504d');r(x+6,y+3,2,2,'#42504d')}
  r(0,0,800,KL_HEIGHT,'#94b784');
  for(let i=0;i<4500;i++)r(rand(800),rand(KL_HEIGHT),1+rand(2),1,['#82a973','#a1be8e','#8bae7b'][rand(3)]);
  for(let i=0;i<6;i++){
    const x=i*159-4;r(x,0,13,KL_HEIGHT,'#c4b89a');r(x+2,0,9,KL_HEIGHT,'#637375');
    for(let y=8;y<KL_HEIGHT;y+=15)r(x+6,y,1,6,'#d9cfac')
  }
  for(const y of (KL_HEIGHT>475?[135,302,449,599]:[135,302,449])){
    r(0,y-3,800,23,'#d6c8a5');r(0,y,800,16,'#687678');
    for(let i=0;i<800;i+=18)r(i,y+7,9,1,'#e4d5ad');
    for(let i=0;i<5;i++){const x=151+i*159;for(let j=0;j<5;j++)r(x+j*2,y+3,1,10,'#efead4')}
  }
  // Raised rail with piers and sleeper ties, drawn apart from the surface road.
  r(0,railY+6,800,4,'#526b6566');for(let x=20;x<800;x+=34)r(x,railY+1,4,11,'#838f82');
  r(0,railY-2,800,7,'#a49c94');r(0,railY+1,800,2,'#595c60');
  for(let x=0;x<800;x+=5)r(x,railY-2,2,6,'#68716a');
  r(0,railY-2,800,1,'#f4adb6');r(0,railY+3,800,1,'#cf8094');
  for(let i=0;i<5;i++){
    const x=streetX(i);text(layout.districts[i].toUpperCase(),x,16,'#2c4f49',10);
    if(layout.stations[i]){
      r(x-27,railY-5,54,6,'#f2d4ad');r(x-24,railY-8,48,4,'#995d70');
      text(layout.stations[i],x,railY+19,'#2a493e',8)
    }
  }
  r(streetX(2),busY,streetX(3)-streetX(2),2,'#edb264');
  for(const n of [2,3]){const x=streetX(n);r(x,319,3,8,'#354c52');r(x-3,317,10,3,'#f1ab5b')}
  // Rows of narrower shoplots and service lanes give each destination a street frontage.
  for(const b of Object.values(blocks)){
    const {x,y,w,kind}=b,base=y+62;
    r(x+3,y+9,w-4,78,kind==='park'?'#7ea878':'#b8c7a2');
    r(x+2,base+3,w-3,23,'#d6cbaa');
    for(let i=0;i<30;i++)r(x+rand(w-6),base+5+rand(18),2,1,'#c6bc9e');
    if(!['park','towers'].includes(kind)){
      for(let n=0;n<5;n++){
        const sx=x+5+n*25, sy=y+23+(n%2)*3;
        const tint=['#b3b6a1','#c5aa8d','#b3b5b0','#c2b49e','#adba9c'][(n+b.col+b.row)%5];
        house(sx,sy,19,9+rand(6),tint,'#96a08c','#d6c4a7');
        r(sx+2,sy-7,14,2,'#879a8e');r(sx+4,sy-3,4,3,'#7c8981')
      }
    }
    const multi=(colors)=>{for(let i=0;i<3;i++)shop(x+13+i*35,base,30,colors[i],['#c87c60','#779d91','#a77878'][i])};
    if(kind==='housing'){
      for(let i=0;i<3;i++){const sx=x+8+i*37;house(sx,base,31,18,'#e6c9a2','#b39a77','#cc8768');poly([[sx-2,base-18],[sx+8,base-31],[sx+34,base-31],[sx+30,base-18]],'#b76c56');r(sx+6,base-13,7,8,'#7a9c95');r(sx+20,base-14,5,14,'#90795b')}
    }else if(['condo','flats','office'].includes(kind)){
      tower(x+16,base,30,42,'#a8bfaf','#608a90');tower(x+57,base-4,24,53,'#e6d9ba','#71969a');tower(x+93,base,20,32,'#a5b8af','#527f86');
    }else if(kind==='towers'){
      for(const sx of [x+32,x+78]){
        for(const [width,height,off] of [[24,36,0],[19,12,36],[13,10,48],[7,7,58]]){
          const left=sx+(24-width)/2;house(left,base-off,width,height,'#c0d1cc','#879da4','#e5e6cd');
          for(let j=2;j<height;j+=4)r(left+1,base-off-height+j,width-2,1,'#748d98')
        }r(sx+11,base-74,2,11,'#d4dfd3')
      }r(x+56,base-30,22,4,'#93abb3');r(x+55,base-31,25,1,'#e3e2ca');
    }else if(kind==='park'){
      poly([[x+19,base],[x+25,base-22],[x+48,base-32],[x+87,base-18],[x+100,base-2],[x+83,base+5]],'#74aeb1');
      for(let i=0;i<6;i++)r(x+32+rand(47),base-14+rand(12),7,1,'#b9d6c9');
      for(const [dx,dy] of [[17,0],[43,-27],[77,-28],[107,-7],[115,0]])tree(x+dx,base+dy)
    }else if(kind==='market'){
      house(x+12,base,101,30,'#8bb8b5','#638d89','#d6deb9');r(x+15,base-29,95,4,'#dfdec2');
      for(let i=0;i<8;i++)r(x+20+i*11,base-16,6,16,'#547779');
      for(let i=0;i<5;i++)r(x+46+i*4,base-36-Math.min(i,4-i)*2,5,8,'#9cc8bb')
    }else if(kind==='mall'){
      house(x+14,base,99,39,'#e3cbaa','#b09a81','#e7d9bc');r(x+20,base-32,85,18,'#789fa6');windows(x+24,base-30,10,2,8,8,'#aec7c0');r(x+45,base-10,35,10,'#536d70')
    }else if(kind==='court'){
      r(x+15,base-45,101,48,'#347f74');g.strokeStyle='#ebdfac';g.lineWidth=1;
      for(const pad of [2,7])g.strokeRect(x+15+pad,base-45+pad,101-2*pad,48-2*pad);
      r(x+66,base-46,2,48,'#dddaca');r(x+21,base-21,90,1,'#dcd9b2');
    }else if(kind==='gym'){
      house(x+11,base,103,34,'#829b99','#577879','#b9c5ad');
      for(let k=0;k<3;k++){const dx=x+20+k*30;r(dx,base-22,20,16,'#38515b');r(dx+3,base-14,15,2,'#d9d5b9');r(dx+4,base-17,3,8,'#cc9e75');r(dx+14,base-17,3,8,'#cc9e75')}
    }else if(kind==='trail'){
      poly([[x+5,base],[x+42,base-49],[x+76,base-29],[x+92,base-40],[x+128,base]],'#659467');
      poly([[x+48,base],[x+70,base-14],[x+53,base-22],[x+74,base-36],[x+59,base-22],[x+81,base-14],[x+60,base]],'#d4b986');
      for(let k=0;k<6;k++)tree(x+10+k*18,base-9-(k%2)*13,true)
    }else if(kind==='studio'){
      house(x+12,base,99,35,'#c2a39b','#967b79','#ded3bd');
      for(let k=0;k<8;k++){r(x+19+k*11,base-25,7,12,k%2?'#73929b':'#b3ced0');r(x+20+k*11,base-4,7,3,'#b3786a')}
    }else if(kind==='noodles'){
      shop(x+19,base,89,'#c89974','#b26651');text('WOK & BROTH',x+61,base-27,'#403a38',7);
      for(let k=0;k<5;k++)r(x+24+k*17,base+2,7,3,'#ad6250')
    }else if(kind==='clinic'){
      house(x+22,base,78,26,'#e7e0bf','#9cb5a7','#c6d4c0');r(x+28,base-21,9,3,'#bb655c');r(x+31,base-24,3,9,'#bb655c');windows(x+46,base-18,6,1,7,6,'#699092')
    }else if(kind==='hawker'){
      for(let i=0;i<4;i++){const sx=x+9+i*29,sy=base-(i%2)*9;r(sx,sy-12,21,12,'#b38960');r(sx+1,sy-21,2,10,'#5d6459');r(sx+18,sy-21,2,10,'#5d6459');poly([[sx-2,sy-20],[sx+3,sy-26],[sx+19,sy-26],[sx+23,sy-20]],i%2?'#c58261':'#dfad62');r(sx+4,sy-13,10,2,'#f2d698')}
    }else{
      const colors={grocer:['#b8bf8c','#98ad88','#e2bc8e'],books:['#bfacba','#d3b59b','#c59f83'],music:['#b890ab','#8d9aa8','#c2998c']};
      multi(colors[kind]||['#d6b691','#e3c296','#b9aa82']);
      if(kind==='music'){
        r(x+48,base-27,30,8,'#503b54');text('JAZZ',x+62,base-21,'#ffbfbb',7);
        for(let i=0;i<9;i++)r(x+17+i*11,base-19+(i%3),2,2,['#fed189','#d28eb2','#a1c3bd'][i%3])
      }
      if(kind==='books')for(let i=0;i<12;i++)r(x+16+i*8,base-10,3,6,['#a57569','#bfa263','#879a94'][i%3]);
      if(kind==='restaurant'){for(let i=0;i<4;i++){r(x+16+i*25,base+1,8,3,'#bc8b64');r(x+19+i*25,base+4,2,3,'#6d6855')}}
      if(kind==='grocer')for(let i=0;i<5;i++)r(x+11+i*5,base+1,4,3,i%2?'#e0a14e':'#719766')
    }
    tree(x+4,base+8,true);tree(x+w-13,base+2,true);
  }
  g.save();g.translate(0,KL_HEIGHT-475);
  poly([[0,461],[162,463],[277,466],[395,460],[562,463],[680,460],[800,464],[800,475],[0,475]],'#709fa5');
  for(let i=0;i<95;i++)r(rand(800),468+rand(7),3+rand(5),1,'#9bbdb6');
  g.restore();
  for(const [x,y] of [[30,138],[275,146],[675,137],[56,304],[688,312],[178,451],[530,457]])car(x,y,'#dba773');
}

function routePoints(journey,blocks){
  const a=blocks[journey.origin],b=blocks[journey.destination];
  const gate=block=>[streetX(block.col),block.y+82];
  const points=[gate(a)];
  let col=a.col;
  for(const [mode,,to] of journey.legs){
    if(mode==='Walk')continue;
    const lane=mode==='LRT'?railY:busY;
    const target=(mode==='LRT'?klLayout.stations:klLayout.districts).indexOf(to);
    // Walk along sidewalks to the station, then follow the schematic transit corridor.
    const prev=points[points.length-1],junction=col*159+1;
    points.push([junction,prev[1]],[junction,lane],[streetX(col),lane],[streetX(target),lane]);col=target
  }
  if(journey.origin!==journey.destination){
    const prev=points[points.length-1],end=gate(b),junction=b.col*159+1;
    points.push([junction,prev[1]],[junction,end[1]],end)
  }
  return points
}
function highlightTrip(trip,blocks){
  const canvas=document.querySelector('#trip-path'),ctx=canvas.getContext('2d');ctx.clearRect(0,0,canvas.width,canvas.height);
  if(!trip)return;
  const points=routePoints(trip,blocks);ctx.strokeStyle='#fff2a3';ctx.lineWidth=3;ctx.setLineDash([5,3]);
  ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.stroke()
}
function setupKLMap(){
  document.body.classList.add('kl');
  document.querySelector('#city').style.aspectRatio='800 / '+KL_HEIGHT;
  paintKL(klLayout,parcels);
  const route=document.createElement('canvas');route.id='trip-path';route.width=KL_WIDTH;route.height=KL_HEIGHT;
  document.querySelector('#terrain').after(route);
  const key=document.querySelector('#city-key');key.hidden=false;
  for(const [cls,label] of [['rail','Kelana Jaya LRT'],['bus','City bus'],['walk','Walk']]){
    const item=document.createElement('span');item.className=cls;item.textContent=label;key.append(item)
  }
  for(const [kind,label] of [['train','LRT'],['bus','Bus']]){
    const vehicle=document.createElement('div');vehicle.className='vehicle '+kind;vehicle.title=label;
    vehicle.style.top=((kind==='train'?railY-7:busY-7)*100/KL_HEIGHT)+'%';vehicle.setAttribute('aria-hidden','true');document.querySelector('#city').append(vehicle)
  }
  document.querySelector('#mobility').hidden=false
}
