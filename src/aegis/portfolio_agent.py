
from aegis.models import ClientProfile, TradeProposal, RiskLevel


class PortfolioManagementAgent:
    """
    Creates proposed trades using client risk limits.

    This agent only proposes trades.
    It does not execute them.
    """

    def __init__(self):
        # Each value represents the fraction of client capital
        # allocated to each asset.
        #
        # Asset order:
        # A001 = Equity
        # A002 = Bonds
        # A003 = Gold
        # A004 = Real Estate
        # A005 = Money Market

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

        if not market_report:
            raise ValueError("Market report cannot be empty")

        allocations = self.allocation_templates[client.risk_level]

        proposals = []

        for asset_id, allocation in allocations.items():

            if asset_id not in market_report:
                raise ValueError(
                    f"Market data missing for asset {asset_id}"
                )

            current_price = market_report[asset_id]["latest_price"]

            if current_price <= 0:
                raise ValueError(
                    f"Invalid price for asset {asset_id}"
                )

            # Check individual asset allocation limit.
            if allocation > client.max_single_asset_allocation:
                raise ValueError(
                    f"Allocation limit exceeded for {asset_id}"
                )

            # Check equity allocation limit.
            if asset_id == "A001":
                if allocation > client.max_equity_allocation:
                    raise ValueError(
                        "Equity allocation limit exceeded"
                    )

            investment_value = (
                client.investment_amount * allocation
            )

            quantity = investment_value / current_price

            proposal = TradeProposal(
                client_id=client.client_id,
                asset_id=asset_id,
                action="BUY",
                quantity=quantity,
                proposed_price=current_price
            )

            proposals.append(proposal)

        return proposals
