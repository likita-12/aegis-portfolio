
import math

from aegis.models import (
    ClientProfile,
    Portfolio,
    TradeProposal,
    Asset
)

from aegis.config import (
    MAX_PORTFOLIO_EQUITY,
    MAX_SINGLE_ASSET_EXPOSURE
)


class ComplianceAgent:
    """
    Independently checks whether proposed trades follow
    client and system-wide investment policies.

    Checks:
    1. Client and portfolio ownership
    2. Valid trade actions
    3. Valid assets and market prices
    4. Finite and positive financial values
    5. Global single-asset exposure limit
    6. Global equity exposure limit
    7. Client-specific allocation limits

    This agent does not execute trades or modify portfolios.
    """

    def evaluate_compliance(
        self,
        client: ClientProfile,
        portfolio: Portfolio,
        proposals: list[TradeProposal],
        assets: dict[str, Asset]
    ) -> dict:

        reasons = []

        # 1. Validate client and portfolio ownership.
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

        # 2. Validate portfolio cash.
        if (
            not math.isfinite(portfolio.cash_balance)
            or portfolio.cash_balance < 0
        ):
            return {
                "approved": False,
                "reasons": ["Invalid portfolio cash balance."]
            }

        # 3. Validate configured policy limits.
        if (
            not math.isfinite(MAX_PORTFOLIO_EQUITY)
            or not 0 <= MAX_PORTFOLIO_EQUITY <= 1
        ):
            return {
                "approved": False,
                "reasons": ["Invalid global equity policy limit."]
            }

        if (
            not math.isfinite(MAX_SINGLE_ASSET_EXPOSURE)
            or not 0 <= MAX_SINGLE_ASSET_EXPOSURE <= 1
        ):
            return {
                "approved": False,
                "reasons": ["Invalid global asset exposure limit."]
            }

        # 4. Copy existing holdings.
        projected_holdings = {}

        for holding in portfolio.holdings:

            if holding.asset_id in projected_holdings:
                reasons.append(
                    f"Duplicate holding detected: {holding.asset_id}."
                )
                continue

            if (
                not math.isfinite(holding.quantity)
                or holding.quantity < 0
                or not math.isfinite(holding.average_purchase_price)
                or holding.average_purchase_price <= 0
            ):
                reasons.append(
                    f"Invalid existing holding: {holding.asset_id}."
                )
                continue

            if holding.asset_id not in assets:
                reasons.append(
                    f"Missing asset data for holding {holding.asset_id}."
                )
                continue

            projected_holdings[holding.asset_id] = float(
                holding.quantity
            )

        if reasons:
            return {
                "approved": False,
                "reasons": reasons
            }

        projected_cash = float(portfolio.cash_balance)

        # 5. Apply proposed trades to temporary values.
        for index, trade in enumerate(proposals, start=1):

            if trade.client_id != client.client_id:
                reasons.append(
                    f"Trade {index} belongs to another client."
                )
                continue

            if trade.action not in ("BUY", "SELL"):
                reasons.append(
                    f"Trade {index} has an invalid action."
                )
                continue

            if trade.asset_id not in assets:
                reasons.append(
                    f"Missing asset data for {trade.asset_id}."
                )
                continue

            if (
                not math.isfinite(trade.quantity)
                or not math.isfinite(trade.proposed_price)
                or trade.quantity <= 0
                or trade.proposed_price <= 0
            ):
                reasons.append(
                    f"Trade {index} has invalid quantity or price."
                )
                continue

            asset = assets[trade.asset_id]

            if (
                not math.isfinite(asset.current_price)
                or asset.current_price <= 0
            ):
                reasons.append(
                    f"Invalid market price for {trade.asset_id}."
                )
                continue

            if not isinstance(asset.asset_type, str):
                reasons.append(
                    f"Invalid asset type for {trade.asset_id}."
                )
                continue

            trade_value = (
                float(trade.quantity) *
                float(trade.proposed_price)
            )

            if not math.isfinite(trade_value) or trade_value <= 0:
                reasons.append(
                    f"Invalid trade value for {trade.asset_id}."
                )
                continue

            current_quantity = projected_holdings.get(
                trade.asset_id, 0.0
            )

            if trade.action == "BUY":

                if trade_value > projected_cash:
                    reasons.append(
                        f"Insufficient cash for {trade.asset_id}."
                    )
                    continue

                projected_cash -= trade_value

                projected_holdings[trade.asset_id] = (
                    current_quantity + float(trade.quantity)
                )

            else:  # SELL

                if trade.quantity > current_quantity:
                    reasons.append(
                        f"Insufficient holdings for {trade.asset_id}."
                    )
                    continue

                projected_cash += trade_value

                remaining_quantity = (
                    current_quantity - float(trade.quantity)
                )

                if remaining_quantity == 0:
                    projected_holdings.pop(trade.asset_id, None)
                else:
                    projected_holdings[trade.asset_id] = (
                        remaining_quantity
                    )

            if not math.isfinite(projected_cash):
                reasons.append(
                    "Projected cash balance is invalid."
                )
                break

        if reasons:
            return {
                "approved": False,
                "reasons": reasons
            }

        # 6. Calculate projected market value.
        asset_values = {}

        for asset_id, quantity in projected_holdings.items():

            market_value = (
                quantity * assets[asset_id].current_price
            )

            if not math.isfinite(market_value) or market_value < 0:
                reasons.append(
                    f"Invalid projected value for {asset_id}."
                )
                continue

            asset_values[asset_id] = market_value

        if reasons:
            return {
                "approved": False,
                "reasons": reasons
            }

        total_value = projected_cash + sum(asset_values.values())

        if not math.isfinite(total_value) or total_value <= 0:
            return {
                "approved": False,
                "reasons": [
                    "Projected portfolio value must be positive."
                ]
            }

        # 7. Apply the stricter of client and global limits.
        max_single_asset = min(
            client.max_single_asset_allocation,
            MAX_SINGLE_ASSET_EXPOSURE
        )

        max_equity = min(
            client.max_equity_allocation,
            MAX_PORTFOLIO_EQUITY
        )

        # Check single-asset exposure.
        for asset_id, value in asset_values.items():

            allocation = value / total_value

            if allocation > max_single_asset + 1e-9:
                reasons.append(
                    f"{asset_id} exceeds the permitted "
                    f"single-asset exposure."
                )

        # Check total equity exposure.
        equity_value = sum(
            value
            for asset_id, value in asset_values.items()
            if assets[asset_id].asset_type.lower() == "equity"
        )

        equity_allocation = equity_value / total_value

        if equity_allocation > max_equity + 1e-9:
            reasons.append(
                "Equity exposure exceeds the permitted global "
                "or client limit."
            )

        return {
            "approved": len(reasons) == 0,
            "reasons": reasons,
            "projected_cash": round(projected_cash, 2),
            "projected_portfolio_value": round(total_value, 2),
            "equity_allocation": round(equity_allocation, 4),
            "asset_allocations": {
                asset_id: round(value / total_value, 4)
                for asset_id, value in asset_values.items()
            }
        }
