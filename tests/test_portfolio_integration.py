
import pytest

from aegis.portfolio_agent import PortfolioManagementAgent
from aegis.market_simulator import MarketSimulator
from aegis.client_manager import ClientManager
from aegis.agents import MarketIntelligenceAgent


@pytest.fixture
def setup_data():

    simulator = MarketSimulator()

    prices, returns, _ = simulator.simulate()

    clients = ClientManager().generate_clients()

    market_report = MarketIntelligenceAgent().analyze_market(
        prices, returns
    )

    return clients, returns, simulator.assets, market_report


def test_optimized_proposals_are_generated(setup_data):

    clients, returns, assets, market_report = setup_data

    agent = PortfolioManagementAgent()

    proposals = agent.generate_optimized_proposals(
        clients[0],
        returns,
        assets,
        market_report
    )

    assert len(proposals) > 0


def test_optimized_proposals_have_correct_client_id(setup_data):

    clients, returns, assets, market_report = setup_data

    client = clients[0]

    agent = PortfolioManagementAgent()

    proposals = agent.generate_optimized_proposals(
        client, returns, assets, market_report
    )

    for proposal in proposals:
        assert proposal.client_id == client.client_id


def test_optimized_proposals_are_buy_trades(setup_data):

    clients, returns, assets, market_report = setup_data

    agent = PortfolioManagementAgent()

    proposals = agent.generate_optimized_proposals(
        clients[0], returns, assets, market_report
    )

    for proposal in proposals:
        assert proposal.action == "BUY"


def test_optimized_proposals_have_positive_values(setup_data):

    clients, returns, assets, market_report = setup_data

    agent = PortfolioManagementAgent()

    proposals = agent.generate_optimized_proposals(
        clients[0], returns, assets, market_report
    )

    for proposal in proposals:
        assert proposal.quantity > 0
        assert proposal.proposed_price > 0


def test_optimized_allocation_respects_client_limits(setup_data):

    clients, returns, assets, market_report = setup_data

    agent = PortfolioManagementAgent()

    for client in clients:

        proposals = agent.generate_optimized_proposals(
            client, returns, assets, market_report
        )

        total_investment = 0
        equity_investment = 0

        for proposal in proposals:

            value = (
                proposal.quantity * proposal.proposed_price
            )

            allocation = value / client.investment_amount

            assert (
                allocation
                <= client.max_single_asset_allocation + 1e-9
            )

            total_investment += value

            if proposal.asset_id == "A001":
                equity_investment += value

        assert (
            equity_investment / client.investment_amount
            <= client.max_equity_allocation + 1e-9
        )

        assert (
            total_investment
            <= client.investment_amount + 1e-6
        )


def test_optimized_proposals_reject_empty_market_report(setup_data):

    clients, returns, assets, _ = setup_data

    agent = PortfolioManagementAgent()

    with pytest.raises(ValueError):
        agent.generate_optimized_proposals(
            clients[0],
            returns,
            assets,
            {}
        )
