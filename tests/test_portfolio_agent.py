
import pytest

from aegis.portfolio_agent import PortfolioManagementAgent
from aegis.client_manager import ClientManager
from aegis.market_simulator import MarketSimulator


@pytest.fixture
def market_report():
    simulator = MarketSimulator()
    prices, returns, _ = simulator.simulate()

    from aegis.agents import MarketIntelligenceAgent

    agent = MarketIntelligenceAgent()
    return agent.analyze_market(prices, returns)


@pytest.fixture
def clients():
    return ClientManager().generate_clients()


def test_generate_five_proposals_for_each_client(
    clients, market_report
):
    agent = PortfolioManagementAgent()

    for client in clients:
        proposals = agent.generate_proposals(
            client, market_report
        )
        assert len(proposals) == 5


def test_proposals_have_correct_client_id(
    clients, market_report
):
    agent = PortfolioManagementAgent()
    client = clients[0]

    proposals = agent.generate_proposals(
        client, market_report
    )

    for proposal in proposals:
        assert proposal.client_id == client.client_id


def test_all_proposals_are_buy_trades(
    clients, market_report
):
    agent = PortfolioManagementAgent()
    proposals = agent.generate_proposals(
        clients[0], market_report
    )

    for proposal in proposals:
        assert proposal.action == "BUY"


def test_proposal_quantities_and_prices_are_positive(
    clients, market_report
):
    agent = PortfolioManagementAgent()

    for client in clients:
        proposals = agent.generate_proposals(
            client, market_report
        )

        for proposal in proposals:
            assert proposal.quantity > 0
            assert proposal.proposed_price > 0


def test_single_asset_allocation_respects_client_limit(
    clients, market_report
):
    agent = PortfolioManagementAgent()

    for client in clients:
        proposals = agent.generate_proposals(
            client, market_report
        )

        for proposal in proposals:
            investment_value = (
                proposal.quantity * proposal.proposed_price
            )
            allocation = (
                investment_value / client.investment_amount
            )

            assert (
                allocation <= client.max_single_asset_allocation
                + 1e-9
            )


def test_equity_allocation_respects_client_limit(
    clients, market_report
):
    agent = PortfolioManagementAgent()

    for client in clients:
        proposals = agent.generate_proposals(
            client, market_report
        )

        equity_proposals = [
            p for p in proposals if p.asset_id == "A001"
        ]

        total_equity = sum(
            p.quantity * p.proposed_price
            for p in equity_proposals
        )

        equity_allocation = (
            total_equity / client.investment_amount
        )

        assert (
            equity_allocation
            <= client.max_equity_allocation + 1e-9
        )


def test_agent_rejects_empty_market_report(clients):
    agent = PortfolioManagementAgent()

    with pytest.raises(ValueError):
        agent.generate_proposals(clients[0], {})


def test_agent_rejects_missing_asset_data(clients):
    agent = PortfolioManagementAgent()

    incomplete_report = {
        "A001": {"latest_price": 1000}
    }

    with pytest.raises(ValueError):
        agent.generate_proposals(
            clients[0], incomplete_report
        )
