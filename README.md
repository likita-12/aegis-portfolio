# Aegis – Autonomous Portfolio Management System

**Yubi Engineering Campus Challenge – Problem 5**

Aegis is a Python-based multi-agent portfolio management simulation designed to manage 50 distinct client portfolios over a simulated 24-month period. It combines portfolio optimization, risk assessment, compliance validation, and controlled trade execution.

## Features

- Generates 50 client profiles with conservative, moderate, and aggressive risk categories.
- Simulates 24 months of market data across five asset classes.
- Uses mean-variance optimization to calculate portfolio allocations.
- Generates initial investment and monthly rebalancing proposals.
- Applies independent risk and compliance approval checks before execution.
- Executes approved trades using an all-or-nothing workflow.
- Records client results, portfolio history, trade history, and rejection diagnostics.
- Includes automated unit, integration, and edge-case tests.

## Technology Stack

- Python
- NumPy
- Pandas
- Pydantic
- Pytest

## Requirements

- Python 3.11 or later
- pip

## Installation

Clone the repository:

```bash
git clone https://github.com/likita-12/aegis-portfolio.git
cd aegis-portfolio
```

Create and activate a virtual environment.

Windows:

```cmd
python -m venv venv
venv\Scripts\activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
python -m pip install -e .
```

## Run the Complete Simulation

Run the entire 50-client, 24-month simulation with one command:

```bash
python run_simulation.py
```

The simulation generates market data, initializes client portfolios, performs initial allocations, executes monthly rebalancing, and saves the results under `data/results/`.

## Run Automated Tests

```bash
python -m pytest -q
```

## Architecture

```text
aegis-portfolio/
├── src/
│   └── aegis/
│       ├── models.py
│       ├── config.py
│       ├── client_manager.py
│       ├── market_simulator.py
│       ├── optimization_agent.py
│       ├── portfolio_agent.py
│       ├── risk_agent.py
│       ├── compliance_agent.py
│       ├── execution_agent.py
│       ├── portfolio_workflow.py
│       └── agents.py
├── tests/
├── data/
├── run_simulation.py
├── requirements.txt
├── pyproject.toml
├── Dockerfile
├── README.md
└── SUBMISSION.md
```

## Agent Workflow

1. Client Manager generates client profiles and risk categories.
2. Market Simulator generates historical prices and returns.
3. Portfolio Optimization Agent calculates target allocations.
4. Portfolio Management Agent creates trade proposals.
5. Risk Management Agent evaluates portfolio and trade risk.
6. Compliance Agent independently validates investment limits and policy constraints.
7. Trade Execution Agent executes trades only after both approval checks succeed.
8. Portfolio Workflow coordinates the agents and records results.

## Simulation Results

Verified local run:

| Metric                                    |          Result |
| ----------------------------------------- | --------------: |
| Clients                                   |              50 |
| Simulation horizon                        |       24 months |
| Trading days                              |             504 |
| Assets                                    |               5 |
| Initial capital                           | ₹128,084,207.00 |
| Final portfolio value                     | ₹130,669,635.37 |
| Simulated overall return                  |           2.02% |
| Successful initial allocations            |              50 |
| Successful monthly rebalancing executions |           1,200 |
| Rejected executions                       |               0 |
| Executed trades recorded                  |           4,583 |
| Automated tests passed                    |              81 |

These are results from the configured simulation and are not predictions of real-world investment performance.

## Output Files

The simulation generates:

- `data/results/client_results.csv`
- `data/results/monthly_portfolio_history.csv`
- `data/results/trade_history.csv`
- `data/results/rejection_history.csv`
- `data/results/execution_summary.csv`

## Safety and Scope

This project is an educational portfolio-management simulation. It is not connected to a live brokerage or exchange and does not execute real financial transactions.

Trade proposals are evaluated by separate risk and compliance agents before execution. The simulation results demonstrate the configured scenario; additional out-of-sample and stress testing is needed before making broader reliability claims.
