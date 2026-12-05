"""Synthetic population adapter for Kyle's existing state, routine and social engine."""
import random

def expand_population(world,count,plan):
    from ..engine.schemas import Persona,AgentState
    from ..engine.social import SocialMemory
    from ..engine.kl_city import HOMES
    zones={v['kyleId']:v['zone'] for v in plan['venues']}
    jobs={'office':'Design assistant','market':'Print maker','clinic':'Clinic coordinator','books':'Bookseller','studio':'Studio technician','grocer':'Shop assistant','suria':'Kitchen supervisor','pavilion':'Food court coordinator'}
    leisure=['park','books','gym','court','trail','music','kopi','market']
    interests=['books','coffee','running','sketching','photography','food','birds','jazz','music','badminton']
    profiles={}
    for i in range(len(world.people),count):
        rng=random.Random(f'{world.seed}/resident/{i}')
        ident=f'neighbour-{i}';name=f'Jiran {i+1}';home=HOMES[i%3]
        # Most commutes cross the river; a quarter retain neighbourhood jobs.
        cross=i%4!=0;home_zone=zones[home]
        workplaces=[v for v in jobs if (zones[v]!=home_zone)==cross]
        work=rng.choice(workplaces);after=rng.sample(leisure,3)
        likes=rng.sample(interests,3);age=rng.randrange(23,57)
        person=Persona(id=ident,name=name,is_real_user=False,age=age,gender='woman' if i%2 else 'man',seeking=[],bio='Procedurally generated fictional city resident.',values=['kindness','community'],interests=likes,humour='gentle',conversation_style=rng.choice(['thoughtful','chatty','quietly curious']),deal_breakers=[],daily_rhythm='weekday work and evening leisure',answers={},consent_share=['name','interests'],feedback_notes=[],matching_opt_in=False)
        label=world.blocks[work]['label']
        voice=f'I like to stop for {likes[0]} after my shift.'
        story=[f'I work at {label}. I tried a different route home this week.','Did you find a good place to stop?',f'Yes, I found a quiet spot for {likes[1]}.']
        world.people.append(person);world.homes[ident]=home;world.states[ident]=AgentState(ident);world.daily_meetings[ident]=0
        world.lives[ident]=dict(occupation=jobs[work],workplace=work,workdays=[0,1,2,3,4],project=f'Find a favourite {likes[0]} spot in the neighbourhood.',habits='Walks to local venues and takes the train across the river.',breakfast=rng.choice(['kopi','mamak','home']),lunch=rng.choice(['mamak','pavilion','suria','noodles']),evenings=after,days_off=rng.sample(leisure,3),voice=voice,stories=[story],followups=[['How did the new route home go?',f'I still stop for {likes[1]} on the way.']],commitments=[])
        profiles[ident]=dict(age=age,bio=person.bio,occupation=jobs[work],interests=likes,values=person.values,home=home,workplace=work,commute='Across river by train' if cross else 'Within neighbourhood on foot',synthetic=True)
    # Every resident receives independent social memory; engine decisions remain Kyle's.
    world.social=SocialMemory(world.people)
    return profiles
