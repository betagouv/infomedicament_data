# Données d'extraction - RCP et Analytics

Ce dossier contient les données d'entrée et de sortie pour l'extraction RCP.

## 📁 Structure des données

```
data/
├── input/                    # Données d'entrée
│   ├── spec_ids/            # Listes de SpecIds
│   ├── analytics/           # Données analytics Matomo
│   └── config/              # Fichiers de configuration
├── output/                  # Données de sortie
│   ├── extractions/         # Extractions RCP
│   ├── analytics/           # Analyses statistiques
│   └── components/          # Composants et substances
├── processed/               # Données intermédiaires
└── archive/                 # Données archivées
```

## 📊 Types de fichiers

### Données d'entrée

#### Listes SpecIds
- **Format** : Fichier texte, un SpecId par ligne
- **Exemples** :
  - `5000_medicaments.csv` : Top 5000 médicaments les plus consultés
  - `80_pourcent.csv` : SpecIds couvrant 80% du trafic
  - `5000_substances.csv` : Top substances actives

#### Analytics Matomo
- **Format** : CSV avec colonnes Nom, Visites
- **Exemples** :
  - `page_views.csv` : Données brutes Matomo
  - `page_views_ok.csv` : Données nettoyées et validées

### Données de sortie

#### Extractions RCP
- **Formats** : JSONL (structuré), CSV (tabulaire)
- **Exemples** :
  - `rcp_complet.jsonl` : Extraction complète tous SpecIds
  - `rcp_partiel.jsonl` : Extraction échantillon
  - `export_RCP.jsonl` : Export formaté pour analyse

#### Extractions spécialisées
- **Formats** : JSONL avec schémas spécifiques
- **Exemples** :
  - `fiches_infos.jsonl` : Fiches médicaments détaillées
  - `export_notices_partiel.jsonl` : Notices patient
  - `export.jsonl` : Export générique

## 🔧 Conventions de nommage

### Fichiers d'entrée
```
{type}_{description}.{extension}
# Exemples :
spec_ids_5000.txt
analytics_2024_q1.csv
config_production.json
```

### Fichiers de sortie
```
{type}_{scope}_{timestamp}.{extension}
# Exemples :
rcp_extraction_20240923.jsonl
analytics_report_september.csv
components_5000_final.csv
```

### Fichiers intermédiaires
```
{process}_{step}_{id}.{extension}
# Exemples :
parsing_step1_abc123.tmp
validation_errors_20240923.log
cache_mappings_production.json
```

## 📈 Gestion des volumes

### Tailles typiques
- **SpecIds (5000)** : ~50 KB
- **Analytics complet** : ~3-6 MB
- **RCP extraction partielle** : ~25 MB
- **RCP extraction complète** : ~4 GB
- **Fiches infos complètes** : ~100 MB

### Optimisations storage
- **Compression** : Utiliser gzip pour gros fichiers
- **Partitioning** : Diviser par date ou lot
- **Archivage** : Déplacer anciennes versions

## 🚀 Usage avec le module extraction

### Extraction standard
```bash
# Vers ce dossier data/
python -m extraction.cli extract /html/files -o data/output/rcp_$(date +%Y%m%d).jsonl
```

### Analytics
```bash
# Depuis ce dossier data/
python -m extraction.cli analytics data/input/page_views.csv -c 80 -o data/output/top_80pct.txt
```

### Composants
```bash
# Entre ce dossier data/
python -m extraction.cli components data/input/5000_medicaments.csv -o data/output/components_5000.csv
```

## 🔍 Scripts de validation

### Vérification intégrité
```bash
# Validation format JSONL
python -c "
import json
with open('data/output/rcp_extraction.jsonl') as f:
    for i, line in enumerate(f):
        try:
            json.loads(line)
        except:
            print(f'Erreur ligne {i+1}')
"
```

### Statistiques rapides
```bash
# Nombre d'entrées JSONL
wc -l data/output/*.jsonl

# Taille des fichiers
du -h data/output/*

# SpecIds uniques
cut -d',' -f1 data/output/extraction.csv | sort | uniq | wc -l
```

## 📋 Maintenance

### Nettoyage périodique
- **Archiver** extractions > 6 mois
- **Compresser** gros fichiers peu utilisés
- **Supprimer** fichiers temporaires
- **Valider** intégrité des données critiques

### Backup
- **Données d'entrée** : Backup quotidien
- **Extractions critiques** : Backup immédiat
- **Archives** : Backup mensuel
- **Logs** : Conservation 3 mois

### Monitoring
- **Espace disque** : Alerte si >80%
- **Corruption** : Validation automatique
- **Performance** : Temps d'accès fichiers
- **Usage** : Statistiques d'utilisation

## 🔗 Intégration pipeline

### ETL automatisé
```bash
#!/bin/bash
# Pipeline quotidien
DATE=$(date +%Y%m%d)

# 1. Extraction
python -m extraction.cli extract /html/files -o data/output/rcp_${DATE}.jsonl

# 2. Validation
python scripts/validate_extraction.py data/output/rcp_${DATE}.jsonl

# 3. Archive
gzip data/output/rcp_${DATE}.jsonl
mv data/output/rcp_${DATE}.jsonl.gz data/archive/
```

### Intégration BI
- **Export CSV** : Compatible outils BI
- **Format JSONL** : Import direct bases NoSQL
- **APIs** : Endpoints pour accès programmatique
- **Dashboards** : Connexion directe fichiers