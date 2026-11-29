
from Connector.ConnectorResponseModel import AirQualityAttributes, ConnectorResponseModel, PhysicalAttributes
from Utilities.Utility import Utility 

class ScoringService:
    def __init__(
        self, 
        aqi_weight: float = 0.7, 
        pqs_weight: float = 0.3
        
        ):
        self.aqi_weight = aqi_weight
        self.pqs_weight = pqs_weight
        Utility.check_score_weights(aqi_weight, pqs_weight)
        self.config = Utility.read_json("Cataloge/Cataloge.json")["attributes_factors"]
        
    def calculate_airel_score(self, air_quality_attributes: AirQualityAttributes) -> float:
        aqs = (
            (self.config["ariel"]["pm25"] * air_quality_attributes.pm25) +
            (self.config["ariel"]["pm10"] * air_quality_attributes.pm10) +
            (self.config["ariel"]["o3"] * air_quality_attributes.o3) +
            (self.config["ariel"]["no2"] * air_quality_attributes.no2) +
            (self.config["ariel"]["so2"] * air_quality_attributes.so2) +
            (self.config["ariel"]["co"] * air_quality_attributes.co)
        )
        return aqs
    
    def calculate_physical_score(self, physical_attributes: PhysicalAttributes) -> float:
        # Calculate the average of the physical attributes
        pqs = (
            (self.config["physical"]["size_score"] * physical_attributes.size_score) +
            (self.config["physical"]["route_score"] * physical_attributes.route_score) +
            (self.config["physical"]["surface_score"] * physical_attributes.surface_score) +
            (self.config["physical"]["type_score"] * physical_attributes.type_score) +
            (self.config["physical"]["compactness_score"] * physical_attributes.compactness_score) *
            (self.config["physical"]["access_score"] * physical_attributes.access_score) 
        )
        return pqs

    def get_overall_Score(
            self, connector_response: ConnectorResponseModel
        ) -> ConnectorResponseModel:
        aqs = self.calculate_airel_score(connector_response.info.airel_attributes)
        pqs = self.calculate_physical_score(connector_response.info.physical_attribute)
       
        normalized_aqi = 1 - (aqs / 500)  # Assuming AQI ranges from 0 to maximum 500
        score = self.pqs_weight * pqs + self.aqi_weight * normalized_aqi
        connector_response.info.overall_score = score
        connector_response.info.airel_attributes.aqs = aqs
        connector_response.info.physical_attribute.pqs = pqs
        # TODO: add ordering logic here
        return connector_response
    
    def sort_by_score(self, array: list[ConnectorResponseModel]) -> list[ConnectorResponseModel]:
        sorted_connectors = sorted(
            array,
            key=lambda item: item.info.overall_score,
            reverse=True
        )
            
        for index, connector in enumerate(sorted_connectors, start=1):
            connector.info.order = index
                
        return sorted_connectors

