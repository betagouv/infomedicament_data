"""Tests pour le module html_parser."""

from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from extraction.html_parser import RCPParser


class TestRCPParser:
    """Tests pour la classe RCPParser."""

    @pytest.fixture
    def parser(self):
        """Fixture pour créer un parser RCP."""
        return RCPParser()

    @pytest.fixture
    def sample_html(self):
        """Fixture avec un HTML RCP de test."""
        return """
        <html>
            <body>
                <p><a name="RcpDenomination"></a></p>
                <p class="AmmCorpsTexteGras">DOLIPRANE 500 mg comprimé</p>

                <p><a name="RcpSecuritePreclinique"></a></p>
                <p class="AmmCorpsTexte">Sécurité préclinique ligne 1</p>
                <p class="AmmCorpsTexte">Sécurité préclinique ligne 2</p>
                <p class="AmmAnnexeTitre">Fin section</p>

                <p><a name="RcpPrecEmpl"></a></p>
                <p class="AmmCorpsTexte">Précautions d'emploi</p>

                <p class="AmmCorpsTexteGras">Quelque part code ATC : J01AA02</p>
            </body>
        </html>
        """

    def test_extract_cis_from_filename(self, parser):
        """Test extraction CIS depuis nom de fichier."""
        # Test format R
        assert parser.extract_cis_from_filename(Path("R123456.htm")) == "123456"

        # Test format N
        assert parser.extract_cis_from_filename(Path("N789012.htm")) == "789012"

        # Test autre format
        assert parser.extract_cis_from_filename(Path("test.htm")) == "test"

    def test_extract_denomination(self, parser, sample_html):
        """Test extraction de la dénomination."""
        soup = BeautifulSoup(sample_html, "html.parser")
        denomination = parser.extract_denomination(soup)
        assert denomination == "DOLIPRANE 500 mg comprimé"

    def test_extract_code_atc(self, parser, sample_html):
        """Test extraction du code ATC."""
        soup = BeautifulSoup(sample_html, "html.parser")
        code_atc = parser.extract_code_atc(soup)
        assert code_atc == "J01AA02"

    def test_extract_section_by_anchor(self, parser, sample_html):
        """Test extraction d'une section par ancre."""
        soup = BeautifulSoup(sample_html, "html.parser")

        # Test section sécurité préclinique
        section = parser.extract_section_by_anchor(soup, "RcpSecuritePreclinique")
        assert len(section) == 2
        assert section[0] == "Sécurité préclinique ligne 1"
        assert section[1] == "Sécurité préclinique ligne 2"

        # Test section précautions d'emploi
        section = parser.extract_section_by_anchor(soup, "RcpPrecEmpl")
        assert len(section) == 1
        assert section[0] == "Précautions d'emploi"

        # Test section inexistante
        section = parser.extract_section_by_anchor(soup, "RcpInexistant")
        assert section == []

    def test_extract_all_sections(self, parser, sample_html):
        """Test extraction de toutes les sections."""
        soup = BeautifulSoup(sample_html, "html.parser")
        sections = parser.extract_all_sections(soup)

        assert "securite_preclinique" in sections
        assert "precautions_emploi" in sections
        assert len(sections["securite_preclinique"]) == 2
        assert len(sections["precautions_emploi"]) == 1

    def test_detect_encoding_fallback(self, parser):
        """Test fallback d'encodage sur fichier inexistant."""
        encoding = parser.detect_encoding(Path("/inexistant.htm"))
        assert encoding == "utf-8"
