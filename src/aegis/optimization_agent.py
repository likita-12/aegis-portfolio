
import numpy as np
import pandas as pd

from aegis.models import ClientProfile, Asset, RiskLevel

from aegis.config import (
    TRADING_DAYS_PER_YEAR,
    MAX_SINGLE_ASSET_EXPOSURE,
    MAX_PORTFOLIO_EQUITY
)


class PortfolioOptimizationAgent:
    """
    Optimizes portfolio allocations using mean-variance optimization.

    The optimizer:
    1. Estimates annual expected returns.
    2. Calculates annualized covariance.
    3. Uses client-specific risk aversion.
    4. Applies client and global allocation constraints.
    5. Returns optimized weights without executing trades.
    """

    RISK_AVERSION = {
        RiskLevel.CONSERVATIVE: 8.0,
        RiskLevel.MODERATE: 4.0,
        RiskLevel.AGGRESSIVE: 2.0
    }

    def __init__(self, max_iterations=10000, tolerance=1e-10):
        self.max_iterations = max_iterations
        self.tolerance = tolerance

    def _validate_inputs(self, client, returns, assets):

        if not isinstance(returns, pd.DataFrame):
            raise ValueError("Returns must be a pandas DataFrame")

        if returns.empty or len(returns) < 2:
            raise ValueError("Insufficient historical returns")

        if returns.isnull().values.any():
            raise ValueError("Returns contain missing values")

        if not np.isfinite(returns.to_numpy()).all():
            raise ValueError("Returns contain non-finite values")

        if not assets:
            raise ValueError("Asset information cannot be empty")

        if isinstance(assets, dict):
            asset_map = assets
        else:
            asset_map = {
                asset.asset_id: asset for asset in assets
            }

        if set(returns.columns) != set(asset_map.keys()):
            raise ValueError(
                "Returns columns and asset information do not match"
            )

        for asset_id, asset in asset_map.items():

            if not isinstance(asset, Asset):
                raise ValueError(
                    f"Invalid asset information: {asset_id}"
                )

            if asset.asset_type.lower() == "equity":
                pass

        return asset_map

    def _project_weights(
        self,
        weights,
        client,
        equity_mask
    ):
        """
        Projects weights into the feasible allocation region
        defined by both client and global investment policies.
        """

        weights = np.maximum(weights, 0.0)

        # Apply the stricter single-asset allocation limit.
        max_single_asset = min(
            client.max_single_asset_allocation,
            MAX_SINGLE_ASSET_EXPOSURE
        )

        weights = np.minimum(
            weights,
            max_single_asset
        )

        # Apply the stricter equity allocation limit.
        max_equity = min(
            client.max_equity_allocation,
            MAX_PORTFOLIO_EQUITY
        )

        equity_total = weights[equity_mask].sum()

        if equity_total > max_equity:
            weights[equity_mask] *= (
                max_equity / equity_total
            )

        # Total invested capital cannot exceed 100%.
        total = weights.sum()

        if total > 1.0:
            weights /= total

        return weights

    def optimize(
        self,
        client: ClientProfile,
        returns: pd.DataFrame,
        assets: list[Asset] | dict[str, Asset]
    ) -> dict:
        """
        Returns optimized asset weights and portfolio statistics.
        """

        asset_map = self._validate_inputs(
            client, returns, assets
        )

        # Maintain a consistent asset ordering.
        asset_ids = sorted(asset_map.keys())

        returns = returns[asset_ids]

        # Estimate annual expected returns.
        expected_returns = (
            returns.mean().to_numpy()
            * TRADING_DAYS_PER_YEAR
        )

        # Calculate annualized covariance matrix.
        covariance = (
            returns.cov().to_numpy()
            * TRADING_DAYS_PER_YEAR
        )

        # Ensure numerical symmetry.
        covariance = (
            covariance + covariance.T
        ) / 2.0

        if not np.isfinite(expected_returns).all():
            raise ValueError("Invalid expected returns")

        if not np.isfinite(covariance).all():
            raise ValueError("Invalid covariance matrix")

        # Remove tiny negative eigenvalues from numerical error.
        eigenvalues, eigenvectors = np.linalg.eigh(covariance)

        covariance = (
            eigenvectors
            @ np.diag(np.maximum(eigenvalues, 0.0))
            @ eigenvectors.T
        )

        # Identify equity assets.
        equity_mask = np.array([
            asset_map[asset_id].asset_type.lower() == "equity"
            for asset_id in asset_ids
        ])

        risk_aversion = self.RISK_AVERSION[client.risk_level]

        # Objective:
        # Expected return - risk_aversion * portfolio variance

        # Gradient Lipschitz-based step size.
        largest_eigenvalue = max(
            float(np.linalg.eigvalsh(covariance).max()),
            0.0
        )

        step_size = 1.0 / max(
            2.0 * risk_aversion * largest_eigenvalue,
            1.0
        )

        # Start with no invested capital.
        weights = np.zeros(len(asset_ids))

        # Projected gradient ascent.
        for iteration in range(self.max_iterations):

            gradient = (
                expected_returns
                - 2.0 * risk_aversion
                * (covariance @ weights)
            )

            candidate = weights + step_size * gradient

            updated_weights = self._project_weights(
                candidate,
                client,
                equity_mask
            )

            difference = np.max(
                np.abs(updated_weights - weights)
            )

            weights = updated_weights

            if difference < self.tolerance:
                break

        # Calculate final portfolio statistics.
        expected_portfolio_return = float(
            expected_returns @ weights
        )

        portfolio_variance = float(
            weights @ covariance @ weights
        )

        portfolio_volatility = float(
            np.sqrt(max(portfolio_variance, 0.0))
        )

        equity_allocation = float(
            weights[equity_mask].sum()
        )

        allocations = {
            asset_id: float(weight)
            for asset_id, weight in zip(asset_ids, weights)
        }

        return {
            "client_id": client.client_id,
            "allocations": allocations,
            "cash_weight": float(1.0 - weights.sum()),
            "expected_annual_return": expected_portfolio_return,
            "annualized_volatility": portfolio_volatility,
            "equity_allocation": equity_allocation,
            "risk_aversion": risk_aversion,
            "iterations": iteration + 1
        }
