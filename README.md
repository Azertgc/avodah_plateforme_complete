# AVODAH — Guide de démarrage

Plateforme de services domestiques · Abidjan · Django 4.2 + MySQL

---

## 1. Installation

```bash
# Cloner ou copier le projet dans un dossier
cd avodah_project

# Créer un environnement virtuel
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# Installer les dépendances
pip install -r requirements.txt
```

---

## 2. Configuration

```bash
# Copier le fichier d'exemple
copy .env.example .env      # Windows
# cp .env.example .env      # Mac/Linux

# Ouvrir .env et remplir :
SECRET_KEY=une-cle-tres-longue-et-aleatoire
DEBUG=True
DB_NAME=avodah_db
DB_USER=root
DB_PASSWORD=
DB_HOST=localhost
DB_PORT=3306
```

---

## 3. Base de données MySQL (XAMPP)

```sql
-- Ouvrir phpMyAdmin ou la console MySQL
CREATE DATABASE avodah_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

---

## 4. Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

---

## 5. Créer le superutilisateur admin

```bash
python manage.py createsuperuser
# Saisir : téléphone + prénom + nom + mot de passe
```

---

## 6. Charger les données de test

```bash
python manage.py shell
>>> exec(open('populate.py').read())
```

Comptes créés :

| Rôle | Téléphone | Mot de passe |
|------|-----------|--------------|
| Client | 0701000001 | avodah123 |
| Client | 0701000002 | avodah123 |
| Prestataire (Aya) | 0701000011 | avodah123 |
| Prestataire (Marie-Belle) | 0701000012 | avodah123 |
| Prestataire (Fatou) | 0701000013 | avodah123 |
| Prestataire (Nadège) | 0701000014 | avodah123 |

---

## 7. Lancer le serveur

```bash
python manage.py runserver
```

Ouvrir : http://127.0.0.1:8000  
Admin  : http://127.0.0.1:8000/admin/

---

## 8. Structure des fichiers produits

```
avodah_project/
├── manage.py
├── populate.py              ← Données de test
├── requirements.txt
├── .env.example
├── avodah_project/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
└── avodah/
    ├── models.py            ← Modèles de données
    ├── views.py             ← 20 vues
    ├── urls.py              ← 20 URLs
    ├── forms.py             ← 12 formulaires
    ├── admin.py             ← Interface admin
    ├── services.py          ← Logique métier
    └── templates/avodah/    ← 8 pages HTML
        ├── accueil.html
        ├── base.html
        ├── connexion.html
        ├── creer_demande.html
        ├── creer_offre.html
        ├── dashboard.html
        ├── dashboard_profil.html
        ├── inscription.html
        ├── laisser_avis.html
        ├── modifier_offre.html
        ├── profil.html
        ├── recherche.html
        ├── repondre_proposition.html
        ├── services.html
        └── comment.html
```

---

## 9. URLs disponibles

| URL                                         | Vue                      | Description                  |
|---------------------------------------------|--------------------------|------------------------------|
| `/`                                         | `accueil`                | Page d'accueil               |
| `/recherche/`                               | `recherche`              | Liste prestataires + filtres |
| `/prestataire/<pk>/`                        | `profil_prestataire`     | Profil d'un prestataire      |
| `/connexion/`                               | `vue_connexion`          | Login                        |
| `/deconnexion/`                             | `vue_deconnexion`        | Logout                       |
| `/inscription/`                             | `inscription`            | Créer un compte              |
| `/dashboard/`                               | `dashboard`              | Tableau de bord              |
| `/dashboard/demandes/`                      | `dashboard_demandes`     | Mes demandes                 |
| `/dashboard/propositions/`                  | `dashboard_propositions` | Propositions reçues          |
| `/dashboard/favoris/`                       | `dashboard_favoris`      | Mes favoris                  |
| `/dashboard/profil/`                        | `dashboard_profil`       | Modifier profil              |
| `/offre/creer/`                             | `creer_offre`            | Créer une offre              |
| `/offre/<pk>/modifier/`                     | `modifier_offre`         | Modifier une offre           |
| `/demande/creer/<offre_pk>/`                | `creer_demande`          | Envoyer une demande          |
| `/proposition/<pk>/repondre/`               | `repondre_proposition`   | Répondre                     |
| `/favoris/toggle/<pk>/`                     | `toggle_favori`          | Ajouter/retirer favori       |
| `/avis/laisser/<pk>/`                       | `laisser_avis`           | Laisser un avis              |
| `/admin/`                                   | Admin Django             | Interface admin              |

---

## 10. Étape suivante — Intégrer les templates

Convertir chaque fichier HTML en template Django :

```bash
# Créer le dossier templates
mkdir avodah\templates\avodah    # Windows
```

Pour chaque page HTML, ajouter en haut :
```html
{% extends "avodah/base.html" %}
{% block content %}
  <!-- contenu de la page -->
{% endblock %}
```

Remplacer les données statiques par des variables Django :
```html
<!-- AVANT -->
<div>Aya Kouassi</div>

<!-- APRÈS -->
<div>{{ presta.utilisateur.first_name }} {{ presta.utilisateur.last_name }}</div>
```

---

**Gonty Tia Ben Emmanuel · L3 TCSI · UIST · 2025**
