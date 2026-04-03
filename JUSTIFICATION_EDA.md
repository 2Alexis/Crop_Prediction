# Justification des Choix — Analyse Exploratoire (EDA)

Ce document explique les choix méthodologiques faits dans le notebook `EDA_datasets.ipynb`
et ce qu'on peut conclure de chaque graphique.

---

## 1. Pourquoi l'échelle logarithmique (log₁₀) pour les histogrammes ?

Les données FAO ont des **plages de valeurs extrêmement larges**. Par exemple dans le dataset
Production, les valeurs vont de 0.01 tonnes (petites exploitations) à des milliards de tonnes
(production mondiale de canne à sucre).

Avec un histogramme classique, 99% des barres seraient écrasées à gauche et on ne verrait qu'un
pic à zéro. L'échelle log permet de **voir la forme réelle de la distribution** : on peut
identifier si elle est normale, bimodale, ou uniforme.

**Quand l'utiliser ?** Quand le ratio max/min dépasse 100x. C'est le cas pour tous les datasets
sauf la température (qui est en °C avec une plage raisonnable de -10 à +5).

---

## 2. Pourquoi les boxplots globaux étaient illisibles ?

**Problème :** Un boxplot global mélange des produits aux ordres de grandeur totalement
différents. La production de sucre de canne (~2 milliards tonnes) et la production de vanille
(~10 000 tonnes) se retrouvent sur le même axe Y. Résultat : la boîte est écrasée en bas et
la moustache monte jusqu'au ciel.

**Solutions appliquées :**

- **Boxplots par produit** : chaque produit a sa propre boîte, ce qui montre la distribution
  interne de chaque produit
- **Échelle logarithmique sur l'axe Y** : permet de voir les boîtes de tous les produits
  sur le même graphique sans écrasement
- **Top N boxplots** : pour les datasets avec 200+ produits, on ne montre que les top 15
  pour la lisibilité

---

## 3. Pourquoi formater les nombres en "1M", "500K" plutôt que "1e6" ?

La notation scientifique (1e6, 2.5e10) n'est pas naturelle à lire. Les axes avec "1M"
(1 million), "500K" (500 000), "1.5 Mrd" (1.5 milliard) sont **immédiatement compréhensibles**.

On utilise un `FuncFormatter` de matplotlib qui convertit automatiquement :

- `>= 1 000 000 000` → "X Mrd"
- `>= 1 000 000` → "X M"
- `>= 1 000` → "X K"

---

## 4. Faut-il supprimer les outliers ?

**Non, pas dans ce contexte.** Voici pourquoi :

Les "outliers" détectés par IQR dans des données agricoles sont souvent des **valeurs légitimes** :

- La Chine produit naturellement beaucoup plus de riz que le Luxembourg
- Le Brésil a naturellement plus de terres agricoles que Malte
- Les pays comme l'Inde et les USA dominent les rankings

Ce sont des outliers **statistiques** (loin de Q1-1.5×IQR ou Q3+1.5×IQR) mais pas des
**erreurs de données**. Les supprimer fausserait l'analyse.

**Ce qu'on fait à la place :**

- On les **signale** avec une colonne `is_outlier` pour pouvoir les filtrer si besoin
- On les **exclut des visualisations** où ils écrasent les tendances (ex: calcul de moyenne)
- On les **garde dans les données** pour ne pas perdre d'information

---

## 5. Conclusions par graphique

### Distribution des valeurs (histogrammes log)

- La plupart des datasets ont une distribution **log-normale** (ce qui est classique en
  données économiques/agricoles)
- La température est la seule à avoir une distribution proche d'une **normale centrée sur 0**

### Boxplots par produit

- Montrent la **variabilité intra-produit** entre pays et années
- Les produits avec une grande boîte = grande disparité entre pays producteurs
- Les produits avec une petite boîte = production plus homogène

### Proportion d'outliers

- ~8-16% d'outliers selon les datasets — c'est normal pour des données avec des pays de
  tailles très différentes (Chine vs Liechtenstein)
- Plus le dataset a de grands producteurs dominants, plus il y a d'outliers

### Évolution temporelle

- **Nombre d'observations** ↗ : les pays rapportent de plus en plus de données au fil du temps
- **Valeur moyenne** : montre les tendances globales (croissance de la production, etc.)

### Top pays / zones

- Les agrégats (Monde, Asie, Europe) dominent car ils additionnent les pays membres
- En filtrant les agrégats, on verrait Chine, Inde, USA, Brésil en tête

### Variation de température

- Tendance **clairement croissante** depuis les années 1980
- Les dernières années sont les plus chaudes — cohérent avec le réchauffement climatique
- La heatmap mois/année montre que le réchauffement est **plus prononcé en hiver**
  dans l'hémisphère nord

### Utilisation des terres

- Les **terres agricoles** restent stables globalement, mais les **forêts** diminuent
  dans certaines régions (déforestation)
- Les **prairies permanentes** représentent une part majeure des terres agricoles

### Bilan nutritif

- Les **entrées** (engrais, dépôts atmosphériques) augmentent plus vite que les
  **sorties** (récoltes) → les sols s'enrichissent en nutriments (risque de pollution)

### Production agricole

- Production mondiale en **croissance constante** depuis 1961
- Le sucre de canne, le maïs et le riz dominent en volume
- Les corrélations entre productions montrent quels produits sont **cultivés dans les
  mêmes régions** (ex: blé et orge sont corrélés)

---

## 6. Synthèse par dataset

| Dataset                             | Points clés                                                                                       |
| ----------------------------------- | ------------------------------------------------------------------------------------------------- |
| **Bilan nutritif sols**             | Entrées > Sorties → surplus nutritif croissant. Engrais synthétiques en forte hausse.             |
| **Bilan nutritif terres cultivées** | Distribution très variable selon les pays. Les pays développés ont un bilan plus excédentaire.    |
| **Variation température**           | Réchauffement net depuis 1980. Plus marqué aux pôles et en hiver. Certaines zones dépassent +3°C. |
| **Intrants / Terres**               | Surface agricole mondiale relativement stable. Forêts en déclin. Irrigation en hausse.            |
| **Production Cultures**             | Croissance forte et continue. Dominée par quelques grands produits (canne, maïs, riz, blé).       |
| **Produits Animaux**                | Élevage bovin et porcin dominant. Production de volaille en forte croissance récente.             |
