
from aegis.client_manager import ClientManager
from aegis.models import RiskLevel


def test_generate_50_clients():

    manager = ClientManager(total_clients=50)

    clients = manager.generate_clients()

    assert len(clients) == 50


def test_client_ids_are_unique():

    manager = ClientManager()

    clients = manager.generate_clients()

    client_ids = [client.client_id for client in clients]

    assert len(client_ids) == len(set(client_ids))


def test_all_risk_categories_exist():

    manager = ClientManager()

    clients = manager.generate_clients()

    risk_levels = {
        client.risk_level for client in clients
    }

    assert risk_levels == {
        RiskLevel.CONSERVATIVE,
        RiskLevel.MODERATE,
        RiskLevel.AGGRESSIVE
    }


def test_client_constraints_are_valid():

    manager = ClientManager()

    clients = manager.generate_clients()

    for client in clients:

        assert 0 <= client.max_equity_allocation <= 1

        assert 0 <= client.max_single_asset_allocation <= 1

        assert (
            client.max_single_asset_allocation
            <= client.max_equity_allocation
        )

        assert client.investment_amount > 0


def test_client_generation_is_reproducible():

    manager1 = ClientManager(seed=42)

    manager2 = ClientManager(seed=42)

    clients1 = manager1.generate_clients()

    clients2 = manager2.generate_clients()

    for c1, c2 in zip(clients1, clients2):

        assert c1.client_id == c2.client_id

        assert c1.age == c2.age

        assert c1.investment_amount == c2.investment_amount

        assert c1.risk_level == c2.risk_level


def test_risk_limits_match_client_category():

    manager = ClientManager()

    clients = manager.generate_clients()

    expected_limits = {
        RiskLevel.CONSERVATIVE: 0.30,
        RiskLevel.MODERATE: 0.60,
        RiskLevel.AGGRESSIVE: 0.80
    }

    for client in clients:

        assert (
            client.max_equity_allocation
            == expected_limits[client.risk_level]
        )
