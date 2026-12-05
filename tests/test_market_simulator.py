
import numpy as np

from aegis.market_simulator import MarketSimulator


def test_market_has_five_assets():

    simulator = MarketSimulator()

    assert len(simulator.assets) == 5


def test_market_has_24_months_of_data():

    simulator = MarketSimulator()

    prices, returns, regimes = simulator.simulate()

    assert len(prices) == 505

    assert len(returns) == 504

    assert len(regimes) == 504


def test_all_asset_prices_are_positive():

    simulator = MarketSimulator()

    prices, _, _ = simulator.simulate()

    assert (prices > 0).all().all()


def test_market_data_has_no_missing_values():

    simulator = MarketSimulator()

    prices, returns, _ = simulator.simulate()

    assert not prices.isnull().any().any()

    assert not returns.isnull().any().any()


def test_simulation_is_reproducible():

    simulator1 = MarketSimulator(seed=42)

    simulator2 = MarketSimulator(seed=42)

    prices1, _, _ = simulator1.simulate()

    prices2, _, _ = simulator2.simulate()

    assert np.allclose(
        prices1.values,
        prices2.values
    )


def test_market_contains_all_three_regimes():

    simulator = MarketSimulator()

    _, _, regimes = simulator.simulate()

    assert set(regimes) == {
        "bull",
        "bear",
        "sideways"
    }
