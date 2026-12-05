
import sys
import json
from pathlib import Path

import pandas as pd

# Make the src directory importable.
ROOT_DIR = Path(__file__).resolve().parent
SRC_DIR = ROOT_DIR / "src"

sys.path.insert(0, str(SRC_DIR))

from aegis.client_manager import ClientManager
from aegis.market_simulator import MarketSimulator
from aegis.models import Portfolio
from aegis.portfolio_workflow import PortfolioWorkflow


SIMULATION_MONTHS = 24
TRADING_DAYS_PER_MONTH = 21
INITIAL_LOOKBACK_DAYS = 2


def create_market_snapshot(prices, day_index, original_assets):
    """Create asset objects and market report at a simulation day."""

    asset_map = {}
    market_report = {}

    for original_asset in original_assets:
        asset_id = original_asset.asset_id
        latest_price = float(prices.iloc[day_index][asset_id])

        updated_asset = original_asset.model_copy(
            update={"current_price": latest_price}
        )

        asset_map[asset_id] = updated_asset
        market_report[asset_id] = {
            "latest_price": latest_price
        }

    return asset_map, market_report


def calculate_portfolio_value(portfolio, market_report):
    """Calculate cash plus the current market value of holdings."""

    total_value = float(portfolio.cash_balance)

    for holding in portfolio.holdings:
        price = market_report[holding.asset_id]["latest_price"]
        total_value += float(holding.quantity) * price

    return total_value


def save_trade_records(
    trade_history,
    client_id,
    month,
    proposals,
    execution_result,
):
    """Record trades only when execution succeeds."""

    if not execution_result.get("success", False):
        return

    for proposal in proposals:
        trade_history.append({
            "client_id": client_id,
            "month": month,
            "asset_id": proposal.asset_id,
            "action": proposal.action,
            "quantity": float(proposal.quantity),
            "price": float(proposal.proposed_price),
            "trade_value": (
                float(proposal.quantity)
                * float(proposal.proposed_price)
            ),
            "status": "EXECUTED",
        })


def extract_reasons(evaluation):
    """
    Extract readable reasons from risk, compliance, or execution results.
    Keeps the original reason content instead of inventing explanations.
    """

    if evaluation is None:
        return []

    if isinstance(evaluation, str):
        return [evaluation] if evaluation.strip() else []

    if isinstance(evaluation, (list, tuple)):
        reasons = []
        for item in evaluation:
            reasons.extend(extract_reasons(item))
        return reasons

    if not isinstance(evaluation, dict):
        return []

    reasons = []

    reason_keys = (
        "reasons",
        "errors",
        "violations",
        "reason",
        "message",
        "rejection_reason",
    )

    for key in reason_keys:
        value = evaluation.get(key)

        if value is not None:
            reasons.extend(extract_reasons(value))

    return reasons


def get_evaluation(result, primary_key, fallback_key):
    """Read an evaluation using supported result key alternatives."""

    evaluation = result.get(primary_key)

    if evaluation is None:
        evaluation = result.get(fallback_key)

    return evaluation if isinstance(evaluation, dict) else {}


def record_rejection(
    rejection_history,
    client_id,
    month,
    result,
):
    """Record the actual rejection information returned by the workflow."""

    risk_evaluation = get_evaluation(
        result,
        "risk_evaluation",
        "risk_result",
    )

    compliance_evaluation = get_evaluation(
        result,
        "compliance_evaluation",
        "compliance_result",
    )

    execution_result = result.get("execution_result", {})

    if not isinstance(execution_result, dict):
        execution_result = {}

    risk_reasons = extract_reasons(risk_evaluation)
    compliance_reasons = extract_reasons(compliance_evaluation)
    execution_reasons = extract_reasons(execution_result)

    all_reasons = (
        risk_reasons
        + compliance_reasons
        + execution_reasons
    )

    if not all_reasons:
        all_reasons = [
            "Workflow reported failure without exposing a reason."
        ]

    proposals = result.get("proposals", [])

    rejection_history.append({
        "client_id": client_id,
        "month": month,
        "risk_approved": risk_evaluation.get("approved"),
        "compliance_approved": compliance_evaluation.get("approved"),
        "execution_success": result.get("execution_success"),
        "proposal_count": len(proposals),
        "risk_reasons": json.dumps(
            risk_reasons,
            ensure_ascii=False,
        ),
        "compliance_reasons": json.dumps(
            compliance_reasons,
            ensure_ascii=False,
        ),
        "execution_reasons": json.dumps(
            execution_reasons,
            ensure_ascii=False,
        ),
        "all_reasons": json.dumps(
            all_reasons,
            ensure_ascii=False,
        ),
    })


def main():

    print("=" * 65)
    print("AEGIS AUTONOMOUS PORTFOLIO MANAGEMENT SYSTEM")
    print("=" * 65)

    # --------------------------------------------------
    # STEP 1: Generate client profiles.
    # --------------------------------------------------

    print("\n[1/6] Generating client profiles...")

    client_manager = ClientManager()
    clients = client_manager.generate_clients()

    print(f"Generated clients: {len(clients)}")

    # --------------------------------------------------
    # STEP 2: Simulate market data.
    # --------------------------------------------------

    print("\n[2/6] Simulating market data...")

    simulator = MarketSimulator(
        months=SIMULATION_MONTHS
    )

    prices, returns, regimes = simulator.simulate()
    original_assets = simulator.assets

    print(f"Simulation months: {SIMULATION_MONTHS}")
    print(f"Trading days: {len(returns)}")
    print(f"Assets: {len(original_assets)}")

    # --------------------------------------------------
    # STEP 3: Initialize client portfolios.
    # --------------------------------------------------

    print("\n[3/6] Initializing client portfolios...")

    portfolios = {}

    for client in clients:
        portfolios[client.client_id] = Portfolio(
            client_id=client.client_id,
            cash_balance=float(client.investment_amount),
            holdings=[],
        )

    initial_capital = sum(
        float(client.investment_amount)
        for client in clients
    )

    print(f"Initial capital: Rs. {initial_capital:,.2f}")

    workflow = PortfolioWorkflow()

    trade_history = []
    monthly_history = []
    client_summary = []
    rejection_history = []
    execution_summary = []

    initial_success_count = 0
    initial_rejection_count = 0

    # --------------------------------------------------
    # STEP 4: Initial portfolio allocation.
    # --------------------------------------------------

    print("\n[4/6] Executing initial portfolio allocations...")

    initial_day = INITIAL_LOOKBACK_DAYS

    initial_assets, initial_report = create_market_snapshot(
        prices,
        initial_day,
        original_assets,
    )

    initial_returns = returns.iloc[:initial_day]

    for client in clients:

        portfolio = portfolios[client.client_id]

        result = workflow.run(
            client=client,
            portfolio=portfolio,
            returns=initial_returns,
            assets=initial_assets,
            market_report=initial_report,
        )

        portfolios[client.client_id] = result["updated_portfolio"]

        if result["execution_success"]:
            initial_success_count += 1
        else:
            initial_rejection_count += 1

            record_rejection(
                rejection_history,
                client.client_id,
                0,
                result,
            )

        save_trade_records(
            trade_history,
            client.client_id,
            0,
            result["proposals"],
            result["execution_result"],
        )

        initial_value = calculate_portfolio_value(
            portfolios[client.client_id],
            initial_report,
        )

        monthly_history.append({
            "client_id": client.client_id,
            "month": 0,
            "portfolio_value": initial_value,
            "monthly_return": 0.0,
            "trade_count": len(
                result["execution_result"].get(
                    "executed_trades", []
                )
            ),
            "execution_success": result["execution_success"],
            "compliance_approved": (
                result["compliance_evaluation"]["approved"]
            ),
        })

    print(f"Initial allocations successful: {initial_success_count}")
    print(f"Initial allocations rejected: {initial_rejection_count}")

    execution_summary.append({
        "month": 0,
        "successful": initial_success_count,
        "rejected": initial_rejection_count,
        "no_trades": 0,
    })

    # --------------------------------------------------
    # STEP 5: Monthly portfolio rebalancing.
    # --------------------------------------------------

    print("\n[5/6] Running monthly portfolio rebalancing...")

    monthly_rebalance_successes = 0
    monthly_rebalance_rejections = 0
    no_trade_count = 0

    previous_values = {}

    for client in clients:
        previous_values[client.client_id] = calculate_portfolio_value(
            portfolios[client.client_id],
            initial_report,
        )

    for month in range(1, SIMULATION_MONTHS + 1):

        day_index = month * TRADING_DAYS_PER_MONTH

        historical_returns = returns.iloc[:day_index]

        asset_map, market_report = create_market_snapshot(
            prices,
            day_index,
            original_assets,
        )

        month_successes = 0
        month_rejections = 0
        month_no_trades = 0

        for client in clients:

            client_id = client.client_id
            current_portfolio = portfolios[client_id]

            result = workflow.run_rebalance(
                client=client,
                portfolio=current_portfolio,
                returns=historical_returns,
                assets=asset_map,
                market_report=market_report,
            )

            portfolios[client_id] = result["updated_portfolio"]

            execution_result = result["execution_result"]

            if execution_result.get("status") == "NO_TRADE":
                month_no_trades += 1

            elif result["execution_success"]:
                month_successes += 1

            else:
                month_rejections += 1

                record_rejection(
                    rejection_history,
                    client_id,
                    month,
                    result,
                )

            save_trade_records(
                trade_history,
                client_id,
                month,
                result["proposals"],
                execution_result,
            )

            current_value = calculate_portfolio_value(
                portfolios[client_id],
                market_report,
            )

            previous_value = previous_values[client_id]

            monthly_return = (
                (current_value - previous_value) / previous_value
                if previous_value > 0
                else 0.0
            )

            executed_trades = execution_result.get(
                "executed_trades", []
            )

            monthly_history.append({
                "client_id": client_id,
                "month": month,
                "portfolio_value": current_value,
                "monthly_return": monthly_return,
                "trade_count": len(executed_trades),
                "execution_success": result["execution_success"],
                "compliance_approved": (
                    result["compliance_evaluation"]["approved"]
                ),
            })

            previous_values[client_id] = current_value

        monthly_rebalance_successes += month_successes
        monthly_rebalance_rejections += month_rejections
        no_trade_count += month_no_trades

        execution_summary.append({
            "month": month,
            "successful": month_successes,
            "rejected": month_rejections,
            "no_trades": month_no_trades,
        })

        print(
            f"Month {month:02d}/{SIMULATION_MONTHS}: "
            f"Successful={month_successes}, "
            f"Rejected={month_rejections}, "
            f"No trades={month_no_trades}"
        )

    # --------------------------------------------------
    # STEP 6: Calculate final results.
    # --------------------------------------------------

    print("\n[6/6] Calculating final results...")

    final_assets, final_report = create_market_snapshot(
        prices,
        SIMULATION_MONTHS * TRADING_DAYS_PER_MONTH,
        original_assets,
    )

    total_final_value = 0.0
    total_executed_trades = len(trade_history)

    for client in clients:

        client_id = client.client_id
        portfolio = portfolios[client_id]

        final_value = calculate_portfolio_value(
            portfolio,
            final_report,
        )

        investment_amount = float(client.investment_amount)

        total_return = (
            (final_value - investment_amount) / investment_amount
            if investment_amount > 0
            else 0.0
        )

        total_final_value += final_value

        client_months = [
            row for row in monthly_history
            if row["client_id"] == client_id
        ]

        successful_rebalances = sum(
            1 for row in client_months
            if row["month"] > 0
            and row["execution_success"]
            and row["trade_count"] > 0
        )

        client_summary.append({
            "client_id": client_id,
            "risk_level": client.risk_level.value,
            "initial_investment": investment_amount,
            "final_portfolio_value": final_value,
            "total_return": total_return,
            "total_return_percent": total_return * 100,
            "successful_rebalances": successful_rebalances,
            "final_cash_balance": float(portfolio.cash_balance),
            "final_holdings_count": len(portfolio.holdings),
        })

    overall_return = (
        (total_final_value - initial_capital) / initial_capital
        if initial_capital > 0
        else 0.0
    )

    # --------------------------------------------------
    # Save output files.
    # --------------------------------------------------

    results_dir = ROOT_DIR / "data" / "results"
    results_dir.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(client_summary).to_csv(
        results_dir / "client_results.csv",
        index=False,
    )

    pd.DataFrame(monthly_history).to_csv(
        results_dir / "monthly_portfolio_history.csv",
        index=False,
    )

    pd.DataFrame(trade_history).to_csv(
        results_dir / "trade_history.csv",
        index=False,
    )

    pd.DataFrame(rejection_history).to_csv(
        results_dir / "rejection_history.csv",
        index=False,
    )

    pd.DataFrame(execution_summary).to_csv(
        results_dir / "execution_summary.csv",
        index=False,
    )

    prices.to_csv(
        ROOT_DIR / "data" / "market_prices.csv"
    )

    returns.to_csv(
        ROOT_DIR / "data" / "market_returns.csv"
    )

    pd.DataFrame([
        client.model_dump()
        for client in clients
    ]).to_csv(
        ROOT_DIR / "data" / "clients.csv",
        index=False,
    )

    # --------------------------------------------------
    # Final summary.
    # --------------------------------------------------

    print("\n" + "=" * 65)
    print("SIMULATION COMPLETED")
    print("=" * 65)

    print(f"Clients processed: {len(clients)}")
    print(f"Simulation horizon: {SIMULATION_MONTHS} months")
    print(f"Assets simulated: {len(original_assets)}")

    print("\nINITIAL ALLOCATION")
    print(f"Successful: {initial_success_count}")
    print(f"Rejected: {initial_rejection_count}")

    print("\nMONTHLY REBALANCING")
    print(f"Successful executions: {monthly_rebalance_successes}")
    print(f"Rejected executions: {monthly_rebalance_rejections}")
    print(f"No-trade decisions: {no_trade_count}")

    print("\nFINANCIAL SUMMARY")
    print(f"Initial capital: Rs. {initial_capital:,.2f}")
    print(f"Final portfolio value: Rs. {total_final_value:,.2f}")
    print(f"Overall return: {overall_return * 100:.2f}%")
    print(f"Executed trades recorded: {total_executed_trades}")

    print("\nDIAGNOSTIC SUMMARY")
    print(f"Rejection records: {len(rejection_history)}")
    print(f"Execution summary records: {len(execution_summary)}")

    print("\nOUTPUT FILES")
    print(f"Client results: {results_dir / 'client_results.csv'}")
    print(
        "Monthly history: "
        f"{results_dir / 'monthly_portfolio_history.csv'}"
    )
    print(f"Trade history: {results_dir / 'trade_history.csv'}")
    print(f"Rejection history: {results_dir / 'rejection_history.csv'}")
    print(f"Execution summary: {results_dir / 'execution_summary.csv'}")

    print("\n" + "=" * 65)


if __name__ == "__main__":
    main()
