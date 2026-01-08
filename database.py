"""
Interface base de données pour l'extraction RCP.

Ce module fournit les outils pour interagir avec la base MySQL
contenant les métadonnées des médicaments et leurs composants.
"""

import logging
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import mysql.connector
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class DatabaseConfig:
    """Configuration de connexion à la base de données."""
    host: str = "localhost"
    port: int = 3306
    user: str = "root"
    password: str = "mysql"
    database: str = "pdbm_bdd"
    charset: str = "utf8mb4"

    def get_connection_params(self) -> Dict:
        """Retourne les paramètres de connexion."""
        return {
            'host': self.host,
            'port': self.port,
            'user': self.user,
            'password': self.password,
            'database': self.database,
            'charset': self.charset
        }


class DatabaseConnector:
    """Connecteur pour la base de données MySQL."""

    def __init__(self, config: DatabaseConfig):
        """Initialise le connecteur avec la configuration."""
        self.config = config
        self._connection = None

    def connect(self) -> mysql.connector.MySQLConnection:
        """Établit la connexion à la base."""
        try:
            self._connection = mysql.connector.connect(**self.config.get_connection_params())
            logger.info("Connexion base de données établie")
            return self._connection
        except mysql.connector.Error as e:
            logger.error(f"Erreur connexion MySQL: {e}")
            raise

    def disconnect(self):
        """Ferme la connexion."""
        if self._connection and self._connection.is_connected():
            self._connection.close()
            logger.info("Connexion base de données fermée")

    def __enter__(self):
        """Context manager entry."""
        return self.connect()

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()

    def load_spec_doc_mapping(self) -> pd.DataFrame:
        """Charge la correspondance SpecId -> DocPath."""
        query = """
            SELECT sd.SpecId, sd.DocId, d.DocPath
            FROM Spec_Doc sd
            JOIN Document d ON sd.DocId = d.DocId
        """
        try:
            with self.connect() as conn:
                df = pd.read_sql(query, conn)
                logger.info(f"Mapping SpecId/DocPath chargé: {len(df)} entrées")
                return df
        except Exception as e:
            logger.error(f"Erreur chargement mapping SpecId/DocPath: {e}")
            raise

    def load_elements_mapping(self) -> pd.DataFrame:
        """Charge la correspondance SpecId -> ElmtNom."""
        query = """
            SELECT SpecId, ElmtNom
            FROM Element
        """
        try:
            with self.connect() as conn:
                df = pd.read_sql(query, conn)
                logger.info(f"Mapping SpecId/Element chargé: {len(df)} entrées")
                return df
        except Exception as e:
            logger.error(f"Erreur chargement mapping elements: {e}")
            raise

    def load_composants_global(self) -> Dict[int, List[Tuple]]:
        """Charge tous les composants par SpecId."""
        query = """
            SELECT Composant.*, Subs_Nom.*
            FROM Composant
            JOIN Subs_Nom ON Composant.SubsId = Subs_Nom.SubsId
        """
        composants = {}
        try:
            with self.connect() as conn:
                cursor = conn.cursor()
                cursor.execute(query)
                rows = cursor.fetchall()

                for row in rows:
                    spec_id = row[0]
                    if spec_id:
                        composants.setdefault(spec_id, []).append(row)

                cursor.close()
                logger.info(f"Composants chargés pour {len(composants)} SpecIds")
                return composants

        except Exception as e:
            logger.error(f"Erreur chargement composants: {e}")
            raise

    def fetch_components_for_spec(self, spec_id: str) -> List[Tuple[str, str]]:
        """Récupère les composants (SubsId, NomLib) pour un SpecId."""
        query = """
            SELECT c.SubsId, n.NomLib
            FROM Composant c
            JOIN Subs_Nom n ON c.NomId = n.NomId
            WHERE c.SpecId = %s
        """
        try:
            with self.connect() as conn:
                cursor = conn.cursor()
                cursor.execute(query, (spec_id,))
                rows = cursor.fetchall()
                cursor.close()
                return rows
        except Exception as e:
            logger.error(f"Erreur récupération composants pour SpecId {spec_id}: {e}")
            return []

    def get_spec_id_from_docpath(self, docpath: str) -> Optional[int]:
        """Récupère le SpecId depuis un DocPath."""
        query = """
            SELECT sd.SpecId
            FROM Spec_Doc sd
            JOIN Document d ON sd.DocId = d.DocId
            WHERE d.DocPath = %s
        """
        try:
            with self.connect() as conn:
                cursor = conn.cursor()
                cursor.execute(query, (docpath,))
                result = cursor.fetchone()
                cursor.close()
                return result[0] if result else None
        except Exception as e:
            logger.error(f"Erreur récupération SpecId pour {docpath}: {e}")
            return None

    def validate_spec_ids(self, spec_ids: List[str]) -> List[str]:
        """Valide une liste de SpecIds contre la base."""
        if not spec_ids:
            return []

        placeholders = ','.join(['%s'] * len(spec_ids))
        query = f"SELECT DISTINCT SpecId FROM Spec_Doc WHERE SpecId IN ({placeholders})"

        try:
            with self.connect() as conn:
                cursor = conn.cursor()
                cursor.execute(query, spec_ids)
                valid_ids = [str(row[0]) for row in cursor.fetchall()]
                cursor.close()

                logger.info(f"SpecIds validés: {len(valid_ids)}/{len(spec_ids)}")
                return valid_ids

        except Exception as e:
            logger.error(f"Erreur validation SpecIds: {e}")
            return []