
from aegis.models import ClientProfile, TradeProposal, RiskLevel


class PortfolioManagementAgent:
    """
    Generates proposed BUY trades based on client risk profiles
    and investment allocation limits.

    This agent proposes trades but does not execute them.
    """

    def __init__(self):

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

        # 1. Validate market report
        if not isinstance(market_report, dict) or not market_report:
            raise ValueError("Market report cannot be empty")

        allocations = self.allocation_templates.get(
            client.risk_level
        )

        if allocations is None:
            raise ValueError("Invalid client risk level")

        proposals = []

        # 2. Calculate effective allocations
        for asset_id, template_allocation in allocations.items():

            # 3. Validate asset data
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
                or current_price <= 0
            ):
                raise ValueError(
                    f"Invalid price for {asset_id}"
                )

            # 4. Apply single asset allocation limit
            allocation = min(
                template_allocation,
                client.max_single_asset_allocation
            )

            # 5. Apply equity allocation limit
            if asset_id == "A001":
                allocation = min(
                    allocation,
                    client.max_equity_allocation
                )

            # 6. Calculate investment value
            investment_value = (
                client.investment_amount * allocation
            )

            # 7. Calculate quantity
            quantity = investment_value / current_price

            if quantity <= 0:
                raise ValueError(
                    f"Invalid quantity for {asset_id}"
                )

            # 8. Create trade proposal
            proposal = TradeProposal(
                client_id=client.client_id,
                asset_id=asset_id,
                action="BUY",
                quantity=quantity,
                proposed_price=current_price
            )

            proposals.append(proposal)

        return proposals
