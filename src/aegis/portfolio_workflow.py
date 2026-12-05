
from aegis.models import ClientProfile, Portfolio, Asset

from aegis.portfolio_agent import PortfolioManagementAgent
from aegis.risk_agent import RiskManagementAgent


class PortfolioWorkflow:
    """
    Coordinates portfolio optimization and risk validation.

    Workflow:
    1. Generate optimized trade proposals.
    2. Validate proposals using the Risk Management Agent.
    3. Return the proposals and risk decision.

    This workflow does not execute trades.
    """

    def __init__(self, portfolio_agent=None, risk_agent=None):

        self.portfolio_agent = (
            portfolio_agent
            if portfolio_agent is not None
            else PortfolioManagementAgent()
        )

        self.risk_agent = (
            risk_agent
            if risk_agent is not None
            else RiskManagementAgent()
        )

    def run(
        self,
        client: ClientProfile,
        portfolio: Portfolio,
        returns,
        assets: list[Asset] | dict[str, Asset],
        market_report: dict
    ) -> dict:

        # Convert asset list into a dictionary if necessary.
        if isinstance(assets, dict):
            asset_map = assets
        else:
            asset_map = {
                asset.asset_id: asset
                for asset in assets
            }

        # Step 1: Generate optimized trade proposals.
        proposals = (
            self.portfolio_agent.generate_optimized_proposals(
                client=client,
                returns=returns,
                assets=asset_map,
                market_report=market_report
            )
        )

        # Step 2: Validate proposals using Risk Management Agent.
        risk_result = self.risk_agent.evaluate_proposals(
            client=client,
            portfolio=portfolio,
            proposals=proposals,
            assets=asset_map
        )

        # Step 3: Return the complete decision.
        return {
            "client_id": client.client_id,
            "proposals": proposals,
            "risk_evaluation": risk_result,
            "approved": risk_result["approved"]
        }
