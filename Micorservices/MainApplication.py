import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
from dataclasses import asdict
from MQTT.MqttRequestModel import MQTTRequestModel
from MQTT.MqttManager import MQTTManager
from Micorservices.ApplicationDataModel import ApplicationDataModel, LocationModel
from Utilities.Utility import Utility
from pydantic import BaseModel
import paho.mqtt.client as mqtt
import random
import json
import time

def consumer(mqtt: MQTTManager, mqtt_config: dict):
    mqtt.subscribe(
        model=MQTTRequestModel(
            topic= mqtt_config["info_protocol"]["topic"],
            payload=None
        ),
        qos=mqtt_config["qos"] 
    )
    print("[MQTT] Subscribed to info updates topic.")
    
def provider(mqtt: MQTTManager, mqtt_config: dict, payload: BaseModel):
    mqtt.publish(
        MQTTRequestModel(
            topic=mqtt_config["location_protocol"]["topic"], # to publish the location updates
            payload=payload
        ),
        qos= mqtt_config["qos"]
    )
    print(f"[Location Published] {payload.location.latitude}, {payload.location.longitude}")

def prepare_payload() -> BaseModel:
    payload = ApplicationDataModel(
        location=LocationModel(
            latitude=45.06622557930954,
            longitude=7.659991392255953
        ),
        proximity=600  # Random proximity for demonstration
    )
    return payload

def handle_incoming_info(data: json) -> None:
    print(f"[Info Received App Side] for id: {data.get('info', {}).get('park_id', 'N/A')}")
    # Here you can process the incoming info data as needed

if __name__ == "__main__":
    catalog = Utility.read_json("Cataloge/Cataloge.json")
    mqtt_config = catalog["northbound_mqtt"]

    main_app_mqtt = MQTTManager(
        client_id=mqtt_config["location_protocol"]["client_id"],
        broker=mqtt_config["broker"], 
        port=mqtt_config["port"], 
        callback= handle_incoming_info
    )
    main_app_mqtt.start()
    try:
        consumer(main_app_mqtt, mqtt_config) # Subscribe        
        while True:
            
            payload = prepare_payload()
            provider(main_app_mqtt, mqtt_config, payload) # Publish

            time.sleep(20)
    except KeyboardInterrupt:
        main_app_mqtt.stop()
