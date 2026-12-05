
import pandas as pd

from aegis.models import ClientProfile


class MarketIntelligenceAgent:
    """
    Analyzes simulated market data.
    It provides information but does not make or execute trades.
    """

    def analyze_market(self, prices: pd.DataFrame,
                       returns: pd.DataFrame) -> dict:
        if prices.empty or returns.empty:
            raise ValueError("Market data cannot be empty")

        if len(prices.columns) == 0:
            raise ValueError("Market data must contain assets")

        latest_prices = prices.iloc[-1]
        recent_returns = returns.tail(20)
        annual_volatility = (
            returns.std() * (252 ** 0.5)
        )

        market_report = {}

        for asset_id in prices.columns:
            market_report[asset_id] = {
                "latest_price": float(latest_prices[asset_id]),
                "average_recent_return": float(
                    recent_returns[asset_id].mean()
                ),
                "annualized_volatility": float(
                    annual_volatility[asset_id]
                )
            }

        return market_report


class ClientProfileAgent:
    """
    Reads client information and identifies investment restrictions.
    It does not change the client's risk profile.
    """

    def analyze_client(self, client: ClientProfile) -> dict:
        return {
            "client_id": client.client_id,
            "risk_level": client.risk_level.value,
            "investment_goal": client.investment_goal,
            "investment_horizon_years": (
                client.investment_horizon_years
            ),
            "investment_amount": client.investment_amount,
            "max_equity_allocation": (
                client.max_equity_allocation
            ),
            "max_single_asset_allocation": (
                client.max_single_asset_allocation
            )
        }
