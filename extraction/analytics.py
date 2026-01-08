"""
Analyse des statistiques de consultation des médicaments.

Ce module fournit des outils pour analyser les données de consultation
et extraire les médicaments les plus consultés.
"""

import logging
import re
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


class AnalyticsProcessor:
    """Processeur d'analytics pour les consultations médicaments."""

    def __init__(self):
        """Initialise le processeur d'analytics."""
        self.uri_regex = re.compile(r"specid=(\d+)")

    def load_and_prepare_analytics(self, csv_path: Path) -> pd.DataFrame:
        """
        Charge et prépare les données d'analytics.

        Args:
            csv_path: Chemin vers le fichier CSV d'analytics

        Returns:
            DataFrame préparé avec colonnes: specid, Visites, Pourcentage, Cumul_%
        """
        try:
            df = pd.read_csv(csv_path)
            logger.info(f"Analytics chargé: {len(df)} lignes depuis {csv_path}")

            # Extraire le specid si l'URI correspond au format
            df["specid"] = df["Nom"].str.extract(self.uri_regex)

            # Ne conserver que les lignes valides
            df = df.dropna(subset=["specid"]).copy()
            df["specid"] = df["specid"].astype(int)

            # Nettoyer/convertir la colonne Visites
            df["Visites"] = pd.to_numeric(df["Visites"], errors="coerce").fillna(0).astype(int)

            # Calculer pourcentages
            total_visites = df["Visites"].sum()
            if total_visites == 0:
                raise ValueError("La somme des visites est nulle.")

            logger.info(f"Total des visites: {total_visites:,}")
            df["Pourcentage"] = 100 * df["Visites"] / total_visites

            # Ordonner par visites décroissantes et calculer cumul
            df = df.sort_values("Visites", ascending=False).reset_index(drop=True)
            df["Cumul_%"] = df["Pourcentage"].cumsum()

            logger.info(f"Données préparées: {len(df)} SpecIds valides")
            return df

        except Exception as e:
            logger.error(f"Erreur préparation analytics depuis {csv_path}: {e}")
            raise

    def get_specids_for_coverage(self, df: pd.DataFrame, coverage_percent: float) -> list[int]:
        """
        Récupère les SpecIds représentant un pourcentage de couverture donné.

        Args:
            df: DataFrame préparé avec colonnes Cumul_%
            coverage_percent: Pourcentage de couverture souhaité

        Returns:
            Liste des SpecIds pour atteindre la couverture
        """
        # Trouver le premier index où le cumul dépasse la cible
        cut_indices = df[df["Cumul_%"] >= coverage_percent].index

        if len(cut_indices) == 0:
            # Si aucun point n'atteint la couverture, prendre tout
            last_idx = len(df) - 1
            cumul_reel = df.loc[last_idx, "Cumul_%"]
            logger.warning(f"Couverture {coverage_percent}% non atteinte, max: {cumul_reel:.2f}%")
        else:
            last_idx = cut_indices[0]
            cumul_reel = df.loc[last_idx, "Cumul_%"]
            logger.info(f"Couverture atteinte à l'index {last_idx}: {cumul_reel:.2f}%")

        specids = df.loc[:last_idx, "specid"].tolist()
        logger.info(f"SpecIds sélectionnés: {len(specids)} pour {coverage_percent}% de couverture")

        return specids

    def get_top_specids(self, df: pd.DataFrame, count: int) -> list[int]:
        """
        Récupère les N SpecIds les plus consultés.

        Args:
            df: DataFrame préparé
            count: Nombre de SpecIds à retourner

        Returns:
            Liste des top N SpecIds
        """
        top_specids = df.head(count)["specid"].tolist()
        logger.info(f"Top {count} SpecIds extraits")
        return top_specids

    def get_analytics_summary(self, df: pd.DataFrame) -> dict:
        """
        Génère un résumé des analytics.

        Args:
            df: DataFrame préparé

        Returns:
            Dictionnaire avec les statistiques de base
        """
        summary = {
            "total_specids": len(df),
            "total_visites": df["Visites"].sum(),
            "visites_moyenne": df["Visites"].mean(),
            "visites_mediane": df["Visites"].median(),
            "visites_max": df["Visites"].max(),
            "visites_min": df["Visites"].min(),
            "top_10_visites": df.head(10)["Visites"].sum(),
            "top_10_pourcentage": df.head(10)["Pourcentage"].sum(),
            "top_100_pourcentage": df.head(100)["Pourcentage"].sum() if len(df) >= 100 else 100.0,
        }

        logger.info(
            f"Résumé analytics: {summary['total_specids']} SpecIds, "
            f"{summary['total_visites']:,} visites totales"
        )

        return summary

    def filter_by_visit_threshold(self, df: pd.DataFrame, min_visits: int) -> pd.DataFrame:
        """
        Filtre les SpecIds par seuil de visites minimum.

        Args:
            df: DataFrame préparé
            min_visits: Nombre minimum de visites

        Returns:
            DataFrame filtré
        """
        filtered_df = df[df["Visites"] >= min_visits].copy()
        logger.info(
            f"Filtrage par seuil {min_visits} visites: "
            f"{len(filtered_df)}/{len(df)} SpecIds conservés"
        )

        return filtered_df

    def export_analytics_report(self, df: pd.DataFrame, output_path: Path) -> None:
        """
        Exporte un rapport d'analytics.

        Args:
            df: DataFrame préparé
            output_path: Chemin du fichier de rapport
        """
        try:
            summary = self.get_analytics_summary(df)

            with open(output_path, "w", encoding="utf-8") as f:
                f.write("# Rapport Analytics - Consultations Médicaments\n\n")
                f.write(f"Total SpecIds: {summary['total_specids']:,}\n")
                f.write(f"Total visites: {summary['total_visites']:,}\n")
                f.write(f"Visites moyenne: {summary['visites_moyenne']:.1f}\n")
                f.write(f"Visites médiane: {summary['visites_mediane']:.0f}\n")
                f.write(f"Top 10 représentent: {summary['top_10_pourcentage']:.1f}%\n")
                f.write(f"Top 100 représentent: {summary['top_100_pourcentage']:.1f}%\n\n")

                f.write("## Top 20 des SpecIds les plus consultés\n\n")
                top_20 = df.head(20)
                for idx, row in top_20.iterrows():
                    f.write(
                        f"{idx + 1:2d}. SpecId {row['specid']} - "
                        f"{row['Visites']:,} visites ({row['Pourcentage']:.2f}%)\n"
                    )

            logger.info(f"Rapport analytics exporté: {output_path}")

        except Exception as e:
            logger.error(f"Erreur export rapport analytics: {e}")
            raise
