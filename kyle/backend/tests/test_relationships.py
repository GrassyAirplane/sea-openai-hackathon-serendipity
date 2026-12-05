import unittest

from app.match import RelationshipGraph
from app.relationships import resident_metrics
from app.schemas import Affinity, Encounter, Turn


class RelationshipTests(unittest.TestCase):
    def test_history_tracks_real_deltas_and_scenes_at_replay_time(self):
        graph = RelationshipGraph()
        for i, value in enumerate([.9,.9,.2],1):
            event = Encounter(str(i), i, 'court', ['a','b','c'], [Turn('a','Play?'),Turn('b','Maybe.')],
                              [Affinity('a','b',value,'scene evidence',[0,1]),
                               Affinity('b','a',value,'scene evidence',[0,1])])
            graph.record(event,i,'18:00')
            graph.record(event,i,'18:00')
        rows = [dict(pair=k,events=v) for k,v in graph.timelines.items()]
        early = resident_metrics(rows,'a',2,'b','drops')
        self.assertEqual(early['total'],0)
        result = resident_metrics(rows,'a',3,'b','drops')
        self.assertEqual(result['total'],1)
        drop = result['events'][0]
        self.assertEqual((drop['day'],drop['time'],drop['venue']),(3,'18:00','court'))
        self.assertAlmostEqual(drop['before'],.675)
        self.assertAlmostEqual(drop['after'],(2/3)*.875)
        self.assertEqual(drop['quotes'],[dict(speaker='a',text='Play?'),dict(speaker='b',text='Maybe.')])
        self.assertEqual({p['id'] for p in result['peers']},{'b','c'})
        self.assertEqual(next(p for p in result['peers'] if p['id']=='c')['score'],None)
        self.assertEqual(resident_metrics(rows,'c',3,'a','shared')['total'],3)
        self.assertEqual(resident_metrics(rows,'stranger',3)['peers'],[])
