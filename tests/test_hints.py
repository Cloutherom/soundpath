import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from soundpath import HintSession, SceneObject, bearing_to_clock, generate  # noqa: E402


def load_example():
    data = json.loads((ROOT / "examples" / "bus_stop_scene.json").read_text(encoding="utf-8"))
    return [SceneObject.from_dict(o) for o in data["objects"]]


class ClockTest(unittest.TestCase):
    def test_clock_face(self):
        self.assertEqual(bearing_to_clock(0), 12)
        self.assertEqual(bearing_to_clock(30), 1)
        self.assertEqual(bearing_to_clock(90), 3)
        self.assertEqual(bearing_to_clock(-30), 11)
        self.assertEqual(bearing_to_clock(-90), 9)
        self.assertEqual(bearing_to_clock(180), 6)


class GenerateTest(unittest.TestCase):
    def test_danger_first_then_navigation_by_distance_then_info(self):
        hints = generate(load_example())
        self.assertEqual([h.object_id for h in hints], ["scooter-1", "light-1", "crossing-1", "stop-1", "notice-1"])
        self.assertEqual(hints[0].priority, "danger")
        self.assertEqual(hints[-1].priority, "info")

    def test_phrases(self):
        texts = {h.object_id: h.text for h in generate(load_example())}
        self.assertEqual(texts["scooter-1"], "Внимание: самокат на тротуаре, на 1 час, 2 метра.")
        self.assertEqual(texts["light-1"], "Светофор: красный, на 12 часов, 8 метров.")
        self.assertEqual(texts["stop-1"], "Остановка «Площадь Победы», на 11 часов, 15 метров, маршруты 5, 12, 38.")
        self.assertEqual(texts["notice-1"], "Объявление: «Вход в метро закрыт, обход справа».")

    def test_phrases_are_short(self):
        for h in generate(load_example()):
            self.assertLessEqual(len(h.text), 120)


class SessionTest(unittest.TestCase):
    def test_repeats_only_changed_objects(self):
        session = HintSession()
        objects = load_example()
        self.assertEqual(len(session.update(objects)), 5)
        self.assertEqual(session.update(objects), [])
        light = next(o for o in objects if o.id == "light-1")
        light.state = "green"
        changed = session.update(objects)
        self.assertEqual([h.object_id for h in changed], ["light-1"])
        self.assertIn("зелёный", changed[0].text)


if __name__ == "__main__":
    unittest.main()
