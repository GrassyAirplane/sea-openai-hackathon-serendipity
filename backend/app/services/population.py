"""Synthetic population adapter for Kyle's existing state, routine and social engine."""
import random
import json
from pathlib import Path

def expand_population(world,count,plan):
    from ..engine.schemas import Persona,AgentState
    from ..engine.social import SocialMemory
    from ..engine.kl_city import HOMES
    zones={v['kyleId']:v['zone'] for v in plan['venues']}
    jobs={'office':'Design assistant','market':'Print maker','clinic':'Clinic coordinator','books':'Bookseller','studio':'Studio technician','grocer':'Shop assistant','suria':'Kitchen supervisor','pavilion':'Food court coordinator'}
    leisure=['park','books','gym','court','trail','music','kopi','market']
    interests=['books','coffee','running','sketching','photography','food','birds','jazz','music','badminton']
    fixture=next((parent/folder/'mamak/fake-agents.json' for parent in Path(__file__).resolve().parents for folder in ('asset','assets') if (parent/folder/'mamak/fake-agents.json').is_file()),None)
    identities={p['id']:p for p in json.loads(fixture.read_text(encoding='utf-8'))} if fixture else {}
    profiles={}
    for i in range(len(world.people),count):
        rng=random.Random(f'{world.seed}/resident/{i}')
        ident=f'neighbour-{i}';name=f'Jiran {i+1}';home=HOMES[i%3]
        # Most commutes cross the river; a quarter retain neighbourhood jobs.
        cross=i%4!=0;home_zone=zones[home]
        workplaces=[v for v in jobs if (zones[v]!=home_zone)==cross]
        work=rng.choice(workplaces);after=rng.sample(leisure,3)
        likes=rng.sample(interests,3);age=rng.randrange(23,57)
        identity=identities.get(ident,{})
        name=identity.get('name',name);age=identity.get('age',age);likes=identity.get('interests',likes)
        work=identity.get('workplace',work);cross=zones[work]!=home_zone;occupation=identity.get('occupation',jobs[work])
        person=Persona(id=ident,name=name,is_real_user=False,age=age,gender=identity.get('gender','woman' if i%2 else 'man'),seeking=[],bio=identity.get('bio','Procedurally generated fictional city resident.'),values=identity.get('values',['kindness','community']),interests=likes,humour='gentle',conversation_style=identity.get('conversation_style',rng.choice(['thoughtful','chatty','quietly curious'])),deal_breakers=[],daily_rhythm='weekday work and evening leisure',answers={},consent_share=['name','interests'],feedback_notes=[],matching_opt_in=False)
        label=world.blocks[work]['label']
        voice=identity.get('voice',f'I like to stop for {likes[0]} after my shift.')
        story=[f'I work at {label}. I tried a different route home this week.','Did you find a good place to stop?',f'Yes, I found a quiet spot for {likes[1]}.']
        world.people.append(person);world.homes[ident]=home;world.states[ident]=AgentState(ident);world.daily_meetings[ident]=0
        world.lives[ident]=dict(occupation=occupation,workplace=work,workdays=[0,1,2,3,4],project=identity.get('project',f'Find a favourite {likes[0]} spot in the neighbourhood.'),habits=identity.get('habits','Walks to local venues and takes the train across the river.'),breakfast=rng.choice(['kopi','mamak','home']),lunch=rng.choice(['mamak','pavilion','suria','noodles']),evenings=after,days_off=rng.sample(leisure,3),voice=voice,stories=[story],followups=[['How did the new route home go?',f'I still stop for {likes[1]} on the way.']],commitments=[])
        profiles[ident]=dict(name=name,age=age,bio=person.bio,occupation=occupation,interests=likes,values=person.values,home=home,workplace=work,commute='Across river by train' if cross else 'Within neighbourhood on foot',synthetic=True)
        if identity:profiles[ident].update(identity)
    # Every resident receives independent social memory; engine decisions remain Kyle's.
    world.social=SocialMemory(world.people)
    # The platform's preview protagonist is Aina; prefer an actual user agent
    # when the caller supplies one. Reservations are simulation-only encounters.
    protagonist=next((p.id for p in world.people if p.is_real_user),None)
    if protagonist is None:protagonist=next((p.id for p in world.people if p.id=='aina'),world.people[0].id)
    fake_ids=[p.id for p in world.people if p.id in identities and p.id!=protagonist]
    slots=[('09:00','kopi'),('11:00','books'),('13:00','mamak'),('18:00','park'),('21:00','music')]
    introductions=[]
    for index,(hour,venue) in enumerate(slots):
        guests=fake_ids[index*2:index*2+2]
        if not guests:continue
        booking=dict(day=1,time=hour,tick=index+1,venue=venue,participants=[protagonist,*guests],kind='Simulated introduction',source='10 fake agents',synthetic=True)
        world.bookings.setdefault(index+1,[]).append(booking)
        introductions.append(booking)
    world.fake_agent_introductions=dict(main_agent_id=protagonist,group='10 fake agents',schedule=introductions)
    return profiles
