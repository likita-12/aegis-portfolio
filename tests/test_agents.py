
from aegis.agents import (
    MarketIntelligenceAgent,
    ClientProfileAgent
)
from aegis.market_simulator import MarketSimulator
from aegis.client_manager import ClientManager


def test_market_agent_returns_all_assets():
    simulator = MarketSimulator()
    prices, returns, _ = simulator.simulate()

    agent = MarketIntelligenceAgent()
    report = agent.analyze_market(prices, returns)

    assert len(report) == 5


def test_market_agent_returns_valid_prices():
    simulator = MarketSimulator()
    prices, returns, _ = simulator.simulate()

    agent = MarketIntelligenceAgent()
    report = agent.analyze_market(prices, returns)

    for asset in report.values():
        assert asset["latest_price"] > 0


def test_market_agent_returns_volatility():
    simulator = MarketSimulator()
    prices, returns, _ = simulator.simulate()

    agent = MarketIntelligenceAgent()
    report = agent.analyze_market(prices, returns)

    for asset in report.values():
        assert asset["annualized_volatility"] >= 0


def test_market_agent_rejects_empty_data():
    import pandas as pd
    import pytest

    agent = MarketIntelligenceAgent()

    with pytest.raises(ValueError):
        agent.analyze_market(pd.DataFrame(), pd.DataFrame())


def test_client_agent_returns_correct_profile():
    manager = ClientManager()
    client = manager.generate_clients()[0]

    agent = ClientProfileAgent()
    profile = agent.analyze_client(client)

    assert profile["client_id"] == client.client_id
    assert profile["risk_level"] == client.risk_level.value
    assert profile["investment_amount"] == client.investment_amount


def test_client_agent_returns_allocation_limits():
    manager = ClientManager()
    client = manager.generate_clients()[0]

    agent = ClientProfileAgent()
    profile = agent.analyze_client(client)

    assert 0 <= profile["max_equity_allocation"] <= 1
    assert 0 <= profile["max_single_asset_allocation"] <= 1
