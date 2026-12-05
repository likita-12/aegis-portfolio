
import math

from aegis.models import (
    ClientProfile,
    Portfolio,
    TradeProposal,
    Asset
)


class RiskManagementAgent:
    """
    Evaluates proposed trades before execution.

    Checks:
    1. Client and portfolio ownership
    2. Valid trade actions, quantities and prices
    3. Available cash for BUY orders
    4. Available holdings for SELL orders
    5. Valid existing portfolio holdings
    6. Maximum single-asset allocation
    7. Maximum equity allocation

    This agent does not execute trades or modify the portfolio.
    """

    @staticmethod
    def _is_finite(value):
        try:
            return math.isfinite(float(value))
        except (TypeError, ValueError, OverflowError):
            return False

    def evaluate_proposals(
        self,
        client: ClientProfile,
        portfolio: Portfolio,
        proposals: list[TradeProposal],
        assets: dict[str, Asset]
    ) -> dict:

        reasons = []

        # 1. Verify portfolio ownership.
        if portfolio.client_id != client.client_id:
            return {
                "approved": False,
                "reasons": [
                    "Portfolio does not belong to the client."
                ]
            }

        if not proposals:
            return {
                "approved": False,
                "reasons": ["No trade proposals provided."]
            }

        # 2. Validate client risk limits.
        if (
            not self._is_finite(client.max_single_asset_allocation)
            or not self._is_finite(client.max_equity_allocation)
        ):
            return {
                "approved": False,
                "reasons": ["Invalid client risk allocation limits."]
            }

        if not (
            0 <= client.max_single_asset_allocation <= 1
            and 0 <= client.max_equity_allocation <= 1
        ):
            return {
                "approved": False,
                "reasons": ["Client risk allocation limits must be between 0 and 1."]
            }

        # 3. Validate existing portfolio cash.
        if (
            not self._is_finite(portfolio.cash_balance)
            or portfolio.cash_balance < 0
        ):
            return {
                "approved": False,
                "reasons": ["Invalid portfolio cash balance."]
            }

        projected_cash = float(portfolio.cash_balance)

        # 4. Create a temporary copy of existing holdings.
        # The original portfolio is never modified.
        projected_holdings = {}

        for holding in portfolio.holdings:

            asset_id = holding.asset_id

            if asset_id in projected_holdings:
                reasons.append(
                    f"Duplicate existing holding: {asset_id}."
                )
                continue

            if (
                not self._is_finite(holding.quantity)
                or holding.quantity < 0
                or not self._is_finite(
                    holding.average_purchase_price
                )
                or holding.average_purchase_price <= 0
            ):
                reasons.append(
                    f"Invalid existing holding: {asset_id}."
                )
                continue

            projected_holdings[asset_id] = float(
                holding.quantity
            )

            if asset_id not in assets:
                reasons.append(
                    f"Market data missing for holding {asset_id}."
                )

        if reasons:
            return {
                "approved": False,
                "reasons": reasons
            }

        # 5. Validate market prices for existing holdings.
        for asset_id in projected_holdings:

            market_price = assets[asset_id].current_price

            if (
                not self._is_finite(market_price)
                or market_price <= 0
            ):
                reasons.append(
                    f"Invalid market price for holding {asset_id}."
                )

        if reasons:
            return {
                "approved": False,
                "reasons": reasons
            }

        # 6. Apply proposals to temporary portfolio values.
        for trade in proposals:

            if trade.client_id != client.client_id:
                reasons.append(
                    f"Trade for {trade.asset_id} belongs to another client."
                )
                continue

            if trade.asset_id not in assets:
                reasons.append(
                    f"Asset data missing for {trade.asset_id}."
                )
                continue

            if trade.action not in ("BUY", "SELL"):
                reasons.append(
                    f"Invalid trade action for {trade.asset_id}."
                )
                continue

            if (
                not self._is_finite(trade.quantity)
                or not self._is_finite(trade.proposed_price)
                or trade.quantity <= 0
                or trade.proposed_price <= 0
            ):
                reasons.append(
                    f"Invalid quantity or price for {trade.asset_id}."
                )
                continue

            market_price = assets[trade.asset_id].current_price

            if (
                not self._is_finite(market_price)
                or market_price <= 0
            ):
                reasons.append(
                    f"Invalid market price for {trade.asset_id}."
                )
                continue

            quantity = float(trade.quantity)
            price = float(trade.proposed_price)

            trade_value = quantity * price

            if (
                not math.isfinite(trade_value)
                or trade_value <= 0
            ):
                reasons.append(
                    f"Invalid trade value for {trade.asset_id}."
                )
                continue

            asset_id = trade.asset_id

            current_quantity = projected_holdings.get(
                asset_id,
                0.0
            )

            if trade.action == "BUY":

                if trade_value > projected_cash:
                    reasons.append(
                        f"Insufficient cash to buy {asset_id}."
                    )
                    continue

                projected_cash -= trade_value

                projected_holdings[asset_id] = (
                    current_quantity + quantity
                )

            else:  # SELL

                if quantity > current_quantity:
                    reasons.append(
                        f"Insufficient holdings to sell {asset_id}."
                    )
                    continue

                projected_cash += trade_value

                remaining_quantity = (
                    current_quantity - quantity
                )

                if remaining_quantity == 0:
                    projected_holdings.pop(asset_id, None)
                else:
                    projected_holdings[asset_id] = remaining_quantity

            if (
                not math.isfinite(projected_cash)
                or projected_cash < 0
            ):
                reasons.append(
                    "Invalid projected cash balance."
                )
                break

            if not math.isfinite(
                projected_holdings.get(asset_id, 0.0)
            ):
                reasons.append(
                    f"Invalid projected quantity for {asset_id}."
                )
                break

        if reasons:
            return {
                "approved": False,
                "reasons": reasons
            }

        # 7. Calculate projected asset values using current market prices.
        projected_asset_values = {}

        for asset_id, quantity in projected_holdings.items():

            market_price = float(
                assets[asset_id].current_price
            )

            asset_value = quantity * market_price

            if (
                not math.isfinite(asset_value)
                or asset_value < 0
            ):
                reasons.append(
                    f"Invalid projected market value for {asset_id}."
                )
                continue

            projected_asset_values[asset_id] = asset_value

        if reasons:
            return {
                "approved": False,
                "reasons": reasons
            }

        total_asset_value = sum(
            projected_asset_values.values()
        )

        total_portfolio_value = (
            projected_cash + total_asset_value
        )

        if (
            not math.isfinite(total_portfolio_value)
            or total_portfolio_value <= 0
        ):
            return {
                "approved": False,
                "reasons": [
                    "Projected portfolio value must be positive and finite."
                ]
            }

        # 8. Check maximum single-asset allocation.
        for asset_id, value in projected_asset_values.items():

            allocation = value / total_portfolio_value

            if allocation > client.max_single_asset_allocation + 1e-9:
                reasons.append(
                    f"{asset_id} exceeds the maximum single-asset allocation."
                )

        # 9. Calculate total equity exposure.
        equity_value = 0.0

        for asset_id, value in projected_asset_values.items():

            asset_type = assets[asset_id].asset_type.lower()

            if asset_type == "equity":
                equity_value += value

        equity_allocation = (
            equity_value / total_portfolio_value
        )

        if (
            equity_allocation
            > client.max_equity_allocation + 1e-9
        ):
            reasons.append(
                "Projected equity allocation exceeds the client's limit."
            )

        # 10. Return the risk evaluation.
        return {
            "approved": len(reasons) == 0,
            "reasons": reasons,
            "projected_cash": round(projected_cash, 2),
            "projected_portfolio_value": round(
                total_portfolio_value,
                2
            ),
            "equity_allocation": round(
                equity_allocation,
                4
            ),
            "asset_allocations": {
                asset_id: round(
                    value / total_portfolio_value,
                    4
                )
                for asset_id, value in projected_asset_values.items()
            }
        }
