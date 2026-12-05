
import numpy as np
import pandas as pd
import pytest

from aegis.optimization_agent import PortfolioOptimizationAgent
from aegis.market_simulator import MarketSimulator
from aegis.client_manager import ClientManager


@pytest.fixture
def market_data():
    simulator = MarketSimulator()

    prices, returns, _ = simulator.simulate()

    return returns, simulator.assets


@pytest.fixture
def clients():
    return ClientManager().generate_clients()


@pytest.fixture
def optimizer():
    return PortfolioOptimizationAgent()


def test_optimizer_returns_all_asset_allocations(
    optimizer, clients, market_data
):
    returns, assets = market_data

    result = optimizer.optimize(
        clients[0], returns, assets
    )

    assert len(result["allocations"]) == 5


def test_allocation_weights_are_non_negative(
    optimizer, clients, market_data
):
    returns, assets = market_data

    for client in clients:
        result = optimizer.optimize(
            client, returns, assets
        )

        for weight in result["allocations"].values():
            assert weight >= 0


def test_single_asset_limit_is_respected(
    optimizer, clients, market_data
):
    returns, assets = market_data

    for client in clients:
        result = optimizer.optimize(
            client, returns, assets
        )

        for weight in result["allocations"].values():
            assert (
                weight
                <= client.max_single_asset_allocation + 1e-9
            )


def test_equity_limit_is_respected(
    optimizer, clients, market_data
):
    returns, assets = market_data

    for client in clients:
        result = optimizer.optimize(
            client, returns, assets
        )

        assert (
            result["equity_allocation"]
            <= client.max_equity_allocation + 1e-9
        )


def test_total_allocation_does_not_exceed_100_percent(
    optimizer, clients, market_data
):
    returns, assets = market_data

    for client in clients:
        result = optimizer.optimize(
            client, returns, assets
        )

        total = sum(result["allocations"].values())

        assert total <= 1.0 + 1e-9


def test_cash_weight_is_non_negative(
    optimizer, clients, market_data
):
    returns, assets = market_data

    for client in clients:
        result = optimizer.optimize(
            client, returns, assets
        )

        assert result["cash_weight"] >= -1e-9


def test_optimizer_returns_valid_risk_metrics(
    optimizer, clients, market_data
):
    returns, assets = market_data

    result = optimizer.optimize(
        clients[0], returns, assets
    )

    assert np.isfinite(result["expected_annual_return"])
    assert np.isfinite(result["annualized_volatility"])
    assert result["annualized_volatility"] >= 0


def test_optimizer_rejects_empty_returns(
    optimizer, clients, market_data
):
    _, assets = market_data

    with pytest.raises(ValueError):
        optimizer.optimize(
            clients[0],
            pd.DataFrame(),
            assets
        )


def test_optimizer_rejects_missing_values(
    optimizer, clients, market_data
):
    returns, assets = market_data

    invalid_returns = returns.copy()
    invalid_returns.iloc[0, 0] = np.nan

    with pytest.raises(ValueError):
        optimizer.optimize(
            clients[0],
            invalid_returns,
            assets
        )


def test_optimizer_is_deterministic(
    optimizer, clients, market_data
):
    returns, assets = market_data
    client = clients[0]

    first = optimizer.optimize(client, returns, assets)
    second = optimizer.optimize(client, returns, assets)

    np.testing.assert_allclose(
        list(first["allocations"].values()),
        list(second["allocations"].values())
    )
