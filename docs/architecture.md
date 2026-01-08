# Architecture technique - Extraction RCP

## Vue d'ensemble

Système d'extraction automatisée de données depuis les fichiers RCP (Résumé des Caractéristiques du Produit) avec support multi-format et traitement parallèle.

## Flux de données

```
[HTML Files] → [Parser] → [Database] → [Processor] → [Exporter]
                   ↓          ↓           ↓           ↓
              [Encoding]  [Mappings]  [Images]   [CSV/JSON]
              [Sections]  [Components] [URLs]    [Analytics]
```

## Modules

### 1. HTML Parser (`html_parser.py`)
**Rôle** : Parsing et extraction depuis fichiers HTML RCP

**Fonctionnalités** :
- Détection automatique d'encodage (chardet)
- Extraction par ancres RCP standardisées
- Support HTML préservé ou texte nettoyé
- Extraction de métadonnées (CIS, dénomination, code ATC)

**Sections supportées** :
- `RcpSecuritePreclinique` → `securite_preclinique`
- `RcpPrecEmpl` → `precautions_emploi`
- `RcpDenomination` → `denomination`
- `RcpContreindications` → `contre_indications`
- `RcpFertGrossAllait` → `fertilite_grossesse_allaitement`

### 2. Database (`database.py`)
**Rôle** : Interface avec MySQL pour métadonnées et composants

**Tables utilisées** :
- `Spec_Doc` : Mapping SpecId → DocId
- `Document` : Mapping DocId → DocPath (fichier HTML)
- `Composant` : Mapping SpecId → SubsId + NomId
- `Subs_Nom` : Mapping SubsId/NomId → NomLib
- `Element` : Mapping SpecId → ElmtNom (forme pharmaceutique)

**Optimisations** :
- Cache global des mappings en mémoire
- Requêtes par batch pour validation
- Context manager pour connexions
- Pandas pour gestion DataFrames

### 3. Image Processor (`image_processor.py`)
**Rôle** : Traitement des images dans le contenu HTML

**Fonctionnalités** :
- Conversion URLs relatives → absolues
- Pattern matching regex optimisé
- Conformité W3C des balises `<img>`
- Validation et extraction d'URLs

**Transformation** :
```html
<!-- Avant -->
<img src="../images/molecule.png" alt="Structure">

<!-- Après -->
<img src="https://cellar-c2.services.clever-cloud.com/info-medicaments/exports/images/molecule.png" alt="Structure" />
```

### 4. Data Exporter (`data_exporter.py`)
**Rôle** : Export vers différents formats

**Formats supportés** :
- **JSON Lines** : Format structuré pour analyse
- **CSV basique** : Compatible extractRcp.py (SubsId)
- **CSV étendu** : Compatible extractRcpMulti.py (NomLib + Element)
- **Listes SpecIds** : Format texte simple

**Transformations** :
- Jointure des listes en texte
- Dédoublonnage des composants
- Formatage des séparateurs (| pour CSV)

### 5. Analytics (`analytics.py`)
**Rôle** : Analyse des statistiques de consultation

**Fonctionnalités** :
- Parsing CSV analytics avec regex SpecId
- Calcul de pourcentages et cumuls
- Extraction par seuil de couverture
- Génération de rapports

**Métriques** :
- Total visites et SpecIds
- Distribution et médiane
- Top N et couverture cumulative
- Filtrage par seuils

### 6. Extractor (`extractor.py`)
**Rôle** : Orchestrateur principal

**Pipeline d'extraction** :
1. Chargement des mappings base de données
2. Validation des fichiers HTML contre DocPath
3. Parsing parallèle ou séquentiel
4. Enrichissement avec composants et éléments
5. Traitement optionnel des images
6. Export vers format cible

## Algorithme de traitement

### Extraction d'un fichier RCP

```python
def process_single_file(html_file: Path) -> Dict:
    # 1. Parse HTML avec détection d'encodage
    rcp_data = parser.parse_rcp_file(html_file)

    # 2. Résolution SpecId depuis nom de fichier
    spec_id = resolve_spec_id_from_docpath(html_file.name)

    # 3. Enrichissement avec composants
    rcp_data['composants'] = composants_cache.get(spec_id, [])

    # 4. Ajout élément pharmaceutique
    rcp_data['element'] = elements_cache.get(spec_id, "")

    # 5. Traitement images (optionnel)
    if enable_images:
        rcp_data = process_images_in_sections(rcp_data)

    return rcp_data
```

### Optimisations de performance

**Cache en mémoire** :
```python
# Chargement unique au démarrage
_spec_doc_df = load_spec_doc_mapping()     # SpecId → DocPath
_elements_df = load_elements_mapping()      # SpecId → ElmtNom
_composants_data = load_composants_global() # SpecId → [Composants]
```

**Traitement parallèle** :
```python
with ProcessPoolExecutor(max_workers=4) as executor:
    futures = [executor.submit(process_file, f) for f in files]
    for future in as_completed(futures):
        results.append(future.result())
```

## Interface CLI

### Commandes principales

```bash
# Extraction
extraction-cli extract /html/dir -o output.jsonl --processes 4

# Composants
extraction-cli components spec_ids.txt -o composants.csv

# Analytics
extraction-cli analytics stats.csv -c 80 -o top_specs.txt

# Rapport
extraction-cli report stats.csv -o rapport.md
```

### Configuration via arguments

- **Base de données** : `--db-host`, `--db-user`, `--db-password`, `--db-name`
- **Performance** : `--processes`, `--limit`
- **Formats** : `--format`, `--csv-format`
- **Options** : `--enable-images`, `--pattern`

## Formats de données

### JSON Lines (interne)
```json
{
  "cis": "123456",
  "denomination": "DOLIPRANE 500 mg",
  "code_atc": "N02BE01",
  "securite_preclinique": ["Texte section..."],
  "precautions_emploi": ["Texte précautions..."],
  "composants": [["123456", "PARA", "Paracétamol"]],
  "element": "Comprimé"
}
```

### CSV basique (compatible extractRcp.py)
```csv
cis,denomination,code_atc,securite_preclinique,precautions_emploi,SubsId
123456,DOLIPRANE 500 mg,N02BE01,Texte sécurité,Texte précautions,PARA|CAFF
```

### CSV étendu (compatible extractRcpMulti.py)
```csv
cis,denomination,code_atc,securite_preclinique,precautions_emploi,NomLib,element
123456,DOLIPRANE 500 mg,N02BE01,Texte sécurité,Texte précautions,Paracétamol | Caféine,Comprimé
```

## Métriques de performance

### Throughput typique
- **Parsing HTML seul** : 500 fichiers/minute
- **Extraction complète séquentielle** : 100 RCP/minute
- **Extraction parallèle (4 workers)** : 400 RCP/minute
- **Traitement analytics** : 10K entrées/seconde

### Consommation mémoire
- **Cache mappings** : ~50 MB pour 100K SpecIds
- **Traitement parallèle** : ~200 MB par worker
- **Export CSV** : Streaming, consommation constante

### Goulots d'étranglement
1. **I/O disque** : Lecture des fichiers HTML
2. **Parsing HTML** : CPU-intensif avec BeautifulSoup
3. **Base de données** : Chargement initial des mappings

## Extensibilité

### Nouveau format d'export
```python
class CustomExporter(DataExporter):
    def export_to_xml(self, data_list: List[Dict], output_file: Path):
        # Implémentation export XML
        pass
```

### Nouvelle section RCP
```python
class ExtendedRCPParser(RCPParser):
    def __init__(self):
        super().__init__()
        self.sections_map.update({
            'RcpNouvellSection': 'nouvelle_section'
        })
```

### Traitement d'images personnalisé
```python
class CustomImageProcessor(ImageProcessor):
    def __init__(self, custom_base_url: str):
        super().__init__(base_url=custom_base_url)

    def process_custom_tags(self, html: str) -> str:
        # Traitement spécialisé
        pass
```

## Sécurité et robustesse

### Gestion d'erreurs
- Try/catch à tous les niveaux d'extraction
- Logging détaillé des échecs
- Continuation sur erreur individuelle
- Validation des données d'entrée

### Encodage et caractères
- Détection automatique avec chardet
- Fallback UTF-8 robuste
- Gestion des caractères spéciaux médicaux
- Nettoyage des caractères de contrôle

### Base de données
- Paramètres de connexion configurables
- Timeout et retry sur requêtes
- Validation des SpecIds en amont
- Connexions context manager

## Migration et compatibilité

### Rétrocompatibilité
- Formats CSV identiques aux scripts originaux
- Même structure de sortie
- Options CLI similaires
- Performance équivalente ou supérieure

### Différences notables
- Architecture modulaire vs scripts monolithiques
- Logging structuré vs prints
- Configuration centralisée vs hardcodée
- Tests unitaires vs validation manuelle

## Monitoring recommandé

### Métriques clés
- Taux de succès d'extraction par format HTML
- Temps de traitement moyen par fichier
- Distribution des tailles de sections extraites
- Couverture des composants par SpecId

### Alertes
- Échec de connexion base de données
- Taux d'erreur parsing HTML > 5%
- Temps de traitement > seuil acceptable
- Absence de sections critiques > 10%