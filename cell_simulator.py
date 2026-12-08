import json
import random
import time
from datetime import datetime, timedelta, timezone
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

BROKER = "broker.emqx.io"
PORT = 1883
TOPIC_TELEMETRY = "ipar40/cella01/telemetria"
TOPIC_CONTROL = "ipar40/cella01/vezerles"

SAMPLE_INTERVAL_SEC = 0.5
TIME_SCALE = 10.0
IDEAL_CYCLE_TIME_SEC = 2.0
CYCLE_NOISE_STD = 0.15
SCRAP_PROBABILITY = 0.04

PACKET_LOSS_RATE = 0.10
INJECTED_DELAY_SEC = 0.00

class ManufacturingCellSimulator:
    def __init__(self, seed=42):
        self.rng = random.Random(seed)
        self.state = "RUNNING"
        self.good_parts = 0
        self.scrap_parts = 0
        self.cycle_timer = 0.0
        self.current_target_cycle = self._sample_cycle_time()
        self.seq_id = 0
        self.sim_time = datetime.now(timezone.utc)
        self.interventions_executed = 0

    def _sample_cycle_time(self):
        noisy = self.rng.gauss(IDEAL_CYCLE_TIME_SEC, CYCLE_NOISE_STD)
        return max(1.2, noisy)

    def apply_intervention(self, command):
        """Visszacsatolt beavatkozás végrehajtása MQTT parancs hatására."""
        if command == "RESET_FAULT" and self.state in ("ERROR", "BLOCKED"):
            self.state = "RUNNING"
            self.interventions_executed += 1
            return True
        return False

    def step(self, dt):
        r = self.rng.random()
        if self.state == "RUNNING":
            if r < 0.015:
                self.state = "IDLE"
            elif r < 0.025:
                self.state = "BLOCKED"
            elif r < 0.032:
                self.state = "ERROR"
        elif self.state in ("IDLE", "BLOCKED"):
            if r < 0.12:
                self.state = "RUNNING"
        elif self.state == "ERROR":
            if r < 0.06:
                self.state = "RUNNING"

        if self.state == "RUNNING":
            self.cycle_timer += dt
            if self.cycle_timer >= self.current_target_cycle:
                self.cycle_timer -= self.current_target_cycle
                self.current_target_cycle = self._sample_cycle_time()
                if self.rng.random() < SCRAP_PROBABILITY:
                    self.scrap_parts += 1
                else:
                    self.good_parts += 1

        self.sim_time += timedelta(seconds=dt)

    def get_payload(self):
        self.seq_id += 1
        return {
            "seq_id": self.seq_id,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "sim_timestamp_utc": self.sim_time.isoformat(),
            "cell_id": "CELL_01",
            "state": self.state,
            "good_parts_total": self.good_parts,
            "scrap_parts_total": self.scrap_parts,
            "ideal_cycle_time_s": IDEAL_CYCLE_TIME_SEC,
            "sampling_interval_s": SAMPLE_INTERVAL_SEC,
            "interventions_executed": self.interventions_executed
        }

def run_simulation(sim_duration_sec=600, seed=42):
    sim = ManufacturingCellSimulator(seed=seed)

    def on_control_message(client, userdata, msg):
        try:
            cmd_data = json.loads(msg.payload.decode("utf-8"))
            cmd = cmd_data.get("command")
            if sim.apply_intervention(cmd):
                print(f"[BEAVATKOZÁS VÉGREHAJTVA] Parancs: {cmd} -> Új állapot: RUNNING (Összesen: {sim.interventions_executed})")
        except Exception as e:
            print(f"Vezérlési üzenet hiba: {e}")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="cell_publisher_gmpwo9")
    client.on_message = on_control_message
    client.connect(BROKER, PORT, 60)
    client.subscribe(TOPIC_CONTROL, qos=1)
    client.loop_start()

    total_steps = int(sim_duration_sec / SAMPLE_INTERVAL_SEC)
    real_step_interval = SAMPLE_INTERVAL_SEC / TIME_SCALE
    dropped = 0

    print(f"Szimuláció indítva: {sim_duration_sec} s ({total_steps} minta) | Veszteség: {PACKET_LOSS_RATE*100:.0f}% | Seed: {seed}")

    try:
        for _ in range(total_steps):
            loop_start = time.time()
            sim.step(SAMPLE_INTERVAL_SEC)
            payload = sim.get_payload()

            if sim.rng.random() < PACKET_LOSS_RATE:
                dropped += 1
            else:
                if INJECTED_DELAY_SEC > 0:
                    time.sleep(INJECTED_DELAY_SEC)
                client.publish(TOPIC_TELEMETRY, json.dumps(payload), qos=0)

            elapsed = time.time() - loop_start
            time.sleep(max(0.0, real_step_interval - elapsed))
    finally:
        time.sleep(0.5)
        client.loop_stop()
        client.disconnect()
        print(f"Leállt | Üzenetek: {sim.seq_id} | Eldobott: {dropped} | Jó db: {sim.good_parts} | Selejt: {sim.scrap_parts} | Beavatkozások: {sim.interventions_executed}")

if __name__ == "__main__":
    run_simulation(sim_duration_sec=600, seed=42)