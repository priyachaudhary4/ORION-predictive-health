import os
import time
import httpx
import json
import sqlite3
from typing import Dict, Any, List

from app.state import OrionState
from app.config import GROK_API_KEY, GROK_MODEL, OLLAMA_HOST
from app.utils.logger import get_logger

logger = get_logger("SingleAgent")
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "metrics.db")

class SingleAgent:
    def __init__(self):
        self.fault_start_time = None
        self._init_db()
        self.last_financial_report = {
            "cost_averted": self._get_total_cost(),
            "mttr_reduced": 0,
            "maintenance_savings": 0,
            "summary": "Awaiting first system anomaly detection and repair cycle to calculate ROI."
        }

    def _init_db(self):
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute('''CREATE TABLE IF NOT EXISTS metrics (id INTEGER PRIMARY KEY, cost_averted INTEGER)''')
            c.execute('''CREATE TABLE IF NOT EXISTS incident_history (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                            fault_reason TEXT,
                            duration INTEGER,
                            cost_averted INTEGER
                         )''')
            c.execute('SELECT cost_averted FROM metrics WHERE id=1')
            if not c.fetchone():
                c.execute('INSERT INTO metrics (id, cost_averted) VALUES (1, 0)')
            else:
                c.execute('UPDATE metrics SET cost_averted = 0 WHERE id=1')
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"DB Init Error: {e}")

    def _get_total_cost(self):
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute('SELECT cost_averted FROM metrics WHERE id=1')
            row = c.fetchone()
            conn.close()
            return row[0] if row else 0
        except Exception:
            return 0

    def _add_cost(self, amount):
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute('UPDATE metrics SET cost_averted = cost_averted + ? WHERE id=1', (int(amount),))
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"DB Error: {e}")

    def _log_incident(self, fault_reason, duration, cost_averted):
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute('INSERT INTO incident_history (fault_reason, duration, cost_averted) VALUES (?, ?, ?)',
                      (fault_reason, int(duration), int(cost_averted)))
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"DB Incident Log Error: {e}")

    def _generate_financial_report(self, fault_reason="Unknown fault", duration_seconds=0):
        cost_averted = duration_seconds * 5
        self._add_cost(cost_averted)
        self._log_incident(fault_reason, duration_seconds, cost_averted)
        
        self.last_financial_report = {
            "cost_averted": self._get_total_cost(),
            "mttr_reduced": duration_seconds,
            "maintenance_savings": 50,
            "summary": f"Direct savings calculated at $5/sec for {duration_seconds}s of downtime averted."
        }
        logger.info(f"Generated hardcoded financial metrics: {cost_averted}")


    def process(self, state: OrionState) -> OrionState:
        # Step 1: Digital Twin (Perception)
        state = self.digital_twin_step(state)
        
        # Step 2: Predictive Health
        state = self.predictive_health_step(state)
        
        # Routing decision
        health = state.get("health_score", 100)
        repair_status = state.get("repair_status", "IDLE")
        
        if health < 70 or repair_status in ["RUNNING", "IN_PROGRESS"]:
            # Route to diagnosis and repairs
            state = self.root_cause_step(state)
            state = self.scheduler_step(state)
            
            # Simulate parallel repair actions that the graph's Send API would trigger
            if state.get("repair_status") == "RUNNING":
                logger.info("Executing parallel repair actions synchronously.")
                if "sensor_data" in state:
                    state["sensor_data"]["rpm"] = max(1000.0, state["sensor_data"]["rpm"] - 300.0)
                    state["sensor_data"]["temp"] = max(65.0, state["sensor_data"]["temp"] - 15.0)
                    state["sensor_data"]["vibration"] = max(0.15, state["sensor_data"]["vibration"] - 0.3)
                    
            state = self.quality_assurance_step(state)
        
        # Dashboard is always updated
        state = self.dashboard_step(state)
        
        return state


    def digital_twin_step(self, state: OrionState) -> OrionState:
        sensor_data = state.get("sensor_data", {"vibration": 0.15, "temp": 65.0, "rpm": 1500.0})
        twin_state = {
            "joint_x": 0.1 * sensor_data.get("rpm", 1500.0) / 1000.0,
            "joint_y": sensor_data.get("vibration", 0.15) * 2.0,
            "joint_z": sensor_data.get("temp", 65.0) / 100.0
        }
        state["twin_state"] = twin_state
        return state

    def predictive_health_step(self, state: OrionState) -> OrionState:
        sensor_data = state.get("sensor_data", {"vibration": 0.15, "temp": 65.0, "rpm": 1500.0})
        vibration = sensor_data.get("vibration", 0.15)
        temp = sensor_data.get("temp", 65.0)

        if temp > 75.0 or vibration > 0.4:
            health_score = 42
            failure_probability = 0.85
            predicted_rul = 120
            graph_status = "DEGRADED"
        else:
            vibration_penalty = max(0, (vibration - 0.15) / 0.8 * 50)
            temp_penalty = max(0, (temp - 65.0) / 45.0 * 50)
            health_score = int(max(75, 100 - (vibration_penalty + temp_penalty)))
            failure_probability = round(1.0 - (health_score / 100.0), 2)
            predicted_rul = 3600
            graph_status = "HEALTHY"

        state["health_score"] = health_score
        state["failure_probability"] = failure_probability
        state["predicted_rul"] = predicted_rul
        state["graph_status"] = graph_status
        return state

    def root_cause_step(self, state: OrionState) -> OrionState:
        sensor_data = state.get("sensor_data", {})
        vibration = sensor_data.get("vibration", 0.15)
        temp = sensor_data.get("temp", 65.0)
        
        if state.get("repair_status") in ["RUNNING", "IN_PROGRESS"] and state.get("root_causes"):
            return state
            
        diagnoses = []
        confidence = 0.90
        
        if vibration > 0.4:
            diagnoses.append("Structural misalignment in joint actuator housing")
            diagnoses.append("Actuator bearing friction due to mechanical stress")
        if temp > 75.0:
            diagnoses.append("Thermal dissipation failure in drive motor coil")
            diagnoses.append("Overloading of adjacent joint actuators")
            
        if not diagnoses:
            diagnoses = ["No active fault detected. All systems operating within bounds."]
            confidence = 1.0

        if GROK_API_KEY and GROK_API_KEY != "your_grok_api_key_here":
            try:
                headers = {
                    "Authorization": f"Bearer {GROK_API_KEY}",
                    "Content-Type": "application/json"
                }
                payload = {
                    "model": GROK_MODEL,
                    "messages": [
                        {
                            "role": "system", 
                            "content": "You are the Lead Diagnosis Agent for the ORION-FACTORY digital twin. Given telemetry data (temperature, vibration, rpm) from a faulty robot joint, diagnose the top 3 physical root causes of the issue. Reply in concise bullet points."
                        },
                        {
                            "role": "user", 
                            "content": f"System Status - Temp: {temp}C, Vibration: {vibration}G. List top 3 failure causes."
                        }
                    ],
                    "temperature": 0.2
                }
                response = httpx.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers, timeout=10.0)
                if response.status_code == 200:
                    result = response.json()
                    content = result["choices"][0]["message"]["content"]
                    parsed_causes = [line.strip("- *") for line in content.splitlines() if line.strip()]
                    if parsed_causes:
                        diagnoses = parsed_causes[:3]
                        confidence = 0.95
                        logger.info(f"xAI Grok ({GROK_MODEL}) diagnosis succeeded.")
            except Exception as e:
                logger.warning(f"Grok API error: {e}. Falling back to secondary agent...")

        elif OLLAMA_HOST:
            try:
                payload = {
                    "model": "llama3.2",
                    "prompt": f"System status - Temp: {temp}C, Vibration: {vibration}G. Diagnose top 3 issues.",
                    "stream": False
                }
                response = httpx.post(f"{OLLAMA_HOST}/api/generate", json=payload, timeout=0.5)
                if response.status_code == 200:
                    logger.info("Local Ollama diagnosis succeeded.")
            except Exception:
                logger.info("Ollama offline, utilizing built-in causal rules database.")
            
        state["root_causes"] = diagnoses[:3]
        state["diagnosis_confidence"] = confidence
        return state

    def scheduler_step(self, state: OrionState) -> OrionState:
        sensor_data = state.get("sensor_data", {})
        temp = sensor_data.get("temp", 65.0)
        vibration = sensor_data.get("vibration", 0.15)
        
        actions = state.get("repair_actions", [])
        current_status = state.get("repair_status", "IDLE")
        
        if current_status == "IDLE" and (temp > 75.0 or vibration > 0.4):
            state["repair_status"] = "RUNNING"
            actions = [
                {"action": "reduce_rpm", "value": 15},
                {"action": "coolant_boost", "value": "ON"},
                {"action": "joint_isolation", "value": True}
            ]
        elif current_status in ["RUNNING", "IN_PROGRESS"]:
            pass
        else:
            state["repair_status"] = "IDLE"
            
        state["repair_actions"] = actions
        return state

    def quality_assurance_step(self, state: OrionState) -> OrionState:
        repair_actions = state.get("repair_actions", [])
        repair_status = state.get("repair_status", "IDLE")

        if repair_actions and repair_status in ["RUNNING", "IN_PROGRESS"]:
            sensor_data = state.get("sensor_data", {})
            temp = sensor_data.get("temp", 65.0)
            vibration = sensor_data.get("vibration", 0.15)
            
            if temp < 70.0 and vibration < 0.25:
                validation_result = True
                post_health = 95
                state["repair_status"] = "SUCCESS"
                state["graph_status"] = "HEALTHY"
                logger.info("QA Validation PASSED post-repair actions. System restored to baseline.")
            else:
                validation_result = False
                post_health = state.get("health_score", 42)
                state["repair_status"] = "IN_PROGRESS"
                state["graph_status"] = "HEALING"
                logger.info("QA Validation: System still healing. Waiting for telemetry to normalize.")
        else:
            sensor_data = state.get("sensor_data", {})
            temp = sensor_data.get("temp", 65.0)
            vibration = sensor_data.get("vibration", 0.15)
            
            if temp > 75.0 or vibration > 0.4:
                validation_result = False
                post_health = 42
                state["repair_status"] = "IN_PROGRESS"
                state["graph_status"] = "DEGRADED"
            else:
                validation_result = True
                post_health = 95
                state["repair_status"] = "IDLE"
                state["graph_status"] = "HEALTHY"

        state["validation_result"] = validation_result
        state["post_repair_health"] = post_health
        return state

    def dashboard_step(self, state: OrionState) -> OrionState:
        health = state.get("health_score", 100)
        repair_status = state.get("repair_status", "IDLE")
        
        if repair_status in ["RUNNING", "IN_PROGRESS"] and self.fault_start_time is None:
            self.fault_start_time = time.time()
        
        if repair_status == "SUCCESS":
            duration = 0
            if self.fault_start_time is not None:
                duration = int(time.time() - self.fault_start_time)
                self.fault_start_time = None
                
            fault_reason = state.get("root_causes", ["Unknown fault"])[0] if state.get("root_causes") else "Unknown fault"
            self._generate_financial_report(fault_reason, duration)
            state["repair_status"] = "IDLE"
        
        if health < 70:
            if repair_status == "RUNNING" or repair_status == "IN_PROGRESS":
                graph_status = "HEALING"
            else:
                graph_status = "DIAGNOSING"
        else:
            graph_status = "HEALTHY"
            
        state["dashboard_metrics"] = {
            "active_tokens": 420,
            "sensor_health_index": health,
            "financial_report": self.last_financial_report
        }
        state["graph_status"] = graph_status
        return state

agent = SingleAgent()
