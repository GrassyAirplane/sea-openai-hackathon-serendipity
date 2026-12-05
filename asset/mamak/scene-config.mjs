const seated=(id,pos,yaw,height=1.75)=>({id,pos,yaw,height,clip:'Sit_Idle'});
const walker=(id,path,height=1.75)=>({id,pos:path[0],path,height,clip:'Walk'});
export const SCENES={
 mamak:{title:'Lepak at the mamak.',subtitle:'A little conversation, a table for two, and time to wander.',url:'./Mamak_Scene.glb',source:'Mamak_Kit.blend',props:23,overview:[[7,5.3,7],[0,1,0]],detail:[[-4,2.6,5],[-.8,.9,1.3]],counter:[[4,3,3],[.1,1,-.8]],dialogue:['One teh tarik, less sweet. / Teh tarik satu, kurang manis.','Sure. Roti canai too? / Boleh. Roti canai sekali?','Let us sit here. / Jom duduk sini.','MRT after lunch? / Lepas makan, naik MRT?'],actors:[
  seated('civilian_02',[-1.6,0,2.1],Math.PI,1.65),seated('civilian_05',[-1.6,0,.7],0,1.78),seated('civilian_14',[0,0,2.1],Math.PI,1.68),seated('civilian_08',[0,0,.7],0,1.82),
  walker('civilian_12',[[2.5,0,1.1],[2.5,0,2.7],[.8,0,2.7]],1.75),{id:'civilian_18',pos:[-.25,0,-1.25],yaw:0,clip:'Idle_LookAround',height:1.8},
 ]},
 station:{title:'Jumpa di stesen.',subtitle:'Putrajaya Line inspired · platform, ticket gates, and a waiting train.',url:'/mrt/MRT_Station.glb',source:'/mrt/MRT_Kit.blend',props:20,overview:[[-15,10,16],[0,1,-1]],detail:[[-6,3.5,6],[-2,1,0]],counter:[[8,4,6],[5,1,0]],dialogue:['Platform one is over there. / Peron satu kat sana.','The train is here. / Jom, tren dah sampai.','Meet at the entrance? / Jumpa dekat pintu masuk?','Sure, let us ride together. / Boleh, kita naik sama-sama.'],actors:[
  walker('civilian_02',[[-5,0,1.5],[-1,0,1.5],[-1,0,0],[-5,0,0]],1.65),
  walker('civilian_05',[[0,0,.7],[4,0,.7],[4,0,2.2],[0,0,2.2]],1.78),
  walker('civilian_14',[[-6,0,2.2],[-2.5,0,2.2]],1.68),
  walker('civilian_08',[[4.5,0,-.7],[1,0,-.7]],1.82),
  {id:'civilian_12',pos:[-1.4,0,-1.6],yaw:Math.PI/2,clip:'Talk',height:1.75},
  {id:'civilian_18',pos:[-.5,0,-1.6],yaw:-Math.PI/2,clip:'Idle_LookAround',height:1.8},
 ]},
 interior:{title:'Next stop: serendipity.',subtitle:'Blue seats, grab handles, bilingual signs, and a shared journey.',url:'/mrt/MRT_Interior.glb',source:'/mrt/MRT_Kit.blend',props:20,overview:[[-9,6,9],[0,1,0]],detail:[[-4,2.4,4],[-1.5,1,0]],counter:[[4,2.5,3],[1,1,0]],dialogue:['Is this seat free? / Tempat duduk ini kosong?','Yes, please sit. / Ya, silakan duduk.','Getting off at TRX too? / Turun di TRX juga?','Yes! Where to next? / Ya! Nak pergi mana lepas tu?'],actors:[
  seated('civilian_02',[-2.8,0,-1.1],0,1.65),seated('civilian_05',[-2.8,0,1.1],Math.PI,1.78),seated('civilian_14',[2.8,0,-1.1],0,1.68),
  walker('civilian_08',[[-3.9,0,0],[-.6,0,0],[3.9,0,0]],1.82),
  {id:'civilian_12',pos:[1,0,.4],yaw:Math.PI,clip:'Talk',height:1.75},
  {id:'civilian_18',pos:[1.8,0,-.4],yaw:0,clip:'Idle_Breathe',height:1.8},
 ]},
};



SCENES.world={title:'Malaysia 2',subtitle:'Explore the city / Terokai bandar  /  click a location to enter',url:'/outdoor/Neighborhood.glb',source:'/outdoor/Neighborhood_Kit.blend',overview:[[65,60,75],[0,2,0]],detail:[[12,10,25],[0,1,11]],counter:[[25,15,12],[20,6,-6]],dialogue:['Let us get a teh tarik. / Jom minum teh tarik.','Meet at the mamak? / Jumpa di mamak?','Next, the station. / Lepas ini, ke stesen.'],actors:[walker('civilian_02',[[-12,0,8.2],[12,0,8.2]],1.65),walker('civilian_05',[[-12,0,6],[12,0,6]],1.78),walker('civilian_14',[[14,0,8.2],[24,0,8.2]],1.68),walker('civilian_08',[[-24,0,8.2],[-14,0,8.2]],1.82),{id:'civilian_12',pos:[2,0,8.2],clip:'Talk',height:1.75},{id:'civilian_18',pos:[3,0,8.2],clip:'Idle_Breathe',height:1.8}]};
