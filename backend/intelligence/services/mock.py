import hashlib

from intelligence.prompts import SAFETY


def hash_embedding(text, dimensions=64):
    seed = hashlib.sha256((text or "").encode("utf-8")).digest()
    values = []
    while len(values) < dimensions:
        seed = hashlib.sha256(seed).digest()
        values.extend((byte - 127.5) / 127.5 for byte in seed)
    return values[:dimensions]


class MockProvider:
    """Même contrat que Ollama, sans modèle. Réservé à AI_MOCK_MODE."""

    name = "mock"

    def generate(self, messages, *, operation="generate"):
        joined = " ".join(item.get("content", "") for item in messages)
        if "rubric" in operation or "poids" in joined.lower():
            return (
                '{"axes":[{"name":"Mots-clés","weight":40},{"name":"Résumé","weight":30},'
                '{"name":"Carte","weight":20},{"name":"Diagnostic","weight":10}],'
                '"rationale":"Répartition pédagogique de démonstration."}'
            )
        if "tutor" in operation:
            return (
                '{"level":1,"message":"Quel signe supplémentaire distinguerait cette hypothèse ?",'
                '"revealed_answer":false,"topic":"raisonnement","insufficient_context":false}'
            )
        if "debrief" in operation:
            return (
                '{"did_well":["Diagnostic envisagé"],"missed":["Justification incomplète"],'
                '"reasoning_errors":[],"pattern":"","competencies_affected":["diagnostic_reasoning"],'
                '"recommended_revision":"Revoir les signes distinctifs.","recommended_next_focus":"diagnostic différentiel",'
                '"why_wrong":"Le contexte fourni ne suffit pas à confirmer un seul diagnostic."}'
            )
        if "case" in operation:
            return (
                '{"title":"Dyspnée aiguë de démonstration","patient_profile":"Adulte, 34 ans",'
                '"chief_complaint":"Essoufflement depuis ce matin",'
                '"history":"Toux et gêne respiratoire apparues ce matin, sans douleur thoracique décrite.",'
                '"symptoms":["dyspnée","toux"],"vitals":["Fréquence respiratoire : 28 /min"],'
                '"expected_diagnosis":"asthme","educational_only":true,'
                '"learning_objectives":["Reconnaître une dyspnée"],'
                '"reasoning":"Simulation pédagogique.","treatment":"À relire par le formateur"}'
            )
        if "concept" in operation:
            return (
                '{"score":55,"missing_concepts":["un signe du cas"],"incorrect_relationships":[],'
                '"strengths":["La carte contient des nœuds."],'
                '"feedback":["Lecture de démonstration, sans effet sur le score automatique."]}'
            )
        return (
            '{"diagnosis_score":0,"reasoning_score":0,"evidence_score":0,"treatment_score":0,'
            '"overall_reasoning_score":0,"strengths":[],"weaknesses":[],"errors":[],'
            '"recommendations":["' + SAFETY[:80].replace('"', "") + '"]}'
        )

    def embed(self, text):
        return hash_embedding(text)
