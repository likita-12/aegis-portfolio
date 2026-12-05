
import numpy as np
import pandas as pd

from pathlib import Path
from aegis.models import Asset
from aegis.config import (
    TRADING_DAYS_PER_YEAR,
    RANDOM_SEED
)


class MarketSimulator:

    def __init__(self, months=24, seed=RANDOM_SEED):

        self.months = months
        self.seed = seed

        self.trading_days = months * 21

        self.assets = [

            Asset(
                asset_id="A001",
                asset_name="Indian Equity Fund",
                asset_type="equity",
                current_price=1000,
                expected_return=0.12,
                volatility=0.20
            ),

            Asset(
                asset_id="A002",
                asset_name="Government Bond Fund",
                asset_type="bond",
                current_price=100,
                expected_return=0.07,
                volatility=0.05
            ),

            Asset(
                asset_id="A003",
                asset_name="Gold Fund",
                asset_type="gold",
                current_price=500,
                expected_return=0.08,
                volatility=0.12
            ),

            Asset(
                asset_id="A004",
                asset_name="Real Estate Fund",
                asset_type="real_estate",
                current_price=200,
                expected_return=0.09,
                volatility=0.10
            ),

            Asset(
                asset_id="A005",
                asset_name="Money Market Fund",
                asset_type="money_market",
                current_price=100,
                expected_return=0.05,
                volatility=0.01
            )
        ]

    def generate_regimes(self):

        regimes = []

        # Repeat bull, bear and sideways market phases.
        pattern = ["bull", "sideways", "bear"]

        for day in range(self.trading_days):

            phase = (day // 84) % len(pattern)

            regimes.append(pattern[phase])

        return regimes

    def simulate(self):

        rng = np.random.default_rng(self.seed)

        dates = pd.bdate_range(
            start="2025-01-01",
            periods=self.trading_days + 1
        )

        regimes = self.generate_regimes()

        market_prices = {}

        for asset in self.assets:

            prices = [asset.current_price]

            for day in range(self.trading_days):

                regime = regimes[day]

                if regime == "bull":
                    drift_adjustment = 0.08

                elif regime == "bear":
                    drift_adjustment = -0.12

                else:
                    drift_adjustment = 0.0

                daily_return = (
                    asset.expected_return
                    + drift_adjustment
                    - (asset.volatility ** 2) / 2
                ) / TRADING_DAYS_PER_YEAR

                random_shock = rng.normal(0, 1)

                price_change = (
                    daily_return
                    + asset.volatility
                    * np.sqrt(1 / TRADING_DAYS_PER_YEAR)
                    * random_shock
                )

                next_price = prices[-1] * np.exp(price_change)

                prices.append(next_price)

            market_prices[asset.asset_id] = prices

        prices_df = pd.DataFrame(
            market_prices,
            index=dates
        )

        prices_df.index.name = "date"

        returns_df = prices_df.pct_change().dropna()

        return prices_df, returns_df, regimes


def main():

    simulator = MarketSimulator()

    prices, returns, regimes = simulator.simulate()

    project_root = Path(__file__).resolve().parents[2]

    data_folder = project_root / "data"

    data_folder.mkdir(exist_ok=True)

    prices.to_csv(data_folder / "market_prices.csv")

    returns.to_csv(data_folder / "market_returns.csv")

    print("\nMARKET SIMULATION COMPLETED")

    print("Number of assets:", len(simulator.assets))

    print("Number of trading days:", simulator.trading_days)

    print("Number of price observations:", len(prices))

    print("\nSample Market Prices:")

    print(prices.head())

    print("\nFinal Market Prices:")

    print(prices.tail(1))

    print("\nMarket Regimes:")

    print(pd.Series(regimes).value_counts())


if __name__ == "__main__":
    main()
