import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))
from Connector.ConnectorResponseModel import ConnectorResponseModel
from Micorservices.Services.ScoringService import ScoringService

from dataclasses import asdict
from MQTT.MqttRequestModel import MQTTRequestModel, MobileResponseModel
from MQTT.MqttManager import MQTTManager
from Micorservices.ApplicationDataModel import ApplicationDataModel, LocationModel
from Utilities.Utility import Utility
from pydantic import BaseModel
import paho.mqtt.client as mqtt
import random
import json
import time
import uuid

scoring_service_result: dict[str, list[ConnectorResponseModel]] = {}
scoring_service: ScoringService

def consumer(mqtt: MQTTManager, mqtt_config: dict):
    # 1. Listen for incoming park info from Device Connector
    mqtt.subscribe(
        model=MQTTRequestModel(
            topic= mqtt_config["info_protocol"]["topic"],
            payload=None
        ),
        qos=mqtt_config["qos"] 
    )
    # 2. Listen for incoming user locations from Mobile App
    mqtt.subscribe(
        model=MQTTRequestModel(
            topic=mqtt_config["mobile_protocol"]["location_topic"],
            payload=None
        ),
        qos=mqtt_config["qos"]
    )
    print(f"[MQTT] Subscribed to\n    mobile on {mqtt_config['mobile_protocol']['location_topic']}\n    connector on {mqtt_config['info_protocol']['topic']}.")

def provider(mqtt: MQTTManager, mqtt_config: dict, payload: BaseModel):
    mqtt.publish(
        MQTTRequestModel(
            topic=mqtt_config["location_protocol"]["topic"], # to publish the location updates
            payload=payload
        ),
        qos= mqtt_config["qos"]
    )
    print(f"[Location Published]\n at topic: {mqtt_config['location_protocol']['topic']}\n for request_id: {payload.request_id}")

def handle_mobile_location(data: dict) -> None:
    location_payload = ApplicationDataModel(**data)
    print(f"[Mobile Location Received]\n    req_id={location_payload.request_id}")

    # Forward immediately to Device Connector
    main_app_mqtt.publish(
        MQTTRequestModel(
            topic=mqtt_config["location_protocol"]["topic"],
            payload=location_payload
        ),
        qos=mqtt_config["qos"]
    )
    print(f"[Location Forwarded to Device Connector]\n    req_id={location_payload.request_id}\n    at topic: {mqtt_config['location_protocol']['topic']}\n")

def handle_connector_info(data: dict) -> None:
    """
    1. Create a list for this request_id if it's the first park arriving
    2. Add this park to its matching request list
        calculate scores via service
    3. Check if all expected parks for this request have arrived
        .pop() removes it from `batches` AND gives you the full list at once

    """
    #TODO: check edge case if the park number is 0
    data_model = ConnectorResponseModel(**data)
    req_id = data_model.identifier.request_id
    if req_id not in scoring_service_result:
        scoring_service_result[req_id] = []
    if data_model.identifier.total_parks > 0:
        scored_data_model = scoring_service.get_overall_Score(data_model)
        scoring_service_result[req_id].append(scored_data_model)
    if len(scoring_service_result[req_id]) == scored_data_model.identifier.total_parks:
        full_batch = scoring_service_result.pop(req_id)
        sorted_batch =scoring_service.sort_by_score(full_batch)
        print(f"[Batch Complete]\n    {len(sorted_batch)} parks\n    for request {req_id}")
        mobile_response: MobileResponseModel = MobileResponseModel(
            request_id=str(req_id),
            parks=sorted_batch
        )
        main_app_mqtt.publish(
            MQTTRequestModel(
                topic=mqtt_config["mobile_protocol"]["response_topic"],
                payload=mobile_response
            ),
            qos=mqtt_config["qos"]
        )
        print(f"[Published to Mobile]\n    for request_id: {req_id}\n")
    
def route_incoming_message(topic: str, data: dict) -> None:
    """Routes incoming MQTT messages based on topic."""
    if topic == mqtt_config["mobile_protocol"]["location_topic"]:
        handle_mobile_location(data)
    else:
        handle_connector_info(data)
           
if __name__ == "__main__":
    catalog = Utility.read_json("Cataloge/Cataloge.json")
    mqtt_config = catalog["northbound_mqtt"]
    scoring_service = ScoringService(aqi_weight=0.7, pqs_weight=0.3)

    main_app_mqtt = MQTTManager(
        client_id=mqtt_config["location_protocol"]["client_id"],
        broker=mqtt_config["broker"], 
        port=mqtt_config["port"], 
        callback= route_incoming_message
    )
    main_app_mqtt.start()
    try:
        consumer(main_app_mqtt, mqtt_config) # Subscribe        
        while True:            
            time.sleep(1) # to keep the Python script alive while the background MQTT thread waits for incoming messages.
    except KeyboardInterrupt:
        main_app_mqtt.stop()
