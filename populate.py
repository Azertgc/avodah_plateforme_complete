"""
AVODAH — populate.py
Script de création des données de test.

Usage :
    python manage.py shell
    >>> exec(open('populate.py').read())

Ou créer une commande management :
    python manage.py populate_db
"""

import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'avodah_project.settings')
django.setup()

from django.utils import timezone
from datetime import timedelta
from avodah.models import (
    Utilisateur, ProfilPrestataire,
    Service, TypeService,
    Offre,
    Demande, Proposition,
)

print('Nettoyage des données existantes...')
Proposition.objects.all().delete()
Demande.objects.all().delete()
Offre.objects.all().delete()
TypeService.objects.all().delete()
Service.objects.all().delete()
Utilisateur.objects.filter(is_superuser=False).delete()

# =============================================================
#  1. SERVICES
# =============================================================
print('Création des services...')

services_data = [
    ('nettoyage_maison',  'Nettoyage complet de domicile : salon, chambres, cuisine, salle de bain.'),
    ('nettoyage_bureau',  'Nettoyage des espaces de bureau et sanitaires.'),
    ('grand_menage',      'Nettoyage de lieux de cérémonie, vaisselle et lessive inclus.'),
    ('lessive',           'Lavage et repassage de vêtements à domicile.'),
    ('vaisselle',         'Lavage de vaisselle en grande quantité pour événements.'),
    ('garde_nounou',      'Garde d\'enfants permanente ou temporaire à domicile.'),
    ('garde_babysitter',  'Garde d\'enfants à la journée selon vos besoins.'),
    ('cuisine_evenement', 'Préparation de repas pour vos événements et cérémonies.'),
]

services = {}
for nom, desc in services_data:
    s = Service.objects.create(nom=nom, description=desc, est_actif=True)
    services[nom] = s
    print(f'  ✓ Service : {s.get_nom_display()}')

# Types de service
types_data = {
    'nettoyage_maison':  [('Avec vaisselle', ''), ('Sans vaisselle', ''), ('Avec lessive', '')],
    'nettoyage_bureau':  [('Standard', ''), ('Grand bureau', '')],
    'grand_menage':      [('Domicile', ''), ('Salle cérémonie', ''), ('Extérieur', '')],
    'lessive':           [('Lavage simple', ''), ('Lavage + repassage', '')],
    'vaisselle':         [('Petite quantité -200', ''), ('Grande quantité +200', '')],
    'garde_nounou':      [('Mensuelle', ''), ('Indéterminée', ''), ('Temporaire', '')],
    'garde_babysitter':  [('Journalier', ''), ('Demi-journée', '')],
    'cuisine_evenement': [('Par personne', ''), ('Par plat', ''), ('Forfait', '')],
}

types = {}
for service_nom, liste in types_data.items():
    types[service_nom] = []
    for nom_type, desc in liste:
        t = TypeService.objects.create(
            service=services[service_nom],
            nom=nom_type,
            description=desc,
            
        )
        types[service_nom].append(t)

# =============================================================
#  2. UTILISATEURS
# =============================================================
print('Création des utilisateurs...')

# Clients
client1 = Utilisateur.objects.create_user(
    telephone='0701000001',
    password='avodah123',
    first_name='Christelle',
    last_name='Mensah',
    role='client',
    ville='Abidjan',
    quartier='Cocody',
    username='robert'
)
client2 = Utilisateur.objects.create_user(
    telephone='0701000002',
    password='avodah123',
    first_name='Robert',
    last_name='Brou',
    role='client',
    ville='Abidjan',
    quartier='Marcory',
    username='aya'
)
print(f'  ✓ Client : {client1}')
print(f'  ✓ Client : {client2}')

# Prestataires
presta1 = Utilisateur.objects.create_user(
    telephone='0701000011',
    password='avodah123',
    first_name='Aya',
    last_name='Kouassi',
    role='prestataire',
    ville='Abidjan',
    quartier='Cocody',
    username='mariebelle'
)
presta2 = Utilisateur.objects.create_user(
    telephone='0701000012',
    password='avodah123',
    first_name='Marie-Belle',
    last_name='Traoré',
    role='prestataire',
    ville='Abidjan',
    quartier='Plateau',
    username='fatou'
)
presta3 = Utilisateur.objects.create_user(
    telephone='0701000013',
    password='avodah123',
    first_name='Fatou',
    last_name='Diabaté',
    role='prestataire',
    ville='Abidjan',
    quartier='Marcory',
    username='nadege'
)
presta4 = Utilisateur.objects.create_user(
    telephone='0701000014',
    password='avodah123',
    first_name='Nadège',
    last_name='Kouamé',
    role='prestataire',
    ville='Abidjan',
    quartier='Yopougon',
    username='christelle',
)
print(f'  ✓ Prestataire : {presta1}')
print(f'  ✓ Prestataire : {presta2}')
print(f'  ✓ Prestataire : {presta3}')
print(f'  ✓ Prestataire : {presta4}')

# Mise à jour des profils prestataires (créés automatiquement par le signal)
ProfilPrestataire.objects.filter(utilisateur=presta1).update(
    description='Nounou expérimentée avec 5 ans de pratique auprès de nourrissons et enfants.',
    langues='Français, Dioula',
    annees_experience=5,
    disponible=True,
    note_moyenne=5.0,
    nb_avis=47,
)
ProfilPrestataire.objects.filter(utilisateur=presta2).update(
    description='Femme de ménage professionnelle, propre et ponctuelle.',
    langues='Français, Baoulé',
    annees_experience=3,
    disponible=True,
    note_moyenne=4.8,
    nb_avis=31,
)
ProfilPrestataire.objects.filter(utilisateur=presta3).update(
    description='Baby-sitter disponible pour garde d\'enfants à la journée.',
    langues='Français',
    annees_experience=7,
    disponible=False,
    note_moyenne=4.9,
    nb_avis=19,
)
ProfilPrestataire.objects.filter(utilisateur=presta4).update(
    description='Nounou spécialisée petits enfants, disponible rapidement.',
    langues='Français, Dioula',
    annees_experience=2,
    disponible=True,
    note_moyenne=4.6,
    nb_avis=8,
)
print('  ✓ Profils prestataires mis à jour')

# =============================================================
#  3. OFFRES PRESTATAIRES
# =============================================================
print('Création des offres...')

# Aya — Garde Nounou mensuelle
offre_aya = Offre.objects.create(
    prestataire=presta1,
    type_service=types['garde_nounou'][0],
    prix=35000,
    unite='mois',
    description='Disponible lun-sam 7h-18h.',
    est_active=True,
)
# ConditionService.objects.create(
#     offre=offre_aya,
#     type_condition='nounou',
#     type_garde='mensuel',
#     nb_mois=None,
#     nb_enfant_max=2,
#     jours_disponibles='lundi,mardi,mercredi,jeudi,vendredi,samedi',
# )

# Aya — Baby-sitter
offre_aya_bs = Offre.objects.create(
    prestataire=presta1,
    type_service=types['garde_babysitter'][0],
    prix=35000,
    unite='mois',
    description='Disponible lundi, jeudi, samedi.',
    est_active=True,
)
# ConditionService.objects.create(
#     offre=offre_aya_bs,
#     type_condition='babysitter',
#     jours_disponibles='lundi,jeudi,samedi',
#     prix_par_enfant=5000,
#     nb_enfant_max=3,
# )
# Tarif.objects.bulk_create([
#     Tarif(offre=offre_aya_bs, nom_element='1 enfant',  categorie='piece', prix_unitaire=5000),
#     Tarif(offre=offre_aya_bs, nom_element='2 enfants', categorie='piece', prix_unitaire=8000),
#     Tarif(offre=offre_aya_bs, nom_element='3 enfants', categorie='piece', prix_unitaire=10000),
# ])

# Marie-Belle — Nettoyage Maison
offre_mb = Offre.objects.create(
    prestataire=presta2,
    type_service=types['nettoyage_maison'][0],
    prix=35000,
    unite='mois',
    description='Salon, chambre, cuisine, douche. Lessive optionnelle.',
    est_active=True,
)
# ConditionService.objects.create(
#     offre=offre_mb,
#     type_condition='nettoyage',
#     pieces_dispo='salon,chambre,cuisine,douche',
#     avec_vaisselle=True,
#     avec_lessive=True,
# )
# Tarif.objects.bulk_create([
#     Tarif(offre=offre_mb, nom_element='Salon',   categorie='piece', prix_unitaire=5000),
#     Tarif(offre=offre_mb, nom_element='Chambre', categorie='piece', prix_unitaire=3000),
#     Tarif(offre=offre_mb, nom_element='Cuisine', categorie='piece', prix_unitaire=4000),
#     Tarif(offre=offre_mb, nom_element='Douche',  categorie='piece', prix_unitaire=2500),
# ])

# Fatou — Baby-sitter
offre_fatou = Offre.objects.create(
    prestataire=presta3,
    type_service=types['garde_babysitter'][0],
    prix=35000,
    unite='mois',
    description='Disponible lundi, jeudi et samedi.',
    est_active=True,
)
# ConditionService.objects.create(
#     offre=offre_fatou,
#     type_condition='babysitter',
#     jours_disponibles='lundi,jeudi,samedi',
#     prix_par_enfant=5000,
#     nb_enfant_max=3,
# )

# Nadège — Garde Nounou
offre_nadege = Offre.objects.create(
    prestataire=presta4,
    type_service=types['garde_nounou'][0],
    prix=35000,
    unite='mois',
    description='Spécialisée petits enfants 0-5 ans.',
    est_active=True,
)
# ConditionService.objects.create(
#     offre=offre_nadege,
#     type_condition='nounou',
#     type_garde='mensuel',
#     nb_enfant_max=2,
#     jours_disponibles='lundi,mardi,mercredi,jeudi,vendredi',
# )
print('  ✓ Offres et conditions créées')

# =============================================================
#  4. DEMANDES ET PROPOSITIONS
# =============================================================
print('Création des demandes et propositions...')

# Demande 1 — en cours de négociation (Tour 2)
demande1 = Demande.objects.create(
    client=client1,
    prestataire=presta1,
    service=services['garde_nounou'],
    
    description='Cherche nounou pour 2 enfants de 3 et 6 ans, 3 mois.',
    statut='en_attente',
)
# Tour 1 — client propose 30 000 FCFA
prop1_tour1 = Proposition.objects.create(
    demande=demande1,
    auteur=client1,
    prix=30000,
    description='Proposition pour garde de 2 enfants pendant 3 mois.',
    proposition_parente=None,
    statut='contre_offre',
    date_expiration=timezone.now() - timedelta(hours=1),
)
# Tour 2 — prestataire contre-propose 35 000 FCFA
prop1_tour2 = Proposition.objects.create(
    demande=demande1,
    auteur=presta1,
    prix=35000,
    description='Contre-proposition pour garde nounou.',
    proposition_parente=prop1_tour1,
    statut='en_attente',
    date_expiration=timezone.now() + timedelta(hours=18),
)
print(f'  ✓ Demande en cours (Tour 2) : {demande1}')

# Demande 2 — acceptée (accord conclu)
demande2 = Demande.objects.create(
    client=client1,
    prestataire=presta3,
    service=services['garde_babysitter'],
    
    description='Baby-sitter pour 2 enfants, lundi/jeudi/samedi.',
    statut='acceptee',
)
prop2 = Proposition.objects.create(
    demande=demande2,
    auteur=client1,
    prix=8000,
    description='Baby-sitter pour 2 enfants.',
    proposition_parente=None,
    statut='acceptee',
    date_expiration=timezone.now() - timedelta(days=3),
)
print(f'  ✓ Demande acceptée : {demande2}')

# Demande 3 — en attente (pas encore de réponse)
demande3 = Demande.objects.create(
    client=client2,
    prestataire=presta2,
    service=services['nettoyage_maison'],
    description='Nettoyage de 3 pièces + lessive.',
    statut='en_attente',
)
prop3 = Proposition.objects.create(
    demande=demande3,
    auteur=client2,
    prix=12000,
    description='Nettoyage de 3 pièces.',
    proposition_parente=None,
    statut='en_attente',
    date_expiration=timezone.now() + timedelta(hours=20),
)
print(f'  ✓ Demande en attente : {demande3}')


# =============================================================
#  RÉSUMÉ
# =============================================================
print()
print('=' * 50)
print('DONNÉES DE TEST CRÉÉES AVEC SUCCÈS')
print('=' * 50)
print(f'  Clients      : {Utilisateur.objects.filter(role="client").count()}')
print(f'  Prestataires : {Utilisateur.objects.filter(role="prestataire").count()}')
print(f'  Services     : {Service.objects.count()}')
print(f'  Offres       : {Offre.objects.count()}')
print(f'  Demandes     : {Demande.objects.count()}')
print(f'  Propositions : {Proposition.objects.count()}')
print()
print('  Comptes de test :')
print('  Client 1     : 0701000001 / avodah123')
print('  Client 2     : 0701000002 / avodah123')
print('  Prestataire 1: 0701000011 / avodah123 (Aya Kouassi)')
print('  Prestataire 2: 0701000012 / avodah123 (Marie-Belle Traoré)')
print('  Prestataire 3: 0701000013 / avodah123 (Fatou Diabaté)')
print('  Prestataire 4: 0701000014 / avodah123 (Nadège Kouamé)')
print()
print('  Superuser admin à créer :')
print('  python manage.py createsuperuser')
