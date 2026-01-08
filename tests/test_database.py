"""Tests pour le module database."""

from unittest.mock import MagicMock, Mock, patch

import pandas as pd
import pytest

from extraction.database import DatabaseConfig, DatabaseConnector


class TestDatabaseConfig:
    """Tests pour la classe DatabaseConfig."""

    def test_default_config(self):
        """Test configuration par défaut."""
        config = DatabaseConfig()
        assert config.host == "localhost"
        assert config.port == 3306
        assert config.user == "root"
        assert config.password == "mysql"
        assert config.database == "pdbm_bdd"

    def test_custom_config(self):
        """Test configuration personnalisée."""
        config = DatabaseConfig(
            host="remote-db",
            port=3307,
            user="custom_user",
            password="custom_pass",
            database="custom_db",
        )
        assert config.host == "remote-db"
        assert config.port == 3307
        assert config.user == "custom_user"

    def test_get_connection_params(self):
        """Test récupération des paramètres de connexion."""
        config = DatabaseConfig()
        params = config.get_connection_params()

        expected_keys = {"host", "port", "user", "password", "database", "charset"}
        assert set(params.keys()) == expected_keys
        assert params["host"] == "localhost"
        assert params["port"] == 3306


class TestDatabaseConnector:
    """Tests pour la classe DatabaseConnector."""

    @pytest.fixture
    def config(self):
        """Fixture pour la configuration."""
        return DatabaseConfig()

    @pytest.fixture
    def connector(self, config):
        """Fixture pour le connecteur."""
        return DatabaseConnector(config)

    @patch("extraction.database.mysql.connector.connect")
    def test_connect_success(self, mock_connect, connector):
        """Test connexion réussie."""
        mock_connection = MagicMock()
        mock_connect.return_value = mock_connection

        result = connector.connect()

        assert result == mock_connection
        mock_connect.assert_called_once_with(**connector.config.get_connection_params())

    @patch("extraction.database.mysql.connector.connect")
    def test_connect_failure(self, mock_connect, connector):
        """Test échec de connexion."""
        mock_connect.side_effect = Exception("Connection failed")

        with pytest.raises(Exception, match="Connection failed"):
            connector.connect()

    @patch("extraction.database.mysql.connector.connect")
    def test_context_manager(self, mock_connect, connector):
        """Test utilisation en context manager. On vérifie notamment que la connexion se ferme."""
        mock_connection = Mock()
        mock_connection.is_connected.return_value = True
        mock_connect.return_value = mock_connection

        with connector as conn:
            assert conn == mock_connection

        mock_connection.close.assert_called_once()

    @patch("extraction.database.pd.read_sql")
    @patch("extraction.database.mysql.connector.connect")
    def test_load_spec_doc_mapping(self, mock_connect, mock_read_sql, connector):
        """Test chargement du mapping SpecId/DocPath.
        On teste notamment le format du DataFrame retourné.
        """
        mock_connection = MagicMock()
        mock_connect.return_value = mock_connection

        # Mock du DataFrame retourné
        expected_df = pd.DataFrame(
            {
                "SpecId": [123456, 789012],
                "DocId": [1, 2],
                "DocPath": ["R123456.htm", "R789012.htm"],
            }
        )
        mock_read_sql.return_value = expected_df

        result = connector.load_spec_doc_mapping()

        assert len(result) == 2
        assert "SpecId" in result.columns
        assert "DocPath" in result.columns
        mock_read_sql.assert_called_once()

    @patch("extraction.database.mysql.connector.connect")
    def test_fetch_components_for_spec(self, mock_connect, connector):
        """Test récupération des composants pour un SpecId.
        Il y a plusieurs composants possibles par SpecId. On vérifie que le code
        itère bien sur le curseur quand c'est le cas.
        """
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_connection.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_connection
        # This ensures 'with self.connect() as conn' returns themock_connection
        mock_connection.__enter__.return_value = mock_connection
        # This ensures 'with conn.cursor() as cursor' returns the mock_cursor
        mock_cursor.__enter__.return_value = mock_cursor

        # Mock des résultats
        mock_cursor.fetchall.return_value = [
            ("SUBS001", "Paracetamol"),
            ("SUBS002", "Caféine"),
        ]

        result = connector.fetch_components_for_spec("123456")

        assert len(result) == 2
        assert result[0] == ("SUBS001", "Paracetamol")
        assert result[1] == ("SUBS002", "Caféine")
        mock_cursor.execute.assert_called_once()
        mock_cursor.close.assert_called_once()

    @patch("extraction.database.mysql.connector.connect")
    def test_get_spec_id_from_docpath(self, mock_connect, connector):
        """Test récupération SpecId depuis DocPath."""
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_connection.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_connection

        # This ensures 'with self.connect() as conn' returns themock_connection
        mock_connection.__enter__.return_value = mock_connection
        # This ensures 'with conn.cursor() as cursor' returns the mock_cursor
        mock_cursor.__enter__.return_value = mock_cursor

        # Mock résultat trouvé
        mock_cursor.fetchone.return_value = (123456,)

        result = connector.get_spec_id_from_docpath("R123456.htm")
        assert result == 123456

        # Mock aucun résultat
        mock_cursor.fetchone.return_value = None
        result = connector.get_spec_id_from_docpath("inexistant.htm")
        assert result is None

    @patch("extraction.database.mysql.connector.connect")
    def test_validate_spec_ids(self, mock_connect, connector):
        """Test validation des SpecIds."""
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_connection.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_connection
        # This ensures 'with self.connect() as conn' returns themock_connection
        mock_connection.__enter__.return_value = mock_connection
        # This ensures 'with conn.cursor() as cursor' returns the mock_cursor
        mock_cursor.__enter__.return_value = mock_cursor

        # Mock des SpecIds valides
        mock_cursor.fetchall.return_value = [(123456,), (789012,)]

        spec_ids = ["123456", "789012", "999999"]  # 999999 invalide
        result = connector.validate_spec_ids(spec_ids)

        assert len(result) == 2
        assert "123456" in result
        assert "789012" in result
        assert "999999" not in result

        # Test avec liste vide
        result = connector.validate_spec_ids([])
        assert result == []
