import {NextRequest} from 'next/server';
import {readFile} from 'node:fs/promises';
import path from 'node:path';
import {randomInt} from 'node:crypto';
import {forwardBackend} from '@/lib/backend';
import type {MatchProfileData} from '@/components/MatchProfile';
export async function POST(request:NextRequest){
 if(request.headers.get('origin')!==request.nextUrl.origin)return Response.json({error:'Open this action from the app.'},{status:403});
 if(process.env.DEMO_MODE==='false')return forwardBackend(request,'/api/matches');
 try{
 const body=await request.json(),context=body.userContext||body.context||{};const aliases:Record<string,string>={male:'man',female:'woman',nonbinary:'other','non-binary':'other'};const gender=aliases[context.gender]||context.gender;
 if(!['man','woman','other'].includes(gender))return Response.json({error:'Choose your gender beside your name first.'},{status:400});
 let content:string;try{content=await readFile(path.resolve(process.cwd(),'../asset/mamak/fake-agents.json'),'utf8')}catch{content=await readFile(path.resolve(process.cwd(),'../backend/app/data/demo-matches.json'),'utf8')}
 const profiles:MatchProfileData[]=JSON.parse(content);for(const profile of profiles){if(profile.portrait){const url=profile.portrait.url;if(/^\.\/portraits\/[A-Za-z0-9_-]+\.png$/.test(url))profile.portrait.url='/world-view/'+url.slice(2);else delete profile.portrait;}}
 const opposite=gender==='man'?'woman':gender==='woman'?'man':null;const eligible=profiles.filter(p=>opposite?p.gender===opposite:p.gender!==gender);const profile=eligible[randomInt(eligible.length)];
 const explicit=JSON.stringify({memories:context.memories,daily:context.daily,quickAnswer:context.quickAnswer}).toLowerCase();const sharedInterests=profile.interests.filter(i=>explicit.includes(i.toLowerCase()));
 const summary=sharedInterests.length?`${profile.name} enjoys ${profile.interests.join(', ')}. Your own notes mention ${sharedInterests.join(', ')}, which gives you something concrete to start with. An ordinary shared topic can leave room for a conversation to find its own pace.\n\nThat is a possibility to explore rather than a promise about chemistry. You could compare how you each enjoy those things, discover an unexpected difference, or simply find one question worth following a little further.`:`${profile.name} enjoys ${profile.interests.join(', ')}. Their profile offers a few easy subjects to explore, without needing to assume you share the same interests or spend your time in the same way.\n\nThere is not enough explicit overlap in your notes yet to claim a common passion. A light question gives you room to discover whether one of these corners of their world interests you too. This is one possible introduction, with room to be curious and room to decide.`;
 return Response.json({profile,summary,sharedInterests,conversationStarter:`What first got you interested in ${profile.interests[0]}?`,source:'demo'});
 }catch{return Response.json({error:'Could not prepare this introduction.'},{status:400});}
}
