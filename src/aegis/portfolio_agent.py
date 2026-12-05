
import math

from aegis.models import (
    ClientProfile,
    TradeProposal,
    RiskLevel,
    Asset
)

from aegis.optimization_agent import PortfolioOptimizationAgent


class PortfolioManagementAgent:
    """
    Generates BUY trade proposals using either predefined
    allocations or optimized portfolio weights.

    This agent proposes trades but does not execute them.
    """

    def __init__(self, optimizer=None):

        self.optimizer = (
            optimizer if optimizer is not None
            else PortfolioOptimizationAgent()
        )

        self.allocation_templates = {
            RiskLevel.CONSERVATIVE: {
                "A001": 0.10,
                "A002": 0.10,
                "A003": 0.10,
                "A004": 0.10,
                "A005": 0.10
            },

            RiskLevel.MODERATE: {
                "A001": 0.20,
                "A002": 0.20,
                "A003": 0.20,
                "A004": 0.20,
                "A005": 0.20
            },

            RiskLevel.AGGRESSIVE: {
                "A001": 0.25,
                "A002": 0.25,
                "A003": 0.20,
                "A004": 0.15,
                "A005": 0.15
            }
        }

    def generate_proposals(
        self,
        client: ClientProfile,
        market_report: dict
    ) -> list[TradeProposal]:

        if not isinstance(market_report, dict) or not market_report:
            raise ValueError("Market report cannot be empty")

        allocations = self.allocation_templates.get(
            client.risk_level
        )

        if allocations is None:
            raise ValueError("Invalid client risk level")

        proposals = []

        for asset_id, template_allocation in allocations.items():

            if asset_id not in market_report:
                raise ValueError(
                    f"Market data missing for {asset_id}"
                )

            asset_data = market_report[asset_id]

            if not isinstance(asset_data, dict):
                raise ValueError(
                    f"Invalid market data for {asset_id}"
                )

            if "latest_price" not in asset_data:
                raise ValueError(
                    f"Latest price missing for {asset_id}"
                )

            current_price = asset_data["latest_price"]

            if (
                isinstance(current_price, bool)
                or not isinstance(current_price, (int, float))
                or not math.isfinite(current_price)
                or current_price <= 0
            ):
                raise ValueError(
                    f"Invalid price for {asset_id}"
                )

            allocation = min(
                template_allocation,
                client.max_single_asset_allocation
            )

            if asset_id == "A001":
                allocation = min(
                    allocation,
                    client.max_equity_allocation
                )

            investment_value = (
                client.investment_amount * allocation
            )

            quantity = investment_value / current_price

            if quantity <= 0:
                raise ValueError(
                    f"Invalid quantity for {asset_id}"
                )

            proposals.append(
                TradeProposal(
                    client_id=client.client_id,
                    asset_id=asset_id,
                    action="BUY",
                    quantity=quantity,
                    proposed_price=current_price
                )
            )

        return proposals

    def generate_optimized_proposals(
        self,
        client: ClientProfile,
        returns,
        assets: list[Asset] | dict[str, Asset],
        market_report: dict
    ) -> list[TradeProposal]:
        """
        Converts optimized portfolio weights into BUY proposals.

        Parameters:
            client: Client investment profile.
            returns: Historical asset returns DataFrame.
            assets: Asset objects used by the optimizer.
            market_report: Current market prices by asset ID.

        Returns:
            List of optimized BUY trade proposals.
        """

        if not isinstance(market_report, dict) or not market_report:
            raise ValueError("Market report cannot be empty")

        # Run portfolio optimization.
        optimization_result = self.optimizer.optimize(
            client=client,
            returns=returns,
            assets=assets
        )

        allocations = optimization_result["allocations"]

        if not allocations:
            raise ValueError("Optimizer returned no allocations")

        proposals = []

        for asset_id, weight in allocations.items():

            if (
                not isinstance(weight, (int, float))
                or isinstance(weight, bool)
                or not math.isfinite(weight)
                or weight < 0
            ):
                raise ValueError(
                    f"Invalid optimized allocation for {asset_id}"
                )

            # No trade is needed for zero allocation.
            if weight <= 1e-12:
                continue

            if asset_id not in market_report:
                raise ValueError(
                    f"Market data missing for {asset_id}"
                )

            asset_data = market_report[asset_id]

            if not isinstance(asset_data, dict):
                raise ValueError(
                    f"Invalid market data for {asset_id}"
                )

            if "latest_price" not in asset_data:
                raise ValueError(
                    f"Latest price missing for {asset_id}"
                )

            current_price = asset_data["latest_price"]

            if (
                isinstance(current_price, bool)
                or not isinstance(current_price, (int, float))
                or not math.isfinite(current_price)
                or current_price <= 0
            ):
                raise ValueError(
                    f"Invalid market price for {asset_id}"
                )

            # Convert optimized weight into investment value.
            investment_value = (
                client.investment_amount * weight
            )

            # Convert investment value into asset quantity.
            quantity = investment_value / current_price

            if not math.isfinite(quantity) or quantity <= 0:
                raise ValueError(
                    f"Invalid trade quantity for {asset_id}"
                )

            proposal = TradeProposal(
                client_id=client.client_id,
                asset_id=asset_id,
                action="BUY",
                quantity=quantity,
                proposed_price=current_price
            )

            proposals.append(proposal)

        return proposals
