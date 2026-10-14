from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from cases.models import (
    Activity, Attempt, Badge, ClinicalCase, Message, Notification, Resource, UserBadge,
)

User = get_user_model()

VITALS_ASTHMA = [
    {'label': 'Température', 'stable': '38,2 °C', 'warn': '39,1 °C', 'alert': '40,3 °C'},
    {'label': 'Fréquence cardiaque', 'stable': '128 bpm', 'warn': '136 bpm', 'alert': '148 bpm'},
    {'label': 'Fréquence respiratoire', 'stable': '32 /min', 'warn': '36 /min', 'alert': '42 /min'},
    {'label': 'SpO₂ (air ambiant)', 'stable': '90 %', 'warn': '86 %', 'alert': '78 %'},
    {'label': 'DEP', 'stable': '55 % préd.', 'warn': '45 % préd.', 'alert': '32 % préd.'},
]


class Command(BaseCommand):
    help = 'Charge les comptes et cas de démonstration MED CASE.'

    def handle(self, *args, **options):
        admin = self._user('admin', 'admin', 'Administration', '', User.Role.ADMIN, email='admin@medcase.ma')
        trainer = self._user(
            'formateur@medcase.ma', 'medcase', 'Karim', 'Ben Ali', User.Role.TRAINER,
            email='formateur@medcase.ma', specialty='Pneumologie', year_label='Formateur',
        )
        amal = self._user(
            'etudiant@medcase.ma', 'medcase', 'Amal', 'Baccara', User.Role.STUDENT,
            email='etudiant@medcase.ma', year_label='2ème année',
        )
        yasmine = self._user(
            'yasmine.mansouri@med.ma', 'medcase', 'Yasmine', 'Mansouri', User.Role.STUDENT,
            email='yasmine.mansouri@med.ma', year_label='3ème année',
        )
        omar = self._user(
            'omar.elfassi@med.ma', 'medcase', 'Omar', 'El Fassi', User.Role.STUDENT,
            email='omar.elfassi@med.ma', year_label='2ème année',
        )

        asthma = self._case(
            trainer,
            slug='asthme-aigu-severe',
            title='Asthme aigu sévère',
            specialty='Pneumologie',
            level=2,
            icon='lungs',
            summary='Exacerbation sévère chez un adulte jeune, dyspnée aiguë et hypoxémie.',
            narrative=(
                'Un homme de 28 ans que vous ne connaissez pas s’est présenté il y a dix minutes. '
                'Il dit s’appeler Y. B. et se plaint d’une respiration très difficile apparue brutalement ce soir. '
                'Il est assis au bord du brancard, les mains sur les genoux, incapable de terminer ses phrases. '
                '« Je n’arrive plus à respirer normalement. »'
            ),
            patient_label='Homme, 28 ans',
            context='Urgences',
            location='Urgences — Salle 7 · Lit 3',
            role_prompt='Vous êtes l’interne de garde · Senior : Dr. Ben Ali',
            expected_keywords=[
                'dyspnée', 'sibilants', 'DEP', 'SpO2 basse', 'tachypnée',
                'hypoxémie', 'asthme', 'infection respiratoire',
            ],
            suggestions=['bronchospasme', 'corticothérapie', 'oxygénothérapie', 'éosinophilie'],
            vitals=VITALS_ASTHMA,
            expected_diagnosis='asthme aigu sévère',
            clinical_notes='Auscultation : sibilants diffus. DEP à 55 % de la théorique. CRP élevée, leucocytes 13,2 G/L. ECG normal.',
            questions=[
                {'q': 'Quel signe de gravité retenez-vous en premier ?', 'a': 'Parole entrecoupée, FR 32/min, SpO₂ 90 %, DEP 55 %.'},
                {'q': 'Quel traitement immédiat ?', 'a': 'Oxygène, bronchodilatateurs nébulisés, corticothérapie systémique.'},
            ],
        )
        self._case(
            trainer, slug='pancreatite-aigue', title='Pancréatite aiguë', specialty='Gastro-entérologie',
            level=2, icon='flask', icon_tone='warn',
            summary='Douleur épigastrique transfixiante après un repas gras.',
            narrative='Femme de 46 ans, douleur épigastrique brutale irradiant dans le dos, nausées, défense épigastrique.',
            patient_label='Femme, 46 ans', expected_diagnosis='pancréatite aiguë',
            expected_keywords=['douleur épigastrique', 'lipase', 'irradiation dorsale'],
        )
        self._case(
            trainer, slug='insuffisance-renale-aigue', title='Insuffisance rénale aiguë',
            specialty='Néphrologie', level=3, icon='droplet', icon_tone='info',
            summary='Oligurie et élévation de la créatinine après une déshydratation.',
            narrative='Homme de 67 ans, créatinine passée de 90 à 240 µmol/L en 48 h, diurèse 300 ml/24 h.',
            patient_label='Homme, 67 ans', expected_diagnosis='insuffisance rénale aiguë',
            expected_keywords=['oligurie', 'créatinine', 'déshydratation'],
        )
        self._case(
            trainer, slug='syndrome-coronarien-aigu', title='Syndrome coronarien aigu',
            specialty='Cardiologie', level=3, icon='heart-pulse', icon_tone='danger',
            summary='Douleur constrictive rétrosternale au repos.',
            narrative='Homme de 58 ans, douleur constrictive depuis 40 minutes, sueurs, irradiant au bras gauche.',
            patient_label='Homme, 58 ans', expected_diagnosis='syndrome coronarien aigu',
            expected_keywords=['douleur thoracique', 'ECG', 'troponine'],
        )
        self._case(
            trainer, slug='meningite-bacterienne', title='Méningite bactérienne',
            specialty='Neurologie', level=3, icon='brain', icon_tone='violet',
            summary='Fièvre, céphalées et raideur de nuque.',
            narrative='Étudiante de 19 ans, fièvre à 39,4 °C, photophobie, raideur méningée.',
            patient_label='Femme, 19 ans', expected_diagnosis='méningite bactérienne',
            expected_keywords=['fièvre', 'raideur de nuque', 'photophobie'],
        )
        self._case(
            trainer, slug='acidose-metabolique', title='Acidose métabolique',
            specialty='Réanimation', level=2, icon='gauge',
            summary='Polypnée et pH artériel abaissé.',
            narrative='Homme de 34 ans diabétique, polypnée, pH 7,18, bicarbonates 8 mmol/L.',
            patient_label='Homme, 34 ans', expected_diagnosis='acidocétose diabétique',
            expected_keywords=['pH', 'bicarbonates', 'polypnée'],
        )
        gastro = self._case(
            trainer, slug='gastro-enterite-aigue', title='Gastro-entérite aiguë',
            specialty='Gastro-entérologie', level=1, icon='droplet',
            summary='Diarrhée aiguë et déshydratation modérée.',
            patient_label='Enfant, 6 ans', expected_diagnosis='gastro-entérite aiguë',
            expected_keywords=['diarrhée', 'déshydratation'],
        )
        para = self._case(
            trainer, slug='intoxication-paracetamol', title='Intoxication au paracétamol',
            specialty='Toxicologie', level=2, icon='pill', icon_tone='warn',
            summary='Ingestion volontaire de paracétamol il y a 6 heures.',
            patient_label='Femme, 22 ans', expected_diagnosis='intoxication au paracétamol',
            expected_keywords=['paracétamol', 'N-acétylcystéine', 'foie'],
        )

        Attempt.objects.update_or_create(
            student=amal, case=asthma,
            defaults={
                'status': Attempt.Status.IN_PROGRESS,
                'step': 2,
                'keywords': ['dyspnée', 'sibilants', 'DEP', 'SpO2 basse', 'tachypnée', 'hypoxémie'],
                'summary': (
                    'Homme de 28 ans, asthmatique connu, se présente aux urgences pour une dyspnée aiguë '
                    'avec sibilants diffus, utilisation des muscles accessoires et tachypnée à 32/min. '
                    'L’examen montre une hypoxémie à 90 % et un DEP à 55 % de la valeur prédite.'
                ),
            },
        )
        Attempt.objects.update_or_create(
            student=amal, case=para,
            defaults={
                'status': Attempt.Status.GRADED,
                'step': 4,
                'keywords': ['paracétamol', 'N-acétylcystéine', 'foie'],
                'summary': 'Ingestion de paracétamol à H6, indication de N-acétylcystéine selon le nomogramme, surveillance hépatique.',
                'diagnosis': 'intoxication au paracétamol',
                'map_nodes': ['dose', 'délai', 'antidote', 'foie'],
                'auto_score': 92,
                'final_score': 92,
                'axis_scores': {'keywords': 40, 'summary': 30, 'map': 20, 'diagnosis': 10},
                'trainer_comment': 'Raisonnement clair, antidote bien indiqué.',
                'submitted_at': timezone.now(),
            },
        )
        Attempt.objects.update_or_create(
            student=yasmine, case=gastro,
            defaults={
                'status': Attempt.Status.SUBMITTED,
                'step': 4,
                'keywords': ['diarrhée'],
                'summary': 'Diarrhée aiguë avec signes de déshydratation modérée chez un enfant de 6 ans. Réhydratation orale à privilégier.',
                'diagnosis': 'gastro-entérite',
                'auto_score': 71,
                'axis_scores': {'keywords': 20, 'summary': 30, 'map': 0, 'diagnosis': 3.5},
                'submitted_at': timezone.now(),
            },
        )

        Activity.objects.get_or_create(
            user=amal,
            title='Cas « Intoxication au paracétamol » terminé',
            defaults={'kind': 'success', 'meta': 'Aujourd’hui · 09:42', 'body': 'Score obtenu : 92 %.'},
        )
        Activity.objects.get_or_create(
            user=amal,
            title='Note ajoutée sur « Asthme aigu sévère »',
            defaults={'kind': 'brand', 'meta': 'Hier · 20:15', 'body': 'Bien revoir la lecture des DEP avant l’évaluation.'},
        )

        Notification.objects.get_or_create(
            user=amal, title='Échéance dans 2 jours',
            defaults={'body': 'Asthme aigu sévère est encore en cours.', 'kind': 'warning'},
        )
        Notification.objects.get_or_create(
            user=amal, title='Commentaire du formateur',
            defaults={'body': 'Dr. Ben Ali a commenté votre résumé.', 'kind': 'info'},
        )
        Notification.objects.get_or_create(
            user=trainer, title='Copie à corriger',
            defaults={'body': 'Yasmine Mansouri a soumis Gastro-entérite aiguë.', 'kind': 'warning'},
        )

        Message.objects.get_or_create(
            sender=trainer, recipient=amal, subject='Lecture du DEP',
            defaults={'body': 'Revoyez le seuil de 50 % du DEP avant de classer la sévérité de l’asthme.'},
        )
        Message.objects.get_or_create(
            sender=amal, recipient=trainer, subject='Question sur la nébulisation',
            defaults={'body': 'Faut-il répéter le salbutamol toutes les 20 minutes dans ce cas ?', 'read': True},
        )

        for title, kind, specialty, summary in (
            ('Guide de l’asthme chez l’adulte', 'Guide', 'Pneumologie', 'Critères de gravité et traitement de l’exacerbation.'),
            ('Nomogramme du paracétamol', 'Fiche', 'Toxicologie', 'Indication de la N-acétylcystéine selon l’heure et la concentration.'),
            ('Gaz du sang : lecture rapide', 'Fiche', 'Réanimation', 'pH, PaCO₂ et bicarbonates en quatre questions.'),
        ):
            Resource.objects.get_or_create(title=title, defaults={'kind': kind, 'specialty': specialty, 'summary': summary})

        badges = []
        for code, title, description, icon in (
            ('diagnostic-fiable', 'Diagnostic fiable', 'Trois diagnostics corrects d’affilée.', 'target'),
            ('serie-6', 'Série de 6 jours', 'Six jours d’étude consécutifs.', 'flame'),
            ('mot-juste', 'Le mot juste', 'Tous les mots-clés attendus trouvés.', 'check-circle'),
            ('premiere-copie', 'Première copie', 'Premier cas soumis.', 'flag'),
        ):
            badge, _ = Badge.objects.get_or_create(
                code=code, defaults={'title': title, 'description': description, 'icon': icon},
            )
            badges.append(badge)
        UserBadge.objects.get_or_create(user=amal, badge=badges[0])
        UserBadge.objects.get_or_create(user=amal, badge=badges[3])

        self.stdout.write(self.style.SUCCESS(
            'Démo prête : admin/admin · formateur@medcase.ma/medcase · etudiant@medcase.ma/medcase'
        ))

    def _user(self, username, password, first, last, role, **extra):
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                'first_name': first,
                'last_name': last,
                'role': role,
                'email': extra.get('email', ''),
                'year_label': extra.get('year_label', ''),
                'specialty': extra.get('specialty', ''),
            },
        )
        if created:
            user.set_password(password)
            user.save()
        return user

    def _case(self, author, **data):
        slug = data.pop('slug')
        case, _ = ClinicalCase.objects.update_or_create(
            slug=slug,
            defaults={**data, 'author': author, 'status': ClinicalCase.Status.PUBLISHED},
        )
        return case
