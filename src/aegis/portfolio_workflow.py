
from aegis.models import ClientProfile, Portfolio, Asset

from aegis.portfolio_agent import PortfolioManagementAgent
from aegis.risk_agent import RiskManagementAgent
from aegis.compliance_agent import ComplianceAgent
from aegis.execution_agent import TradeExecutionAgent


class PortfolioWorkflow:
    """
    Coordinates initial portfolio allocation and monthly rebalancing.

    Workflow:
    1. Generate initial or rebalancing trade proposals.
    2. Validate proposals using the Risk Management Agent.
    3. Validate proposals using the Compliance Agent.
    4. Execute trades only when both checks approve.

    The original portfolio is never modified.
    """

    def __init__(
        self,
        portfolio_agent=None,
        risk_agent=None,
        compliance_agent=None,
        execution_agent=None,
    ):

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

        self.compliance_agent = (
            compliance_agent
            if compliance_agent is not None
            else ComplianceAgent()
        )

        self.execution_agent = (
            execution_agent
            if execution_agent is not None
            else TradeExecutionAgent()
        )

    @staticmethod
    def _prepare_assets(assets):
        """Convert asset list into a dictionary."""

        if isinstance(assets, dict):
            return assets

        return {
            asset.asset_id: asset
            for asset in assets
        }

    def _execute_workflow(
        self,
        client,
        portfolio,
        proposals,
        asset_map,
    ):
        """Apply risk, compliance, and execution checks."""

        # STEP 1: Risk evaluation.
        risk_result = self.risk_agent.evaluate_proposals(
            client=client,
            portfolio=portfolio,
            proposals=proposals,
            assets=asset_map,
        )

        # STEP 2: Compliance evaluation.
        compliance_result = (
            self.compliance_agent.evaluate_compliance(
                client=client,
                portfolio=portfolio,
                proposals=proposals,
                assets=asset_map,
            )
        )

        # Both approvals are mandatory.
        approved = (
            risk_result["approved"]
            and compliance_result["approved"]
        )

        # STEP 3: Execute trades.
        execution_result = self.execution_agent.execute_trades(
            portfolio=portfolio,
            proposals=proposals,
            assets=asset_map,
            risk_approved=risk_result["approved"],
            compliance_approved=compliance_result["approved"],
        )

        return {
            "client_id": client.client_id,
            "proposals": proposals,
            "risk_evaluation": risk_result,
            "compliance_evaluation": compliance_result,
            "approved": approved,
            "execution_result": execution_result,
            "execution_success": execution_result["success"],
            "updated_portfolio": execution_result["portfolio"],
        }

    def run(
        self,
        client: ClientProfile,
        portfolio: Portfolio,
        returns,
        assets: list[Asset] | dict[str, Asset],
        market_report: dict,
    ) -> dict:
        """
        Generate and execute the initial optimized allocation.
        """

        asset_map = self._prepare_assets(assets)

        proposals = (
            self.portfolio_agent.generate_optimized_proposals(
                client=client,
                returns=returns,
                assets=asset_map,
                market_report=market_report,
            )
        )

        return self._execute_workflow(
            client=client,
            portfolio=portfolio,
            proposals=proposals,
            asset_map=asset_map,
        )

    def run_rebalance(
        self,
        client: ClientProfile,
        portfolio: Portfolio,
        returns,
        assets: list[Asset] | dict[str, Asset],
        market_report: dict,
    ) -> dict:
        """
        Generate and execute monthly BUY/SELL rebalancing trades.

        The current portfolio is used to calculate target differences.
        Only historical returns supplied by the caller are used.
        """

        asset_map = self._prepare_assets(assets)

        proposals = (
            self.portfolio_agent.generate_rebalance_proposals(
                client=client,
                portfolio=portfolio,
                returns=returns,
                assets=asset_map,
                market_report=market_report,
            )
        )

        # No trade is required when the portfolio is already
        # sufficiently close to its optimized target allocation.
        if not proposals:
            return {
                "client_id": client.client_id,
                "proposals": [],
                "risk_evaluation": {
                    "approved": True,
                    "reasons": [],
                },
                "compliance_evaluation": {
                    "approved": True,
                    "reasons": [],
                },
                "approved": True,
                "execution_result": {
                    "success": True,
                    "status": "NO_TRADE",
                    "reason": "Portfolio already matches target allocation",
                    "executed_trades": [],
                    "portfolio": portfolio,
                },
                "execution_success": True,
                "updated_portfolio": portfolio,
            }

        return self._execute_workflow(
            client=client,
            portfolio=portfolio,
            proposals=proposals,
            asset_map=asset_map,
        )
