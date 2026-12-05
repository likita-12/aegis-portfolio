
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
    2. Valid trade actions and assets
    3. Valid financial values
    4. Available cash and holdings
    5. Global single-asset exposure limit
    6. Global equity exposure limit
    7. Client-specific allocation limits

    This agent never executes trades or modifies portfolios.
    """

    @staticmethod
    def _is_finite(value):
        try:
            return math.isfinite(float(value))
        except (TypeError, ValueError, OverflowError):
            return False

    def evaluate_compliance(
        self,
        client: ClientProfile,
        portfolio: Portfolio,
        proposals: list[TradeProposal],
        assets: dict[str, Asset]
    ) -> dict:

        reasons = []

        # 1. Verify ownership.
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
            not self._is_finite(portfolio.cash_balance)
            or portfolio.cash_balance < 0
        ):
            return {
                "approved": False,
                "reasons": ["Invalid portfolio cash balance."]
            }

        # 3. Validate global and client policy limits.
        policy_limits = [
            ("Global equity limit", MAX_PORTFOLIO_EQUITY),
            ("Global single-asset limit", MAX_SINGLE_ASSET_EXPOSURE),
            ("Client equity limit", client.max_equity_allocation),
            (
                "Client single-asset limit",
                client.max_single_asset_allocation
            )
        ]

        for label, limit in policy_limits:
            if (
                not self._is_finite(limit)
                or not 0 <= limit <= 1
            ):
                reasons.append(f"Invalid {label}.")

        if reasons:
            return {
                "approved": False,
                "reasons": reasons
            }

        max_single_asset = min(
            float(client.max_single_asset_allocation),
            float(MAX_SINGLE_ASSET_EXPOSURE)
        )

        max_equity = min(
            float(client.max_equity_allocation),
            float(MAX_PORTFOLIO_EQUITY)
        )

        # 4. Validate existing holdings.
        projected_holdings = {}

        for holding in portfolio.holdings:

            asset_id = holding.asset_id

            if asset_id in projected_holdings:
                reasons.append(
                    f"Duplicate holding detected: {asset_id}."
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

            if asset_id not in assets:
                reasons.append(
                    f"Missing asset data for holding {asset_id}."
                )
                continue

            asset = assets[asset_id]

            if (
                not self._is_finite(asset.current_price)
                or asset.current_price <= 0
            ):
                reasons.append(
                    f"Invalid market price for holding {asset_id}."
                )
                continue

            if (
                not isinstance(asset.asset_type, str)
                or not asset.asset_type.strip()
            ):
                reasons.append(
                    f"Invalid asset type for holding {asset_id}."
                )
                continue

            projected_holdings[asset_id] = float(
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
                not self._is_finite(trade.quantity)
                or not self._is_finite(trade.proposed_price)
                or trade.quantity <= 0
                or trade.proposed_price <= 0
            ):
                reasons.append(
                    f"Trade {index} has invalid quantity or price."
                )
                continue

            asset = assets[trade.asset_id]

            if (
                not self._is_finite(asset.current_price)
                or asset.current_price <= 0
            ):
                reasons.append(
                    f"Invalid market price for {trade.asset_id}."
                )
                continue

            if (
                not isinstance(asset.asset_type, str)
                or not asset.asset_type.strip()
            ):
                reasons.append(
                    f"Invalid asset type for {trade.asset_id}."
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
                        f"Insufficient cash for {asset_id}."
                    )
                    continue

                projected_cash -= trade_value

                projected_holdings[asset_id] = (
                    current_quantity + quantity
                )

            else:  # SELL

                if quantity > current_quantity:
                    reasons.append(
                        f"Insufficient holdings for {asset_id}."
                    )
                    continue

                projected_cash += trade_value

                remaining_quantity = (
                    current_quantity - quantity
                )

                if remaining_quantity == 0:
                    projected_holdings.pop(asset_id, None)
                else:
                    projected_holdings[asset_id] = (
                        remaining_quantity
                    )

            if (
                not math.isfinite(projected_cash)
                or projected_cash < 0
            ):
                reasons.append(
                    "Projected cash balance is invalid."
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

        # 6. Calculate projected market values.
        asset_values = {}

        for asset_id, quantity in projected_holdings.items():

            market_price = float(
                assets[asset_id].current_price
            )

            market_value = quantity * market_price

            if (
                not math.isfinite(market_value)
                or market_value < 0
            ):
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

        total_asset_value = sum(asset_values.values())

        total_value = projected_cash + total_asset_value

        if (
            not math.isfinite(total_value)
            or total_value <= 0
        ):
            return {
                "approved": False,
                "reasons": [
                    "Projected portfolio value must be positive and finite."
                ]
            }

        # 7. Check single-asset exposure.
        for asset_id, value in asset_values.items():

            allocation = value / total_value

            if allocation > max_single_asset + 1e-9:
                reasons.append(
                    f"{asset_id} exceeds the permitted "
                    f"single-asset exposure."
                )

        # 8. Check total equity exposure.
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

        # 9. Return compliance evaluation.
        return {
            "approved": len(reasons) == 0,
            "reasons": reasons,
            "projected_cash": round(projected_cash, 2),
            "projected_portfolio_value": round(total_value, 2),
            "equity_allocation": round(equity_allocation, 4),
            "asset_allocations": {
                asset_id: round(
                    value / total_value,
                    4
                )
                for asset_id, value in asset_values.items()
            }
        }
