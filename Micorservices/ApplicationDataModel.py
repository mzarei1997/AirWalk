import uuid

from pydantic import BaseModel

class LocationModel(BaseModel):
    latitude: float
    longitude: float
    
class ApplicationDataModel(BaseModel):
    request_id: uuid.UUID
    location: LocationModel
    proximity: int