# Problem 5 – Autonomous Portfolio Management System

**Candidate Name:** Likita Reddy  
**Institution & Roll Identifier:** VIT-AP University | [Enter Roll Number]  
**GitHub Repository Link:** https://github.com/likita-12/aegis-portfolio  
**Target Commit Hash:** [Enter Final Commit SHA]

## 1. Problem Definition

The objective is to develop a multi-agent portfolio management system that manages 50 distinct simulated client accounts over a two-year horizon while enforcing client-specific investment constraints and global compliance limits.

## 2. Solution Approach with Use Case

The system generates client profiles across conservative, moderate, and aggressive risk categories. It simulates market prices and returns for five assets over 24 months.

For each client, the optimizer calculates target allocations. The portfolio agent generates initial investment and monthly rebalancing proposals. Risk and compliance agents independently evaluate each proposal. The execution agent processes trades only when both approval checks succeed.

The workflow records portfolio values, executed trades, and rejection diagnostics for analysis.

## 3. User Interface Design

The current implementation uses a command-line interface. It displays simulation progress, monthly execution results, financial summaries, and output file locations. No graphical dashboard is included.

## 4. System Architecture & Technical Approach

The system uses modular Python agents coordinated by a portfolio workflow.

Pydantic models represent clients, assets, holdings, portfolios, and trade proposals. NumPy supports numerical calculations, while Pandas handles market returns, historical data, and result reporting.

The optimization agent uses mean-variance optimization. It estimates annualized expected returns and covariance, applies risk-aversion parameters, and projects allocations onto client-specific and global investment constraints.

The market simulator generates 504 trading days across five assets. Risk and compliance agents independently validate proposed portfolio states. The execution agent uses temporary portfolio state and commits changes only after successful validation.

## 5. Invariants, Concurrency & Edge Conditions

The implementation checks client ownership, valid trade actions, positive finite prices and quantities, available cash, available holdings, single-asset exposure, and equity allocation limits.

Risk and compliance approvals are both required before execution. The execution workflow avoids partial portfolio updates when a trade batch fails.

The current simulation processes clients sequentially; parallel execution is not implemented.

The automated suite contains 81 passing tests, including unit and integration tests.

## 6. Empirical Benchmarks & Performance Metrics

Verified local simulation environment: Python 3.12.10, NumPy 2.2.6, Pandas 2.2.3, and Pydantic 2.11.5 on Windows.

Simulation results:

- Clients processed: 50
- Simulation period: 24 months
- Trading days: 504
- Assets: 5
- Initial capital: ₹128,084,207.00
- Final portfolio value: ₹130,669,635.37
- Overall simulated return: 2.02%
- Successful initial allocations: 50
- Successful monthly rebalancing executions: 1,200
- Rejected executions: 0
- Recorded executed trades: 4,583
- Automated tests: 81 passed

The return is specific to the configured synthetic market simulation and is not evidence of expected real-world returns. Runtime and throughput benchmarks have not yet been independently measured.

## 7. Trade-Off Analysis & Scalability Limits

The modular agent architecture separates optimization, risk assessment, compliance, and execution, improving maintainability and auditability.

The current implementation uses in-memory portfolio state and sequential client processing. At ten times the client workload, optimization and repeated historical calculations may become bottlenecks. Potential improvements include vectorized batch calculations, cached market statistics, persistent transactional storage, and controlled parallel processing with isolated client state.

## 8. AI Assistance Audit Log

ChatGPT was used as an AI development assistant for code review, debugging suggestions, test interpretation, and documentation.

One AI-generated diagnosis incorrectly suspected inconsistent market prices between the asset map and market report. Inspection of the simulation code showed that both values were derived from the same market price. The diagnosis was rejected after checking the implementation. Further investigation identified rebalancing tolerance and exposure-restoration behavior as relevant issues. The portfolio logic was corrected and then verified with the automated test suite and a complete simulation run.
