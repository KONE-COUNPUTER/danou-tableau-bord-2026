# Tableau de bord territorial de Danou — version Streamlit

## Fichiers (à garder dans le même dossier)

- **app.py** — l'application Streamlit
- **villages_danou.xlsx** — coordonnées GPS et population des 11 villages (RGPH5 2023)
- **budget_pdesc.xlsx** — budget du PDESC 2023-2027 par secteur et sources de financement
- **requirements.txt** — bibliothèques Python nécessaires

## Installation (Windows, PowerShell)

1. Vérifier Python :
```
python --version
```

2. Se placer dans le dossier contenant les 4 fichiers ci-dessus :
```
cd C:\Users\Admin\Downloads\danou_dashboard
```
(adapter le chemin selon l'endroit où vous avez enregistré les fichiers)

3. Installer les bibliothèques :
```
pip install -r requirements.txt
```

4. Lancer l'application :
```
streamlit run app.py
```

Une page s'ouvre automatiquement dans le navigateur (`http://localhost:8501`) avec trois onglets :
carte des villages, démographie, et budget PDESC.

## Mettre à jour les données

- **Villages / population / coordonnées GPS** : modifiez `villages_danou.xlsx` (feuille "Villages Danou").
  Idéal pour intégrer les résultats de votre diagnostic de terrain (GPS précis, effectifs vérifiés).
- **Budget PDESC** : modifiez `budget_pdesc.xlsx` (feuilles "Budget_Secteurs" et "Financement",
  cellules à fond jaune) pour refléter une reprogrammation budgétaire.

Après modification, relancez simplement `streamlit run app.py` (ou rafraîchissez la page si
l'application tourne déjà) — le tableau de bord se met à jour automatiquement.

## Déploiement en ligne (optionnel)

Pour que la mairie ou vos partenaires consultent ce tableau de bord sans installer Python,
déposez ces 4 fichiers dans un dépôt GitHub et connectez-le sur **share.streamlit.io**
(Streamlit Community Cloud, gratuit).
