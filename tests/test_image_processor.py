"""Tests pour le module image_processor."""

import pytest

from extraction.image_processor import ImageProcessor


class TestImageProcessor:
    """Tests pour la classe ImageProcessor."""

    @pytest.fixture
    def processor(self):
        """Fixture pour créer un processeur d'images."""
        return ImageProcessor()

    def test_process_images_in_html(self, processor):
        """Test traitement des images dans HTML."""
        html_content = """
        <p class="AmmCorpsTexte">
            Voici une image: <img src="../images/test.png" alt="Test">
        </p>
        """

        processed = processor.process_images_in_html(html_content)

        # Vérifier que l'URL relative a été convertie
        assert "../images/test.png" not in processed
        assert (
            "https://cellar-c2.services.clever-cloud.com/info-medicaments/exports/images/test.png"
            in processed
        )
        assert (
            '<img src="https://cellar-c2.services.clever-cloud.com/'
            'info-medicaments/exports/images/test.png" alt="Test" />' in processed
        )

    def test_process_images_multiple(self, processor):
        """Test traitement de multiples images."""
        html_content = """
        <p>
            <img src="../images/img1.jpg" class="image">
            <img alt="Test" src="../images/img2.png">
        </p>
        """

        processed = processor.process_images_in_html(html_content)

        # Vérifier que les deux images ont été traitées
        assert "img1.jpg" in processed
        assert "img2.png" in processed
        assert "../images/" not in processed
        assert "cellar-c2.services.clever-cloud.com" in processed

    def test_process_images_no_images(self, processor):
        """Test avec HTML sans images."""
        html_content = "<p>Texte sans images</p>"
        processed = processor.process_images_in_html(html_content)
        assert processed == html_content

    def test_process_images_empty_content(self, processor):
        """Test avec contenu vide."""
        assert processor.process_images_in_html("") == ""
        assert processor.process_images_in_html(None) is None

    def test_extract_image_urls(self, processor):
        """Test extraction des URLs d'images."""
        html_content = """
        <img src="image1.jpg">
        <img alt="test" src="https://example.com/image2.png">
        <p>Texte</p>
        """

        urls = processor.extract_image_urls(html_content)
        assert len(urls) == 2
        assert "image1.jpg" in urls
        assert "https://example.com/image2.png" in urls

    def test_validate_image_url(self, processor):
        """Test validation des URLs d'images."""
        # URLs valides
        assert processor.validate_image_url("https://example.com/image.jpg")
        assert processor.validate_image_url("http://test.com/photo.png")
        assert processor.validate_image_url(f"{processor.base_url}/test.gif")

        # URLs invalides
        assert not processor.validate_image_url("")
        assert not processor.validate_image_url("invalid-url")
        assert not processor.validate_image_url("https://example.com/file.txt")

    def test_count_images_in_content(self, processor):
        """Test comptage des images."""
        html_content = """
        <img src="img1.jpg">
        <p>Texte</p>
        <img src="img2.png" alt="test">
        """

        count = processor.count_images_in_content(html_content)
        assert count == 2

        # Test avec contenu vide
        assert processor.count_images_in_content("") == 0
        assert processor.count_images_in_content(None) == 0

    def test_get_image_info(self, processor):
        """Test récupération d'informations détaillées."""
        html_content = """
        <img src="../images/rel1.jpg">
        <img src="https://example.com/abs1.png">
        <img src="../images/rel2.gif">
        """

        info = processor.get_image_info(html_content)

        assert info["count"] == 3
        assert info["relative_count"] == 2
        assert info["absolute_count"] == 1
        assert len(info["relative_urls"]) == 2
        assert len(info["absolute_urls"]) == 1
