from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from django.db.models import Avg
from django.db.models.signals import post_save
from django.dispatch import receiver


# ════════════════════════════════════════════════════════════
#  1. UTILISATEUR
# ════════════════════════════════════════════════════════════

class Utilisateur(AbstractUser):
    ROLES = [('client','Client'), ('prestataire','Prestataire')]
    telephone        = models.CharField(max_length=20, unique=True)
    role             = models.CharField(max_length=20, choices=ROLES, default='client')
    ville            = models.CharField(max_length=100, blank=True)
    quartier         = models.CharField(max_length=100, blank=True)
    est_verifie      = models.BooleanField(default=False)
    date_inscription = models.DateTimeField(auto_now_add=True)

    USERNAME_FIELD  = 'telephone'
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']

    def nom_complet(self):
        return f"{self.first_name} {self.last_name}".strip() or self.telephone

    def initiales(self):
        f = self.first_name[0] if self.first_name else '?'
        l = self.last_name[0]  if self.last_name  else '?'
        return f"{f}{l}".upper()
    def est_client(self):
        return self.role == 'client'

    def est_prestataire(self):
        return self.role == 'prestataire'

    def __str__(self):
        return f"{self.nom_complet()} ({self.role})"


# ════════════════════════════════════════════════════════════
#  2. PROFIL PRESTATAIRE
# ════════════════════════════════════════════════════════════

class ProfilPrestataire(models.Model):
    utilisateur       = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='profil_prestataire')
    description       = models.TextField(blank=True)
    photo             = models.ImageField(upload_to='photos/', blank=True, null=True)
    langues           = models.CharField(max_length=200, blank=True)
    annees_experience = models.PositiveIntegerField(default=0)
    note_moyenne      = models.DecimalField(max_digits=3, decimal_places=1, default=0)
    nb_avis           = models.PositiveIntegerField(default=0)
    disponible        = models.BooleanField(default=True)
    est_actif         = models.BooleanField(default=True)
    date_creation     = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-note_moyenne', '-nb_avis']

    def __str__(self):
        return f"Profil — {self.utilisateur.nom_complet()}"


# ════════════════════════════════════════════════════════════
#  3. SERVICES
# ════════════════════════════════════════════════════════════

class Service(models.Model):
    NOM_CHOICES = [
        ('nettoyage_maison',  'Nettoyage Maison'),
        ('nettoyage_bureau',  'Nettoyage Bureau'),
        ('grand_menage',      'Grand Ménage / Cérémonie'),
        ('lessive',           'Lessive'),
        ('vaisselle',         'Vaisselle'),
        ('garde_nounou',      'Garde Nounou'),
        ('garde_babysitter',  'Garde Baby-Sitter'),
        ('cuisine_evenement', 'Cuisine Événement'),
    ]
    nom         = models.CharField(max_length=50, choices=NOM_CHOICES, unique=True)
    description = models.TextField(blank=True)
    est_actif   = models.BooleanField(default=True)

    def __str__(self):
        return self.get_nom_display()


class TypeService(models.Model):
    service     = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='types')
    nom         = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    def __str__(self):
        return f"{self.service} → {self.nom}"


# ════════════════════════════════════════════════════════════
#  4. DÉTAILS PAR SERVICE (copie manuscrite)
# ════════════════════════════════════════════════════════════

class NettoyageMaison(models.Model):
    type_service   = models.ForeignKey(TypeService, on_delete=models.CASCADE, related_name='details_maison')
    pieces         = models.JSONField(default=list)
    avec_vaisselle = models.BooleanField(default=False)
    avec_lessive   = models.BooleanField(default=False)
    nb_pieces      = models.PositiveIntegerField(default=1)
    prix_par_piece = models.DecimalField(max_digits=10, decimal_places=0, default=0)

    def prix_total(self): return self.prix_par_piece * self.nb_pieces
    def __str__(self): return f"Nettoyage Maison — {self.nb_pieces} pièce(s)"


class NettoyageBureau(models.Model):
    type_service   = models.ForeignKey(TypeService, on_delete=models.CASCADE, related_name='details_bureau')
    pieces         = models.JSONField(default=list)
    nb_pieces      = models.PositiveIntegerField(default=1)
    prix_par_piece = models.DecimalField(max_digits=10, decimal_places=0, default=0)

    def prix_total(self): return self.prix_par_piece * self.nb_pieces
    def __str__(self): return f"Nettoyage Bureau — {self.nb_pieces} pièce(s)"


class GrandMenage(models.Model):
    TYPE_LIEU = [('domicile','Domicile'),('salle','Salle cérémonie'),('exterieur','Extérieur')]
    type_service     = models.ForeignKey(TypeService, on_delete=models.CASCADE, related_name='details_grand_menage')
    type_lieu        = models.CharField(max_length=20, choices=TYPE_LIEU, default='salle')
    inclut_vaisselle = models.BooleanField(default=False)
    inclut_lessive   = models.BooleanField(default=False)
    prix_total_val   = models.DecimalField(max_digits=10, decimal_places=0, default=0)

    def __str__(self): return f"Grand Ménage — {self.get_type_lieu_display()}"


class TypeVetement(models.Model):
    nom = models.CharField(max_length=100)
    def __str__(self): return self.nom


class PrixVetement(models.Model):
    prestataire   = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='prix_vetements')
    type_vetement = models.ForeignKey(TypeVetement, on_delete=models.CASCADE)
    prix          = models.DecimalField(max_digits=10, decimal_places=0)

    class Meta:
        unique_together = ('prestataire', 'type_vetement')

    def __str__(self): return f"{self.prestataire} — {self.type_vetement} : {self.prix} FCFA"


class CommandeLessive(models.Model):
    type_service  = models.ForeignKey(TypeService, on_delete=models.CASCADE, related_name='details_lessive')
    type_vetement = models.ForeignKey(TypeVetement, on_delete=models.CASCADE)
    quantite      = models.PositiveIntegerField(default=0)

    def __str__(self): return f"{self.quantite} × {self.type_vetement}"


class Vaisselle(models.Model):
    type_service       = models.ForeignKey(TypeService, on_delete=models.CASCADE, related_name='details_vaisselle')
    nb_assiettes       = models.PositiveIntegerField(default=0)
    inclut_cassables   = models.BooleanField(default=True)
    nb_marmites        = models.PositiveIntegerField(default=0)
    nb_gobelets_verres = models.PositiveIntegerField(default=0)
    prix_par_element   = models.DecimalField(max_digits=8, decimal_places=0, default=0)

    def prix_total(self):
        return self.prix_par_element * (self.nb_assiettes + self.nb_marmites + self.nb_gobelets_verres)

    def __str__(self): return f"Vaisselle — {self.nb_assiettes} assiettes"


class GardeNounou(models.Model):
    DUREE_TYPE = [('indeterminee','Indéterminée'),('par_mois','Par mois'),('par_semaines','Par semaines')]
    PERIODE    = [('1_periode','1 Période'),('personnalise','Personnalisé')]
    type_service = models.ForeignKey(TypeService, on_delete=models.CASCADE, related_name='details_nounou')
    duree_type   = models.CharField(max_length=20, choices=DUREE_TYPE, default='indeterminee')
    nb_mois      = models.PositiveIntegerField(default=0)
    nb_semaines  = models.PositiveIntegerField(default=0)
    nb_enfants   = models.PositiveIntegerField(default=1)
    periode      = models.CharField(max_length=20, choices=PERIODE, default='1_periode')
    prix_mensuel = models.DecimalField(max_digits=10, decimal_places=0, default=0)

    def __str__(self): return f"Garde Nounou — {self.nb_enfants} enfant(s)"


class GardeBabySitter(models.Model):
    type_service      = models.ForeignKey(TypeService, on_delete=models.CASCADE, related_name='details_babysitter')
    jours_disponibles = models.JSONField(default=list)
    chaque_jour       = models.BooleanField(default=False)
    nb_jours          = models.PositiveIntegerField(default=0)
    prix_par_jour     = models.DecimalField(max_digits=8, decimal_places=0, default=0)
    prix_par_heure    = models.DecimalField(max_digits=8, decimal_places=0, default=0)

    def __str__(self): return f"Baby-Sitter — {self.nb_jours} jour(s)"


class CuisineEvenement(models.Model):
    TARIFICATION = [('par_plat','Par plat'),('par_personne','Par personne'),('par_type_plat','Par type de plat')]
    type_service       = models.ForeignKey(TypeService, on_delete=models.CASCADE, related_name='details_cuisine')
    type_tarification  = models.CharField(max_length=20, choices=TARIFICATION, default='par_personne')
    fourniture_incluse = models.BooleanField(default=False)
    nb_plats           = models.PositiveIntegerField(default=0)
    nb_personnes       = models.PositiveIntegerField(default=0)
    type_plat          = models.CharField(max_length=100, blank=True)
    prix_unitaire      = models.DecimalField(max_digits=10, decimal_places=0, default=0)

    def prix_total(self):
        if self.type_tarification == 'par_plat':     return self.prix_unitaire * self.nb_plats
        if self.type_tarification == 'par_personne': return self.prix_unitaire * self.nb_personnes
        return self.prix_unitaire

    def __str__(self): return f"Cuisine Événement — {self.get_type_tarification_display()}"


# ════════════════════════════════════════════════════════════
#  5. OFFRE PRESTATAIRE
# ════════════════════════════════════════════════════════════

class Offre(models.Model):
    prestataire   = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='offres')
    type_service  = models.ForeignKey(TypeService, on_delete=models.CASCADE, related_name='offres')
    prix          = models.DecimalField(max_digits=10, decimal_places=0)
    unite         = models.CharField(max_length=50)
    description   = models.TextField(blank=True)
    est_active    = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    def __str__(self): return f"{self.prestataire} — {self.type_service} : {self.prix} FCFA/{self.unite}"


# ════════════════════════════════════════════════════════════
#  6. DEMANDE
# ════════════════════════════════════════════════════════════

class Demande(models.Model):
    STATUTS     = [('en_attente','En attente'),('acceptee','Acceptée'),('refusee','Refusée'),('annulee','Annulée')]
    INITIATEURS = [('client','Client'),('prestataire','Prestataire')]

    client       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='demandes_client')
    prestataire  = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='demandes_prestataire', null=True, blank=True)
    service      = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='demandes')
    type_service = models.ForeignKey(TypeService, on_delete=models.CASCADE, null=True, blank=True)
    description  = models.TextField()
    date         = models.DateTimeField(auto_now_add=True)
    statut       = models.CharField(max_length=20, choices=STATUTS, default='en_attente')
    initiateur   = models.CharField(max_length=20, choices=INITIATEURS, default='client')

    def coordonnees_visibles(self):
        return self.statut == 'acceptee'

    def __str__(self): return f"Demande #{self.pk} — {self.service} — {self.statut}"


# ════════════════════════════════════════════════════════════
#  7. PROPOSITION / NÉGOCIATION
# ════════════════════════════════════════════════════════════

class Proposition(models.Model):
    STATUTS = [
        ('en_attente','En attente'), ('acceptee','Acceptée'),
        ('refusee','Refusée'), ('contre_offre','Contre-offre'), ('expiree','Expirée'),
    ]
    demande             = models.ForeignKey(Demande, on_delete=models.CASCADE, related_name='propositions')
    auteur              = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='propositions_envoyees')
    prix                = models.DecimalField(max_digits=10, decimal_places=0)
    date_debut          = models.DateField(null=True, blank=True)
    date_fin            = models.DateField(null=True, blank=True)
    description         = models.TextField(blank=True)
    statut              = models.CharField(max_length=20, choices=STATUTS, default='en_attente')
    date_proposition    = models.DateTimeField(auto_now_add=True)
    date_expiration     = models.DateTimeField(null=True, blank=True)
    proposition_parente = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='contre_propositions')

    def save(self, *args, **kwargs):
        if not self.date_expiration:
            self.date_expiration = timezone.now() + timedelta(hours=24)
        super().save(*args, **kwargs)

    def est_expiree(self):
        return timezone.now() > self.date_expiration

    def __str__(self): return f"Proposition #{self.pk} — {self.auteur} — {self.prix} FCFA — {self.statut}"


# ════════════════════════════════════════════════════════════
#  8. MESSAGERIE
# ════════════════════════════════════════════════════════════

class Message(models.Model):
    demande    = models.ForeignKey(Demande, on_delete=models.CASCADE, related_name='messages')
    expediteur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='messages_envoyes')
    contenu    = models.TextField()
    date_envoi = models.DateTimeField(auto_now_add=True)
    lu         = models.BooleanField(default=False)

    class Meta:
        ordering = ['date_envoi']

    def __str__(self): return f"Message de {self.expediteur} — {self.date_envoi:%d/%m %H:%M}"


# ════════════════════════════════════════════════════════════
#  9. AVIS
# ════════════════════════════════════════════════════════════

class Avis(models.Model):
    client      = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='avis_donnes')
    prestataire = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='avis_recus')
    demande     = models.OneToOneField(Demande, on_delete=models.CASCADE, related_name='avis', null=True, blank=True)
    note        = models.IntegerField(choices=[(i, f"{i}★") for i in range(1, 6)])
    commentaire = models.TextField()
    date        = models.DateTimeField(auto_now_add=True)
    approuve    = models.BooleanField(default=False)

    class Meta:
        ordering = ['-date']
        unique_together = ('client', 'prestataire', 'demande')

    def __str__(self): return f"Avis {self.client} → {self.prestataire} : {self.note}★"


# ════════════════════════════════════════════════════════════
#  10. FAVORIS
# ════════════════════════════════════════════════════════════

class Favori(models.Model):
    client      = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='favoris')
    prestataire = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='mis_en_favori')
    date        = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('client', 'prestataire')

    def __str__(self): return f"{self.client} ❤ {self.prestataire}"


# ════════════════════════════════════════════════════════════
#  SIGNAL — Mise à jour automatique note moyenne
# ════════════════════════════════════════════════════════════

@receiver(post_save, sender=Avis)
def maj_note_moyenne(sender, instance, **kwargs):
    if instance.approuve:
        profil = ProfilPrestataire.objects.filter(utilisateur=instance.prestataire).first()
        if profil:
            res = Avis.objects.filter(prestataire=instance.prestataire, approuve=True).aggregate(moyenne=Avg('note'))
            profil.note_moyenne = res['moyenne'] or 0
            profil.nb_avis      = Avis.objects.filter(prestataire=instance.prestataire, approuve=True).count()
            profil.save()
