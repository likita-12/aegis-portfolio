from enum import Enum
from typing import List
from pydantic import BaseModel, Field


class RiskLevel(str, Enum):
    CONSERVATIVE = "conservative"
    MODERATE = "moderate"
    AGGRESSIVE = "aggressive"


class ClientProfile(BaseModel):
    client_id: str
    name: str
    age: int = Field(gt=0, le=120)
    risk_level: RiskLevel
    investment_amount: float = Field(gt=0)
    investment_goal: str
    investment_horizon_years: int = Field(gt=0)
    max_equity_allocation: float = Field(ge=0, le=1)
    max_single_asset_allocation: float = Field(ge=0, le=1)


class Asset(BaseModel):
    asset_id: str
    asset_name: str
    asset_type: str
    current_price: float = Field(gt=0)
    expected_return: float
    volatility: float = Field(ge=0)


class PortfolioHolding(BaseModel):
    asset_id: str
    quantity: float = Field(ge=0)
    average_purchase_price: float = Field(gt=0)


class Portfolio(BaseModel):
    client_id: str
    cash_balance: float = Field(ge=0)
    holdings: List[PortfolioHolding] = Field(default_factory=list)


class TradeProposal(BaseModel):
    client_id: str
    asset_id: str
    action: str
    quantity: float = Field(gt=0)
    proposed_price: float = Field(gt=0)
