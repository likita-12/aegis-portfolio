import pytest
from pydantic import ValidationError

from aegis.models import ClientProfile, RiskLevel, Asset, TradeProposal


def test_create_valid_client():
    client = ClientProfile(
        client_id="C001",
        name="Client One",
        age=35,
        risk_level=RiskLevel.MODERATE,
        investment_amount=1_000_000,
        investment_goal="Long-term growth",
        investment_horizon_years=10,
        max_equity_allocation=0.60,
        max_single_asset_allocation=0.20,
    )
    assert client.client_id == "C001"


def test_reject_invalid_investment():
    with pytest.raises(ValidationError):
        ClientProfile(
            client_id="C002",
            name="Client Two",
            age=35,
            risk_level=RiskLevel.MODERATE,
            investment_amount=-1000,
            investment_goal="Growth",
            investment_horizon_years=10,
            max_equity_allocation=0.60,
            max_single_asset_allocation=0.20,
        )


def test_create_valid_asset():
    asset = Asset(
        asset_id="A001",
        asset_name="Sample Equity",
        asset_type="equity",
        current_price=100,
        expected_return=0.10,
        volatility=0.15,
    )
    assert asset.current_price == 100


def test_reject_zero_trade_quantity():
    with pytest.raises(ValidationError):
        TradeProposal(
            client_id="C001",
            asset_id="A001",
            action="BUY",
            quantity=0,
            proposed_price=100,
        )
