"""
Script de nettoyage des datasets FAO pour le projet Crop_prediction.
- Sélection de l'unité la plus représentative par produit
- Suppression des doublons
- Traitement des valeurs nulles
- Détection des valeurs aberrantes (IQR)
- Correction de l'encodage
- Suppression des colonnes inutiles
"""

import pandas as pd
import numpy as np
import os
import warnings

warnings.filterwarnings('ignore')

RAW_DIR = r'c:\Users\alexi\Desktop\Crop_prediction\data\raw'
CLEANED_DIR = r'c:\Users\alexi\Desktop\Crop_prediction\data\cleaned'

FILES = [
    'Environnement_Bilan_nutritif_des_sols_F_Toutes_les_Données_(Normalisé).csv',
    'Environnement_Bilan_nutritif_terres_cultivées_F_Toutes_les_Données_(Normalisé).csv',
    'Environnement_variation_temperature_F_Toutes_les_Données_(Normalisé).csv',
    'Intrants_TerresUtilisation_F_Toutes_les_Données_(Normalisé).csv',
    'Production_Cultures_ProduitsAnimaux_F_Toutes_les_Données_(Normalisé).csv',
]


def load_csv(filepath):
    """Charge un CSV en essayant plusieurs encodages."""
    for enc in ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252']:
        try:
            df = pd.read_csv(filepath, encoding=enc)
            return df, enc
        except (UnicodeDecodeError, UnicodeError):
            continue
    raise ValueError(f"Impossible de lire {filepath} avec les encodages testés")


def normalize_columns(df):
    """Normalise les noms de colonnes (corrige les problèmes d'encodage)."""
    rename_map = {}
    for col in df.columns:
        new_col = col
        # Corrections courantes d'encodage cassé
        new_col = new_col.replace('Ã©', 'é').replace('Ã\x89', 'É').replace('Ã¨', 'è')
        new_col = new_col.replace('Ã´', 'ô').replace('Ã¢', 'â').replace('Ã®', 'î')
        new_col = new_col.replace('Ã', 'É')  # fallback pour É mal encodé
        if new_col != col:
            rename_map[col] = new_col
    if rename_map:
        df = df.rename(columns=rename_map)
    return df


def find_column(df, keywords):
    """Trouve une colonne dont le nom contient un des mots-clés (insensible à la casse)."""
    for col in df.columns:
        col_lower = col.lower()
        for kw in keywords:
            if kw in col_lower:
                return col
    return None


def select_representative_unit(df, product_col, unit_col):
    """
    Pour chaque produit, garde uniquement l'unité avec le plus de lignes.
    """
    if product_col is None or unit_col is None:
        return df

    # Compter les lignes par (produit, unité)
    counts = df.groupby([product_col, unit_col]).size().reset_index(name='_count')

    # Pour chaque produit, trouver l'unité avec le max de lignes
    best_units = counts.loc[counts.groupby(product_col)['_count'].idxmax()]
    best_units = best_units[[product_col, unit_col]].rename(columns={unit_col: '_best_unit'})

    # Merger et filtrer
    df = df.merge(best_units, on=product_col, how='left')
    df = df[df[unit_col] == df['_best_unit']]
    df = df.drop(columns=['_best_unit'])

    return df


def remove_useless_columns(df):
    """Supprime les colonnes entièrement nulles ou inutiles."""
    cols_to_drop = []
    for col in df.columns:
        # Supprimer les colonnes 100% null
        if df[col].isnull().all():
            cols_to_drop.append(col)
        # Supprimer la colonne Note si elle est > 95% null
        elif 'note' in col.lower() and df[col].isnull().mean() > 0.95:
            cols_to_drop.append(col)
        # Supprimer Code zone (M49) — redondant avec Code zone
        elif col == 'Code zone (M49)':
            cols_to_drop.append(col)
        # Supprimer les colonnes "Code ..." — redondantes avec les colonnes texte
        elif col.lower().startswith('code '):
            cols_to_drop.append(col)

    if cols_to_drop:
        df = df.drop(columns=cols_to_drop)

    return df, cols_to_drop


def handle_missing_values(df, value_col):
    """Supprime les lignes où la colonne Valeur est nulle."""
    if value_col and value_col in df.columns:
        n_before = len(df)
        df = df.dropna(subset=[value_col])
        n_removed = n_before - len(df)
        return df, n_removed
    return df, 0


def detect_outliers_iqr(df, value_col, group_col=None):
    """
    Détecte les outliers via IQR (groupé par produit si possible).
    Ajoute une colonne 'is_outlier'.
    """
    if value_col is None or value_col not in df.columns:
        df['is_outlier'] = False
        return df, 0

    df['is_outlier'] = False

    if group_col and group_col in df.columns:
        for group_val, group_df in df.groupby(group_col):
            values = group_df[value_col].dropna()
            if len(values) < 10:  # Pas assez de données pour IQR fiable
                continue
            Q1 = values.quantile(0.25)
            Q3 = values.quantile(0.75)
            IQR = Q3 - Q1
            if IQR == 0:
                continue
            lower = Q1 - 1.5 * IQR
            upper = Q3 + 1.5 * IQR
            mask = (df[group_col] == group_val) & (
                (df[value_col] < lower) | (df[value_col] > upper)
            )
            df.loc[mask, 'is_outlier'] = True
    else:
        values = df[value_col].dropna()
        if len(values) >= 10:
            Q1 = values.quantile(0.25)
            Q3 = values.quantile(0.75)
            IQR = Q3 - Q1
            if IQR > 0:
                lower = Q1 - 1.5 * IQR
                upper = Q3 + 1.5 * IQR
                df.loc[(df[value_col] < lower) | (df[value_col] > upper), 'is_outlier'] = True

    n_outliers = df['is_outlier'].sum()
    return df, n_outliers


def remove_duplicates(df):
    """Supprime les doublons exacts."""
    n_before = len(df)
    # Exclure is_outlier de la vérification de doublons si elle existe
    check_cols = [c for c in df.columns if c != 'is_outlier']
    df = df.drop_duplicates(subset=check_cols)
    n_removed = n_before - len(df)
    return df, n_removed


def clean_file(filename):
    """Pipeline complet de nettoyage pour un fichier."""
    filepath = os.path.join(RAW_DIR, filename)
    short_name = filename.split('_F_')[0] if '_F_' in filename else filename[:40]

    print(f"\n{'='*80}")
    print(f"📂 {short_name}")
    print(f"{'='*80}")

    # 1. Chargement
    df, enc = load_csv(filepath)
    n_original = len(df)
    print(f"  ✅ Chargé : {n_original:,} lignes, {len(df.columns)} colonnes (encodage: {enc})")

    # 2. Normaliser les noms de colonnes
    df = normalize_columns(df)

    # 3. Identifier les colonnes clés
    unit_col = find_column(df, ['unité', 'unite', 'unit'])
    prod_col = find_column(df, ['code produit'])
    value_col = find_column(df, ['valeur'])

    if unit_col:
        units_before = df[unit_col].nunique()
        print(f"  📊 Unités avant filtrage : {df[unit_col].unique().tolist()}")

    # 4. Sélection de l'unité la plus représentative
    if prod_col and unit_col:
        df = select_representative_unit(df, prod_col, unit_col)
        units_after = df[unit_col].nunique()
        print(f"  🔄 Sélection d'unité : {units_before} → {units_after} unité(s) distincte(s)")
        # Afficher le mapping produit → unité choisie
        mapping = df.groupby(prod_col)[unit_col].first().reset_index()
        unit_counts = mapping[unit_col].value_counts()
        for u, c in unit_counts.items():
            print(f"     - {u} : choisi pour {c} produit(s)")
    elif unit_col:
        print(f"  ℹ️ Pas de colonne 'Code Produit' → pas de filtrage d'unité")

    n_after_unit = len(df)
    print(f"  📉 Après sélection d'unité : {n_after_unit:,} lignes ({n_original - n_after_unit:,} supprimées)")

    # 5. Suppression des colonnes inutiles
    df, dropped_cols = remove_useless_columns(df)
    if dropped_cols:
        print(f"  🗑️ Colonnes supprimées : {dropped_cols}")

    # 6. Valeurs nulles
    df, n_nulls_removed = handle_missing_values(df, value_col)
    if n_nulls_removed > 0:
        print(f"  🧹 Valeurs nulles supprimées (Valeur) : {n_nulls_removed:,}")
    else:
        print(f"  ✅ Aucune valeur nulle dans 'Valeur'")

    # 7. Doublons
    df, n_dups = remove_duplicates(df)
    if n_dups > 0:
        print(f"  🔁 Doublons exacts supprimés : {n_dups:,}")
    else:
        print(f"  ✅ Aucun doublon exact")

    # 8. Outliers
    group_col = prod_col if prod_col else None
    df, n_outliers = detect_outliers_iqr(df, value_col, group_col)
    pct_outliers = (n_outliers / len(df) * 100) if len(df) > 0 else 0
    print(f"  ⚠️ Outliers détectés (IQR) : {n_outliers:,} ({pct_outliers:.1f}%)")

    # 9. Résumé final
    print(f"\n  📋 RÉSUMÉ FINAL :")
    print(f"     Lignes : {n_original:,} → {len(df):,} ({n_original - len(df):,} supprimées au total)")
    print(f"     Colonnes : {len(df.columns)}")
    if value_col and value_col in df.columns:
        print(f"     Nulls restants dans Valeur : {df[value_col].isnull().sum()}")
    if unit_col and unit_col in df.columns:
        remaining_units = df[unit_col].unique().tolist()
        print(f"     Unités restantes : {remaining_units}")

    return df


def main():
    os.makedirs(CLEANED_DIR, exist_ok=True)

    print("🚀 Début du nettoyage des datasets FAO")
    print(f"   Dossier source : {RAW_DIR}")
    print(f"   Dossier destination : {CLEANED_DIR}")

    for filename in FILES:
        filepath = os.path.join(RAW_DIR, filename)
        if not os.path.exists(filepath):
            print(f"\n⚠️ Fichier non trouvé : {filename}")
            continue

        df_cleaned = clean_file(filename)

        # Construire le nom du fichier de sortie
        base_name = os.path.splitext(filename)[0]
        output_name = base_name + '_cleaned.csv'
        output_path = os.path.join(CLEANED_DIR, output_name)

        # Sauvegarder en UTF-8
        df_cleaned.to_csv(output_path, index=False, encoding='utf-8-sig')
        size_mb = os.path.getsize(output_path) / 1024 / 1024
        print(f"  💾 Sauvegardé : {output_name} ({size_mb:.1f} MB)")

    print(f"\n{'='*80}")
    print("✅ Nettoyage terminé ! Fichiers nettoyés dans data/cleaned/")
    print(f"{'='*80}")


if __name__ == '__main__':
    main()
