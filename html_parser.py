"""
Parsing HTML pour les documents RCP.

Ce module fournit des outils pour extraire les informations structurées
depuis les fichiers HTML des RCP (Résumé des Caractéristiques du Produit).
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional

import chardet
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class RCPParser:
    """Analyseur HTML pour les documents RCP."""

    def __init__(self):
        """Initialise l'analyseur RCP."""
        self.sections_map = {
            'RcpSecuritePreclinique': 'securite_preclinique',
            'RcpPrecEmpl': 'precautions_emploi',
            'RcpDenomination': 'denomination',
            'RcpContreindications': 'contre_indications',
            'RcpFertGrossAllait': 'fertilite_grossesse_allaitement'
        }

    def detect_encoding(self, file_path: Path) -> str:
        """Détecte l'encodage d'un fichier HTML."""
        try:
            with open(file_path, 'rb') as f:
                raw_data = f.read()
                result = chardet.detect(raw_data)
                encoding = result.get('encoding') or 'utf-8'
                logger.debug(f"Encodage détecté pour {file_path}: {encoding}")
                return encoding
        except Exception as e:
            logger.warning(f"Erreur détection encodage {file_path}: {e}")
            return 'utf-8'

    def parse_html_file(self, file_path: Path) -> BeautifulSoup:
        """Parse un fichier HTML avec détection d'encodage."""
        encoding = self.detect_encoding(file_path)

        try:
            with open(file_path, 'rb') as f:
                raw_data = f.read()
                soup = BeautifulSoup(
                    raw_data.decode(encoding, errors='ignore'),
                    'html.parser'
                )
                return soup
        except Exception as e:
            logger.error(f"Erreur parsing HTML {file_path}: {e}")
            raise

    def extract_cis_from_filename(self, file_path: Path) -> str:
        """Extrait le code CIS depuis le nom de fichier."""
        filename = file_path.name
        # Format: R123456.htm ou N123456.htm
        if filename.startswith(('R', 'N')):
            cis = filename[1:].split('.htm')[0]
            return cis
        return filename.split('.htm')[0]

    def extract_section_by_anchor(self, soup: BeautifulSoup, anchor_name: str) -> List[str]:
        """Extrait une section RCP par nom d'ancre."""
        contents = []
        anchor = soup.find('a', attrs={'name': anchor_name})

        if not anchor:
            logger.debug(f"Ancre {anchor_name} non trouvée")
            return contents

        parent = anchor.find_parent()
        if not parent:
            return contents

        next_p = parent.find_next('p')
        while next_p and 'AmmCorpsTexte' in next_p.get('class', []):
            text = next_p.get_text(strip=True)
            if text:
                contents.append(text)
            next_p = next_p.find_next_sibling('p')

        logger.debug(f"Section {anchor_name}: {len(contents)} paragraphes extraits")
        return contents

    def extract_section_html(self, soup: BeautifulSoup, anchor_name: str) -> List[str]:
        """Extrait une section RCP avec HTML préservé."""
        contents = []
        anchor = soup.find('a', attrs={'name': anchor_name})

        if not anchor:
            return contents

        parent = anchor.find_parent()
        if not parent:
            return contents

        next_p = parent.find_next('p')
        while next_p and 'AmmCorpsTexte' in next_p.get('class', []):
            html_content = str(next_p)
            if html_content.strip():
                contents.append(html_content)
            next_p = next_p.find_next_sibling('p')

        return contents

    def extract_denomination(self, soup: BeautifulSoup) -> str:
        """Extrait la dénomination du médicament."""
        anchor = soup.find('a', attrs={'name': 'RcpDenomination'})
        if anchor:
            parent = anchor.find_parent()
            next_p = parent.find_next('p', class_='AmmCorpsTexteGras')
            if next_p:
                return next_p.get_text(strip=True)
        return ""

    def extract_code_atc(self, soup: BeautifulSoup) -> str:
        """Extrait le code ATC."""
        paragraphs = soup.find_all('p', class_='AmmCorpsTexteGras')
        for p in paragraphs:
            text = p.get_text(strip=True)
            if "code ATC : " in text:
                code_atc = text.split("code ATC : ", 1)[1].strip()
                return code_atc
        return ""

    def extract_all_sections(self, soup: BeautifulSoup) -> Dict[str, List[str]]:
        """Extrait toutes les sections définies."""
        sections = {}
        for anchor_name, section_key in self.sections_map.items():
            sections[section_key] = self.extract_section_by_anchor(soup, anchor_name)
        return sections

    def parse_rcp_file(self, file_path: Path) -> Dict:
        """Parse complètement un fichier RCP."""
        try:
            soup = self.parse_html_file(file_path)
            cis = self.extract_cis_from_filename(file_path)

            # Extractions principales
            denomination = self.extract_denomination(soup)
            code_atc = self.extract_code_atc(soup)
            sections = self.extract_all_sections(soup)

            result = {
                'cis': cis,
                'file_path': str(file_path),
                'denomination': denomination,
                'code_atc': code_atc,
                **sections
            }

            logger.info(f"RCP parsé avec succès: {file_path.name} (CIS: {cis})")
            return result

        except Exception as e:
            logger.error(f"Erreur parsing RCP {file_path}: {e}")
            raise