from typing import Optional, List
from pydantic import BaseModel
from app.models.provider import ProviderStatus, ServiceType, ProviderType


class ProviderCreate(BaseModel):
    business_name: str
    bio: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    phone: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    service_type: ServiceType = ServiceType.IN_SALON
    service_radius_km: float = 10.0
    travel_fee_per_km: float = 0.0
    categories: Optional[List[str]] = None
    provider_type: ProviderType = ProviderType.FEMALE
    has_cosmetology_license: bool = False
    has_business_permit: bool = False


class ProviderUpdate(BaseModel):
    business_name: Optional[str] = None
    bio: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    service_type: Optional[ServiceType] = None
    service_radius_km: Optional[float] = None
    travel_fee_per_km: Optional[float] = None
    categories: Optional[List[str]] = None


class ProviderOut(BaseModel):
    id: int
    user_id: int
    business_name: str
    bio: Optional[str]
    address: Optional[str]
    city: Optional[str]
    phone: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    service_type: ServiceType
    service_radius_km: float
    travel_fee_per_km: float
    status: ProviderStatus
    avg_rating: float
    review_count: int
    booking_count: int
    categories: Optional[List[str]]
    cover_image_url: Optional[str]
    portfolio_urls: Optional[List[str]]
    id_verified: bool
    provider_type: ProviderType
    has_cosmetology_license: bool
    has_business_permit: bool

    model_config = {"from_attributes": True}


class ProviderSearchResult(BaseModel):
    items: List[ProviderOut]
    total: int
    page: int
    pages: int
