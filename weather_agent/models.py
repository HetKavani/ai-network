"""
Pydantic data models for the Weather Specialist Agent.
"""

from typing import Optional
from pydantic import BaseModel, Field


class WeatherTaskResult(BaseModel):
    """Structured response payload returned inside the A2A Artifact by Weather Agent."""
    location: str = Field(..., description="Target location or city name")
    temperature: str = Field(..., description="Current temperature (e.g. 24°C / 75°F)")
    condition: str = Field(..., description="Weather condition (e.g. Sunny, Partly Cloudy, Rain)")
    humidity: str = Field("55%", description="Relative humidity percentage")
    wind_speed: str = Field("12 km/h", description="Wind speed")
    forecast: str = Field(..., description="Detailed text forecast summary")
    simulated: bool = Field(False, description="True when values are placeholder/simulated rather than live provider data")
    data_source: str = Field("simulated", description="Origin of the weather data (e.g. 'simulated' or a provider name)")
    error: Optional[str] = Field(None, description="Error message if request failed")
