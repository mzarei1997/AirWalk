import queue
import sys
from pathlib import Path

from pyparsing import Empty
sys.path.append(str(Path(__file__).resolve().parent.parent))
from MQTT.MqttRequestModel import MQTTRequestModel 
from MQTT.MqttManager import MQTTManager
from Connector.DeviceConnector import DeviceConnector
from Utilities.Utility import Utility
import paho.mqtt.client as mqtt
import json
import time
import random
from pydantic import BaseModel
from Connector.ConnectorResponseModel import ConnectorResponseModel
# 1. Subscribe to incoming locations
# 2. Check if a new location arrived
# TAKE the item out of the queue so it becomes empty again!
# Fetch the parks using your existing method
# Publish the result ONCE

def consumer(mqtt: MQTTManager, mqtt_config: dict):
    main_connector_mqtt.subscribe(
        model=MQTTRequestModel(
            topic= mqtt_config["location_protocol"]["topic"], 
            payload=None
        ),
            qos=mqtt_config["qos"]
        )
    print("[MQTT] Subscribed to location updates topic.")
        
def create_device_connector() -> DeviceConnector:
    cataloge = Utility.read_json("Cataloge/Cataloge.json")
    cataloge_mqtt = cataloge["southbound_mqtt"]
    dc = DeviceConnector(
        client_id=cataloge_mqtt["client_id"],
        broker=cataloge_mqtt["broker"],
        port=cataloge_mqtt["port"],
        api_timeout=cataloge_mqtt["timeout"],
    )
    return dc

def published_ready_batch(result: list[ConnectorResponseModel]) -> None:
    if not result:
        print("[No Parks Found] No parks within the specified proximity.")
        return
    for item in result:
        park_id = item.info.park_id
        park_topic = mqtt_config["info_protocol"]["topic"].replace("+", park_id)
        main_connector_mqtt.publish(
            MQTTRequestModel(
                topic=park_topic,
                payload=item
            ),
            qos=mqtt_config["qos"]
        )
        print(f"[Info Published]\n    for park_id: {park_id}\n    at topic: {park_topic}")

if __name__ == "__main__":
    catalog = Utility.read_json("Cataloge/Cataloge.json")
    mqtt_config = catalog["northbound_mqtt"]
    deviceConnector = create_device_connector()
    deviceConnector.callback = published_ready_batch  # Hook up event callback

    main_connector_mqtt = MQTTManager(
        client_id=mqtt_config["info_protocol"]["client_id"],
        broker=mqtt_config["broker"], 
        port=mqtt_config["port"],
        callback=deviceConnector.handle_incoming_location
    )
    main_connector_mqtt.start()
    # client.user_data_set({"connector": deviceConnector})

    try:
        consumer(main_connector_mqtt, mqtt_config) # Subscribe
        while True:
            time.sleep(1) # to free up the CPU and allow other threads to run
            # Why This Is Much Cleaner
# Purely event-driven: publish_parks_batch is never called when idle—only at the exact moment get_last_parks_batch() finishes.
# No location_queue overhead: Eliminates the intermediate queue and queue.Empty checks completely, matching the exact callback pattern you already use in MainApplication.py.
    except KeyboardInterrupt:
        main_connector_mqtt.stop()

