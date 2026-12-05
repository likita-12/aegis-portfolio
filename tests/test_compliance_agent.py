
import math

from aegis.compliance_agent import ComplianceAgent
from aegis.models import (
    ClientProfile,
    RiskLevel,
    Portfolio,
    TradeProposal,
    Asset
)


def create_client(
    client_id="C001",
    max_equity=1.0,
    max_single=1.0
):
    return ClientProfile(
        client_id=client_id,
        name="Test Client",
        age=25,
        risk_level=RiskLevel.MODERATE,
        investment_amount=1000,
        investment_goal="Long-term growth",
        investment_horizon_years=5,
        max_equity_allocation=max_equity,
        max_single_asset_allocation=max_single
    )


def create_asset(asset_id="A001"):
    return Asset(
        asset_id=asset_id,
        asset_name="Test Equity",
        asset_type="equity",
        current_price=100,
        expected_return=0.10,
        volatility=0.15
    )


def create_trade(
    client_id="C001",
    asset_id="A001",
    action="BUY",
    quantity=1,
    price=100
):
    return TradeProposal(
        client_id=client_id,
        asset_id=asset_id,
        action=action,
        quantity=quantity,
        proposed_price=price
    )


def test_approve_compliant_trade():
    agent = ComplianceAgent()
    client = create_client()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000
    )

    result = agent.evaluate_compliance(
        client,
        portfolio,
        [create_trade()],
        {"A001": create_asset()}
    )

    assert result["approved"] is True
    assert result["reasons"] == []
    assert result["projected_cash"] == 900
    assert result["equity_allocation"] == 0.1


def test_reject_wrong_portfolio_owner():
    agent = ComplianceAgent()

    client = create_client("C001")

    portfolio = Portfolio(
        client_id="C002",
        cash_balance=1000
    )

    result = agent.evaluate_compliance(
        client,
        portfolio,
        [create_trade()],
        {"A001": create_asset()}
    )

    assert result["approved"] is False


def test_reject_trade_for_another_client():
    agent = ComplianceAgent()
    client = create_client()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000
    )

    trade = create_trade(client_id="C002")

    result = agent.evaluate_compliance(
        client,
        portfolio,
        [trade],
        {"A001": create_asset()}
    )

    assert result["approved"] is False
    assert any("another client" in reason for reason in result["reasons"])


def test_reject_missing_asset():
    agent = ComplianceAgent()
    client = create_client()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000
    )

    result = agent.evaluate_compliance(
        client,
        portfolio,
        [create_trade()],
        {}
    )

    assert result["approved"] is False
    assert any("Missing asset data" in reason for reason in result["reasons"])


def test_reject_nan_quantity():
    agent = ComplianceAgent()
    client = create_client()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000
    )

    trade = TradeProposal.model_construct(
        client_id="C001",
        asset_id="A001",
        action="BUY",
        quantity=float("nan"),
        proposed_price=100
    )

    result = agent.evaluate_compliance(
        client,
        portfolio,
        [trade],
        {"A001": create_asset()}
    )

    assert result["approved"] is False


def test_reject_single_asset_exposure_above_global_limit():
    agent = ComplianceAgent()
    client = create_client()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000
    )

    trade = create_trade(quantity=2.1)

    result = agent.evaluate_compliance(
        client,
        portfolio,
        [trade],
        {"A001": create_asset()}
    )

    assert result["approved"] is False
    assert any(
        "single-asset exposure" in reason
        for reason in result["reasons"]
    )


def test_reject_equity_exposure_above_global_limit():
    agent = ComplianceAgent()
    client = create_client()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000
    )

    assets = {
        f"A00{i}": create_asset(f"A00{i}")
        for i in range(1, 5)
    }

    proposals = [
        create_trade(
            asset_id=f"A00{i}",
            quantity=1.51
        )
        for i in range(1, 5)
    ]

    result = agent.evaluate_compliance(
        client,
        portfolio,
        proposals,
        assets
    )

    assert result["approved"] is False
    assert any(
        "Equity exposure" in reason
        for reason in result["reasons"]
    )


def test_compliance_does_not_modify_original_portfolio():
    agent = ComplianceAgent()
    client = create_client()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000
    )

    result = agent.evaluate_compliance(
        client,
        portfolio,
        [create_trade()],
        {"A001": create_asset()}
    )

    assert result["approved"] is True
    assert portfolio.cash_balance == 1000
    assert portfolio.holdings == []
