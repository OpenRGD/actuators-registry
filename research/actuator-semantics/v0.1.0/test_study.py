import copy
import unittest
from check_study import analyze, load

class StudyTests(unittest.TestCase):
    def setUp(self):
        self.data=load("observations.json")
        self.rows={r["id"]:r for r in self.data["observations"]}
    def reject(self):
        with self.assertRaises(ValueError):analyze(self.data)
    def test_exact_expected(self):
        self.assertEqual(analyze(self.data),load("expected-results.json"))
    def test_no_physical_promotion(self):
        self.data["authority"]["physical_execution"]=True;self.reject()
    def test_no_fake_source_hash(self):
        self.data["sources"][0]["source_byte_digest"]="sha256:"+"a"*64;self.reject()
    def test_winding_mix(self):
        self.rows["m18-torque"]["source"]="maxon36";self.reject()
    def test_stall_not_peak(self):
        self.rows["xm-stall"]["rating"]="peak";self.reject()
    def test_estimate_not_measurement(self):
        self.rows["xm-estimate"]["origin"]="independent_measurement";self.reject()
    def test_duplicate_voltage(self):
        self.rows["xm-stall"]["value"]["points"][1]["voltage_V"]="11.10";self.reject()
    def test_no_interpolation(self):
        self.rows["xm-stall"]["value"]["interpolation_allowed"]=True;self.reject()
    def test_driver_choice_preserved(self):
        self.rows["c80-driver"]["value"]["values"]=["with_board"];self.reject()
    def test_terminal_not_phase(self):
        self.rows["m18-resistance"]["target"]="phase";self.reject()
    def test_signed_coordinate(self):
        self.rows["qb-angle"]["rating"]="unsigned_travel";self.reject()
    def test_no_cartesian_stiffness(self):
        self.rows["qb-stiffness"]["conditions"]["load"]="all_loads";self.reject()

if __name__=="__main__":unittest.main()
