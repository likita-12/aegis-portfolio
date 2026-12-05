# Aegis – Autonomous Portfolio Management System

A Python-based educational simulation project for the Yubi Engineering Campus Challenge, Problem 5.

## Current scope

This starter repository contains the Stage 1 foundation:
- Validated client, asset, portfolio, holding, and trade-proposal models
- Central simulation configuration
- Automated unit tests

The multi-agent workflow, market simulator, compliance engine, 50-client / 24-month simulation, dashboard, and benchmarks are planned stages and are not implemented yet.

## Requirements

- Python 3.11
- pip

## Setup (Windows PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e .
```

## Run tests

```powershell
python -m pytest tests/ -v
```

## Project structure

```text
aegis-portfolio/
├── src/
│   └── aegis/
│       ├── __init__.py
│       ├── config.py
│       └── models.py
├── tests/
│   └── test_models.py
├── data/
├── README.md
├── SUBMISSION.md
├── Dockerfile
├── pyproject.toml
└── requirements.txt
```

## Important safety design principle

Investment agents will only propose trades. A separate deterministic risk and compliance gate must approve every proposed trade before execution. This project is a simulation, not investment advice or a production trading system.
