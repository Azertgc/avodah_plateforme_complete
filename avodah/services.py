# =============================================================
#  AVODAH — avodah/services.py
#  Logique métier extraite des vues pour garder le code propre
# =============================================================

from django.utils import timezone
from .models import Demande, Proposition


def traiter_reponse_proposition(proposition, action, prix_contre=None):
    """
    Traite la réponse à une proposition.

    action : 'accepter' | 'refuser' | 'contre_offre'
    prix_contre : int — requis si action = 'contre_offre'

    Retourne : (succes: bool, message: str, nouvelle_prop: Proposition|None)
    """
    demande = proposition.demande

    if proposition.est_expiree():
        proposition.statut = 'expiree'
        proposition.save(update_fields=['statut'])
        return False, 'Cette proposition a expiré (24h dépassées).', None

    if proposition.statut != 'en_attente':
        return False, 'Cette proposition a déjà été traitée.', None

    # ── Accepter ──────────────────────────────────────────────
    if action == 'accepter':
        proposition.statut = 'acceptee'
        proposition.save(update_fields=['statut'])

        demande.statut = 'acceptee'
        demande.save(update_fields=['statut'])

        return True, 'Accord conclu ! Les coordonnées sont maintenant visibles.', None

    # ── Refuser ───────────────────────────────────────────────
    elif action == 'refuser':
        proposition.statut = 'refusee'
        proposition.save(update_fields=['statut'])

        demande.statut = 'refusee'
        demande.save(update_fields=['statut'])

        return True, 'Proposition refusée.', None

    # ── Contre-offre ──────────────────────────────────────────
    elif action == 'contre_offre':
        if not prix_contre or prix_contre <= 0:
            return False, 'Vous devez renseigner un prix valide pour une contre-offre.', None

        # Marquer l'ancienne proposition
        proposition.statut = 'contre_offre'
        proposition.save(update_fields=['statut'])

        # Créer la nouvelle proposition en copiant les champs fixes
        nouvelle = Proposition(
            demande        = demande,
            auteur         = proposition.demande.prestataire
                             if proposition.auteur == demande.client
                             else demande.client,
            service        = demande.service,
            parent         = proposition,
            statut         = 'en_attente',
            prix           = prix_contre,
            # Champs fixes — ne changent pas
            nb_pieces      = proposition.nb_pieces,
            avec_vaisselle = proposition.avec_vaisselle,
            nb_enfants     = proposition.nb_enfants,
            nb_mois        = proposition.nb_mois,
            nb_jours       = proposition.nb_jours,
            nb_personnes   = proposition.nb_personnes,
            nb_plats       = proposition.nb_plats,
        )
        nouvelle.full_clean()
        nouvelle.save()

        demande.statut = 'en_cours'
        demande.save(update_fields=['statut'])

        return (
            True,
            f'Contre-offre envoyée : {prix_contre:,} FCFA. '
            f"L'autre partie a 24h pour répondre.",
            nouvelle,
        )

    return False, 'Action inconnue.', None


def verifier_expiration_propositions():
    """
    Marque comme 'expiree' toutes les Proposition dont
    date_expiration est dépassée et statut = 'en_attente'.

    À appeler au début des vues qui affichent des propositions,
    ou via une tâche cron planifiée.
    """
    expirees = Proposition.objects.filter(
        statut='en_attente',
        date_expiration__lt=timezone.now()
    )
    count = expirees.count()
    expirees.update(statut='expiree')
    return count


def coordonnees_visibles(demande, user):
    """
    Retourne True si l'utilisateur peut voir les coordonnées
    de l'autre partie dans cette demande.

    Règle cahier des charges :
      - La demande doit être 'acceptee'
      - L'utilisateur doit être le client ou le prestataire
    """
    if demande.statut != 'acceptee':
        return False
    return user in [demande.client, demande.prestataire]


def get_historique_propositions(demande):
    """
    Retourne les propositions d'une demande triées
    du plus ancien au plus récent (historique de négociation).
    """
    return demande.propositions.select_related(
        'auteur'
    ).order_by('date_creation')


def peut_laisser_avis(demande, user):
    """
    Retourne True si l'utilisateur peut laisser un avis
    sur cette demande.

    Conditions :
      - La demande doit être 'acceptee'
      - L'utilisateur doit être le client
      - Aucun avis n'existe déjà pour cette demande
    """
    if demande.statut != 'acceptee':
        return False
    if demande.client != user:
        return False
    return not hasattr(demande, 'avis')
