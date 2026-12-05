
from aegis.models import (
    Portfolio,
    PortfolioHolding,
    TradeProposal,
    Asset
)
from aegis.execution_agent import TradeExecutionAgent


def create_asset():
    return {
        "A001": Asset(
            asset_id="A001",
            asset_name="Equity Fund",
            asset_type="equity",
            current_price=100,
            expected_return=0.10,
            volatility=0.15
        )
    }


def test_execute_valid_buy():
    agent = TradeExecutionAgent()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000,
        holdings=[]
    )

    trade = TradeProposal(
        client_id="C001",
        asset_id="A001",
        action="BUY",
        quantity=2,
        proposed_price=100
    )

    result = agent.execute_trades(
        portfolio,
        [trade],
        create_asset(),
        True,
        True
    )

    assert result["success"] is True
    assert result["portfolio"].cash_balance == 800
    assert result["portfolio"].holdings[0].quantity == 2


def test_execute_valid_sell():
    agent = TradeExecutionAgent()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000,
        holdings=[
            PortfolioHolding(
                asset_id="A001",
                quantity=5,
                average_purchase_price=80
            )
        ]
    )

    trade = TradeProposal(
        client_id="C001",
        asset_id="A001",
        action="SELL",
        quantity=2,
        proposed_price=100
    )

    result = agent.execute_trades(
        portfolio,
        [trade],
        create_asset(),
        True,
        True
    )

    assert result["success"] is True
    assert result["portfolio"].cash_balance == 1200
    assert result["portfolio"].holdings[0].quantity == 3


def test_reject_without_risk_approval():
    agent = TradeExecutionAgent()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000
    )

    trade = TradeProposal(
        client_id="C001",
        asset_id="A001",
        action="BUY",
        quantity=1,
        proposed_price=100
    )

    result = agent.execute_trades(
        portfolio,
        [trade],
        create_asset(),
        False,
        True
    )

    assert result["success"] is False
    assert result["status"] == "REJECTED"
    assert result["executed_trades"] == []


def test_reject_without_compliance_approval():
    agent = TradeExecutionAgent()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000
    )

    trade = TradeProposal(
        client_id="C001",
        asset_id="A001",
        action="BUY",
        quantity=1,
        proposed_price=100
    )

    result = agent.execute_trades(
        portfolio,
        [trade],
        create_asset(),
        True,
        False
    )

    assert result["success"] is False
    assert result["status"] == "REJECTED"


def test_reject_insufficient_cash():
    agent = TradeExecutionAgent()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=100
    )

    trade = TradeProposal(
        client_id="C001",
        asset_id="A001",
        action="BUY",
        quantity=5,
        proposed_price=100
    )

    result = agent.execute_trades(
        portfolio,
        [trade],
        create_asset(),
        True,
        True
    )

    assert result["success"] is False
    assert result["portfolio"].cash_balance == 100


def test_reject_insufficient_holdings():
    agent = TradeExecutionAgent()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000
    )

    trade = TradeProposal(
        client_id="C001",
        asset_id="A001",
        action="SELL",
        quantity=5,
        proposed_price=100
    )

    result = agent.execute_trades(
        portfolio,
        [trade],
        create_asset(),
        True,
        True
    )

    assert result["success"] is False


def test_batch_failure_does_not_partially_update_portfolio():
    agent = TradeExecutionAgent()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000
    )

    trades = [
        TradeProposal(
            client_id="C001",
            asset_id="A001",
            action="BUY",
            quantity=2,
            proposed_price=100
        ),
        TradeProposal(
            client_id="C001",
            asset_id="A001",
            action="BUY",
            quantity=20,
            proposed_price=100
        )
    ]

    result = agent.execute_trades(
        portfolio,
        trades,
        create_asset(),
        True,
        True
    )

    assert result["success"] is False

    # Original portfolio must remain unchanged.
    assert portfolio.cash_balance == 1000
    assert portfolio.holdings == []

    # No trades should be recorded as executed.
    assert result["executed_trades"] == []


def test_reject_duplicate_trade():
    agent = TradeExecutionAgent()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000
    )

    trade = TradeProposal(
        client_id="C001",
        asset_id="A001",
        action="BUY",
        quantity=1,
        proposed_price=100
    )

    result = agent.execute_trades(
        portfolio,
        [trade, trade],
        create_asset(),
        True,
        True
    )

    assert result["success"] is False
    assert result["portfolio"].cash_balance == 1000


def test_original_portfolio_is_not_modified():
    agent = TradeExecutionAgent()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000
    )

    trade = TradeProposal(
        client_id="C001",
        asset_id="A001",
        action="BUY",
        quantity=2,
        proposed_price=100
    )

    result = agent.execute_trades(
        portfolio,
        [trade],
        create_asset(),
        True,
        True
    )

    assert result["success"] is True

    assert portfolio.cash_balance == 1000
    assert portfolio.holdings == []

    assert result["portfolio"].cash_balance == 800


import math


def test_reject_nan_trade_quantity():
    agent = TradeExecutionAgent()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000
    )

    # model_construct bypasses Pydantic validation deliberately.
    # This tests whether the execution engine independently protects itself.
    trade = TradeProposal.model_construct(
        client_id="C001",
        asset_id="A001",
        action="BUY",
        quantity=float("nan"),
        proposed_price=100
    )

    result = agent.execute_trades(
        portfolio,
        [trade],
        create_asset(),
        True,
        True
    )

    assert result["success"] is False
    assert result["executed_trades"] == []
    assert portfolio.cash_balance == 1000


def test_reject_infinite_trade_price():
    agent = TradeExecutionAgent()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000
    )

    trade = TradeProposal.model_construct(
        client_id="C001",
        asset_id="A001",
        action="BUY",
        quantity=1,
        proposed_price=float("inf")
    )

    result = agent.execute_trades(
        portfolio,
        [trade],
        create_asset(),
        True,
        True
    )

    assert result["success"] is False
    assert result["executed_trades"] == []


def test_weighted_average_purchase_price():
    agent = TradeExecutionAgent()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000
    )

    trades = [
        TradeProposal(
            client_id="C001",
            asset_id="A001",
            action="BUY",
            quantity=2,
            proposed_price=100
        ),
        TradeProposal(
            client_id="C001",
            asset_id="A001",
            action="BUY",
            quantity=2,
            proposed_price=200
        )
    ]

    result = agent.execute_trades(
        portfolio,
        trades,
        create_asset(),
        True,
        True
    )

    assert result["success"] is True

    holding = result["portfolio"].holdings[0]

    assert holding.quantity == 4
    assert math.isclose(
        holding.average_purchase_price,
        150.0
    )
    assert result["portfolio"].cash_balance == 400


def test_failed_batch_does_not_reserve_trade():
    agent = TradeExecutionAgent()

    portfolio = Portfolio(
        client_id="C001",
        cash_balance=1000
    )

    first_trade = TradeProposal(
        client_id="C001",
        asset_id="A001",
        action="BUY",
        quantity=2,
        proposed_price=100
    )

    invalid_trade = TradeProposal(
        client_id="C001",
        asset_id="A001",
        action="BUY",
        quantity=20,
        proposed_price=100
    )

    failed_result = agent.execute_trades(
        portfolio,
        [first_trade, invalid_trade],
        create_asset(),
        True,
        True
    )

    assert failed_result["success"] is False

    # The first trade was not committed.
    assert portfolio.cash_balance == 1000

    # It should be possible to execute that trade in a new valid batch.
    valid_result = agent.execute_trades(
        portfolio,
        [first_trade],
        create_asset(),
        True,
        True
    )

    assert valid_result["success"] is True
    assert valid_result["portfolio"].cash_balance == 800
