import asyncio
import datetime
import random
from typing import Dict, List, Set
from backend.database import log_audit, transaction

class TelemetrySimulator:
    def __init__(self):
        self.subscribers: Set[asyncio.Queue] = set()
        self.running = False
        self._task = None

    def subscribe(self) -> asyncio.Queue:
        q = asyncio.Queue()
        self.subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue):
        self.subscribers.discard(q)

    async def broadcast(self, data: Dict):
        for q in list(self.subscribers):
            try:
                await q.put(data)
            except Exception:
                self.subscribers.discard(q)

    async def start(self):
        if not self.running:
            self.running = True
            self._task = asyncio.create_task(self._simulation_loop())

    async def stop(self):
        self.running = False
        if self._task:
            self._task.cancel()

    async def _simulation_loop(self):
        while self.running:
            try:
                await asyncio.sleep(6) # send telemetry packet every 6s
                await self._generate_step()
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[Simulator Error] {e}")

    async def _generate_step(self):
        now = datetime.datetime.now(datetime.timezone.utc)
        packets = []
        rows = []

        # Skip real hardware sensors (is_simulated = false) when MQTT bridge is active
        from backend.mqtt_bridge import mqtt_bridge
        query = "SELECT id, metrics, zone_id FROM devices WHERE type = 'SENSOR' AND status = 'ONLINE'"
        if mqtt_bridge.is_enabled:
            query += " AND is_simulated"

        with transaction() as conn:
            sensors = conn.execute(query + " ORDER BY id").fetchall()
            thresholds = {
                (t["zone_id"], t["metric"]): t
                for t in conn.execute(
                    "SELECT zone_id, metric, danger_min, danger_max, auto_actions FROM thresholds"
                ).fetchall()
            }

            for s in sensors:
                device_id = s["id"]
                zone_id = s["zone_id"]

                for m in s["metrics"]:
                    val = 0.0
                    if m == "TEMP":
                        val = round(21.0 + random.uniform(-1.5, 2.5), 1)
                    elif m == "HUMI":
                        val = round(70.0 + random.uniform(-3.0, 4.0), 1)
                    elif m == "SOIL":
                        val = round(55.0 + random.uniform(-2.0, 2.0), 1)
                    elif m == "LIGHT":
                        val = round(65.0 + random.uniform(-15.0, 15.0), 1)

                    rows.append((zone_id, device_id, m, val, now))

                    # Auto trigger action if value breaches danger bounds
                    thresh = thresholds.get((zone_id, m))
                    if thresh and (val < thresh["danger_min"] or val > thresh["danger_max"]):
                        for act in thresh["auto_actions"]:
                            if act.get("action") == "ON" and act.get("target_metric") == "PUMP":
                                triggered = conn.execute(
                                    """
                                    UPDATE actuator_states a
                                    SET state = 'ON', last_action_at = %s
                                    FROM devices d
                                    JOIN zones z ON z.id = d.zone_id
                                    JOIN farms f ON f.id = z.farm_id
                                    WHERE a.device_id = d.id
                                      AND a.mode = 'AUTO'
                                      AND a.state <> 'ON'
                                      AND d.zone_id = %s
                                      AND d.type = 'ACTUATOR'
                                      AND d.metrics @> '["PUMP"]'
                                    RETURNING d.id AS device_id, d.name AS device_name,
                                              z.id AS zone_id, z.name AS zone_name,
                                              f.id AS farm_id, f.name AS farm_name
                                    """,
                                    (now, zone_id),
                                ).fetchall()
                                for t in triggered:
                                    log_audit(
                                        user_id=None,
                                        user_name="Hệ thống tự động (Simulator)",
                                        role="SYSTEM",
                                        event_type="DEVICE_CONTROL",
                                        action=f"Tự động bật {t['device_name']}: ON",
                                        details=f"OFF (AUTO) -> ON (AUTO) do {m}={val} vượt ngưỡng nguy hiểm [{thresh['danger_min']}, {thresh['danger_max']}]",
                                        farm_name=t["farm_name"],
                                        zone_name=t["zone_name"],
                                        device_name=t["device_name"],
                                        ip_address="127.0.0.1",
                                        farm_id=t["farm_id"],
                                        zone_id=t["zone_id"],
                                        device_id=t["device_id"],
                                        old_value={"state": "OFF", "mode": "AUTO"},
                                        new_value={"state": "ON", "mode": "AUTO", "trigger_metric": m, "trigger_value": val},
                                        conn=conn,
                                    )

                    packets.append({
                        "event": "telemetry",
                        "data": {
                            "zone_id": zone_id,
                            "device_id": device_id,
                            "metric": m,
                            "value": val,
                            "timestamp": now.isoformat()
                        }
                    })

            with conn.cursor() as cursor:
                cursor.executemany(
                    "INSERT INTO telemetry (zone_id, device_id, metric, value, recorded_at) VALUES (%s, %s, %s, %s, %s)",
                    rows,
                )

        for packet in packets:
            await self.broadcast(packet)

simulator = TelemetrySimulator()
