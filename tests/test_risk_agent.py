
import pytest

from aegis.models import (
    ClientProfile,
    RiskLevel,
    Asset,
    Portfolio,
    PortfolioHolding,
    TradeProposal,
)

from aegis.risk_agent import RiskManagementAgent


@pytest.fixture
def client():
    return ClientProfile(
        client_id="C001",
        name="Test Client",
        age=35,
        risk_level=RiskLevel.MODERATE,
        investment_amount=100000,
        investment_goal="Long-term growth",
        investment_horizon_years=10,
        max_equity_allocation=0.60,
        max_single_asset_allocation=0.40,
    )


@pytest.fixture
def assets():
    return {
        "A001": Asset(
            asset_id="A001",
            asset_name="Equity Fund",
            asset_type="equity",
            current_price=100,
            expected_return=0.10,
            volatility=0.15,
        ),
        "A002": Asset(
            asset_id="A002",
            asset_name="Bond Fund",
            asset_type="bond",
            current_price=100,
            expected_return=0.05,
            volatility=0.05,
        ),
    }


@pytest.fixture
def portfolio():
    return Portfolio(
        client_id="C001",
        cash_balance=80000,
        holdings=[
            PortfolioHolding(
                asset_id="A001",
                quantity=100,
                average_purchase_price=90,
            ),
        ],
    )


@pytest.fixture
def risk_agent():
    return RiskManagementAgent()


def test_approve_valid_buy_proposal(
    client, portfolio, assets, risk_agent
):
    proposals = [
        TradeProposal(
            client_id="C001",
            asset_id="A002",
            action="BUY",
            quantity=50,
            proposed_price=100,
        )
    ]

    result = risk_agent.evaluate_proposals(
        client, portfolio, proposals, assets
    )

    assert result["approved"] is True
    assert result["reasons"] == []


def test_reject_wrong_portfolio_owner(
    client, assets, risk_agent
):
    portfolio = Portfolio(
        client_id="C999",
        cash_balance=80000,
    )

    proposals = [
        TradeProposal(
            client_id="C001",
            asset_id="A001",
            action="BUY",
            quantity=10,
            proposed_price=100,
        )
    ]

    result = risk_agent.evaluate_proposals(
        client, portfolio, proposals, assets
    )

    assert result["approved"] is False


def test_reject_empty_proposals(
    client, portfolio, assets, risk_agent
):
    result = risk_agent.evaluate_proposals(
        client, portfolio, [], assets
    )

    assert result["approved"] is False


def test_reject_insufficient_cash(
    client, portfolio, assets, risk_agent
):
    proposals = [
        TradeProposal(
            client_id="C001",
            asset_id="A002",
            action="BUY",
            quantity=1000,
            proposed_price=100,
        )
    ]

    result = risk_agent.evaluate_proposals(
        client, portfolio, proposals, assets
    )

    assert result["approved"] is False
    assert any(
        "Insufficient cash" in reason
        for reason in result["reasons"]
    )


def test_reject_insufficient_holdings(
    client, portfolio, assets, risk_agent
):
    proposals = [
        TradeProposal(
            client_id="C001",
            asset_id="A001",
            action="SELL",
            quantity=200,
            proposed_price=100,
        )
    ]

    result = risk_agent.evaluate_proposals(
        client, portfolio, proposals, assets
    )

    assert result["approved"] is False
    assert any(
        "Insufficient holdings" in reason
        for reason in result["reasons"]
    )


def test_reject_wrong_trade_owner(
    client, portfolio, assets, risk_agent
):
    proposals = [
        TradeProposal(
            client_id="C999",
            asset_id="A002",
            action="BUY",
            quantity=10,
            proposed_price=100,
        )
    ]

    result = risk_agent.evaluate_proposals(
        client, portfolio, proposals, assets
    )

    assert result["approved"] is False


def test_reject_missing_asset(
    client, portfolio, risk_agent
):
    proposals = [
        TradeProposal(
            client_id="C001",
            asset_id="UNKNOWN",
            action="BUY",
            quantity=10,
            proposed_price=100,
        )
    ]

    result = risk_agent.evaluate_proposals(
        client, portfolio, proposals, {}
    )

    assert result["approved"] is False


def test_original_portfolio_is_not_modified(
    client, portfolio, assets, risk_agent
):
    original_cash = portfolio.cash_balance
    original_quantity = portfolio.holdings[0].quantity

    proposals = [
        TradeProposal(
            client_id="C001",
            asset_id="A002",
            action="BUY",
            quantity=50,
            proposed_price=100,
        )
    ]

    risk_agent.evaluate_proposals(
        client, portfolio, proposals, assets
    )

    assert portfolio.cash_balance == original_cash
    assert portfolio.holdings[0].quantity == original_quantity
