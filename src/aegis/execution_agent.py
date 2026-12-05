
import math
from aegis.models import Portfolio, PortfolioHolding, TradeProposal, Asset


class TradeExecutionAgent:
    """
    Executes simulated trades after risk and compliance approval.

    Features:
    - BUY and SELL execution
    - Cash and holdings updates
    - All-or-nothing batch execution
    - Duplicate trade prevention
    - Invalid financial value protection
    - No real financial transactions

    The original portfolio is never modified.
    """

    def __init__(self):
        # Tracks previously executed proposals during this process.
        self.executed_trades = set()

    @staticmethod
    def _trade_key(trade):
        """
        Creates a fingerprint for duplicate detection.

        A permanent trade_id will be added in a later stage.
        """
        return (
            trade.client_id,
            trade.asset_id,
            trade.action,
            float(trade.quantity),
            float(trade.proposed_price)
        )

    def execute_trades(
        self,
        portfolio: Portfolio,
        proposals: list[TradeProposal],
        assets: dict[str, Asset],
        risk_approved: bool,
        compliance_approved: bool
    ) -> dict:

        # Gate 1: Risk approval.
        if not risk_approved:
            return {
                "success": False,
                "status": "REJECTED",
                "reason": "Risk approval not granted.",
                "executed_trades": [],
                "portfolio": portfolio
            }

        # Gate 2: Compliance approval.
        if not compliance_approved:
            return {
                "success": False,
                "status": "REJECTED",
                "reason": "Compliance approval not granted.",
                "executed_trades": [],
                "portfolio": portfolio
            }

        if not proposals:
            return {
                "success": False,
                "status": "REJECTED",
                "reason": "No trade proposals provided.",
                "executed_trades": [],
                "portfolio": portfolio
            }

        # Validate portfolio cash.
        if (
            not math.isfinite(portfolio.cash_balance)
            or portfolio.cash_balance < 0
        ):
            return {
                "success": False,
                "status": "REJECTED",
                "reason": "Invalid portfolio cash balance.",
                "executed_trades": [],
                "portfolio": portfolio
            }

        # Work on temporary copies.
        # Original portfolio remains unchanged until success.
        projected_cash = float(portfolio.cash_balance)

        projected_holdings = {}

        for holding in portfolio.holdings:

            if holding.asset_id in projected_holdings:
                return {
                    "success": False,
                    "status": "REJECTED",
                    "reason": (
                        f"Duplicate existing holding: {holding.asset_id}"
                    ),
                    "executed_trades": [],
                    "portfolio": portfolio
                }

            if (
                not math.isfinite(holding.quantity)
                or holding.quantity < 0
                or not math.isfinite(holding.average_purchase_price)
                or holding.average_purchase_price <= 0
            ):
                return {
                    "success": False,
                    "status": "REJECTED",
                    "reason": (
                        f"Invalid existing holding: {holding.asset_id}"
                    ),
                    "executed_trades": [],
                    "portfolio": portfolio
                }

            projected_holdings[holding.asset_id] = {
                "quantity": float(holding.quantity),
                "average_price": float(
                    holding.average_purchase_price
                )
            }

        # Validate the entire batch before committing anything.
        batch_keys = set()
        execution_records = []

        for index, trade in enumerate(proposals, start=1):

            try:
                key = self._trade_key(trade)
            except (TypeError, ValueError, OverflowError):
                return {
                    "success": False,
                    "status": "REJECTED",
                    "reason": f"Invalid trade at position {index}.",
                    "executed_trades": [],
                    "portfolio": portfolio
                }

            if key in batch_keys or key in self.executed_trades:
                return {
                    "success": False,
                    "status": "REJECTED",
                    "reason": (
                        f"Duplicate trade detected: {trade.asset_id}"
                    ),
                    "executed_trades": [],
                    "portfolio": portfolio
                }

            batch_keys.add(key)

            if trade.client_id != portfolio.client_id:
                return {
                    "success": False,
                    "status": "REJECTED",
                    "reason": (
                        f"Trade belongs to another client: "
                        f"{trade.client_id}"
                    ),
                    "executed_trades": [],
                    "portfolio": portfolio
                }

            if trade.action not in ("BUY", "SELL"):
                return {
                    "success": False,
                    "status": "REJECTED",
                    "reason": (
                        f"Invalid trade action: {trade.action}"
                    ),
                    "executed_trades": [],
                    "portfolio": portfolio
                }

            if (
                not math.isfinite(trade.quantity)
                or not math.isfinite(trade.proposed_price)
                or trade.quantity <= 0
                or trade.proposed_price <= 0
            ):
                return {
                    "success": False,
                    "status": "REJECTED",
                    "reason": "Invalid trade quantity or price.",
                    "executed_trades": [],
                    "portfolio": portfolio
                }

            if trade.asset_id not in assets:
                return {
                    "success": False,
                    "status": "REJECTED",
                    "reason:": (
                        f"Missing market data: {trade.asset_id}"
                    ),
                    "executed_trades": [],
                    "portfolio": portfolio
                }

            # Check market asset data.
            market_asset = assets[trade.asset_id]

            if (
                not math.isfinite(market_asset.current_price)
                or market_asset.current_price <= 0
            ):
                return {
                    "success": False,
                    "status": "REJECTED",
                    "reason": "Invalid market asset price.",
                    "executed_trades": [],
                    "portfolio": portfolio
                }

            quantity = float(trade.quantity)
            price = float(trade.proposed_price)
            trade_value = quantity * price

            if not math.isfinite(trade_value) or trade_value <= 0:
                return {
                    "success": False,
                    "status": "REJECTED",
                    "reason": "Invalid trade value.",
                    "executed_trades": [],
                    "portfolio": portfolio
                }

            holding = projected_holdings.get(
                trade.asset_id,
                {
                    "quantity": 0.0,
                    "average_price": price
                }
            )

            current_quantity = holding["quantity"]

            if trade.action == "BUY":

                if trade_value > projected_cash:
                    return {
                        "success": False,
                        "status": "REJECTED",
                        "reason": (
                            f"Insufficient cash for {trade.asset_id}."
                        ),
                        "executed_trades": [],
                        "portfolio": portfolio
                    }

                new_quantity = current_quantity + quantity

                if not math.isfinite(new_quantity):
                    return {
                        "success": False,
                        "status": "REJECTED",
                        "reason": "Invalid resulting holding quantity.",
                        "executed_trades": [],
                        "portfolio": portfolio
                    }

                # Calculate weighted average purchase price.
                old_cost = (
                    current_quantity * holding["average_price"]
                )

                new_cost = old_cost + trade_value

                if not math.isfinite(new_cost):
                    return {
                        "success": False,
                        "status": "REJECTED",
                        "reason": "Invalid holding cost.",
                        "executed_trades": [],
                        "portfolio": portfolio
                    }

                average_price = new_cost / new_quantity

                projected_cash -= trade_value

                projected_holdings[trade.asset_id] = {
                    "quantity": new_quantity,
                    "average_price": average_price
                }

            else:  # SELL

                if quantity > current_quantity:
                    return {
                        "success": False,
                        "status": "REJECTED",
                        "reason": (
                            f"Insufficient holdings for {trade.asset_id}."
                        ),
                        "executed_trades": [],
                        "portfolio": portfolio
                    }

                projected_cash += trade_value

                remaining_quantity = current_quantity - quantity

                if remaining_quantity == 0:
                    projected_holdings.pop(trade.asset_id)
                else:
                    projected_holdings[trade.asset_id] = {
                        "quantity": remaining_quantity,
                        "average_price": holding["average_price"]
                    }

            if not math.isfinite(projected_cash):
                return {
                    "success": False,
                    "status": "REJECTED",
                    "reason:": "Invalid resulting cash balance.",
                    "executed_trades": [],
                    "portfolio": portfolio
                }

            execution_records.append({
                "trade_index": index,
                "client_id": trade.client_id,
                "asset_id": trade.asset_id,
                "action": trade.action,
                "quantity": quantity,
                "proposed_price": price,
                "execution_price": price,
                "trade_value": trade_value,
                "status": "EXECUTED"
            })

        # Construct a completely new validated portfolio.
        # Nothing has changed in the original portfolio yet.
        try:
            updated_holdings = [
                PortfolioHolding(
                    asset_id=asset_id,
                    quantity=values["quantity"],
                    average_purchase_price=values["average_price"]
                )
                for asset_id, values in projected_holdings.items()
                if values["quantity"] > 0
            ]

            updated_portfolio = Portfolio(
                client_id=portfolio.client_id,
                cash_balance=projected_cash,
                holdings=updated_holdings
            )

        except Exception as error:
            return {
                "success": False,
                "status": "REJECTED",
                "reason": f"Portfolio validation failed: {error}",
                "executed_trades": [],
                "portfolio": portfolio
            }

        # Commit duplicate fingerprints only after full success.
        self.executed_trades.update(batch_keys)

        return {
            "success": True,
            "status": "EXECUTED",
            "reason": None,
            "executed_trades": execution_records,
            "portfolio": updated_portfolio
        }
