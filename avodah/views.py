# =============================================================
#  AVODAH — views.py  (corrigé selon models.py réel)
#  Offre (pas OffrePrestataire), pas de Tarif ni ConditionService
# =============================================================

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils import timezone
from django import forms

from .models import (
    Utilisateur, ProfilPrestataire,
    Service, TypeService,
    Offre,
    Demande, Proposition,
    Avis, Favori,
)
from .forms import (
    InscriptionForm, ConnexionForm,
    ModifierUtilisateurForm, ProfilPrestaForm,
    OffreForm, DemandeForm, PropositionForm,
    RepondrePropositionForm, AvisForm, RechercheForm,
)


# =============================================================
#  UTILITAIRE
# =============================================================

def _marquer_expirees():
    """Marque les propositions expirées automatiquement."""
    Proposition.objects.filter(
        statut='en_attente',
        date_expiration__lt=timezone.now()
    ).update(statut='expiree')


# =============================================================
#  1. ACCUEIL
# =============================================================

def accueil(request):
    services     = Service.objects.filter(est_actif=True)
    prestataires = ProfilPrestataire.objects.filter(
        disponible=True, est_actif=True
    ).select_related('utilisateur').order_by('-note_moyenne')[:6]

    contexte = {
        'services':        services,
        'prestataires':    prestataires,
        'nb_prestataires': ProfilPrestataire.objects.count(),
        'nb_clients':      Utilisateur.objects.filter(role='client').count(),
    }

    # ── Utilisateur connecté → contenu personnalisé ──────────
    if request.user.is_authenticated:

        if request.user.est_client():
            # CLIENT : afficher les offres des prestataires disponibles
            offres_recentes = Offre.objects.filter(
                est_active=True
            ).select_related(
                'prestataire__profil_prestataire',
                'type_service__service'
            ).order_by('-date_creation')[:8]

            contexte['mode']           = 'client'
            contexte['offres_recentes'] = offres_recentes

        elif request.user.est_prestataire():
            # PRESTATAIRE : afficher les demandes publiques des clients
            _marquer_expirees()
            demandes_qs = Demande.objects.filter(
                statut='en_attente',
                prestataire=None          # demandes publiques sans prestataire ciblé
            ).select_related('client', 'service').order_by('-date')[:8]

            # Pour chaque demande, trouver la proposition en attente
            # (ne peut pas se faire dans le template avec .filter())
            demandes_clients = []
            for d in demandes_qs:
                # Vérifier si ce prestataire a déjà proposé sur cette demande
                deja_propose = d.propositions.filter(
                    auteur=request.user
                ).exists()
                demandes_clients.append({
                    'demande':       d,
                    'deja_propose':  deja_propose,
                })

            propositions_en_attente = Proposition.objects.filter(
                auteur=request.user,
                statut='en_attente'
            ).count()

            contexte['mode']                   = 'prestataire'
            contexte['demandes_clients']        = demandes_clients
            contexte['propositions_en_attente'] = propositions_en_attente
    else:
        # Non connecté → page publique classique
        contexte['mode'] = 'public'

    return render(request, 'avodah/accueil.html', contexte)


# =============================================================
#  2. RECHERCHE
# =============================================================

def recherche(request):
    form = RechercheForm(request.GET)
    f    = request.GET

    qs = ProfilPrestataire.objects.filter(
        est_actif=True
    ).select_related('utilisateur').distinct()

    service = f.get('service', '')
    if service:
        qs = qs.filter(
            utilisateur__offres__type_service__service__nom=service,
            utilisateur__offres__est_active=True
        )

    ville = f.get('ville', '')
    if ville:
        qs = qs.filter(utilisateur__ville__icontains=ville)

    budget = f.get('budget_max', '')
    if budget:
        try:
            qs = qs.filter(utilisateur__offres__prix__lte=int(budget))
        except ValueError:
            pass

    note_min = f.get('note_min', '')
    if note_min:
        try:
            qs = qs.filter(note_moyenne__gte=float(note_min))
        except ValueError:
            pass

    exp_min = f.get('exp_min', '')
    if exp_min:
        try:
            qs = qs.filter(annees_experience__gte=int(exp_min))
        except ValueError:
            pass

    if f.get('disponible'):
        qs = qs.filter(disponible=True)

    tri = f.get('tri', '-note_moyenne')
    tri_map = {
        '-note_moyenne':      '-note_moyenne',
        'prix_min':           'note_moyenne',
        '-annees_experience': '-annees_experience',
    }
    qs = qs.order_by(tri_map.get(tri, '-note_moyenne'))

    paginator = Paginator(qs, 8)
    page_obj  = paginator.get_page(f.get('page'))

    return render(request, 'avodah/recherche.html', {
        'page_obj': page_obj,
        'total':    qs.count(),
        'filtres':  f,
        'form':     form,
        'services': Service.objects.filter(est_actif=True),
    })


# =============================================================
#  3. PROFIL PRESTATAIRE
# =============================================================

def profil_prestataire(request, pk):
    profil = get_object_or_404(ProfilPrestataire, utilisateur__pk=pk)
    offres = Offre.objects.filter(
        prestataire=profil.utilisateur, est_active=True
    ).select_related('type_service__service')

    avis = Avis.objects.filter(
        prestataire=profil.utilisateur, approuve=True
    ).select_related('client').order_by('-date')[:10]

    est_favori = False
    if request.user.is_authenticated and request.user.est_client():
        est_favori = Favori.objects.filter(
            client=request.user, prestataire=profil.utilisateur
        ).exists()

    return render(request, 'avodah/profil.html', {
        'profil':     profil,
        'offres':     offres,
        'avis':       avis,
        'est_favori': est_favori,
    })


# =============================================================
#  4. CONNEXION
# =============================================================

def vue_connexion(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    form   = ConnexionForm(request, data=request.POST or None)
    erreur = None

    if request.method == 'POST':
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect(request.GET.get('next', 'dashboard'))
        else:
            erreur = 'Numéro de téléphone ou mot de passe incorrect.'

    return render(request, 'avodah/connexion.html', {
        'form': form, 'erreur': erreur,
    })


# =============================================================
#  5. DÉCONNEXION
# =============================================================

def vue_deconnexion(request):
    logout(request)
    messages.success(request, 'Vous avez été déconnecté.')
    return redirect('accueil')


# =============================================================
#  6. INSCRIPTION
# =============================================================

def inscription(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    form = InscriptionForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f'Bienvenue {user.first_name} !')
        return redirect('dashboard')

    return render(request, 'avodah/inscription.html', {'form': form})


# =============================================================
#  7. DASHBOARD
# =============================================================

@login_required(login_url='/connexion/')
def dashboard(request):
    user = request.user
    _marquer_expirees()

    if user.est_client():
        demandes_recentes = Demande.objects.filter(
            client=user
        ).select_related('service', 'prestataire').order_by('-date')[:5]

        nb_en_attente = Proposition.objects.filter(
            demande__client=user, statut='en_attente'
        ).count()

        nb_accords = Demande.objects.filter(
            client=user, statut='acceptee'
        ).count()

        nb_favoris = Favori.objects.filter(client=user).count()

        favoris = Favori.objects.filter(
            client=user
        ).select_related('prestataire__profil_prestataire')[:10]

        suggestions = ProfilPrestataire.objects.filter(
            disponible=True, est_actif=True
        ).order_by('-note_moyenne')[:3]

        return render(request, 'avodah/dashboard.html', {
            'role':              'client',
            'demandes_recentes': demandes_recentes,
            'nb_en_attente':     nb_en_attente,
            'nb_accords':        nb_accords,
            'nb_favoris':        nb_favoris,
            'favoris':           favoris,
            'suggestions':       suggestions,
        })

    else:
        try:
            profil = user.profil_prestataire
        except ProfilPrestataire.DoesNotExist:
            profil = None

        mes_offres = Offre.objects.filter(
            prestataire=user
        ).select_related('type_service__service')

        # Propositions envoyées par ce prestataire sur des demandes publiques
        propositions_recues = Proposition.objects.filter(
            auteur=user, statut='en_attente'
        ).select_related('demande__service', 'demande__client').order_by('date_expiration')

        nb_accords = Demande.objects.filter(
            prestataire=user, statut='acceptee'
        ).count()

        # Demandes où ce prestataire est impliqué (ciblé ou a proposé)
        from django.db.models import Q
        demandes_recentes = Demande.objects.filter(
            Q(prestataire=user) | Q(propositions__auteur=user)
        ).distinct().select_related('service', 'client').order_by('-date')[:5]

        return render(request, 'avodah/dashboard.html', {
            'role':                'prestataire',
            'profil':              profil,
            'mes_offres':          mes_offres,
            'propositions_recues': propositions_recues,
            'nb_accords':          nb_accords,
            'demandes_recentes':   demandes_recentes,
            'nb_en_attente':       propositions_recues.count(),
            'nb_favoris':          0,
            'favoris':             [],
        })


# =============================================================
#  8. DASHBOARD DEMANDES
# =============================================================

@login_required(login_url='/connexion/')
def dashboard_demandes(request):
    _marquer_expirees()
    user = request.user

    if user.est_client():
        demandes = Demande.objects.filter(
            client=user
        ).select_related('service', 'prestataire').prefetch_related(
            'propositions__auteur'
        ).order_by('-date')
    else:
        demandes = Demande.objects.filter(
            prestataire=user
        ).select_related('service', 'client').prefetch_related(
            'propositions__auteur'
        ).order_by('-date')

    statut = request.GET.get('statut', '')
    if statut:
        demandes = demandes.filter(statut=statut)

    paginator = Paginator(demandes, 10)
    page_obj  = paginator.get_page(request.GET.get('page'))

    return render(request, 'avodah/dashboard_demandes.html', {
        'page_obj':      page_obj,
        'statut_filtre': statut,
        'statuts':       Demande.STATUTS,
    })


# =============================================================
#  9. DASHBOARD PROPOSITIONS (prestataire)
# =============================================================

@login_required(login_url='/connexion/')
def dashboard_propositions(request):
    if not request.user.est_prestataire():
        messages.error(request, 'Accès réservé aux prestataires.')
        return redirect('dashboard')

    _marquer_expirees()

    propositions = Proposition.objects.filter(
        demande__prestataire=request.user, statut='en_attente'
    ).select_related('demande__service', 'demande__client', 'auteur').order_by('date_expiration')

    return render(request, 'avodah/dashboard_propositions.html', {
        'propositions': propositions,
    })


# =============================================================
#  10. DASHBOARD FAVORIS
# =============================================================

@login_required(login_url='/connexion/')
def dashboard_favoris(request):
    if not request.user.est_client():
        return redirect('dashboard')

    favoris = Favori.objects.filter(
        client=request.user
    ).select_related('prestataire__profil_prestataire').order_by('-date')

    return render(request, 'avodah/dashboard_favoris.html', {
        'favoris': favoris,
    })


# =============================================================
#  11. DASHBOARD PROFIL
# =============================================================

@login_required(login_url='/connexion/')
def dashboard_profil(request):
    user        = request.user
    form_user   = ModifierUtilisateurForm(instance=user)
    form_presta = None
    profil      = None

    if user.est_prestataire():
        try:
            profil      = user.profil_prestataire
            form_presta = ProfilPrestaForm(instance=profil)
        except ProfilPrestataire.DoesNotExist:
            pass

    if request.method == 'POST':
        form_user = ModifierUtilisateurForm(request.POST, instance=user)
        if user.est_prestataire() and profil:
            form_presta = ProfilPrestaForm(
                request.POST, request.FILES, instance=profil
            )
            if form_user.is_valid() and form_presta.is_valid():
                form_user.save()
                form_presta.save()
                messages.success(request, 'Profil mis à jour.')
                return redirect('dashboard_profil')
        else:
            if form_user.is_valid():
                form_user.save()
                messages.success(request, 'Profil mis à jour.')
                return redirect('dashboard_profil')

    return render(request, 'avodah/dashboard_profil.html', {
        'form_user':   form_user,
        'form_presta': form_presta,
    })


# =============================================================
#  12. CRÉER UNE OFFRE (prestataire)
# =============================================================

@login_required(login_url='/connexion/')
def creer_offre(request):
    if not request.user.est_prestataire():
        messages.error(request, 'Seuls les prestataires peuvent créer des offres.')
        return redirect('dashboard')

    form = OffreForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        offre             = form.save(commit=False)
        offre.prestataire = request.user
        offre.save()
        messages.success(request, 'Offre publiée avec succès.')
        return redirect('dashboard')

    return render(request, 'avodah/creer_offre.html', {'form': form})


# =============================================================
#  13. MODIFIER UNE OFFRE
# =============================================================

@login_required(login_url='/connexion/')
def modifier_offre(request, pk):
    offre = get_object_or_404(Offre, pk=pk, prestataire=request.user)
    form  = OffreForm(request.POST or None, instance=offre)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Offre mise à jour.')
        return redirect('dashboard')

    return render(request, 'avodah/modifier_offre.html', {
        'offre': offre, 'form': form,
    })


# =============================================================
#  14. SUPPRIMER UNE OFFRE
# =============================================================

@login_required(login_url='/connexion/')
def supprimer_offre(request, pk):
    offre = get_object_or_404(Offre, pk=pk, prestataire=request.user)
    if request.method == 'POST':
        if offre.est_active:
            offre.est_active = False
            offre.save()
            messages.success(request, f'Offre "{offre.type_service}" désactivée.')
        else:
            offre.est_active = True
            offre.save()
            messages.success(request, f'Offre "{offre.type_service}" réactivée.')
    return redirect('dashboard_profil')


# =============================================================
#  15. CRÉER UNE DEMANDE (client)
# =============================================================

@login_required(login_url='/connexion/')
def creer_demande(request, offre_pk):
    if not request.user.est_client():
        messages.error(request, 'Seuls les clients peuvent envoyer des demandes.')
        return redirect('accueil')

    offre   = get_object_or_404(Offre, pk=offre_pk, est_active=True)
    service = offre.type_service.service

    form_demande     = DemandeForm(request.POST or None)
    form_proposition = PropositionForm(request.POST or None)

    if request.method == 'POST':
        if form_demande.is_valid() and form_proposition.is_valid():
            demande             = form_demande.save(commit=False)
            demande.client      = request.user
            demande.prestataire = offre.prestataire
            demande.service     = service
            demande.statut      = 'en_attente'
            demande.initiateur  = 'client'
            demande.save()

            proposition               = form_proposition.save(commit=False)
            proposition.demande       = demande
            proposition.auteur        = request.user
            proposition.statut        = 'en_attente'
            proposition.save()

            messages.success(
                request,
                f'Proposition envoyée à {offre.prestataire.first_name}. '
                f'Réponse attendue dans 24h.'
            )
            return redirect('dashboard')

    return render(request, 'avodah/creer_demande.html', {
        'offre':           offre,
        'service':         service,
        'form_demande':    form_demande,
        'form_proposition': form_proposition,
    })


# =============================================================
#  16. ANNULER UNE DEMANDE
# =============================================================

@login_required(login_url='/connexion/')
def annuler_demande(request, pk):
    demande = get_object_or_404(Demande, pk=pk, client=request.user)
    if request.method == 'POST':
        if demande.statut == 'acceptee':
            messages.error(request, 'Impossible d\'annuler un accord conclu.')
        else:
            demande.statut = 'annulee'
            demande.save()
            messages.success(request, 'Demande annulée.')
    return redirect('dashboard')


# =============================================================
#  17. RÉPONDRE À UNE PROPOSITION
# =============================================================

@login_required(login_url='/connexion/')
def repondre_proposition(request, pk):
    proposition = get_object_or_404(Proposition, pk=pk)
    demande     = proposition.demande

    if proposition.auteur == request.user:
        messages.error(request, 'Vous ne pouvez pas répondre à votre propre proposition.')
        return redirect('dashboard')

    if proposition.est_expiree():
        proposition.statut = 'expiree'
        proposition.save()
        messages.warning(request, 'Cette proposition a expiré.')
        return redirect('dashboard')

    form = RepondrePropositionForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        action = form.cleaned_data['action']
        prix   = form.cleaned_data.get('prix')

        if action == 'accepter':
            proposition.statut = 'acceptee'
            proposition.save()
            demande.statut = 'acceptee'
            demande.save()
            messages.success(request, 'Accord conclu ! Les coordonnées sont maintenant visibles.')

        elif action == 'refuser':
            proposition.statut = 'refusee'
            proposition.save()
            demande.statut = 'refusee'
            demande.save()
            messages.info(request, 'Proposition refusée.')

        elif action == 'contre_offre':
            proposition.statut = 'contre_offre'
            proposition.save()

            Proposition.objects.create(
                demande             = demande,
                auteur              = request.user,
                proposition_parente = proposition,
                prix                = prix,
                statut              = 'en_attente',
            )
            demande.statut = 'en_attente'
            demande.save()
            messages.success(request, f'Contre-offre envoyée : {prix:,} FCFA.')

        return redirect('dashboard')

    return render(request, 'avodah/repondre_proposition.html', {
        'proposition': proposition,
        'demande':     demande,
        'form':        form,
    })


# =============================================================
#  18. TOGGLE FAVORI
# =============================================================

@login_required(login_url='/connexion/')
def toggle_favori(request, prestataire_pk):
    if not request.user.est_client():
        return redirect('accueil')

    prestataire = get_object_or_404(Utilisateur, pk=prestataire_pk, role='prestataire')

    if request.method == 'POST':
        favori, created = Favori.objects.get_or_create(
            client=request.user, prestataire=prestataire,
        )
        if not created:
            favori.delete()
            messages.info(request, f'{prestataire.first_name} retiré des favoris.')
        else:
            messages.success(request, f'{prestataire.first_name} ajouté aux favoris.')

    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or 'accueil'
    return redirect(next_url)


# =============================================================
#  19. LAISSER UN AVIS
# =============================================================

@login_required(login_url='/connexion/')
def laisser_avis(request, demande_pk):
    demande = get_object_or_404(
        Demande, pk=demande_pk, client=request.user, statut='acceptee'
    )

    if hasattr(demande, 'avis'):
        messages.warning(request, 'Vous avez déjà laissé un avis pour cette mission.')
        return redirect('dashboard')

    form = AvisForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        avis             = form.save(commit=False)
        avis.client      = request.user
        avis.prestataire = demande.prestataire
        avis.demande     = demande
        avis.save()
        messages.success(request, 'Avis soumis — visible après validation.')
        return redirect('dashboard')

    return render(request, 'avodah/laisser_avis.html', {
        'demande': demande, 'form': form,
    })


# =============================================================
#  PUBLIER UNE DEMANDE (client)
#  Le client publie une demande publique sans cibler
#  un prestataire spécifique. Les prestataires la voient
#  sur l'accueil et peuvent envoyer une proposition.
# =============================================================

@login_required(login_url='/connexion/')
def publier_demande(request):
    if not request.user.est_client():
        messages.error(request, 'Seuls les clients peuvent publier des demandes.')
        return redirect('accueil')

    # Formulaire avec service en plus
    class DemandePubliqueForm(DemandeForm):
        service = forms.ModelChoiceField(
            queryset=Service.objects.filter(est_actif=True),
            widget=forms.Select(attrs={'class': 'input-field'}),
            label='Type de service recherché',
            empty_label='Choisir un service...'
        )
        class Meta(DemandeForm.Meta):
            fields = ['service', 'description']

    form = DemandePubliqueForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        demande             = form.save(commit=False)
        demande.client      = request.user
        demande.prestataire = None
        demande.statut      = 'en_attente'
        demande.initiateur  = 'client'

        # ── Champs spécifiques selon le service ─────────────────
        # Récupérés depuis le POST et injectés dans la description
        POST = request.POST
        service_nom = ''
        try:
            service_nom = demande.service.nom
        except Exception:
            pass

        details_lines = []

        # Champs communs
        prix_voulu = POST.get('prix_voulu', '').strip()
        if prix_voulu:
            details_lines.append(f"Budget souhaité : {prix_voulu} FCFA")

        date_debut = POST.get('date_debut', '').strip()
        if date_debut:
            details_lines.append(f"Date de début souhaitée : {date_debut}")

        # Champs nettoyage / grand ménage / bureau
        if service_nom in ('nettoyage_maison', 'nettoyage_bureau', 'grand_menage'):
            nb_pieces = POST.get('nb_pieces', '').strip()
            if nb_pieces:
                details_lines.append(f"Nombre de pièces : {nb_pieces}")
            superficie = POST.get('superficie', '').strip()
            if superficie:
                details_lines.append(f"Superficie approximative : {superficie} m²")
            frequence = POST.get('frequence', '').strip()
            if frequence:
                details_lines.append(f"Fréquence : {frequence}")
            options = []
            if POST.get('avec_vaisselle'):
                options.append('vaisselle incluse')
            if POST.get('avec_lessive'):
                options.append('lessive incluse')
            if options:
                details_lines.append(f"Options : {', '.join(options)}")

        # Lessive
        elif service_nom == 'lessive':
            nb_kg = POST.get('nb_kg', '').strip()
            if nb_kg:
                details_lines.append(f"Quantité estimée : {nb_kg} kg")
            if POST.get('avec_repassage'):
                details_lines.append("Repassage inclus : oui")
            frequence = POST.get('frequence', '').strip()
            if frequence:
                details_lines.append(f"Fréquence : {frequence}")

        # Vaisselle
        elif service_nom == 'vaisselle':
            nb_couverts = POST.get('nb_couverts', '').strip()
            if nb_couverts:
                details_lines.append(f"Nombre de couverts/assiettes : {nb_couverts}")
            date_evenement = POST.get('date_evenement', '').strip()
            if date_evenement:
                details_lines.append(f"Date de l'événement : {date_evenement}")

        # Garde nounou
        elif service_nom == 'garde_nounou':
            nb_enfants = POST.get('nb_enfants', '').strip()
            ages_enfants = POST.get('ages_enfants', '').strip()
            if nb_enfants:
                details_lines.append(f"Nombre d'enfants : {nb_enfants}")
            if ages_enfants:
                details_lines.append(f"Âges des enfants : {ages_enfants}")
            nb_mois = POST.get('nb_mois', '').strip()
            if nb_mois:
                details_lines.append(f"Durée souhaitée : {nb_mois} mois")
            horaires = POST.get('horaires', '').strip()
            if horaires:
                details_lines.append(f"Horaires : {horaires}")
            taches = POST.get('taches', '').strip()
            if taches:
                details_lines.append(f"Tâches demandées : {taches}")

        # Baby-sitter
        elif service_nom == 'garde_babysitter':
            nb_enfants = POST.get('nb_enfants', '').strip()
            ages_enfants = POST.get('ages_enfants', '').strip()
            if nb_enfants:
                details_lines.append(f"Nombre d'enfants : {nb_enfants}")
            if ages_enfants:
                details_lines.append(f"Âges des enfants : {ages_enfants}")
            nb_jours = POST.get('nb_jours', '').strip()
            if nb_jours:
                details_lines.append(f"Nombre de jours / semaine : {nb_jours}")
            jours_dispo = POST.get('jours_dispo', '').strip()
            if jours_dispo:
                details_lines.append(f"Jours souhaités : {jours_dispo}")
            horaires = POST.get('horaires', '').strip()
            if horaires:
                details_lines.append(f"Horaires : {horaires}")

        # Cuisine événement
        elif service_nom == 'cuisine_evenement':
            nb_personnes = POST.get('nb_personnes', '').strip()
            if nb_personnes:
                details_lines.append(f"Nombre de personnes : {nb_personnes}")
            type_plats = POST.get('type_plats', '').strip()
            if type_plats:
                details_lines.append(f"Types de plats souhaités : {type_plats}")
            date_evenement = POST.get('date_evenement', '').strip()
            if date_evenement:
                details_lines.append(f"Date de l'événement : {date_evenement}")
            if POST.get('fournitures_incluses'):
                details_lines.append("Fournitures : incluses par le client")

        # Fusionner les détails avec la description libre
        description_libre = demande.description.strip()
        if details_lines:
            details_bloc = "\n".join(f"• {l}" for l in details_lines)
            demande.description = f"{details_bloc}\n\n{description_libre}" if description_libre else details_bloc

        demande.save()

        messages.success(
            request,
            f'Votre demande de {demande.service.get_nom_display()} a été publiée. '
            f'Les prestataires peuvent maintenant vous contacter.'
        )
        return redirect('detail_demande', pk=demande.pk)

    services = Service.objects.filter(est_actif=True)

    return render(request, 'avodah/publier_demande.html', {
        'form':     form,
        'services': services,
    })


# =============================================================
#  DÉTAIL D'UNE DEMANDE
#  Le prestataire voit les infos complètes et peut envoyer
#  une proposition. Le client voit l'historique complet.
# =============================================================

@login_required(login_url='/connexion/')
def detail_demande(request, pk):
    """
    Page de détail d'une demande.
    - Client : voit l'historique des propositions + peut répondre
    - Prestataire : voit les infos complètes + peut envoyer une proposition
    """
    demande = get_object_or_404(Demande, pk=pk)

    # Vérifier que l'utilisateur est concerné par cette demande
    if request.user != demande.client and request.user != demande.prestataire:
        # Prestataire non lié → il peut quand même voir et proposer
        if not request.user.est_prestataire():
            messages.error(request, 'Accès non autorisé.')
            return redirect('accueil')

    _marquer_expirees()

    # Historique des propositions dans l'ordre chronologique
    propositions = demande.propositions.select_related(
        'auteur'
    ).order_by('date_proposition')

    # Dernière proposition en attente de réponse
    prop_en_attente = demande.propositions.filter(
        statut='en_attente'
    ).order_by('-date_proposition').first()

    # Formulaire de nouvelle proposition (prestataire)
    form_proposition = None
    if request.user.est_prestataire() and demande.statut in ['en_attente', 'en_cours']:
        form_proposition = PropositionForm()

    if request.method == 'POST' and request.user.est_prestataire():
        form_proposition = PropositionForm(request.POST)
        if form_proposition.is_valid():
            prop             = form_proposition.save(commit=False)
            prop.demande     = demande
            prop.auteur      = request.user
            prop.statut      = 'en_attente'

            # Lier à la dernière proposition si c'est une contre-offre
            if prop_en_attente and prop_en_attente.auteur == demande.client:
                prop.proposition_parente = prop_en_attente
                prop_en_attente.statut   = 'contre_offre'
                prop_en_attente.save()

            prop.save()

            # Mettre à jour le statut de la demande
            if demande.prestataire is None:
                demande.prestataire = request.user
            demande.statut = 'en_cours'
            demande.save()

            messages.success(
                request,
                f'Votre proposition de {prop.prix:,} FCFA a été envoyée. '
                f'Le client a 24h pour répondre.'
            )
            return redirect('detail_demande', pk=demande.pk)

    return render(request, 'avodah/detail_demande.html', {
        'demande':          demande,
        'propositions':     propositions,
        'prop_en_attente':  prop_en_attente,
        'form_proposition': form_proposition,
        'est_client':       request.user == demande.client,
        'est_prestataire':  request.user.est_prestataire(),
        'peut_proposer':    request.user.est_prestataire() and demande.statut in ['en_attente', 'en_cours'],
    })


# =============================================================
#  20. PAGES STATIQUES
# =============================================================

def services(request):
    return render(request, 'avodah/services.html', {
        'services': Service.objects.filter(est_actif=True),
    })


def comment(request):
    faq_items = [
        ("L'inscription est-elle gratuite ?",
         "Oui, l'inscription est entièrement gratuite pour les clients et les prestataires."),
        ("Comment sont vérifiés les prestataires ?",
         "Notre équipe d'administration examine chaque profil soumis avant activation."),
        ("Mes informations personnelles sont-elles partagées ?",
         "Non. Vos coordonnées complètes ne sont partagées qu'après accord mutuel confirmé."),
        ("Comment fonctionne le système de propositions ?",
         "Le client envoie une proposition via formulaire. Le prestataire a 24h pour répondre."),
        ("Que se passe-t-il si le prestataire ne répond pas en 24h ?",
         "La proposition est automatiquement marquée Expirée."),
        ("Les avis sont-ils vérifiés ?",
         "Oui. Tous les avis sont modérés par notre équipe avant publication."),
    ]
    return render(request, 'avodah/comment.html', {'faq_items': faq_items})