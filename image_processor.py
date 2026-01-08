"""
Traitement des images dans les documents RCP.

Ce module fournit des outils pour traiter les URLs d'images
et convertir les chemins relatifs en URLs absolues.
"""

import logging
import re
from typing import Optional

logger = logging.getLogger(__name__)


class ImageProcessor:
    """Processeur pour les images dans les documents RCP."""

    def __init__(self, base_url: str = "https://cellar-c2.services.clever-cloud.com/info-medicaments/exports/images/"):
        """
        Initialise le processeur d'images.

        Args:
            base_url: URL de base pour les images
        """
        self.base_url = base_url.rstrip('/')
        self.img_pattern = re.compile(
            r'<img([^>]*?)src="\.\.\/images\/([^"]+)"([^>]*?)>',
            re.IGNORECASE
        )

    def process_images_in_html(self, html_content: str) -> str:
        """
        Traite les balises img dans le contenu HTML.

        Convertit les URLs relatives en URLs absolues et assure
        la conformité W3C des balises.

        Args:
            html_content: Contenu HTML à traiter

        Returns:
            Contenu HTML avec URLs d'images mises à jour
        """
        if not html_content:
            return html_content

        def replace_img(match) -> str:
            before_src = match.group(1)
            image_path = match.group(2)
            after_src = match.group(3)

            # Construire l'URL absolue
            absolute_url = f"{self.base_url}/{image_path}"

            # Reconstruire la balise avec fermeture W3C
            return f'<img{before_src}src="{absolute_url}"{after_src} />'

        processed_content = self.img_pattern.sub(replace_img, html_content)

        # Logger si des images ont été trouvées
        if '<img' in processed_content and processed_content != html_content:
            logger.debug(f"Images traitées dans le contenu HTML")

        return processed_content

    def extract_image_urls(self, html_content: str) -> list[str]:
        """
        Extrait toutes les URLs d'images du contenu HTML.

        Args:
            html_content: Contenu HTML à analyser

        Returns:
            Liste des URLs d'images trouvées
        """
        if not html_content:
            return []

        # Pattern pour extraire les URLs src des balises img
        src_pattern = re.compile(r'<img[^>]*src="([^"]+)"[^>]*>', re.IGNORECASE)
        urls = src_pattern.findall(html_content)

        logger.debug(f"URLs d'images extraites: {len(urls)}")
        return urls

    def validate_image_url(self, url: str) -> bool:
        """
        Valide une URL d'image.

        Args:
            url: URL à valider

        Returns:
            True si l'URL semble valide
        """
        if not url:
            return False

        # Vérifier le format de base
        if not url.startswith(('http://', 'https://', self.base_url)):
            return False

        # Vérifier l'extension
        valid_extensions = ('.jpg', '.jpeg', '.png', '.gif', '.svg', '.webp')
        return any(url.lower().endswith(ext) for ext in valid_extensions)

    def count_images_in_content(self, html_content: str) -> int:
        """
        Compte le nombre d'images dans le contenu HTML.

        Args:
            html_content: Contenu HTML à analyser

        Returns:
            Nombre d'images trouvées
        """
        if not html_content:
            return 0

        img_tags = re.findall(r'<img[^>]*>', html_content, re.IGNORECASE)
        return len(img_tags)

    def get_image_info(self, html_content: str) -> dict:
        """
        Récupère des informations détaillées sur les images.

        Args:
            html_content: Contenu HTML à analyser

        Returns:
            Dictionnaire avec les informations sur les images
        """
        if not html_content:
            return {'count': 0, 'urls': [], 'relative_count': 0, 'absolute_count': 0}

        all_urls = self.extract_image_urls(html_content)
        relative_urls = [url for url in all_urls if url.startswith('../images/')]
        absolute_urls = [url for url in all_urls if url.startswith(('http://', 'https://'))]

        return {
            'count': len(all_urls),
            'urls': all_urls,
            'relative_count': len(relative_urls),
            'absolute_count': len(absolute_urls),
            'relative_urls': relative_urls,
            'absolute_urls': absolute_urls
        }