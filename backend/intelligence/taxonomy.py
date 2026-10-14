COMPETENCIES = (
    ("history_taking", "Recueil d'informations"),
    ("clinical_observation", "Observation clinique"),
    ("vital_interpretation", "Lecture des constantes"),
    ("laboratory_interpretation", "Lecture des examens"),
    ("differential_diagnosis", "Diagnostic différentiel"),
    ("diagnostic_reasoning", "Raisonnement diagnostique"),
    ("treatment_selection", "Choix du traitement"),
    ("treatment_justification", "Justification du traitement"),
    ("clinical_communication", "Communication clinique"),
    ("clinical_decision_making", "Décision clinique"),
)

ERROR_LABELS = {
    "KNOWLEDGE_GAP": "Lacune de connaissance",
    "MISINTERPRETATION": "Mauvaise interprétation",
    "MISSING_INFORMATION": "Information manquante",
    "PREMATURE_CLOSURE": "Conclusion trop rapide",
    "ANCHORING": "Ancrage sur une première idée",
    "WRONG_DIFFERENTIAL": "Différentiel incomplet",
    "WRONG_DIAGNOSIS": "Diagnostic incorrect",
    "WRONG_TREATMENT": "Traitement incorrect",
    "DOSAGE_ERROR": "Erreur de posologie",
    "UNJUSTIFIED_CONCLUSION": "Conclusion peu justifiée",
    "INCOMPLETE_REASONING": "Raisonnement incomplet",
    "IRRELEVANT_INFORMATION": "Information hors sujet",
}

ERROR_TYPES = tuple(ERROR_LABELS)

EVENT_LABELS = {
    "CASE_OPENED": "Ouverture du cas",
    "VITALS_VIEWED": "Lecture des constantes",
    "LABS_VIEWED": "Lecture des examens",
    "HISTORY_VIEWED": "Lecture de l'histoire",
    "DIAGNOSIS_SELECTED": "Premier diagnostic proposé",
    "DIAGNOSIS_CHANGED": "Diagnostic modifié",
    "HINT_REQUESTED": "Demande d'indice",
    "TREATMENT_SELECTED": "Traitement proposé",
    "ANSWER_SAVED": "Réponse enregistrée",
    "ANSWER_SUBMITTED": "Copie soumise",
}

EVENT_KINDS = (
    "CASE_OPENED",
    "VITALS_VIEWED",
    "LABS_VIEWED",
    "HISTORY_VIEWED",
    "DIAGNOSIS_SELECTED",
    "DIAGNOSIS_CHANGED",
    "HINT_REQUESTED",
    "TREATMENT_SELECTED",
    "ANSWER_SAVED",
    "ANSWER_SUBMITTED",
)
