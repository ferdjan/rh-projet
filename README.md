# Gestion utilisateurs (inspiré SAP)

Application bureau **Python 3.10+**, **PySide6**, **PostgreSQL** : Launchpad, données maîtres par infotypes (IT0001/2/8), assistant d’embauche, T-Codes, RBAC.

## Prérequis

- PostgreSQL 14+
- Python 3.10+

## Installation

```bash
cd "cursor Project"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
```

Copier `.env.example` vers `.env` et ajuster `DATABASE_URL`.

## Initialiser la base

```bash
python -m sap_usermgmt.db.init_db
```

Crée le schéma et des comptes de démo : `admin` / `admin123`, `hr_editor` / `editor123`, `hr_viewer` / `viewer123`.

## Lancer l’application

```bash
python -m sap_usermgmt.main
```

## T-Codes (exemples)

- `/n/HOME` ou vide + Entrée : Launchpad
- `/n/MASTER` : Données maîtres
- `/n/HIRE` ou `/n/ADD_USER` : Assistant embauche

Les tuiles et écrans respectent les permissions du rôle connecté.
