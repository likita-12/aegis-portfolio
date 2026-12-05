# Problem 5 – Aegis Autonomous Portfolio Management System

**Candidate Name:** Likita Reddy  
**Institution:** VIT-AP University  
**GitHub Repository:** https://github.com/likita-12/aegis-portfolio  
**Target Implementation Commit:** babf14c6046fa217f8bda6262156caddbcadbc3f

## 1. Problem Definition

Develop an autonomous multi-agent portfolio management system to manage 50 distinct client portfolios over a simulated two-year investment horizon while enforcing risk limits and compliance constraints.

## 2. Solution and Use Case

Aegis generates client profiles, simulates market data, initializes portfolios, optimizes asset allocations, evaluates proposed trades, and executes approved rebalancing decisions. It supports different client risk profiles and produces portfolio, trade, and execution reports.

## 3. User Interface

The application provides a command-line interface. It displays simulation progress, client execution statistics, financial summaries, and the locations of generated CSV reports. No graphical user interface is implemented.

## 4. Architecture and Technical Approach

The modular Python implementation includes client management, market simulation, portfolio optimization, portfolio management, risk assessment, compliance validation, trade execution, and workflow orchestration agents.

NumPy and Pandas support numerical calculations and data processing. Pydantic provides structured data models. The optimizer uses mean-variance portfolio optimization with risk-profile-based parameters. Proposed trades pass through risk and compliance validation before execution.

## 5. Invariants, Concurrency, and Edge Conditions

Risk and compliance checks validate proposed trades, client-specific limits, global exposure limits, available cash, asset holdings, quantities, and prices. Execution uses temporary portfolio state so rejected proposals do not partially update holdings. The workflow requires both risk and compliance approval.

The current simulation processes clients sequentially; concurrent execution is not implemented. Automated tests cover core behavior and integration scenarios.

## 6. Empirical Benchmarks and Performance Metrics

The deterministic benchmark uses 50 clients, 5 assets, 24 months, and 504 trading days with random seed 42. The simulation ran in **6.27 seconds**, measured using Python's performance timer around the end-to-end execution command. The automated test suite passed **81 tests in 3.66 seconds**.

Initial simulated capital was ₹128,084,207.00 and final portfolio value was ₹130,669,635.37, giving a simulated return of 2.02%. The system completed 50 initial allocations and 1,200 monthly rebalancing executions, recording 4,583 trades and zero rejected executions in this run.

The benchmark uses synthetic simulated market data, not live market data. The execution environment was Windows with a Python virtual environment; exact CPU and memory specifications were not recorded. Software dependencies are pinned in requirements.txt.

## 7. Trade-Off Analysis and Scalability Limits

Mean-variance optimization provides an interpretable allocation method but depends on estimated returns and covariance. Synthetic market data improves reproducibility but cannot represent all real market conditions.

At 10x scale, repeated optimization and sequential client processing may increase runtime. Parallel processing, caching, persistent storage, and more efficient optimization methods are potential improvements. Parallel execution would require additional safeguards against concurrent portfolio updates.

## 8. AI Assistance Audit Log

ChatGPT was used for code review, debugging suggestions, test planning, and documentation. Suggestions were independently checked against the source code and test results.

One AI-generated assumption suggested that inconsistent market prices between asset data and the market report could explain trade rejections. Inspection showed both values were derived from the same latest market price in the simulation, disproving that assumption. The diagnosis was corrected, and investigation focused instead on portfolio rebalancing tolerances and exposure-limit restoration. The revised implementation passed all 81 automated tests.
