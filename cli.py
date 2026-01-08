"""
Interface CLI pour l'extraction de données RCP.

Ce module fournit une interface en ligne de commande
pour toutes les opérations d'extraction.
"""

import argparse
import logging
import os
import sys
from pathlib import Path

from .analytics import AnalyticsProcessor
from .database import DatabaseConfig
from .extractor import RCPExtractor

logger = logging.getLogger(__name__)


def setup_logging(level: str = "INFO"):
    """Configure le système de logging."""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


def cmd_extract(args):
    """Commande d'extraction principale."""
    db_config = DatabaseConfig(
        host=args.db_host,
        user=args.db_user,
        password=args.db_password,
        database=args.db_name
    )

    extractor = RCPExtractor(
        db_config=db_config,
        html_dir=args.html_dir,
        enable_images=args.enable_images,
        max_workers=args.processes
    )

    if args.format == 'jsonl':
        extractor.extract_to_jsonl(
            output_file=args.output,
            pattern=args.pattern,
            limit=args.limit
        )
    else:
        extractor.extract_to_csv(
            output_file=args.output,
            csv_format=args.csv_format,
            pattern=args.pattern,
            limit=args.limit
        )

    print(f"✅ Extraction terminée: {args.output}")


def cmd_components(args):
    """Commande d'extraction des composants."""
    db_config = DatabaseConfig(
        host=args.db_host,
        user=args.db_user,
        password=args.db_password,
        database=args.db_name
    )

    extractor = RCPExtractor(
        db_config=db_config,
        html_dir=Path(".")  # Non utilisé pour cette commande
    )

    extractor.extract_components_for_specs(
        spec_ids_file=args.spec_ids_file,
        output_csv=args.output
    )

    print(f"✅ Extraction composants terminée: {args.output}")


def cmd_analytics(args):
    """Commande d'analyse des statistiques."""
    analytics = AnalyticsProcessor()

    spec_ids = analytics.get_specids_for_coverage(
        df=analytics.load_and_prepare_analytics(args.analytics_csv),
        coverage_percent=args.coverage
    )

    # Export vers fichier ou stdout
    if args.output:
        analytics.export_spec_ids_list(spec_ids, args.output)
        print(f"✅ SpecIds exportés: {args.output}")
    else:
        for spec_id in spec_ids:
            print(spec_id)


def cmd_report(args):
    """Commande de génération de rapport."""
    analytics = AnalyticsProcessor()

    df = analytics.load_and_prepare_analytics(args.analytics_csv)
    analytics.export_analytics_report(df, args.output)

    print(f"✅ Rapport généré: {args.output}")


def create_parser():
    """Crée le parser CLI principal."""
    parser = argparse.ArgumentParser(
        description='Extraction de données RCP',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples d'utilisation:

  # Extraction basique vers JSONL
  python cli.py extract /path/to/html -o export.jsonl

  # Extraction vers CSV avec traitement parallèle
  python cli.py extract /path/to/html -o export.csv -f csv --processes 4

  # Extraction des composants pour une liste de SpecIds
  python cli.py components spec_ids.txt -o composants.csv

  # Analyse des top consultés (80% de couverture)
  python cli.py analytics consultations.csv -c 80 -o top_specs.txt

  # Génération de rapport analytics
  python cli.py report consultations.csv -o rapport.md
        """
    )

    parser.add_argument(
        '--log-level',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default='INFO',
        help='Niveau de logging'
    )

    subparsers = parser.add_subparsers(dest='command', help='Commandes disponibles')

    # Commande extract
    extract_parser = subparsers.add_parser(
        'extract',
        help='Extraction des données RCP depuis HTML'
    )
    extract_parser.add_argument(
        'html_dir',
        type=Path,
        help='Répertoire contenant les fichiers HTML'
    )
    extract_parser.add_argument(
        '-o', '--output',
        type=Path,
        required=True,
        help='Fichier de sortie'
    )
    extract_parser.add_argument(
        '-f', '--format',
        choices=['jsonl', 'csv'],
        default='jsonl',
        help='Format de sortie'
    )
    extract_parser.add_argument(
        '--csv-format',
        choices=['basic', 'extended'],
        default='basic',
        help='Format CSV (basic ou extended)'
    )
    extract_parser.add_argument(
        '--pattern',
        default='R*.htm',
        help='Pattern des fichiers à traiter'
    )
    extract_parser.add_argument(
        '--limit',
        type=int,
        help='Limite du nombre de fichiers à traiter'
    )
    extract_parser.add_argument(
        '--enable-images',
        action='store_true',
        help='Active le traitement des images'
    )
    extract_parser.add_argument(
        '-p', '--processes',
        type=int,
        default=os.cpu_count(),
        help='Nombre de processus parallèles'
    )

    # Paramètres base de données pour extract
    extract_parser.add_argument('--db-host', default='localhost', help='Hôte MySQL')
    extract_parser.add_argument('--db-user', default='root', help='Utilisateur MySQL')
    extract_parser.add_argument('--db-password', default='mysql', help='Mot de passe MySQL')
    extract_parser.add_argument('--db-name', default='pdbm_bdd', help='Nom de la base')

    # Commande components
    comp_parser = subparsers.add_parser(
        'components',
        help='Extraction des composants pour une liste de SpecIds'
    )
    comp_parser.add_argument(
        'spec_ids_file',
        type=Path,
        help='Fichier contenant les SpecIds (un par ligne)'
    )
    comp_parser.add_argument(
        '-o', '--output',
        type=Path,
        required=True,
        help='Fichier CSV de sortie'
    )

    # Paramètres base de données pour components
    comp_parser.add_argument('--db-host', default='localhost', help='Hôte MySQL')
    comp_parser.add_argument('--db-user', default='root', help='Utilisateur MySQL')
    comp_parser.add_argument('--db-password', default='mysql', help='Mot de passe MySQL')
    comp_parser.add_argument('--db-name', default='pdbm_bdd', help='Nom de la base')

    # Commande analytics
    analytics_parser = subparsers.add_parser(
        'analytics',
        help='Analyse des statistiques de consultation'
    )
    analytics_parser.add_argument(
        'analytics_csv',
        type=Path,
        help='Fichier CSV des statistiques'
    )
    analytics_parser.add_argument(
        '-c', '--coverage',
        type=float,
        required=True,
        help='Pourcentage de couverture souhaité'
    )
    analytics_parser.add_argument(
        '-o', '--output',
        type=Path,
        help='Fichier de sortie (sinon stdout)'
    )

    # Commande report
    report_parser = subparsers.add_parser(
        'report',
        help='Génération de rapport analytics'
    )
    report_parser.add_argument(
        'analytics_csv',
        type=Path,
        help='Fichier CSV des statistiques'
    )
    report_parser.add_argument(
        '-o', '--output',
        type=Path,
        required=True,
        help='Fichier de rapport de sortie'
    )

    return parser


def main():
    """Point d'entrée principal."""
    parser = create_parser()
    args = parser.parse_args()

    # Configuration du logging
    setup_logging(args.log_level)

    if not args.command:
        parser.print_help()
        sys.exit(1)

    try:
        if args.command == 'extract':
            if not args.html_dir.exists():
                print(f"❌ Répertoire HTML non trouvé: {args.html_dir}")
                sys.exit(1)
            cmd_extract(args)

        elif args.command == 'components':
            if not args.spec_ids_file.exists():
                print(f"❌ Fichier SpecIds non trouvé: {args.spec_ids_file}")
                sys.exit(1)
            cmd_components(args)

        elif args.command == 'analytics':
            if not args.analytics_csv.exists():
                print(f"❌ Fichier analytics non trouvé: {args.analytics_csv}")
                sys.exit(1)
            cmd_analytics(args)

        elif args.command == 'report':
            if not args.analytics_csv.exists():
                print(f"❌ Fichier analytics non trouvé: {args.analytics_csv}")
                sys.exit(1)
            cmd_report(args)

    except KeyboardInterrupt:
        print("\n❌ Opération interrompue par l'utilisateur")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Erreur: {e}")
        print(f"❌ Erreur: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()