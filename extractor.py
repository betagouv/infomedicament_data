"""
Orchestrateur principal pour l'extraction RCP.

Ce module fournit la classe principale qui coordonne
l'ensemble du processus d'extraction des données RCP.
"""

import logging
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
from tqdm import tqdm # barres de progression

from .analytics import AnalyticsProcessor
from .data_exporter import DataExporter
from .database import DatabaseConfig, DatabaseConnector
from .html_parser import RCPParser
from .image_processor import ImageProcessor

logger = logging.getLogger(__name__)


class RCPExtractor:
    """Extracteur principal pour les données RCP."""

    def __init__(
        self,
        db_config: DatabaseConfig,
        html_dir: Path,
        enable_images: bool = False,
        max_workers: Optional[int] = None
    ):
        """
        Initialise l'extracteur RCP.

        Args:
            db_config: Configuration de la base de données
            html_dir: Répertoire contenant les fichiers HTML
            enable_images: Active le traitement des images
            max_workers: Nombre de workers pour le traitement parallèle
        """
        self.db_config = db_config
        self.html_dir = Path(html_dir)
        self.enable_images = enable_images
        self.max_workers = max_workers

        # Composants
        self.parser = RCPParser()
        self.image_processor = ImageProcessor() if enable_images else None
        self.exporter = DataExporter()
        self.analytics = AnalyticsProcessor()
        self.db_connector = DatabaseConnector(db_config)

        # Cache des données
        self._spec_doc_df = None
        self._elements_df = None
        self._composants_data = None

    def _load_database_mappings(self):
        """Charge les mappings de la base de données."""
        if self._spec_doc_df is None:
            logger.info("Chargement des mappings base de données...")
            self._spec_doc_df = self.db_connector.load_spec_doc_mapping()
            self._elements_df = self.db_connector.load_elements_mapping()
            self._composants_data = self.db_connector.load_composants_global()

    def get_valid_html_files(self, pattern: str = "R*.htm") -> List[Path]:
        """
        Récupère la liste des fichiers HTML valides.

        Args:
            pattern: Pattern de fichiers à chercher

        Returns:
            Liste des chemins de fichiers HTML valides
        """
        self._load_database_mappings()

        # Tous les fichiers HTML matchant le pattern
        all_html_files = list(self.html_dir.glob(pattern))

        # Chemins valides basés sur DocPath
        valid_docpaths = set(self._spec_doc_df['DocPath'].values)

        # Filtrer seulement les fichiers présents dans la base
        valid_files = [
            file for file in all_html_files
            if file.name in valid_docpaths
        ]

        logger.info(f"Fichiers HTML valides: {len(valid_files)}/{len(all_html_files)}")
        return valid_files

    def process_single_file(self, html_file: Path) -> Optional[Dict]:
        """
        Traite un seul fichier HTML.

        Args:
            html_file: Chemin du fichier HTML

        Returns:
            Données extraites ou None en cas d'erreur
        """
        try:
            # Parse RCP de base
            rcp_data = self.parser.parse_rcp_file(html_file)

            # Récupérer le SpecId depuis le nom de fichier
            filename = html_file.name
            spec_id_matches = self._spec_doc_df[
                self._spec_doc_df['DocPath'] == filename
            ]['SpecId'].values

            if len(spec_id_matches) == 0:
                logger.warning(f"SpecId non trouvé pour {filename}")
                return None

            spec_id = spec_id_matches[0]
            rcp_data['cis'] = str(spec_id)

            # Ajouter les composants
            rcp_data['composants'] = self._composants_data.get(spec_id, [])

            # Ajouter l'élément
            element_matches = self._elements_df[
                self._elements_df['SpecId'] == spec_id
            ]['ElmtNom'].values

            rcp_data['element'] = element_matches[0] if len(element_matches) > 0 else ""

            # Traitement des images si activé
            if self.enable_images and self.image_processor:
                # Traiter les images dans les sections
                for section_key in ['securite_preclinique', 'precautions_emploi']:
                    if section_key in rcp_data and isinstance(rcp_data[section_key], list):
                        processed_sections = []
                        for section_content in rcp_data[section_key]:
                            processed_content = self.image_processor.process_images_in_html(section_content)
                            processed_sections.append(processed_content)
                        rcp_data[f"{section_key}_html"] = processed_sections

            return rcp_data

        except Exception as e:
            logger.error(f"Erreur traitement {html_file}: {e}")
            return None

    def extract_to_jsonl(
        self,
        output_file: Path,
        pattern: str = "R*.htm",
        limit: Optional[int] = None
    ) -> List[Dict]:
        """
        Extrait les données vers un fichier JSONL.

        Args:
            output_file: Fichier de sortie JSONL
            pattern: Pattern des fichiers à traiter
            limit: Limite optionnelle du nombre de fichiers

        Returns:
            Liste des données extraites
        """
        html_files = self.get_valid_html_files(pattern)

        if limit:
            html_files = html_files[:limit]
            logger.info(f"Limitation à {limit} fichiers")

        logger.info(f"Début extraction vers JSONL: {len(html_files)} fichiers")

        data_list = []
        if self.max_workers and self.max_workers > 1:
            # Traitement parallèle
            with ProcessPoolExecutor(max_workers=self.max_workers) as executor:
                futures = [
                    executor.submit(self.process_single_file, html_file)
                    for html_file in html_files
                ]

                for future in tqdm(as_completed(futures), total=len(futures), desc="Extraction"):
                    result = future.result()
                    if result:
                        data_list.append(result)
        else:
            # Traitement séquentiel
            for html_file in tqdm(html_files, desc="Extraction"):
                result = self.process_single_file(html_file)
                if result:
                    data_list.append(result)

        # Export JSONL
        self.exporter.export_to_jsonl(data_list, output_file)

        logger.info(f"Extraction terminée: {len(data_list)} entrées extraites")
        return data_list

    def extract_to_csv(
        self,
        output_file: Path,
        csv_format: str = "basic",
        pattern: str = "R*.htm",
        limit: Optional[int] = None
    ) -> List[Dict]:
        """
        Extrait les données vers un fichier CSV.

        Args:
            output_file: Fichier de sortie CSV
            csv_format: Format CSV ("basic" ou "extended")
            pattern: Pattern des fichiers à traiter
            limit: Limite optionnelle du nombre de fichiers

        Returns:
            Liste des données extraites
        """
        # Utiliser l'extraction JSONL comme base
        temp_jsonl = output_file.with_suffix('.temp.jsonl')
        data_list = self.extract_to_jsonl(temp_jsonl, pattern, limit)

        # Export CSV selon le format
        if csv_format == "extended":
            self.exporter.export_extended_to_csv(data_list, output_file)
        else:
            self.exporter.export_basic_to_csv(data_list, output_file)

        # Nettoyer le fichier temporaire
        if temp_jsonl.exists():
            temp_jsonl.unlink()

        logger.info(f"Extraction CSV ({csv_format}) terminée: {output_file}")
        return data_list

    def extract_components_for_specs(
        self,
        spec_ids_file: Path,
        output_csv: Path
    ) -> Dict[str, str]:
        """
        Extrait les composants pour une liste de SpecIds.

        Args:
            spec_ids_file: Fichier contenant les SpecIds (un par ligne)
            output_csv: Fichier CSV de sortie

        Returns:
            Dictionnaire {SubsId: NomLib} dédupliqué
        """
        # Charger les SpecIds
        spec_ids = self.exporter.load_spec_ids_from_file(spec_ids_file)
        logger.info(f"SpecIds à traiter: {len(spec_ids)}")

        # Dictionnaire pour déduplication
        unique_components = {}

        for spec_id in spec_ids:
            components = self.db_connector.fetch_components_for_spec(spec_id)
            for subsid, nomlib in components:
                # Conserver seulement la première occurrence
                if subsid not in unique_components:
                    unique_components[subsid] = nomlib

        # Export vers CSV
        self.exporter.export_components_to_csv(unique_components, output_csv)

        logger.info(f"Extraction composants terminée: "
                   f"{len(unique_components)} SubsIds uniques")

        return unique_components

    def generate_top_viewed_specs(
        self,
        analytics_csv: Path,
        coverage_percent: float,
        output_file: Path
    ) -> List[int]:
        """
        Génère la liste des SpecIds les plus consultés.

        Args:
            analytics_csv: Fichier CSV d'analytics
            coverage_percent: Pourcentage de couverture souhaité
            output_file: Fichier de sortie

        Returns:
            Liste des SpecIds
        """
        # Préparer les données analytics
        df = self.analytics.load_and_prepare_analytics(analytics_csv)

        # Extraire les SpecIds pour la couverture
        spec_ids = self.analytics.get_specids_for_coverage(df, coverage_percent)

        # Export vers fichier
        self.exporter.export_spec_ids_list(spec_ids, output_file)

        logger.info(f"SpecIds top consultés générés: {len(spec_ids)} "
                   f"pour {coverage_percent}% de couverture")

        return spec_ids

    def generate_extraction_statistics(self, data_list: List[Dict]) -> Dict:
        """
        Génère des statistiques sur l'extraction.

        Args:
            data_list: Données extraites

        Returns:
            Dictionnaire avec les statistiques
        """
        total_files = len(data_list)
        files_with_sections = sum(
            1 for data in data_list
            if data.get('securite_preclinique') or data.get('precautions_emploi')
        )

        files_with_components = sum(
            1 for data in data_list
            if data.get('composants')
        )

        stats = {
            'total_files_processed': total_files,
            'files_with_sections': files_with_sections,
            'files_with_components': files_with_components,
            'extraction_success_rate': files_with_sections / total_files if total_files > 0 else 0,
            'components_coverage': files_with_components / total_files if total_files > 0 else 0
        }

        logger.info(f"Statistiques extraction: {stats}")
        return stats