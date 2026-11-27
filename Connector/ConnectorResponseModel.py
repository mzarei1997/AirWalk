import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
from pydantic import BaseModel
from Micorservices.ApplicationDataModel import LocationModel
import uuid

class AirQualityAttributes(BaseModel):
    pm25: float
    pm10: float
    o3: float
    no2: float
    so2: float
    co: float
    aqs: float = 0

class PhysicalAttributes(BaseModel):
    size_score: float
    route_score: float
    surface_score: float
    type_score: float
    compactness_score: float
    access_score: float
    pqs: float = 0
    
class ConnectorIdentifierModel(BaseModel):
    request_id: uuid.UUID
    total_parks: int
    
class ConnectorDetailResponseModel(BaseModel):
    park_location: LocationModel
    order: int = 0
    overall_score: float = 0
    park_id: str
    distance: float
    airel_attributes: AirQualityAttributes
    physical_attribute: PhysicalAttributes

class ConnectorResponseModel(BaseModel):
    user_location: LocationModel
    proximity: int
    info: ConnectorDetailResponseModel
    identifier: ConnectorIdentifierModel
