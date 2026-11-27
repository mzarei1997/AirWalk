from typing import Optional, Type
from pydantic import BaseModel

from Connector.ConnectorResponseModel import ConnectorResponseModel

class MQTTRequestModel(BaseModel):
    topic: str
    payload: Optional[BaseModel] = None

class MobileResponseModel(BaseModel):
    request_id: str
    parks: list[ConnectorResponseModel]