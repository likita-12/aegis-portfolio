
import numpy as np
import pandas as pd

from pathlib import Path

from aegis.models import ClientProfile, RiskLevel
from aegis.config import TOTAL_CLIENTS, RANDOM_SEED


class ClientManager:

    def __init__(self, total_clients=TOTAL_CLIENTS, seed=RANDOM_SEED):

        self.total_clients = total_clients
        self.seed = seed

        self.risk_settings = {

            RiskLevel.CONSERVATIVE: {
                "max_equity": 0.30,
                "max_single_asset": 0.10,
                "horizon": 5,
                "goals": [
                    "Capital preservation",
                    "Stable income",
                    "Retirement planning"
                ]
            },

            RiskLevel.MODERATE: {
                "max_equity": 0.60,
                "max_single_asset": 0.20,
                "horizon": 10,
                "goals": [
                    "Balanced growth",
                    "Long-term wealth creation",
                    "Retirement planning"
                ]
            },

            RiskLevel.AGGRESSIVE: {
                "max_equity": 0.80,
                "max_single_asset": 0.25,
                "horizon": 15,
                "goals": [
                    "Long-term growth",
                    "Wealth creation",
                    "Capital appreciation"
                ]
            }
        }

    def generate_clients(self):

        rng = np.random.default_rng(self.seed)

        risk_categories = [
            RiskLevel.CONSERVATIVE,
            RiskLevel.MODERATE,
            RiskLevel.AGGRESSIVE
        ]

        clients = []

        for i in range(self.total_clients):

            risk_level = risk_categories[
                i % len(risk_categories)
            ]

            settings = self.risk_settings[risk_level]

            age = int(rng.integers(25, 66))

            investment_amount = float(
                rng.integers(200_000, 5_000_001)
            )

            goal = rng.choice(settings["goals"])

            client = ClientProfile(

                client_id=f"C{i + 1:03d}",

                name=f"Client {i + 1:03d}",

                age=age,

                risk_level=risk_level,

                investment_amount=investment_amount,

                investment_goal=str(goal),

                investment_horizon_years=settings["horizon"],

                max_equity_allocation=settings["max_equity"],

                max_single_asset_allocation=settings[
                    "max_single_asset"
                ]
            )

            clients.append(client)

        return clients

    def clients_to_dataframe(self, clients):

        records = []

        for client in clients:

            records.append({

                "client_id": client.client_id,

                "name": client.name,

                "age": client.age,

                "risk_level": client.risk_level.value,

                "investment_amount": client.investment_amount,

                "investment_goal": client.investment_goal,

                "investment_horizon_years":
                    client.investment_horizon_years,

                "max_equity_allocation":
                    client.max_equity_allocation,

                "max_single_asset_allocation":
                    client.max_single_asset_allocation

            })

        return pd.DataFrame(records)

    def save_clients(self, clients):

        project_root = Path(__file__).resolve().parents[2]

        data_folder = project_root / "data"

        data_folder.mkdir(exist_ok=True)

        dataframe = self.clients_to_dataframe(clients)

        file_path = data_folder / "clients.csv"

        dataframe.to_csv(file_path, index=False)

        return file_path


def main():

    manager = ClientManager()

    clients = manager.generate_clients()

    file_path = manager.save_clients(clients)

    dataframe = manager.clients_to_dataframe(clients)

    print("\nCLIENT GENERATION COMPLETED")

    print("Total clients:", len(clients))

    print("\nRisk Category Distribution:")

    print(
        dataframe["risk_level"].value_counts()
    )

    print("\nSample Client Profiles:")

    print(dataframe.head(10).to_string(index=False))

    print("\nTotal Investment Capital:")

    print(
        f"₹{dataframe['investment_amount'].sum():,.2f}"
    )

    print("\nClient data saved to:")

    print(file_path)


if __name__ == "__main__":

    main()
