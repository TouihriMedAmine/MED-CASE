class AIUnavailable(Exception):
    """Ollama est arrêté, le modèle manque, ou la réponse est inutilisable."""

    def __init__(self, message=None):
        super().__init__(
            message
            or "L'analyse IA est temporairement indisponible. Votre évaluation habituelle reste disponible."
        )
