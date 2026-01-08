# Arborescence du module extraction - Structure organisée

## 📊 Vue d'ensemble après refactoring

```
extraction/
├── 📦 MODULES PYTHON REFACTORISÉS
│   ├── __init__.py              # Package principal
│   ├── html_parser.py           # Parsing HTML avec détection encodage
│   ├── database.py              # Interface MySQL optimisée
│   ├── image_processor.py       # Traitement images et URLs
│   ├── data_exporter.py         # Export multi-format (CSV, JSONL)
│   ├── analytics.py             # Analyse statistiques Matomo
│   ├── extractor.py             # Orchestrateur principal
│   └── cli.py                   # Interface ligne de commande
│
├── 🧪 TESTS ET QUALITÉ
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── test_html_parser.py
│   │   ├── test_image_processor.py
│   │   └── test_database.py
│   ├── pyproject.toml           # Configuration dépendances et outils
│   ├── .env.example             # Template variables environnement
│   └── .gitignore               # Exclusions Git
│
├── 📊 DONNÉES ORGANISÉES
│   └── data/
│       ├── input/               # SpecIds, analytics Matomo
│       ├── output/              # Extractions, rapports
│       ├── processed/           # Données intermédiaires
│       ├── archive/             # Données archivées
│       └── README.md            # Documentation gestion données
│
├── 📓 NOTEBOOKS EXPLORATION
│   └── notebooks/
│       ├── extractRCPFull.ipynb       # Exploration RCP complète
│       ├── extractFicheInfo.ipynb     # Dev fiches médicaments
│       ├── extractNotices.ipynb       # Notices patient
│       ├── extractSubstancesMarr.ipynb # Substances actives
│       ├── scrap-marr.ipynb           # Scraping web
│       └── README.md                   # Guide notebooks
│
├── 🛠️ SCRIPTS SPÉCIALISÉS
│   └── scripts/
│       └── final/               # Scripts production finalisés
│           ├── extract-rcp.py          # Extraction RCP avancée
│           ├── extract-fiches-infos.py # Fiches batch optimisé
│           ├── extract-matomo.py       # Export Matomo
│           ├── detect-duplicate-content.py  # Détection doublons
│           ├── duplicate-rcp-analysis.py    # Analyse duplicatas
│           ├── check-fiches.py         # Vérification fiches
│           ├── filter_5000.py          # Filtrage top médicaments
│           ├── 📊 Données spécialisées (JSONL, CSV, PNG, HTML)
│           └── README.md               # Documentation scripts
│
├── 🗂️ LEGACY (ARCHIVÉ)
│   └── legacy/
│       ├── extractRcp.py        # ➡️ extraction-cli extract --csv-format basic
│       ├── extractRcpMulti.py   # ➡️ extraction-cli extract --csv-format extended
│       ├── export_most_viewed.py # ➡️ extraction-cli analytics
│       ├── extractSubstances5000.py # ➡️ extraction-cli components
│       ├── chardetect.py        # ➡️ Intégré dans html_parser.py
│       └── README.md            # Guide migration legacy
│
└── 📚 DOCUMENTATION
    ├── docs/
    │   └── architecture.md      # Architecture technique détaillée
    ├── README.md                # Documentation principale
    └── ARBORESCENCE.md          # Ce fichier
```

## 🔄 Changements organisationnels effectués

### ✅ Refactoring modules
- **7 modules Python** créés avec architecture cohérente
- **Tests unitaires** pour validation continue
- **CLI unifié** remplaçant 4 scripts disparates
- **Configuration centralisée** avec pyproject.toml

### 🗂️ Réorganisation fichiers
- **legacy/** : Scripts obsolètes avec guide migration
- **data/** : Séparation input/output/processed/archive
- **notebooks/** : Centralisation exploration Jupyter
- **scripts/final/** : Scripts spécialisés conservés
- **docs/** : Documentation technique centralisée

### 🧹 Nettoyage effectué
- ❌ **Doublons supprimés** : fichiers identiques consolidés
- ❌ **Fichiers temporaires** : `.DS_Store`, cache, logs
- ❌ **Environnements virtuels** : venv déplacés hors repo
- ❌ **Outputs notebooks** : nettoyés pour Git
- ✅ **Structure cohérente** : nomenclature standardisée

## 📈 Migration des scripts legacy

### Correspondances exactes

| Script Legacy | Module/CLI moderne | Statut |
|---------------|-------------------|--------|
| `extractRcp.py` | `extraction-cli extract --csv-format basic` | ✅ Remplacé |
| `extractRcpMulti.py` | `extraction-cli extract --csv-format extended` | ✅ Remplacé |
| `export_most_viewed.py` | `extraction-cli analytics` | ✅ Remplacé |
| `extractSubstances5000.py` | `extraction-cli components` | ✅ Remplacé |
| `chardetect.py` | Intégré dans `html_parser.py` | ✅ Remplacé |

### Scripts final/ conservés
- **extract-rcp.py** : Version avancée avec features spécialisées
- **extract-fiches-infos.py** : Optimisations batch MySQL
- **detect-duplicate-content.py** : Algorithmes analyse doublons
- **duplicate-rcp-analysis.py** : Rapports visuels avancés

## 🎯 Utilisation selon besoin

### 💼 Usage quotidien → Module extraction
```bash
# CLI unifié pour 90% des cas
extraction-cli extract /html/files -o export.jsonl
extraction-cli analytics stats.csv -c 80 -o top.txt
extraction-cli components ids.txt -o composants.csv
```

### 🔬 Recherche/développement → Notebooks
```bash
# Exploration et prototypage
jupyter lab notebooks/extractRCPFull.ipynb
```

### 🛠️ Tâches spécialisées → Scripts final/
```bash
# Fonctionnalités avancées spécifiques
python scripts/final/detect-duplicate-content.py
python scripts/final/duplicate-rcp-analysis.py
```

### 🗂️ Migration/référence → Legacy
```bash
# Consultation pour migration ou comparaison
cat legacy/README.md
```

## 📊 Métriques de l'organisation

### Avant refactoring
- **Scripts** : 5 fichiers Python monolithiques
- **Duplication** : Code répété entre scripts
- **Tests** : Aucune validation automatisée
- **Documentation** : READMEs épars et incomplets
- **Organisation** : Fichiers mélangés dans un seul dossier

### Après refactoring
- **Modules** : 7 modules Python + CLI
- **Tests** : 3 fichiers de tests couvrant fonctions critiques
- **Documentation** : 6 fichiers markdown structurés
- **Organisation** : 5 dossiers thématiques clairement séparés
- **Migration** : Guide complet legacy → moderne

## 🚀 Avantages de la nouvelle structure

### 👨‍💻 Pour les développeurs
- **Modules réutilisables** vs scripts monolithiques
- **Tests automatisés** vs validation manuelle
- **Documentation structurée** vs commentaires épars
- **CLI unifié** vs scripts disparates

### 🏭 Pour la production
- **Performance optimisée** : parallélisme, cache, streaming
- **Gestion d'erreurs robuste** : logging, retry, validation
- **Configuration centralisée** : variables d'environnement
- **Monitoring** : métriques et diagnostics intégrés

### 📊 Pour l'analyse
- **Données organisées** : input/output/processed/archive
- **Formats standardisés** : JSONL, CSV normalisés
- **Pipeline ETL** : intégration facilitée
- **Extensibilité** : nouveaux formats et sources

## 🔮 Prochaines étapes

### Phase 1 : Validation (en cours)
- ✅ Tests sur échantillons de données
- ✅ Comparaison outputs legacy vs moderne
- ✅ Performance benchmarking
- 🔄 Feedback utilisateurs

### Phase 2 : Adoption progressive
- 📋 Formation équipes sur nouveau CLI
- 📋 Migration scripts d'automatisation
- 📋 Intégration dans CI/CD
- 📋 Monitoring production

### Phase 3 : Évolution
- 📋 Nouvelles fonctionnalités (API REST, IA)
- 📋 Optimisations performance
- 📋 Support nouveaux formats
- 📋 Dashboard temps réel

L'architecture est maintenant propre, maintenable et évolutive ! 🎉