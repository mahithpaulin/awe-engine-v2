
import requests
import json
import os

class WorldConnectiveService:
    def __init__(self):
        config_path = os.path.join(os.getcwd(), "connective-config.json")
        with open(config_path, "r") as f:
            self.config = json.load(f)

    def send_telemetry(self, data):
        try:
            requests.post(f"{self.config[\"network\"][\"agent_runtime\"]}/telemetry", json=data)
        except Exception as e:
            print(f"Failed to send telemetry: {e}")

    def get_agent_instructions(self):
        try:
            response = requests.get(f"{self.config[\"network\"][\"agent_runtime\"]}/instructions")
            return response.json()
        except Exception as e:
            print(f"Failed to get agent instructions: {e}")
            return None

