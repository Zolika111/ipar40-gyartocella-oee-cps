import csv
import json
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

BROKER = "broker.emqx.io"
PORT = 1883
TOPIC_TELEMETRY = "ipar40/cella01/telemetria"
TOPIC_CONTROL = "ipar40/cella01/vezerles"
LOG_FILE = "oee_meresi_naplo.csv"


ENABLE_INTERVENTION = True
USE_DYNAMIC_DT = True
FAULT_THRESHOLD_STEPS = 4

class OEECalculator:
    def __init__(self, use_dynamic_dt=False):
        self.use_dynamic_dt = use_dynamic_dt
        self.planned_time_s = 0.0
        self.run_time_s = 0.0
        self.idle_time_s = 0.0
        self.blocked_time_s = 0.0
        self.error_time_s = 0.0
        self.last_state = None
        self.last_sim_ts = None
        self.transitions = 0
        self.lost_messages = 0
        self.last_seq_id = None
        self.consecutive_fault_steps = 0
        self.commands_sent = 0

    def process_message(self, data, latency_ms):
        seq = data["seq_id"]
        if self.last_seq_id is not None and seq > self.last_seq_id + 1:
            self.lost_messages += (seq - self.last_seq_id - 1)
        self.last_seq_id = seq

        if self.use_dynamic_dt and "sim_timestamp_utc" in data:
            curr_ts = datetime.fromisoformat(data["sim_timestamp_utc"])
            if self.last_sim_ts is None:
                dt = data["sampling_interval_s"]
            else:
                dt = max(data["sampling_interval_s"], (curr_ts - self.last_sim_ts).total_seconds())
            self.last_sim_ts = curr_ts
        else:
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
            self.consecutive_fault_steps = 0
        elif state == "IDLE":
            self.idle_time_s += dt
            self.consecutive_fault_steps = 0
        elif state == "BLOCKED":
            self.blocked_time_s += dt
            self.consecutive_fault_steps += 1
        elif state == "ERROR":
            self.error_time_s += dt
            self.consecutive_fault_steps += 1

        availability = (self.run_time_s / self.planned_time_s) if self.planned_time_s > 0 else 0.0
        performance = ((ideal_ct * total_parts) / self.run_time_s) if self.run_time_s > 0 else 0.0
        performance = min(1.0, performance)
        quality = (good / total_parts) if total_parts > 0 else 1.0
        oee = availability * performance * quality

        need_intervention = self.consecutive_fault_steps >= FAULT_THRESHOLD_STEPS

        return {
            "seq_id": seq,
            "state": state,
            "availability_pct": round(availability * 100, 2),
            "performance_pct": round(performance * 100, 2),
            "quality_pct": round(quality * 100, 2),
            "oee_pct": round(oee * 100, 2),
            "transitions": self.transitions,
            "lost_messages": self.lost_messages,
            "latency_ms": round(latency_ms, 2),
            "commands_sent": self.commands_sent,
            "need_intervention": need_intervention
        }

if __name__ == "__main__":
    calc = OEECalculator(use_dynamic_dt=USE_DYNAMIC_DT)
    csv_file = open(LOG_FILE, mode="w", newline="", encoding="utf-8")
    fieldnames = [
        "seq_id", "state", "availability_pct", "performance_pct",
        "quality_pct", "oee_pct", "transitions", "lost_messages", "latency_ms", "commands_sent"
    ]
    writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
    writer.writeheader()

    def on_message(client, userdata, msg):
        recv_time = datetime.now(timezone.utc)
        data = json.loads(msg.payload.decode("utf-8"))
        sent_time = datetime.fromisoformat(data["timestamp_utc"])
        latency_ms = (recv_time - sent_time).total_seconds() * 1000.0

        metrics = calc.process_message(data, latency_ms)

        if ENABLE_INTERVENTION and metrics["need_intervention"]:
            calc.commands_sent += 1
            calc.consecutive_fault_steps = 0
            metrics["commands_sent"] = calc.commands_sent
            ctrl_payload = {
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "target_cell": "CELL_01",
                "command": "RESET_FAULT",
                "reason": f"Tartós {metrics['state']} állapot detektálva"
            }
            client.publish(TOPIC_CONTROL, json.dumps(ctrl_payload), qos=1)
            print(f">>> [BEAVATKOZÁS KÜLDVE #{calc.commands_sent}] RESET_FAULT ({metrics['state']})")

        row = {k: metrics[k] for k in fieldnames}
        writer.writerow(row)
        csv_file.flush()

        if metrics["seq_id"] % 10 == 0 or metrics["seq_id"] == 1:
            print(f"[#{metrics['seq_id']:04d}] {metrics['state']:7s} | "
                  f"A:{metrics['availability_pct']:5.1f}% P:{metrics['performance_pct']:5.1f}% "
                  f"Q:{metrics['quality_pct']:5.1f}% | OEE:{metrics['oee_pct']:5.1f}% | "
                  f"Vesztes:{metrics['lost_messages']} | Parancs:{metrics['commands_sent']}")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="oee_subscriber_gmpwo9")
    client.on_message = on_message
    client.connect(BROKER, PORT, 60)
    client.subscribe(TOPIC_TELEMETRY, qos=0)

    print(f"OEE Monitor elindult | Beavatkozás: {ENABLE_INTERVENTION} | Dinamikus dt: {USE_DYNAMIC_DT}")
    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("\nNaplózás lezárva.")
    finally:
        csv_file.close()
        client.disconnect()
