# =============================================================
#  AVODAH — admin.py  (corrigé selon models.py réel)
#  Classes disponibles :
#  Utilisateur, ProfilPrestataire, Service, TypeService,
#  Offre, Demande, Proposition, Avis, Favori, Message
# =============================================================

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from django.db.models import Avg

from .models import (
    Utilisateur, ProfilPrestataire,
    Service, TypeService,
    Offre,
    Demande, Proposition,
    Avis, Favori, Message,
)

admin.site.site_header = 'AVODAH Administration'
admin.site.site_title  = 'AVODAH Admin'
admin.site.index_title = 'Tableau de bord administrateur'


# =============================================================
#  1. UTILISATEUR
# =============================================================

@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):
    list_display   = ['telephone', 'first_name', 'last_name', 'role',
                      'ville', 'date_inscription', 'is_active']
    list_filter    = ['role', 'is_active', 'ville']
    search_fields  = ['telephone', 'first_name', 'last_name']
    ordering       = ['-date_inscription']
    actions        = ['activer_comptes', 'desactiver_comptes']

    fieldsets = (
        (None, {'fields': ('telephone', 'password')}),
        ('Informations personnelles', {'fields': ('first_name', 'last_name', 'ville', 'quartier')}),
        ('Rôle et statut', {'fields': ('role', 'is_active', 'is_staff', 'is_superuser')}),
        ('Dates', {'fields': ('last_login', 'date_inscription'), 'classes': ('collapse',)}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('telephone', 'first_name', 'last_name', 'role',
                       'ville', 'quartier', 'password1', 'password2'),
        }),
    )
    readonly_fields = ['date_inscription', 'last_login']

    @admin.action(description='✓ Activer les comptes sélectionnés')
    def activer_comptes(self, request, queryset):
        queryset.update(is_active=True)
        self.message_user(request, f'{queryset.count()} compte(s) activé(s).')

    @admin.action(description='✗ Désactiver les comptes sélectionnés')
    def desactiver_comptes(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, f'{queryset.count()} compte(s) désactivé(s).')


# =============================================================
#  2. PROFIL PRESTATAIRE
# =============================================================

@admin.register(ProfilPrestataire)
class ProfilPrestaAdmin(admin.ModelAdmin):
    list_display  = ['utilisateur', 'disponible', 'est_actif',
                     'note_moyenne', 'nb_avis', 'annees_experience']
    list_filter   = ['disponible', 'est_actif']
    search_fields = ['utilisateur__first_name', 'utilisateur__last_name',
                     'utilisateur__telephone']
    ordering      = ['-note_moyenne']
    readonly_fields = ['note_moyenne', 'nb_avis', 'date_creation']
    actions       = ['marquer_disponible', 'marquer_indisponible',
                     'activer_profil', 'recalculer_notes']

    @admin.action(description='✓ Marquer disponible')
    def marquer_disponible(self, request, queryset):
        queryset.update(disponible=True)

    @admin.action(description='✗ Marquer indisponible')
    def marquer_indisponible(self, request, queryset):
        queryset.update(disponible=False)

    @admin.action(description='✓ Activer les profils')
    def activer_profil(self, request, queryset):
        queryset.update(est_actif=True)

    @admin.action(description='↻ Recalculer les notes moyennes')
    def recalculer_notes(self, request, queryset):
        for profil in queryset:
            res = Avis.objects.filter(
                prestataire=profil.utilisateur, approuve=True
            ).aggregate(moyenne=Avg('note'))
            profil.note_moyenne = res['moyenne'] or 0
            profil.nb_avis = Avis.objects.filter(
                prestataire=profil.utilisateur, approuve=True
            ).count()
            profil.save(update_fields=['note_moyenne', 'nb_avis'])
        self.message_user(request, 'Notes recalculées.')


# =============================================================
#  3. SERVICE + TYPE SERVICE
# =============================================================

class TypeServiceInline(admin.TabularInline):
    model  = TypeService
    extra  = 2
    fields = ['nom', 'description']


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ['get_nom_display', 'est_actif', 'nb_types']
    list_filter  = ['est_actif']
    inlines      = [TypeServiceInline]
    actions      = ['activer', 'desactiver']

    def get_nom_display(self, obj):
        return obj.get_nom_display()
    get_nom_display.short_description = 'Service'

    def nb_types(self, obj):
        return obj.types.count()
    nb_types.short_description = 'Nb types'

    @admin.action(description='Activer')
    def activer(self, request, queryset):
        queryset.update(est_actif=True)

    @admin.action(description='Désactiver')
    def desactiver(self, request, queryset):
        queryset.update(est_actif=False)


@admin.register(TypeService)
class TypeServiceAdmin(admin.ModelAdmin):
    list_display  = ['nom', 'service']
    list_filter   = ['service']
    search_fields = ['nom']


# =============================================================
#  4. OFFRE
# =============================================================

@admin.register(Offre)
class OffreAdmin(admin.ModelAdmin):
    list_display  = ['prestataire', 'type_service', 'prix', 'unite',
                     'est_active', 'date_creation']
    list_filter   = ['est_active', 'type_service__service']
    search_fields = ['prestataire__first_name', 'prestataire__last_name',
                     'prestataire__telephone']
    ordering      = ['-date_creation']
    readonly_fields = ['date_creation']
    actions       = ['activer_offres', 'desactiver_offres']

    @admin.action(description='Activer les offres')
    def activer_offres(self, request, queryset):
        queryset.update(est_active=True)

    @admin.action(description='Désactiver les offres')
    def desactiver_offres(self, request, queryset):
        queryset.update(est_active=False)


# =============================================================
#  5. DEMANDE
# =============================================================

class PropositionInline(admin.TabularInline):
    model         = Proposition
    extra         = 0
    readonly_fields = ['auteur', 'prix', 'statut',
                       'date_proposition', 'date_expiration']
    fields        = ['auteur', 'prix', 'statut',
                     'date_proposition', 'date_expiration']
    can_delete    = False


@admin.register(Demande)
class DemandeAdmin(admin.ModelAdmin):
    list_display  = ['pk', 'client', 'prestataire', 'service',
                     'statut', 'date', 'nb_propositions']
    list_filter   = ['statut', 'service']
    search_fields = ['client__first_name', 'client__telephone',
                     'prestataire__first_name', 'prestataire__telephone']
    ordering      = ['-date']
    inlines       = [PropositionInline]
    readonly_fields = ['date', 'client', 'prestataire', 'service']
    actions       = ['forcer_acceptation', 'forcer_annulation']

    def nb_propositions(self, obj):
        return obj.propositions.count()
    nb_propositions.short_description = 'Tours'

    @admin.action(description='⚡ Forcer acceptation')
    def forcer_acceptation(self, request, queryset):
        queryset.update(statut='acceptee')

    @admin.action(description='✗ Annuler les demandes')
    def forcer_annulation(self, request, queryset):
        queryset.exclude(statut='acceptee').update(statut='annulee')


# =============================================================
#  6. PROPOSITION
# =============================================================

@admin.register(Proposition)
class PropositionAdmin(admin.ModelAdmin):
    list_display  = ['pk', 'auteur', 'demande', 'prix', 'statut',
                     'date_proposition', 'date_expiration', 'expire_display']
    list_filter   = ['statut']
    search_fields = ['auteur__first_name', 'auteur__telephone']
    ordering      = ['-date_proposition']
    readonly_fields = ['date_proposition', 'date_expiration']
    actions       = ['marquer_expirees']

    def expire_display(self, obj):
        if obj.est_expiree():
            return format_html('<span style="color:red">✗ Expirée</span>')
        return format_html('<span style="color:green">✓ Active</span>')
    expire_display.short_description = 'État'

    @admin.action(description='Marquer comme expirées')
    def marquer_expirees(self, request, queryset):
        from django.utils import timezone
        queryset.filter(
            statut='en_attente',
            date_expiration__lt=timezone.now()
        ).update(statut='expiree')
        self.message_user(request, 'Propositions expirées mises à jour.')


# =============================================================
#  7. AVIS
# =============================================================

@admin.register(Avis)
class AvisAdmin(admin.ModelAdmin):
    list_display  = ['client', 'prestataire', 'note',
                     'commentaire_court', 'approuve', 'date']
    list_filter   = ['approuve', 'note']
    search_fields = ['client__first_name', 'prestataire__first_name', 'commentaire']
    ordering      = ['-date']
    readonly_fields = ['client', 'prestataire', 'demande', 'date']
    actions       = ['approuver_avis', 'rejeter_avis']

    def commentaire_court(self, obj):
        if obj.commentaire:
            return obj.commentaire[:60] + ('...' if len(obj.commentaire) > 60 else '')
        return '—'
    commentaire_court.short_description = 'Commentaire'

    @admin.action(description='✓ Approuver les avis sélectionnés')
    def approuver_avis(self, request, queryset):
        queryset.update(approuve=True)
        self.message_user(request, f'{queryset.count()} avis approuvé(s).')

    @admin.action(description='✗ Supprimer les avis rejetés')
    def rejeter_avis(self, request, queryset):
        count = queryset.count()
        queryset.delete()
        self.message_user(request, f'{count} avis supprimé(s).')


# =============================================================
#  8. FAVORIS
# =============================================================

@admin.register(Favori)
class FavoriAdmin(admin.ModelAdmin):
    list_display  = ['client', 'prestataire', 'date']
    search_fields = ['client__first_name', 'prestataire__first_name']
    ordering      = ['-date']


# =============================================================
#  9. MESSAGE
# =============================================================

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display  = ['expediteur', 'demande', 'date_envoi', 'lu']
    list_filter   = ['lu']
    search_fields = ['expediteur__first_name', 'contenu']
    ordering      = ['-date_envoi']
    readonly_fields = ['date_envoi']
    actions       = ['marquer_lus']

    @admin.action(description='Marquer comme lus')
    def marquer_lus(self, request, queryset):
        queryset.update(lu=True)