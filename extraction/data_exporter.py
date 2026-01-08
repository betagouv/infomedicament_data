"""
Export de données RCP vers différents formats.

Ce module fournit des outils pour exporter les données extraites
vers les formats CSV et JSON Lines.
"""

import csv
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class DataExporter:
    """Exporteur de données vers différents formats."""

    def __init__(self):
        """Initialise l'exporteur."""
        pass

    def export_to_jsonl(self, data_list: list[dict], output_file: Path) -> None:
        """
        Exporte une liste de données vers un fichier JSON Lines.

        Args:
            data_list: Liste des données à exporter
            output_file: Chemin du fichier de sortie
        """
        try:
            with open(output_file, "w", encoding="utf-8") as f:
                for data in data_list:
                    json.dump(data, f, ensure_ascii=False)
                    f.write("\n")

            logger.info(f"Export JSONL terminé: {len(data_list)} entrées -> {output_file}")

        except Exception as e:
            logger.error(f"Erreur export JSONL vers {output_file}: {e}")
            raise

    def export_basic_to_csv(self, data_list: list[dict], output_file: Path) -> None:
        """
        Exporte vers CSV avec structure basique (compatible extractRcp.py).

        Args:
            data_list: Liste des données à exporter
            output_file: Chemin du fichier de sortie
        """
        fieldnames = [
            "cis",
            "denomination",
            "code_atc",
            "securite_preclinique",
            "precautions_emploi",
            "SubsId",
        ]

        try:
            with open(output_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()

                for data in data_list:
                    # Joindre les listes en texte
                    securite_text = " ".join(data.get("securite_preclinique", []))
                    precautions_text = " ".join(data.get("precautions_emploi", []))

                    # Extraire SubsIds des composants
                    composants = data.get("composants", [])
                    if isinstance(composants, list) and composants:
                        # Format pour extractRcp.py : SubsId séparés par |
                        subside_list = []
                        for comp in composants:
                            if isinstance(comp, dict) and "SubsId" in comp:
                                subsid = str(comp["SubsId"]).replace(" ", "")
                                if subsid:
                                    subside_list.append(subsid)
                        subsids = "|".join(subside_list)
                    else:
                        subsids = ""

                    csv_row = {
                        "cis": data.get("cis", ""),
                        "denomination": data.get("denomination", ""),
                        "code_atc": data.get("code_atc", ""),
                        "securite_preclinique": securite_text,
                        "precautions_emploi": precautions_text,
                        "SubsId": subsids,
                    }
                    writer.writerow(csv_row)

            logger.info(f"Export CSV basique terminé: {len(data_list)} entrées -> {output_file}")

        except Exception as e:
            logger.error(f"Erreur export CSV basique vers {output_file}: {e}")
            raise

    def export_extended_to_csv(self, data_list: list[dict], output_file: Path) -> None:
        """
        Exporte vers CSV avec structure étendue (compatible extractRcpMulti.py).

        Args:
            data_list: Liste des données à exporter
            output_file: Chemin du fichier de sortie
        """
        fieldnames = [
            "cis",
            "denomination",
            "code_atc",
            "securite_preclinique",
            "precautions_emploi",
            "NomLib",
            "element",
        ]

        try:
            with open(output_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()

                for data in data_list:
                    # Joindre les listes en texte
                    securite_text = " ".join(data.get("securite_preclinique", []))
                    precautions_text = " ".join(data.get("precautions_emploi", []))

                    # Extraire NomLib des composants
                    composants = data.get("composants", [])
                    if isinstance(composants, list) and composants:
                        # Format pour extractRcpMulti.py : NomLib séparés par |
                        nomlib_list = []
                        for comp in composants:
                            if isinstance(comp, (list, tuple)) and len(comp) > 0:
                                # Format tuple depuis DB: dernière position = NomLib
                                nomlib = str(comp[-1]).strip()
                                if nomlib:
                                    nomlib_list.append(nomlib)
                        nomlib = " | ".join(nomlib_list)
                    else:
                        nomlib = ""

                    csv_row = {
                        "cis": data.get("cis", ""),
                        "denomination": data.get("denomination", ""),
                        "code_atc": data.get("code_atc", ""),
                        "securite_preclinique": securite_text,
                        "precautions_emploi": precautions_text,
                        "NomLib": nomlib,
                        "element": data.get("element", ""),
                    }
                    writer.writerow(csv_row)

            logger.info(f"Export CSV étendu terminé: {len(data_list)} entrées -> {output_file}")

        except Exception as e:
            logger.error(f"Erreur export CSV étendu vers {output_file}: {e}")
            raise

    def export_components_to_csv(self, components_data: dict[str, str], output_file: Path) -> None:
        """
        Exporte les composants dédupliqués vers CSV.

        Args:
            components_data: Dict {SubsId: NomLib}
            output_file: Chemin du fichier de sortie
        """
        try:
            with open(output_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["SubsId", "NomLib"])
                writer.writerows(components_data.items())

            logger.info(
                f"Export composants terminé: {len(components_data)} entrées -> {output_file}"
            )

        except Exception as e:
            logger.error(f"Erreur export composants vers {output_file}: {e}")
            raise

    def export_spec_ids_list(self, spec_ids: list[str], output_file: Path) -> None:
        """
        Exporte une liste de SpecIds vers un fichier texte.

        Args:
            spec_ids: Liste des SpecIds
            output_file: Chemin du fichier de sortie
        """
        try:
            output_content = "\n".join(str(spec_id) for spec_id in spec_ids)
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(output_content)

            logger.info(f"Export SpecIds terminé: {len(spec_ids)} entrées -> {output_file}")

        except Exception as e:
            logger.error(f"Erreur export SpecIds vers {output_file}: {e}")
            raise

    def load_spec_ids_from_file(self, input_file: Path) -> list[str]:
        """
        Charge une liste de SpecIds depuis un fichier texte.

        Args:
            input_file: Chemin du fichier d'entrée

        Returns:
            Liste des SpecIds chargés
        """
        try:
            with open(input_file, encoding="utf-8") as f:
                spec_ids = [line.strip() for line in f if line.strip()]

            logger.info(f"SpecIds chargés: {len(spec_ids)} depuis {input_file}")
            return spec_ids

        except Exception as e:
            logger.error(f"Erreur chargement SpecIds depuis {input_file}: {e}")
            return []
