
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
    1. Client ownership
    2. Valid trade actions and quantities
    3. Available cash for BUY orders
    4. Available holdings for SELL orders
    5. Maximum single-asset allocation
    6. Maximum equity allocation

    This agent does not execute trades or modify the portfolio.
    """

    def evaluate_proposals(
        self,
        client: ClientProfile,
        portfolio: Portfolio,
        proposals: list[TradeProposal],
        assets: dict[str, Asset]
    ) -> dict:

        reasons = []

        # Check whether the portfolio belongs to the client.
        if portfolio.client_id != client.client_id:
            return {
                "approved": False,
                "reasons": ["Portfolio does not belong to the client."]
            }

        if not proposals:
            return {
                "approved": False,
                "reasons": ["No trade proposals provided."]
            }

        # Copy existing holdings so the original portfolio
        # is never modified.
        projected_holdings = {
            holding.asset_id: holding.quantity
            for holding in portfolio.holdings
        }

        projected_cash = portfolio.cash_balance

        # Validate existing holdings and calculate their value.
        for asset_id, quantity in projected_holdings.items():
            if asset_id not in assets:
                reasons.append(
                    f"Market data missing for holding {asset_id}."
                )

        if reasons:
            return {"approved": False, "reasons": reasons}

        # Apply proposed trades to the projected portfolio.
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

            if trade.quantity <= 0 or trade.proposed_price <= 0:
                reasons.append(
                    f"Invalid quantity or price for {trade.asset_id}."
                )
                continue

            asset_id = trade.asset_id
            trade_value = trade.quantity * trade.proposed_price

            current_quantity = projected_holdings.get(asset_id, 0)

            if trade.action == "BUY":

                if trade_value > projected_cash:
                    reasons.append(
                        f"Insufficient cash to buy {asset_id}."
                    )
                    continue

                projected_cash -= trade_value
                projected_holdings[asset_id] = (
                    current_quantity + trade.quantity
                )

            else:  # SELL

                if trade.quantity > current_quantity:
                    reasons.append(
                        f"Insufficient holdings to sell {asset_id}."
                    )
                    continue

                projected_cash += trade_value
                projected_holdings[asset_id] = (
                    current_quantity - trade.quantity
                )

        if reasons:
            return {"approved": False, "reasons": reasons}

        # Calculate projected portfolio value using current market prices.
        projected_asset_values = {}

        for asset_id, quantity in projected_holdings.items():
            market_price = assets[asset_id].current_price

            projected_asset_values[asset_id] = (
                quantity * market_price
            )

        total_portfolio_value = (
            projected_cash + sum(projected_asset_values.values())
        )

        if total_portfolio_value <= 0:
            return {
                "approved": False,
                "reasons": ["Projected portfolio value must be positive."]
            }

        # Check individual asset allocation limits.
        for asset_id, value in projected_asset_values.items():

            allocation = value / total_portfolio_value

            if allocation > client.max_single_asset_allocation:
                reasons.append(
                    f"{asset_id} exceeds the maximum single-asset allocation."
                )

        # Calculate total equity exposure.
        equity_value = 0

        for asset_id, value in projected_asset_values.items():

            asset_type = assets[asset_id].asset_type.lower()

            if asset_type == "equity":
                equity_value += value

        equity_allocation = equity_value / total_portfolio_value

        if equity_allocation > client.max_equity_allocation:
            reasons.append(
                "Projected equity allocation exceeds the client's limit."
            )

        return {
            "approved": len(reasons) == 0,
            "reasons": reasons,
            "projected_cash": round(projected_cash, 2),
            "projected_portfolio_value": round(
                total_portfolio_value, 2
            ),
            "equity_allocation": round(equity_allocation, 4),
            "asset_allocations": {
                asset_id: round(
                    value / total_portfolio_value, 4
                )
                for asset_id, value in projected_asset_values.items()
            }
        }
