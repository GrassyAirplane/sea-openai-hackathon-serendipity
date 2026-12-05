// City coordinates are shared by the terrain and its interactive overlays.
const classicParcels = {
  kopi: {x:23,y:26,w:185,h:104,label:'Kopi & Kata'},
  park: {x:271,y:26,w:185,h:104,label:'Run Club'},
  books:{x:23,y:182,w:185,h:101,label:'Kinokuniya'},
  jazz: {x:271,y:182,w:185,h:101,label:'Jazz Bar'}
};
function paintCity() {
  const ctx=document.querySelector('#terrain').getContext('2d');
  const rect=(x,y,w,h,c)=>{ctx.fillStyle=c;ctx.fillRect(x,y,w,h)};
  let seed=317;
  const rand=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return Math.floor(seed/4294967296*n)};
  function gravel(x,y,w,h,n,colors){for(let i=0;i<n;i++)rect(x+rand(w),y+rand(h),1+rand(2),1,colors[rand(colors.length)])}
  function tree(x,y){
    rect(x+1,y+12,11,3,'#48774b');rect(x+5,y+8,3,8,'#70503c');
    rect(x+2,y+2,10,8,'#24563e');rect(x,y+5,14,5,'#24563e');rect(x+3,y+9,8,3,'#24563e');
    rect(x+3,y,7,8,'#387448');rect(x+1,y+3,8,5,'#387448');rect(x+4,y+1,4,2,'#529359')
  }
  function lamp(x,y){rect(x+2,y+4,2,8,'#44474a');rect(x,y+1,6,4,'#574c47');rect(x+1,y+2,4,2,'#ffda87');rect(x+1,y,4,1,'#373b40')}
  function oct(x,y,w,h,s,color){
    rect(x+s,y,w-2*s,h,color);
    for(let i=0;i<s;i++)rect(x+i,y+s-i,w-i*2,h-2*(s-i),color)
  }
  rect(0,0,480,300,'#709f52');gravel(0,0,480,300,2100,['#64954c','#7da959','#82ad60']);
  for(let i=0;i<170;i++){const x=rand(480),y=rand(300);rect(x,y,1,2,'#56894b');rect(x+2,y-1,1,2,'#5f964c')}
  rect(224,0,31,300,'#ab946b');rect(0,141,480,24,'#ab946b');rect(226,0,27,300,'#d9c28d');rect(0,143,480,20,'#d9c28d');gravel(226,0,26,300,200,['#c8b180','#e8cd98']);gravel(0,143,480,20,240,['#c8b180','#e8cd98']);
  oct(224,137,32,31,8,'#918470');oct(226,138,28,27,7,'#c0bc9c');oct(229,141,22,21,5,'#53788b');oct(231,143,18,17,5,'#78b6bc');rect(235,147,9,1,'#ceedda');rect(240,155,5,1,'#cee9dc');
  for(const [x,y] of [[6,7],[211,8],[257,4],[463,8],[4,118],[459,115],[6,174],[459,171],[5,277],[210,279],[258,278],[461,277]])tree(x,y);
  lamp(213,129);lamp(263,166);
  const palettes={kopi:['#b98960','#774538','#bd6849'],park:['#568950','#315c67','#5386a1'],books:['#ac96b4','#51405f','#80688e'],jazz:['#54435f','#683955','#a25073']};
  for(const [id,{x,y,w,h}] of Object.entries(classicParcels)){
    const [floor,edge,roof]=palettes[id];
    rect(x+3,y+3,w,h,'#527b47');rect(x,y,w,h,'#40393b');rect(x+3,y+7,w-6,h-10,floor);
    rect(x,y,w,10,edge);rect(x+1,y,w-2,7,roof);rect(x+2,y+1,w-4,1,'#ffffff38');
    if(id!=='park'){gravel(x+4,y+11,w-10,h-16,125,['#30273522','#ffffff18']);rect(x+w/2-8|0,y+h-3,16,5,'#9a7757')}
    if(id==='kopi'){
      rect(x+10,y+16,61,10,'#855c43');rect(x+9,y+14,64,3,'#e0b17d');
      for(let i=0;i<5;i++){rect(x+13+i*11,y+12,4,3,'#f3deac');rect(x+14+i*11,y+11,2,1,'#715244')}
      for(const dx of [12,153]){rect(x+dx,y+50,16,9,'#936544');rect(x+dx+2,y+49,12,7,'#c89b64');rect(x+dx+4,y+60,8,3,'#794f37')}
      for(let i=0;i<10;i++)rect(x+88+i*8,y+11,6,3,i%2?'#f4d097':'#b86e56');
    }else if(id==='park'){
      oct(x+14,y+17,w-28,h-28,13,'#bc7556');oct(x+20,y+22,w-40,h-38,10,'#487e46');
      for(let i=0;i<3;i++)rect(x+55+i*3,y+17,1,5,'#ecd9ab');
      rect(x+13,y+h-11,26,3,'#bb9766');rect(x+16,y+h-8,2,3,'#725940');rect(x+35,y+h-8,2,3,'#725940');
    }else if(id==='books'){
      for(let i=0;i<6;i++){const sx=x+10+i*28;rect(sx,y+16,23,12,'#665044');for(let j=0;j<8;j++)rect(sx+2+j*2,y+18+rand(3),2,6,['#995752','#c0a260','#74969b','#798054'][rand(4)]);rect(sx,y+25,23,2,'#ba8a5e')}
    }else{
      rect(x+104,y+14,67,23,'#393043');rect(x+104,y+34,67,3,'#87637b');rect(x+108,y+15,9,14,'#242532');rect(x+158,y+15,9,14,'#242532');rect(x+132,y+18,14,8,'#b78265');rect(x+137,y+26,2,5,'#d7b794');
      for(let i=0;i<10;i++)rect(x+10+i*17,y+12+(i%3),2,2,['#ffd284','#e791a1','#99bda6'][i%3]);
      for(const dx of [12,159])oct(x+dx,y+62,14,10,3,'#896248')
    }
  }
}
function avatar(id,index){
  const c=document.createElement('canvas');c.width=16;c.height=20;
  const ctx=c.getContext('2d');
  const shirts=['#dd7378','#8ea8da','#62b09e','#e5a067','#b783c1','#aaca6c','#edb36a','#84adce','#c8a6d6','#dc8799'];
  const skin=['#d09a70','#f1c49c','#b47e60','#d5a77c'][index%4];
  const hair=['#352e37','#4a3431','#29282e','#62453f'][index%4];
  const palette={s:skin,h:hair,c:shirts[index%shirts.length],p:'#384052',d:'#282b38',x:'#555342',w:'#fff2d1'};
  const rows=['................','.....hhhhhh.....','....hhhhhhhh....','....hhsssssh....','....hssdsdss....','.....ssssss.....','......ssss......','....cccccccc....','...sccccccccs...','...sccccccccs...','...sccccccccs...','....cccccccc....','.....pppppp.....','.....pp..pp.....','.....pp..pp.....','....ddd..ddd....','................'];
  rows.forEach((row,y)=>[...row].forEach((v,x)=>{if(palette[v]){ctx.fillStyle=palette[v];ctx.fillRect(x,y+2,1,1)}}));
  if(index%3===1){ctx.fillStyle=hair;ctx.fillRect(3,6,2,4)}
  if(index%3===2){ctx.fillStyle='#f1dba1';ctx.fillRect(4,4,8,2);ctx.fillRect(4,5,10,1)}
  return c
}
