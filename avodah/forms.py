# =============================================================
#  AVODAH — forms.py  (corrigé selon models.py réel)
#  Offre (pas OffrePrestataire), pas de Tarif ni ConditionService
# =============================================================

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from .models import (
    Utilisateur, ProfilPrestataire,
    Service, TypeService,
    Offre, Demande, Proposition, Avis,
)


# =============================================================
#  1. INSCRIPTION
# =============================================================

class InscriptionForm(forms.ModelForm):
    password = forms.CharField(
        label='Mot de passe', min_length=6,
        widget=forms.PasswordInput(attrs={'class': 'input-field', 'placeholder': 'Minimum 6 caractères'})
    )
    password2 = forms.CharField(
        label='Confirmer',
        widget=forms.PasswordInput(attrs={'class': 'input-field', 'placeholder': 'Répéter le mot de passe'})
    )
    role = forms.ChoiceField(
        label='Je suis', choices=Utilisateur.ROLES,
        widget=forms.Select(attrs={'class': 'input-field'})
    )

    class Meta:
        model  = Utilisateur
        fields = ['first_name', 'last_name', 'telephone', 'ville', 'quartier']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'input-field', 'placeholder': 'Prénom'}),
            'last_name':  forms.TextInput(attrs={'class': 'input-field', 'placeholder': 'Nom'}),
            'telephone':  forms.TextInput(attrs={'class': 'input-field', 'placeholder': '07 XX XX XX XX'}),
            'ville':      forms.TextInput(attrs={'class': 'input-field', 'placeholder': 'Abidjan'}),
            'quartier':   forms.TextInput(attrs={'class': 'input-field', 'placeholder': 'Cocody'}),
        }

    def clean(self):
        data = super().clean()
        if data.get('password') != data.get('password2'):
            raise forms.ValidationError('Les mots de passe ne correspondent pas.')
        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = self.cleaned_data['role']
        user.set_password(self.cleaned_data['password'])
        # username requis par AbstractUser — on utilise le téléphone
        user.username = self.cleaned_data['telephone']
        if commit:
            user.save()
        return user


# =============================================================
#  2. CONNEXION
# =============================================================

class ConnexionForm(AuthenticationForm):
    username = forms.CharField(
        label='Numéro de téléphone',
        widget=forms.TextInput(attrs={'class': 'input-field', 'placeholder': '07 XX XX XX XX'})
    )
    password = forms.CharField(
        label='Mot de passe',
        widget=forms.PasswordInput(attrs={'class': 'input-field', 'placeholder': '••••••••'})
    )


# =============================================================
#  3. MODIFIER PROFIL UTILISATEUR
# =============================================================

class ModifierUtilisateurForm(forms.ModelForm):
    class Meta:
        model  = Utilisateur
        fields = ['first_name', 'last_name', 'ville', 'quartier']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'input-field'}),
            'last_name':  forms.TextInput(attrs={'class': 'input-field'}),
            'ville':      forms.TextInput(attrs={'class': 'input-field'}),
            'quartier':   forms.TextInput(attrs={'class': 'input-field'}),
        }


# =============================================================
#  4. PROFIL PRESTATAIRE
# =============================================================

class ProfilPrestaForm(forms.ModelForm):
    class Meta:
        model  = ProfilPrestataire
        fields = ['description', 'photo', 'langues', 'annees_experience', 'disponible']
        widgets = {
            'description':       forms.Textarea(attrs={'class': 'input-field', 'rows': 3}),
            'langues':           forms.TextInput(attrs={'class': 'input-field', 'placeholder': 'Français, Dioula...'}),
            'annees_experience': forms.NumberInput(attrs={'class': 'input-field', 'min': 0}),
            'disponible':        forms.CheckboxInput(),
            'photo':             forms.FileInput(attrs={'class': 'input-field'}),
        }


# =============================================================
#  5. OFFRE
# =============================================================

class OffreForm(forms.ModelForm):
    class Meta:
        model  = Offre
        fields = ['type_service', 'prix', 'unite', 'description']
        widgets = {
            'type_service': forms.Select(attrs={'class': 'input-field'}),
            'prix':         forms.NumberInput(attrs={'class': 'input-field', 'placeholder': 'Ex: 50000', 'min': 0}),
            'unite':        forms.TextInput(attrs={'class': 'input-field', 'placeholder': 'mois, heure, journée...'}),
            'description':  forms.Textarea(attrs={'class': 'input-field', 'rows': 3, 'placeholder': 'Détails de votre offre...'}),
        }
        labels = {
            'type_service': 'Type de service',
            'prix':         'Prix (FCFA)',
            'unite':        'Unité',
            'description':  'Description',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['type_service'].queryset = TypeService.objects.select_related('service')


# =============================================================
#  6. DEMANDE
# =============================================================

class DemandeForm(forms.ModelForm):
    class Meta:
        model  = Demande
        fields = ['description']
        widgets = {
            'description': forms.Textarea(attrs={
                'class': 'input-field', 'rows': 4,
                'placeholder': 'Décrivez votre besoin en détail...',
            }),
        }
        labels = {'description': 'Description de votre besoin'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['description'].required = False


# =============================================================
#  7. PROPOSITION
# =============================================================

class PropositionForm(forms.ModelForm):
    class Meta:
        model  = Proposition
        fields = ['prix', 'date_debut', 'date_fin', 'description']
        widgets = {
            'prix':        forms.NumberInput(attrs={'class': 'input-field', 'placeholder': 'Votre prix (FCFA)', 'min': 1}),
            'date_debut':  forms.DateInput(attrs={'class': 'input-field', 'type': 'date'}),
            'date_fin':    forms.DateInput(attrs={'class': 'input-field', 'type': 'date'}),
            'description': forms.Textarea(attrs={'class': 'input-field', 'rows': 3, 'placeholder': 'Conditions, horaires...'}),
        }
        labels = {
            'prix':        'Prix proposé (FCFA)',
            'date_debut':  'Date de début',
            'date_fin':    'Date de fin (optionnel)',
            'description': 'Conditions / Remarques',
        }


# =============================================================
#  8. RÉPONDRE À UNE PROPOSITION
# =============================================================

class RepondrePropositionForm(forms.Form):
    ACTION_CHOICES = [
        ('accepter',     'Accepter la proposition'),
        ('refuser',      'Refuser la proposition'),
        ('contre_offre', 'Faire une contre-offre'),
    ]
    action = forms.ChoiceField(
        choices=ACTION_CHOICES,
        widget=forms.RadioSelect(),
        label='Votre décision',
    )
    prix = forms.IntegerField(
        required=False, min_value=1,
        widget=forms.NumberInput(attrs={'class': 'input-field', 'placeholder': 'Votre contre-prix (FCFA)'}),
        label='Contre-prix (FCFA)',
    )

    def clean(self):
        data   = super().clean()
        action = data.get('action')
        prix   = data.get('prix')
        if action == 'contre_offre' and not prix:
            raise forms.ValidationError('Renseignez un prix pour la contre-offre.')
        return data


# =============================================================
#  9. AVIS
# =============================================================

class AvisForm(forms.ModelForm):
    class Meta:
        model  = Avis
        fields = ['note', 'commentaire']
        widgets = {
            'note':        forms.Select(attrs={'class': 'input-field'}),
            'commentaire': forms.Textarea(attrs={
                'class': 'input-field', 'rows': 3,
                'placeholder': 'Votre expérience avec ce prestataire...',
            }),
        }
        labels = {
            'note':        'Note (1 à 5 étoiles)',
            'commentaire': 'Commentaire',
        }


# =============================================================
#  10. RECHERCHE
# =============================================================

class RechercheForm(forms.Form):
    service = forms.ChoiceField(
        required=False,
        choices=[('', 'Tous les services')] + Service.NOM_CHOICES,
        widget=forms.Select(attrs={'class': 'input-field'}),
        label='Service',
    )
    ville = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'input-field', 'placeholder': 'Ville'}),
        label='Ville',
    )
    budget_max = forms.IntegerField(
        required=False, min_value=0,
        widget=forms.NumberInput(attrs={'class': 'input-field', 'placeholder': 'Budget max FCFA'}),
        label='Budget maximum (FCFA)',
    )
    note_min = forms.FloatField(
        required=False,
        widget=forms.Select(
            choices=[('','Toute note'),('4','4★ et +'),('3','3★ et +'),('2','2★ et +')],
            attrs={'class': 'input-field'},
        ),
        label='Note minimale',
    )
    exp_min = forms.IntegerField(
        required=False,
        widget=forms.Select(
            choices=[('','Peu importe'),('1','1 an et +'),('3','3 ans et +'),('5','5 ans et +')],
            attrs={'class': 'input-field'},
        ),
        label='Expérience minimale',
    )
    disponible = forms.BooleanField(required=False, label='Disponibles uniquement')
    tri = forms.ChoiceField(
        required=False,
        choices=[
            ('-note_moyenne','Note (↓)'),
            ('prix_min','Prix (↑)'),
            ('-annees_experience','Expérience (↓)'),
        ],
        widget=forms.Select(attrs={'class': 'input-field'}),
        label='Trier par',
    )