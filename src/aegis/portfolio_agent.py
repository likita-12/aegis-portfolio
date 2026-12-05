
import math

from aegis.models import (
    ClientProfile,
    TradeProposal,
    RiskLevel,
    Asset,
)

from aegis.optimization_agent import PortfolioOptimizationAgent

from aegis.config import (
    MAX_SINGLE_ASSET_EXPOSURE,
    MAX_PORTFOLIO_EQUITY,
)


class PortfolioManagementAgent:
    """
    Generates initial and rebalancing trade proposals
    using risk-based allocation and mean-variance optimization.
    """

    REQUIRED_ASSETS = {"A001", "A002", "A003", "A004", "A005"}

    def __init__(self):
        self.optimizer = PortfolioOptimizationAgent()

        self.allocation_templates = {
            RiskLevel.CONSERVATIVE: {
                "A001": 0.10,
                "A002": 0.10,
                "A003": 0.10,
                "A004": 0.10,
                "A005": 0.10,
            },
            RiskLevel.MODERATE: {
                "A001": 0.20,
                "A002": 0.20,
                "A003": 0.20,
                "A004": 0.20,
                "A005": 0.20,
            },
            RiskLevel.AGGRESSIVE: {
                "A001": 0.20,
                "A002": 0.20,
                "A003": 0.20,
                "A004": 0.20,
                "A005": 0.20,
            },
        }

    def _validate_market_report(self, market_report):
        """Validate required market prices."""

        if not isinstance(market_report, dict) or not market_report:
            raise ValueError("Market report cannot be empty")

        missing_assets = self.REQUIRED_ASSETS - set(market_report)

        if missing_assets:
            raise ValueError(
                f"Market report is missing assets: "
                f"{sorted(missing_assets)}"
            )

        for asset_id in self.REQUIRED_ASSETS:

            data = market_report[asset_id]

            if not isinstance(data, dict):
                raise ValueError(
                    f"Invalid market data for {asset_id}"
                )

            if "latest_price" not in data:
                raise ValueError(
                    f"Latest price missing for {asset_id}"
                )

            try:
                price = float(data["latest_price"])
            except (TypeError, ValueError, OverflowError):
                raise ValueError(
                    f"Invalid market price for {asset_id}"
                )

            if not math.isfinite(price) or price <= 0:
                raise ValueError(
                    f"Invalid market price for {asset_id}"
                )

    @staticmethod
    def _prepare_asset_map(assets):

        if isinstance(assets, dict):
            return assets

        return {
            asset.asset_id: asset
            for asset in assets
        }

    def generate_proposals(self, client, market_report):
        """
        Generate initial BUY proposals using allocation templates.
        """

        self._validate_market_report(market_report)

        allocations = self.allocation_templates[client.risk_level]

        proposals = []

        for asset_id, weight in allocations.items():

            weight = min(
                weight,
                client.max_single_asset_allocation,
                MAX_SINGLE_ASSET_EXPOSURE,
            )

            if asset_id == "A001":
                weight = min(
                    weight,
                    client.max_equity_allocation,
                    MAX_PORTFOLIO_EQUITY,
                )

            price = float(
                market_report[asset_id]["latest_price"]
            )

            investment_value = (
                float(client.investment_amount) * weight
            )

            quantity = investment_value / price

            if not math.isfinite(quantity) or quantity <= 0:
                raise ValueError(
                    f"Invalid trade quantity for {asset_id}"
                )

            proposals.append(
                TradeProposal(
                    client_id=client.client_id,
                    asset_id=asset_id,
                    action="BUY",
                    quantity=quantity,
                    proposed_price=price,
                )
            )

        return proposals

    def generate_optimized_proposals(
        self,
        client: ClientProfile,
        returns,
        assets: list[Asset] | dict[str, Asset],
        market_report,
    ):
        """
        Generate initial BUY proposals from optimized allocations.
        """

        self._validate_market_report(market_report)

        optimization_result = self.optimizer.optimize(
            client=client,
            returns=returns,
            assets=assets,
        )

        allocations = optimization_result["allocations"]

        proposals = []

        for asset_id, weight in allocations.items():

            if weight <= 0:
                continue

            if asset_id not in market_report:
                raise ValueError(
                    f"Market price missing for {asset_id}"
                )

            price = float(
                market_report[asset_id]["latest_price"]
            )

            if not math.isfinite(price) or price <= 0:
                raise ValueError(
                    f"Invalid market price for {asset_id}"
                )

            investment_value = (
                float(client.investment_amount) * weight
            )

            quantity = investment_value / price

            if not math.isfinite(quantity) or quantity <= 0:
                continue

            proposals.append(
                TradeProposal(
                    client_id=client.client_id,
                    asset_id=asset_id,
                    action="BUY",
                    quantity=quantity,
                    proposed_price=price,
                )
            )

        return proposals

    def generate_rebalance_proposals(
        self,
        client: ClientProfile,
        portfolio,
        returns,
        assets: list[Asset] | dict[str, Asset],
        market_report,
    ):
        """
        Generate BUY and SELL proposals to reach optimized
        target allocations.

        Small adjustments are ignored unless a trade is required
        to restore an allocation limit.
        """

        self._validate_market_report(market_report)

        asset_map = self._prepare_asset_map(assets)

        optimization_result = self.optimizer.optimize(
            client=client,
            returns=returns,
            assets=asset_map,
        )

        allocations = optimization_result["allocations"]

        max_single_asset = min(
            float(client.max_single_asset_allocation),
            float(MAX_SINGLE_ASSET_EXPOSURE),
        )

        max_equity = min(
            float(client.max_equity_allocation),
            float(MAX_PORTFOLIO_EQUITY),
        )

        current_values = {}
        current_quantities = {}

        total_value = float(portfolio.cash_balance)

        if not math.isfinite(total_value) or total_value < 0:
            raise ValueError("Invalid portfolio cash balance")

        # Calculate current portfolio market value.
        for holding in portfolio.holdings:

            asset_id = holding.asset_id

            if asset_id not in market_report:
                raise ValueError(
                    f"Market price missing for {asset_id}"
                )

            if asset_id not in asset_map:
                raise ValueError(
                    f"Asset information missing for {asset_id}"
                )

            price = float(
                market_report[asset_id]["latest_price"]
            )

            asset_price = float(
                asset_map[asset_id].current_price
            )

            if not math.isclose(
                price,
                asset_price,
                rel_tol=1e-10,
                abs_tol=1e-10,
            ):
                raise ValueError(
                    f"Market price mismatch for {asset_id}"
                )

            quantity = float(holding.quantity)

            if not math.isfinite(quantity) or quantity < 0:
                raise ValueError(
                    f"Invalid holding quantity for {asset_id}"
                )

            current_quantities[asset_id] = (
                current_quantities.get(asset_id, 0.0)
                + quantity
            )

            current_values[asset_id] = (
                current_values.get(asset_id, 0.0)
                + quantity * price
            )

            total_value += quantity * price

        if not math.isfinite(total_value) or total_value <= 0:
            raise ValueError("Portfolio value must be positive")

        # Calculate existing equity exposure.
        equity_value = sum(
            current_values.get(asset_id, 0.0)
            for asset_id in current_values
            if asset_map[asset_id].asset_type.lower() == "equity"
        )

        current_equity_allocation = equity_value / total_value

        equity_limit_breached = (
            current_equity_allocation > max_equity + 1e-9
        )

        proposals = []

        all_asset_ids = (
            set(allocations)
            | set(current_values)
        )

        for asset_id in sorted(all_asset_ids):

            if asset_id not in market_report:
                raise ValueError(
                    f"Market price missing for {asset_id}"
                )

            if asset_id not in asset_map:
                raise ValueError(
                    f"Asset information missing for {asset_id}"
                )

            price = float(
                market_report[asset_id]["latest_price"]
            )

            if not math.isfinite(price) or price <= 0:
                raise ValueError(
                    f"Invalid market price for {asset_id}"
                )

            target_weight = float(
                allocations.get(asset_id, 0.0)
            )

            if (
                not math.isfinite(target_weight)
                or target_weight < 0
            ):
                raise ValueError(
                    f"Invalid target allocation for {asset_id}"
                )

            target_value = total_value * target_weight

            current_value = current_values.get(
                asset_id,
                0.0,
            )

            current_quantity = current_quantities.get(
                asset_id,
                0.0,
            )

            difference = target_value - current_value

            current_allocation = current_value / total_value

            single_limit_breached = (
                current_allocation > max_single_asset + 1e-9
            )

            is_equity = (
                asset_map[asset_id].asset_type.lower() == "equity"
            )

            must_reduce_exposure = (
                difference < 0
                and (
                    single_limit_breached
                    or (
                        is_equity
                        and equity_limit_breached
                    )
                )
            )

            tolerance = max(
                1.0,
                total_value * 0.0001,
            )

            # Do not ignore a small adjustment when an exposure
            # limit has already been exceeded.
            if (
                abs(difference) <= tolerance
                and not must_reduce_exposure
            ):
                continue

            if difference > 0:
                action = "BUY"
                quantity = difference / price

            else:
                action = "SELL"

                quantity = abs(difference) / price

                # Prevent floating-point precision from creating
                # a SELL quantity above available holdings.
                quantity = min(
                    quantity,
                    current_quantity,
                )

            if not math.isfinite(quantity) or quantity <= 0:
                continue

            proposals.append(
                TradeProposal(
                    client_id=client.client_id,
                    asset_id=asset_id,
                    action=action,
                    quantity=quantity,
                    proposed_price=price,
                )
            )

        # Sell first to release cash before BUY orders.
        proposals.sort(
            key=lambda proposal: (
                0 if proposal.action == "SELL" else 1,
                proposal.asset_id,
            )
        )

        return proposals
