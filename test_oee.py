import unittest
from datetime import datetime, timedelta, timezone
from cell_simulator import ManufacturingCellSimulator
from oee_monitor import OEECalculator

class TestManufacturingCPS(unittest.TestCase):

    def test_oee_nominal_calculation(self):
        """1. Teszt: Ideális működés (A=100%, P=100%, Q=100% -> OEE=100%)."""
        calc = OEECalculator(use_dynamic_dt=False)
        for i in range(1, 5):
            msg = {
                "seq_id": i,
                "state": "RUNNING",
                "good_parts_total": 1 if i == 4 else 0,
                "scrap_parts_total": 0,
                "ideal_cycle_time_s": 2.0,
                "sampling_interval_s": 0.5
            }
            res = calc.process_message(msg, latency_ms=50.0)
        self.assertEqual(res["availability_pct"], 100.0)
        self.assertEqual(res["performance_pct"], 100.0)
        self.assertEqual(res["quality_pct"], 100.0)
        self.assertEqual(res["oee_pct"], 100.0)

    def test_quality_and_availability_drop(self):
        """2. Teszt: Állásidő és selejt hatása az OEE-re."""
        calc = OEECalculator(use_dynamic_dt=False)
        states = ["RUNNING", "RUNNING", "ERROR", "BLOCKED"]
        for i, st in enumerate(states, start=1):
            msg = {
                "seq_id": i,
                "state": st,
                "good_parts_total": 1,
                "scrap_parts_total": 1,
                "ideal_cycle_time_s": 1.0,
                "sampling_interval_s": 0.5
            }
            res = calc.process_message(msg, latency_ms=40.0)
        self.assertEqual(res["availability_pct"], 50.0)
        self.assertEqual(res["quality_pct"], 50.0)
        self.assertEqual(res["transitions"], 2)

    def test_packet_loss_detection(self):
        """3. Teszt: Sorszámkihagyásból eredő csomagvesztés detektálása."""
        calc = OEECalculator(use_dynamic_dt=False)
        for seq in(1, 2, 5, 10, 11):
            msg = {
                "seq_id": seq,
                "state": "RUNNING",
                "good_parts_total": 0,
                "scrap_parts_total": 0,
                "ideal_cycle_time_s": 2.0,
                "sampling_interval_s": 0.5
            }   
            res = calc.process_message(msg, latency_ms=30.0)
        self.assertEqual(res["lost_messages"], 6)

    def test_dynamic_dt_compensation(self):
        """4. Teszt: Dinamikus időintegrálás kompenzálja a kiesett csomagok idejét."""
        calc = OEECalculator(use_dynamic_dt=True)
        t0 = datetime(2026, 12, 1, 10, 0, 0, tzinfo=timezone.utc)
        msgs = [
            {"seq_id": 1, "sim_timestamp_utc": t0.isoformat(), "state": "RUNNING",
             "good_parts_total": 0, "scrap_parts_total": 0, "ideal_cycle_time_s": 2.0, "sampling_interval_s": 0.5},
            {"seq_id": 4, "sim_timestamp_utc": (t0 + timedelta(seconds=1.5)).isoformat(), "state": "RUNNING",
             "good_parts_total": 1, "scrap_parts_total": 0, "ideal_cycle_time_s": 2.0, "sampling_interval_s": 0.5}
        ]
        for m in msgs:
            res = calc.process_message(m, latency_ms=20.0)
        self.assertEqual(calc.planned_time_s, 2.0)
        self.assertEqual(res["performance_pct"], 100.0)

    def test_intervention_trigger_and_execution(self):
        """5. Teszt: Tartós hibaállapot detektálása és visszaállítása RESET_FAULT paranccsal."""
        sim = ManufacturingCellSimulator(seed=10)
        sim.state = "ERROR"
        calc = OEECalculator()
        for i in range(1, 5):
            res = calc.process_message({
                "seq_id": i, "state": sim.state, "good_parts_total": 0,
                "scrap_parts_total": 0, "ideal_cycle_time_s": 2.0, "sampling_interval_s": 0.5
            }, latency_ms=10.0)
        self.assertTrue(res["need_intervention"])
        executed = sim.apply_intervention("RESET_FAULT")
        self.assertTrue(executed)
        self.assertEqual(sim.state, "RUNNING")
        self.assertEqual(sim.interventions_executed, 1)

    def test_simulator_determinism_with_seed(self):
        """6. Teszt: Azonos seed esetén a szimulátor determinisztikusan reprodukálható."""
        s1 = ManufacturingCellSimulator(seed=123)
        s2 = ManufacturingCellSimulator(seed=123)
        for _ in range(50):
            s1.step(0.5)
            s2.step(0.5)
        self.assertEqual(s1.state, s2.state)
        self.assertEqual(s1.good_parts, s2.good_parts)

if __name__ == "__main__":
    unittest.main(verbosity=2)
