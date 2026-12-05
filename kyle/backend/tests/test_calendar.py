import unittest

from app.kl_city import KLCity
from app.season import SCHEDULE
from app.city_life import calendar_day


class CalendarTests(unittest.TestCase):
    def test_workdays_bookings_and_meals(self):
        city=KLCity(42)
        dev=next(p for p in city.people if p.id=="dev")
        city.day=1  # Friday
        self.assertEqual(calendar_day(city.day).weekday(),4)
        self.assertEqual(city.routine(dev,"11:00"),["office"])
        city.day=2  # Saturday
        self.assertEqual(city.routine(dev,"09:00"),["park"])
        self.assertNotIn("office",city.routine(dev,"11:00"))
        for person in city.people:
            for place in city.routine(person,"13:00"):
                self.assertIn(place,{"kopi","alor","suria","mamak","pavilion","noodles"})

    def test_authored_dialogue_and_activities_are_replayable(self):
        a,b=KLCity(11),KLCity(11)
        lines=set()
        for day in (1,2):
            for hour in SCHEDULE:
                tick=a.advance(a.tick+1,hour,True,day)
                self.assertEqual(tick,b.advance(b.tick+1,hour,True,day))
                self.assertTrue(all(x["activity"] for x in tick["agents"]))
                for event in tick["encounters"]:
                    lines.update(t["text"] for t in event["turns"])
                    self.assertEqual(set(event["participants"]),{t["speaker"] for t in event["turns"]})
        self.assertGreater(len(lines),25)
        self.assertFalse(any("What brings you here?" in line for line in lines))
