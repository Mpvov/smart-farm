#!/usr/bin/env python3
"""
Test runner for contracts samples.
Validates that every sample file complies with uart.md and mqtt.md specs.
Exits 0 on success, 1 on failure.
"""

from datetime import datetime
import json
import os
import re
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAMPLES_DIR = os.path.join(BASE_DIR, "samples")

UART_SENSOR_REGEX = re.compile(r"^!(\d+):(TEMP|HUMI|SOIL|LIGHT):([0-9.]+)#$")
UART_ACTUATOR_REGEX = re.compile(r"^!(\d+):(PUMP|LED|ALERT):(ON|OFF)#$")

MQTT_TELEMETRY_TOPIC_RE = re.compile(r"^smartfarm/zones/(\d+)/telemetry$")
MQTT_CMD_TOPIC_RE = re.compile(r"^smartfarm/zones/(\d+)/cmd/(pump|led|alert)$")
MQTT_ACK_TOPIC_RE = re.compile(r"^smartfarm/zones/(\d+)/ack/(pump|led|alert)$")
MQTT_STATUS_TOPIC_RE = re.compile(r"^smartfarm/zones/(\d+)/status$")

VALID_METRICS = {"TEMP", "HUMI", "SOIL", "LIGHT"}
VALID_SOURCES = {"MANUAL", "AUTO", "SCHEDULE", "ALERT"}
VALID_ACK_STATUSES = {"CONFIRMED", "TIMEOUT", "LOCAL", "SAFETY_TIMEOUT"}
VALID_GW_STATUSES = {"ONLINE", "OFFLINE"}


def _assert_iso_ts(value: object) -> None:
    assert isinstance(value, str) and value.strip(), f"Missing ISO timestamp: {value}"
    datetime.fromisoformat(value.replace("Z", "+00:00"))


def test_uart_sensor_samples():
    path = os.path.join(SAMPLES_DIR, "uart_sensor_samples.txt")
    assert os.path.exists(path), f"Missing {path}"
    with open(path, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]
    assert len(lines) > 0, "No UART sensor samples found"
    for line in lines:
        match = UART_SENSOR_REGEX.match(line)
        assert match is not None, f"Invalid UART sensor format: '{line}'"
        zone, key, val = match.groups()
        assert float(val) is not None, f"Invalid sensor number: '{val}'"
    print(f"[OK] UART Sensor Samples ({len(lines)} lines)")


def test_uart_actuator_samples():
    path = os.path.join(SAMPLES_DIR, "uart_actuator_samples.txt")
    assert os.path.exists(path), f"Missing {path}"
    with open(path, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]
    assert len(lines) > 0, "No UART actuator samples found"
    for line in lines:
        match = UART_ACTUATOR_REGEX.match(line)
        assert match is not None, f"Invalid UART actuator format: '{line}'"
    print(f"[OK] UART Actuator Samples ({len(lines)} lines)")


def test_mqtt_telemetry_samples():
    path = os.path.join(SAMPLES_DIR, "mqtt_telemetry_samples.json")
    assert os.path.exists(path), f"Missing {path}"
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    assert isinstance(data, list) and len(data) > 0, "Invalid telemetry JSON format"
    for item in data:
        topic = item.get("topic", "")
        match = MQTT_TELEMETRY_TOPIC_RE.match(topic)
        assert match is not None, f"Invalid telemetry topic: '{topic}'"
        payload = item.get("payload")
        assert isinstance(payload, dict), f"Missing payload object: {item}"
        assert payload.get("zone_id") == int(match.group(1)), f"Zone mismatch: {item}"
        assert payload.get("metric") in VALID_METRICS, f"Unknown metric: {payload.get('metric')}"
        assert isinstance(payload.get("value"), (int, float)), f"Value must be numeric: {payload.get('value')}"
        _assert_iso_ts(payload.get("ts"))
    print(f"[OK] MQTT Telemetry Samples ({len(data)} items)")


def test_mqtt_command_samples():
    path = os.path.join(SAMPLES_DIR, "mqtt_command_samples.json")
    assert os.path.exists(path), f"Missing {path}"
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    assert isinstance(data, list) and len(data) > 0, "Invalid command JSON format"
    for item in data:
        topic = item.get("topic", "")
        assert MQTT_CMD_TOPIC_RE.match(topic) is not None, f"Invalid command topic: '{topic}'"
        payload = item.get("payload")
        assert isinstance(payload, dict), f"Missing payload object: {item}"
        assert isinstance(payload.get("cmd_id"), str) and payload["cmd_id"].strip(), f"Invalid cmd_id: {payload}"
        action = payload.get("action")
        assert action in {"ON", "OFF"}, f"Invalid action: {action}"
        max_dur = payload.get("max_duration_sec")
        if action == "ON":
            assert isinstance(max_dur, int) and max_dur > 0, f"ON command requires max_duration_sec > 0: {payload}"
        else:
            assert max_dur is None or (isinstance(max_dur, int) and max_dur >= 0), f"Invalid max_duration_sec: {payload}"
        assert payload.get("source") in VALID_SOURCES, f"Invalid source: {payload.get('source')}"
    print(f"[OK] MQTT Command Samples ({len(data)} items)")


def test_mqtt_ack_samples():
    path = os.path.join(SAMPLES_DIR, "mqtt_ack_samples.json")
    assert os.path.exists(path), f"Missing {path}"
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    assert isinstance(data, list) and len(data) > 0, "Invalid ACK JSON format"
    for item in data:
        topic = item.get("topic", "")
        assert MQTT_ACK_TOPIC_RE.match(topic) is not None, f"Invalid ACK topic: '{topic}'"
        payload = item.get("payload")
        assert isinstance(payload, dict), f"Missing payload object: {item}"
        status = payload.get("status")
        assert status in VALID_ACK_STATUSES, f"Invalid ACK status: {status}"
        cmd_id = payload.get("cmd_id")
        if status in {"CONFIRMED", "TIMEOUT"}:
            assert isinstance(cmd_id, str) and cmd_id.strip(), f"{status} requires cmd_id: {payload}"
        else:
            assert cmd_id is None, f"{status} must have cmd_id=null: {payload}"
        assert payload.get("state") in {"ON", "OFF"}, f"Invalid state: {payload.get('state')}"
        _assert_iso_ts(payload.get("ts"))
    print(f"[OK] MQTT ACK Samples ({len(data)} items)")


def test_mqtt_status_samples():
    path = os.path.join(SAMPLES_DIR, "mqtt_status_samples.json")
    assert os.path.exists(path), f"Missing {path}"
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    assert isinstance(data, list) and len(data) > 0, "Invalid status JSON format"
    for item in data:
        topic = item.get("topic", "")
        match = MQTT_STATUS_TOPIC_RE.match(topic)
        assert match is not None, f"Invalid status topic: '{topic}'"
        payload = item.get("payload")
        assert isinstance(payload, dict), f"Missing payload object: {item}"
        assert payload.get("zone_id") == int(match.group(1)), f"Zone mismatch: {item}"
        assert payload.get("status") in VALID_GW_STATUSES, f"Invalid gateway status: {payload.get('status')}"
        _assert_iso_ts(payload.get("ts"))
    print(f"[OK] MQTT Status Samples ({len(data)} items)")


def main():
    try:
        test_uart_sensor_samples()
        test_uart_actuator_samples()
        test_mqtt_telemetry_samples()
        test_mqtt_command_samples()
        test_mqtt_ack_samples()
        test_mqtt_status_samples()
        print("\nAll contract samples passed verification.")
        sys.exit(0)
    except AssertionError as err:
        print(f"\n[FAIL] Contract test failed: {err}", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print(f"\n[ERROR] Unexpected error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
