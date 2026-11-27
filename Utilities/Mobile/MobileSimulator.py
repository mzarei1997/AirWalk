import sys
import time
import uuid
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from Micorservices.ApplicationDataModel import ApplicationDataModel, LocationModel
from Utilities.Utility import Utility
from MQTT.MqttManager import MQTTManager
from MQTT.MqttRequestModel import MQTTRequestModel, MobileResponseModel

# Sample coordinates around Turin (Politecnico di Torino -> Parco del Valentino)
SIMULATED_ROUTE = [
    (45.06622557930954, 7.659991392255953),
    (45.06301200000000, 7.672540000000000),
    (45.05450000000000, 7.685200000000000),
]

def handle_recommendations(topic: str, data: dict) -> None:
    result = MobileResponseModel(**data)
    """Triggered when the gateway publishes the final scored park batch."""
    print(f"\n[Mobile Received]")
    print(f"Request ID: {result.request_id}")
    print(f"Number of recommended parks: {len(result.parks)}")


def build_location_payload(lat: float, lon: float, proximity: int = 600) -> ApplicationDataModel:
    return ApplicationDataModel(
        request_id=str(uuid.uuid4()),
        location=LocationModel(latitude=lat, longitude=lon),
        proximity=proximity,
    )

if __name__ == "__main__":
    catalog = Utility.read_json("Cataloge/Cataloge.json")
    mqtt_config = catalog["northbound_mqtt"]
    mobile_cfg = mqtt_config["mobile_protocol"]

    mobile_mqtt = MQTTManager(
        client_id=mobile_cfg["client_id"],
        broker=mqtt_config["broker"],
        port=mqtt_config["port"],
        callback=handle_recommendations,
    )
    mobile_mqtt.start()

    try:
        # 1. Subscribe to receive the final processed batch from gateway_app
        mobile_mqtt.subscribe(
            model=MQTTRequestModel(
                topic=mobile_cfg["response_topic"],
                payload=None,
            ),
            qos=mqtt_config["qos"],
        )
        print(f"[Mobile Simulator] Subscribed to {mobile_cfg['response_topic']}")

        # 2. Simulate sending user GPS coordinates every 15 seconds
        step = 0
        while True:
            lat, lon = SIMULATED_ROUTE[step % len(SIMULATED_ROUTE)]
            payload = build_location_payload(lat=lat, lon=lon, proximity=600)

            mobile_mqtt.publish(
                MQTTRequestModel(
                    topic=mobile_cfg["location_topic"],
                    payload=payload,
                ),
                qos=mqtt_config["qos"],
            )
            print(f"\n[Mobile Sent] req_id={payload.request_id} | ({lat}, {lon})")

            step += 1
            time.sleep(15)

    except KeyboardInterrupt:
        print("\n[Mobile Simulator] Disconnecting...")
        mobile_mqtt.stop()