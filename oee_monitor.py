import csv
import json
import time
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

BROKER = "broker.emqx.io"
PORT = 1883
TOPIC = "ipar40/cella01/telemetria"
LOG_FILE = "oee_meresi_naplo.csv"

class OEECalculator:
    def __init__(self):
        self.planned_time_s = 0.0
        self.run_time_s = 0.0
        self.idle_time_s = 0.0
        self.blocked_time_s = 0.0
        self.error_time_s = 0.0
        self.last_state = None
        self.transitions = 0
        self.lost_messages = 0
        self.last_seq_id = None

    def process_message(self, data, latency_ms):
        seq = data["seq_id"]
        if self.last_seq_id is not None and seq > self.last_seq_id + 1:
            self.lost_messages += (seq - self.last_seq_id - 1)
        self.last_seq_id = seq

        dt = data["sampling_interval_s"]
        state = data["state"]
        good = data["good_parts_total"]
        scrap = data["scrap_parts_total"]
        total_parts = good + scrap
        ideal_ct = data["ideal_cycle_time_s"]

        if self.last_state is not None and state != self.last_state:
            self.transitions += 1
        self.last_state = state

        self.planned_time_s += dt
        if state == "RUNNING":
            self.run_time_s += dt
        elif state == "IDLE":
            self.idle_time_s += dt
        elif state == "BLOCKED":
            self.blocked_time_s += dt
        elif state == "ERROR":
            self.error_time_s += dt

        # OEE komponensek számítása
        availability = (self.run_time_s / self.planned_time_s) if self.planned_time_s > 0 else 0.0
        performance = ((ideal_ct * total_parts) / self.run_time_s) if self.run_time_s > 0 else 0.0
        performance = min(1.0, performance)
        quality = (good / total_parts) if total_parts > 0 else 1.0
        oee = availability * performance * quality

        return {
            "seq_id": seq,
            "state": state,
            "availability_pct": round(availability * 100, 2),
            "performance_pct": round(performance * 100, 2),
            "quality_pct": round(quality * 100, 2),
            "oee_pct": round(oee * 100, 2),
            "transitions": self.transitions,
            "lost_messages": self.lost_messages,
            "latency_ms": round(latency_ms, 2)
        }

calc = OEECalculator()
csv_file = open(LOG_FILE, mode="w", newline="", encoding="utf-8")
writer = csv.DictWriter(csv_file, fieldnames=[
    "seq_id", "state", "availability_pct", "performance_pct",
    "quality_pct", "oee_pct", "transitions", "lost_messages", "latency_ms"
])
writer.writeheader()

def on_message(client, userdata, msg):
    recv_time = datetime.now(timezone.utc)
    data = json.loads(msg.payload.decode("utf-8"))
    sent_time = datetime.fromisoformat(data["timestamp_utc"])
    latency_ms = (recv_time - sent_time).total_seconds() * 1000.0

    metrics = calc.process_message(data, latency_ms)
    writer.writerow(metrics)
    csv_file.flush()

    print(f"[#{metrics['seq_id']:03d}] Állapot: {metrics['state']:7s} | "
          f"A: {metrics['availability_pct']:5.1f}% | P: {metrics['performance_pct']:5.1f}% | "
          f"Q: {metrics['quality_pct']:5.1f}% | OEE: {metrics['oee_pct']:5.1f}% | "
          f"Késleltetés: {metrics['latency_ms']:5.1f} ms | Elveszett: {metrics['lost_messages']}")

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="oee_subscriber_01")
client.on_message = on_message
client.connect(BROKER, PORT, 60)
client.subscribe(TOPIC, qos=0)

print("OEE Feliratkozó elindult. Várakozás az üzenetekre (leállítás: Ctrl+C)...")
try:
    client.loop_forever()
except KeyboardInterrupt:
    print("\nNaplózás lezárva.")
finally:
    csv_file.close()
    client.disconnect()
