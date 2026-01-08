"""
Module d'extraction de données RCP (Résumé des Caractéristiques du Produit).

Ce module fournit des outils pour :
- Extraire des informations depuis les fichiers HTML RCP
- Traiter les images et URLs dans le contenu
- Exporter les données vers différents formats (CSV, JSON)
- Analyser les statistiques de consultation
- Gérer les composants et substances médicamenteuses
"""

from .html_parser import RCPParser
from .database import DatabaseConfig, DatabaseConnector
from .image_processor import ImageProcessor
from .data_exporter import DataExporter
from .analytics import AnalyticsProcessor
from .extractor import RCPExtractor

__version__ = "1.0.0"
__all__ = [
    "RCPParser",
    "DatabaseConfig",
    "DatabaseConnector",
    "ImageProcessor",
    "DataExporter",
    "AnalyticsProcessor",
    "RCPExtractor"
]