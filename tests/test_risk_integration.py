
from aegis.models import (
    ClientProfile,
    RiskLevel,
    Portfolio,
    Asset
)

from aegis.market_simulator import MarketSimulator
from aegis.portfolio_workflow import PortfolioWorkflow


def create_test_data():

    # Create a sample client
    client = ClientProfile(
        client_id="C001",
        name="Test Client",
        age=30,
        risk_level=RiskLevel.MODERATE,
        investment_amount=100000,
        investment_goal="Long-term wealth creation",
        investment_horizon_years=10,
        max_equity_allocation=0.60,
        max_single_asset_allocation=0.40
    )

    # Simulate market data
    simulator = MarketSimulator(months=24, seed=42)

    prices_df, returns_df, regimes = simulator.simulate()

    # Update asset prices to the latest simulated prices
    assets = {
        asset.asset_id: Asset(
            asset_id=asset.asset_id,
            asset_name=asset.asset_name,
            asset_type=asset.asset_type,
            current_price=float(prices_df[asset.asset_id].iloc[-1]),
            expected_return=asset.expected_return,
            volatility=asset.volatility
        )
        for asset in simulator.assets
    }

    # Create market report using the same latest prices
    market_report = {
        asset_id: {
            "latest_price": float(prices_df[asset_id].iloc[-1])
        }
        for asset_id in prices_df.columns
    }

    # Create an initial portfolio with the full investment amount in cash
    portfolio = Portfolio(
        client_id="C001",
        cash_balance=100000,
        holdings=[]
    )

    return client, portfolio, returns_df, assets, market_report


def test_workflow_generates_proposals():

    client, portfolio, returns, assets, market_report = create_test_data()

    workflow = PortfolioWorkflow()

    result = workflow.run(
        client,
        portfolio,
        returns,
        assets,
        market_report
    )

    assert result["client_id"] == "C001"
    assert len(result["proposals"]) > 0


def test_workflow_proposals_have_correct_client_id():

    client, portfolio, returns, assets, market_report = create_test_data()

    workflow = PortfolioWorkflow()

    result = workflow.run(
        client,
        portfolio,
        returns,
        assets,
        market_report
    )

    for proposal in result["proposals"]:
        assert proposal.client_id == client.client_id


def test_workflow_proposals_are_buy_trades():

    client, portfolio, returns, assets, market_report = create_test_data()

    workflow = PortfolioWorkflow()

    result = workflow.run(
        client,
        portfolio,
        returns,
        assets,
        market_report
    )

    for proposal in result["proposals"]:
        assert proposal.action == "BUY"


def test_workflow_approves_valid_portfolio():

    client, portfolio, returns, assets, market_report = create_test_data()

    workflow = PortfolioWorkflow()

    result = workflow.run(
        client,
        portfolio,
        returns,
        assets,
        market_report
    )

    assert result["approved"] is True
    assert result["risk_evaluation"]["approved"] is True


def test_workflow_rejects_wrong_portfolio_owner():

    client, portfolio, returns, assets, market_report = create_test_data()

    # Change the portfolio owner
    wrong_portfolio = Portfolio(
        client_id="C999",
        cash_balance=100000,
        holdings=[]
    )

    workflow = PortfolioWorkflow()

    result = workflow.run(
        client,
        wrong_portfolio,
        returns,
        assets,
        market_report
    )

    assert result["approved"] is False


def test_workflow_does_not_modify_original_portfolio():

    client, portfolio, returns, assets, market_report = create_test_data()

    original_cash = portfolio.cash_balance
    original_holdings = list(portfolio.holdings)

    workflow = PortfolioWorkflow()

    workflow.run(
        client,
        portfolio,
        returns,
        assets,
        market_report
    )

    assert portfolio.cash_balance == original_cash
    assert portfolio.holdings == original_holdings
