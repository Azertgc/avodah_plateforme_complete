# =============================================================
#  AVODAH — avodah/urls.py
#  Toutes les URLs de l'application
# =============================================================

from django.urls import path
from . import views

urlpatterns = [

    # ─────────────────────────────────────────────────────────
    #  PAGES PUBLIQUES
    # ─────────────────────────────────────────────────────────

    # Accueil → index.html
    path('', views.accueil, name='accueil'),

    # Recherche prestataires → recherche.html
    # GET params : service, ville, mode_tarification,
    #              budget_max, note_min, exp_min, disponible, tri
    path('recherche/', views.recherche, name='recherche'),

    # Profil d'un prestataire → profil.html
    path('prestataire/<int:pk>/', views.profil_prestataire, name='profil_prestataire'),

    # Pages statiques
    path('services/',          views.services,  name='services'),
    path('comment-ca-marche/', views.comment,   name='comment'),

    # ─────────────────────────────────────────────────────────
    #  AUTHENTIFICATION
    # ─────────────────────────────────────────────────────────

    # Connexion → connexion.html
    path('connexion/',   views.vue_connexion,   name='connexion'),

    # Déconnexion (POST recommandé)
    path('deconnexion/', views.vue_deconnexion, name='deconnexion'),

    # Inscription → inscription.html
    path('inscription/', views.inscription,     name='inscription'),

    # ─────────────────────────────────────────────────────────
    #  DASHBOARD — espace privé (login requis)
    # ─────────────────────────────────────────────────────────

    # Tableau de bord principal
    path('dashboard/', views.dashboard, name='dashboard'),

    # Mes demandes (client) ou demandes reçues (prestataire)
    path('dashboard/demandes/', views.dashboard_demandes, name='dashboard_demandes'),

    # Propositions reçues à traiter (prestataire)
    path('dashboard/propositions/', views.dashboard_propositions, name='dashboard_propositions'),

    # Mes favoris (client)
    path('dashboard/favoris/', views.dashboard_favoris, name='dashboard_favoris'),

    # Mon profil — modification
    path('dashboard/profil/', views.dashboard_profil, name='dashboard_profil'),

    # ─────────────────────────────────────────────────────────
    #  OFFRES PRESTATAIRE
    # ─────────────────────────────────────────────────────────

    # Créer une offre (prestataire uniquement)
    path('offre/creer/', views.creer_offre, name='creer_offre'),

    # Modifier une offre existante
    path('offre/<int:pk>/modifier/', views.modifier_offre, name='modifier_offre'),

    # Supprimer / désactiver une offre
    path('offre/<int:pk>/supprimer/', views.supprimer_offre, name='supprimer_offre'),

    # ─────────────────────────────────────────────────────────
    #  DEMANDES
    # ─────────────────────────────────────────────────────────

    # Créer une demande depuis le profil d'un prestataire
    # POST : service, offre_reference, description
    path('demande/creer/<int:offre_pk>/', views.creer_demande, name='creer_demande'),
    path('demande/<int:pk>/detail/',      views.detail_demande, name='detail_demande'),
    path('demande/publier/', views.publier_demande, name='publier_demande'),
    # Annuler une demande (client uniquement)
    path('demande/<int:pk>/annuler/', views.annuler_demande, name='annuler_demande'),

    # ─────────────────────────────────────────────────────────
    #  PROPOSITIONS / NÉGOCIATION
    # ─────────────────────────────────────────────────────────

    # Répondre à une proposition :
    # POST action= 'accepter' | 'refuser' | 'contre_offre'
    path('proposition/<int:pk>/repondre/', views.repondre_proposition, name='repondre_proposition'),

    # ─────────────────────────────────────────────────────────
    #  FAVORIS
    # ─────────────────────────────────────────────────────────

    # Ajouter ou supprimer un favori (toggle)
    # POST → redirige vers la page précédente
    path('favoris/toggle/<int:prestataire_pk>/', views.toggle_favori, name='toggle_favori'),

    # ─────────────────────────────────────────────────────────
    #  AVIS
    # ─────────────────────────────────────────────────────────

    # Laisser un avis sur une demande acceptée
    # POST : note, commentaire
    path('avis/laisser/<int:demande_pk>/', views.laisser_avis, name='laisser_avis'),

]
