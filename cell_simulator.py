import json
import random
import time
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

BROKER = "broker.emqx.io"
PORT = 1883
TOPIC = "ipar40/cella01/telemetria"

SAMPLE_INTERVAL_SEC = 0.5     
IDEAL_CYCLE_TIME_SEC = 2.0     
CYCLE_NOISE_STD = 0.15         
SCRAP_PROBABILITY = 0.04       


PACKET_LOSS_RATE = 0.20      
INJECTED_DELAY_SEC = 0.15

class ManufacturingCellSimulator:
    def __init__(self):
        self.state = "RUNNING"
        self.good_parts = 0
        self.scrap_parts = 0
        self.cycle_timer = 0.0
        self.current_target_cycle = self._sample_cycle_time()
        self.seq_id = 0

    def _sample_cycle_time(self):
        noisy = random.gauss(IDEAL_CYCLE_TIME_SEC, CYCLE_NOISE_STD)
        return max(1.2, noisy)

    def step(self, dt):
        # Véletlenszerű állapotátmenetek Markov-szerű valószínűségekkel
        r = random.random()
        if self.state == "RUNNING":
            if r < 0.015:
                self.state = "IDLE"
            elif r < 0.025:
                self.state = "BLOCKED"
            elif r < 0.032:
                self.state = "ERROR"
        elif self.state in ("IDLE", "BLOCKED"):
            if r < 0.18:
                self.state = "RUNNING"
        elif self.state == "ERROR":
            if r < 0.10:
                self.state = "RUNNING"

        # Termelés szimulációja működő állapotban
        if self.state == "RUNNING":
            self.cycle_timer += dt
            if self.cycle_timer >= self.current_target_cycle:
                self.cycle_timer -= self.current_target_cycle
                self.current_target_cycle = self._sample_cycle_time()
                if random.random() < SCRAP_PROBABILITY:
                    self.scrap_parts += 1
                else:
                    self.good_parts += 1

    def get_payload(self):
        self.seq_id += 1
        return {
            "seq_id": self.seq_id,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "cell_id": "CELL_01",
            "state": self.state,
            "good_parts_total": self.good_parts,
            "scrap_parts_total": self.scrap_parts,
            "ideal_cycle_time_s": IDEAL_CYCLE_TIME_SEC,
            "sampling_interval_s": SAMPLE_INTERVAL_SEC
        }

def run_simulation(duration_sec=120):
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="cell_publisher_01")
    client.connect(BROKER, PORT, 60)
    client.loop_start()

    sim = ManufacturingCellSimulator()
    start_time = time.time()
    dropped = 0

    print(f"Szimuláció indítva ({duration_sec} s) | Csomagvesztés: {PACKET_LOSS_RATE*100:.0f}% | Késleltetés: {INJECTED_DELAY_SEC} s")

    try:
        while (time.time() - start_time) < duration_sec:
            loop_start = time.time()
            sim.step(SAMPLE_INTERVAL_SEC)
            payload = sim.get_payload()

            # Hibainjektálás: csomagvesztés szimulációja
            if random.random() < PACKET_LOSS_RATE:
                dropped += 1
            else:
                if INJECTED_DELAY_SEC > 0:
                    time.sleep(INJECTED_DELAY_SEC)
                client.publish(TOPIC, json.dumps(payload), qos=0)

            elapsed = time.time() - loop_start
            sleep_time = max(0.0, SAMPLE_INTERVAL_SEC - elapsed)
            time.sleep(sleep_time)
    finally:
        client.loop_stop()
        client.disconnect()
        print(f"Szimuláció leállt. Összes üzenet: {sim.seq_id}, Eldobott: {dropped}, Jó db: {sim.good_parts}, Selejt db: {sim.scrap_parts}")

if __name__ == "__main__":
    run_simulation(duration_sec=120)
