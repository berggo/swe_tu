from src.rules import event_details, holder_code
from tests.support import Case


class RuleTests(Case):
    def test_T01_event_endpoints(self):
        values = [event_details(" X ", 1), event_details("Y" * 80, 1000)]
        self.assertEqual(values, [("X", 1), ("Y" * 80, 1000)])
        self.note({"normalized_first": values[0], "last_length": len(values[1][0]), "last_capacity": values[1][1]})

    def test_T02_invalid_events(self):
        titles = [" ", "A" * 81, "First\nSecond"]
        capacities = [0, 1001, True, 1.5]
        codes = [self.rejection(event_details, t, 1).code for t in titles]
        codes += [self.rejection(event_details, "A", c).code for c in capacities]
        self.assertEqual(codes, ["INVALID_TITLE"] * 3 + ["INVALID_CAPACITY"] * 4)
        self.note(codes)

    def test_T03_holder_endpoints(self):
        observed = [holder_code(h) for h in ["H-0000", "H-9999"]]
        self.assertEqual(observed, ["H-0000", "H-9999"])
        self.note(observed)

    def test_T04_holder_partitions(self):
        invalid = ["H-123", "H-12345", "h-0042", "H-١٢٣٤", " H-0042", "H-0042 ", "Ada", "a@example.org"]
        errors = [self.rejection(holder_code, value) for value in invalid]
        for value, error in zip(invalid, errors):
            self.assertEqual(error.code, "INVALID_HOLDER")
            self.assertNotIn(value, error.message)
        self.note({"rejections": len(errors), "distinct_codes": sorted({e.code for e in errors}),
                   "echoes": sum(v in e.message for v, e in zip(invalid, errors))})
