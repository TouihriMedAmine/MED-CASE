from rest_framework import serializers

from intelligence.models import KnowledgeDocument


class KnowledgeDocumentSerializer(serializers.ModelSerializer):
    chunk_count = serializers.SerializerMethodField()

    class Meta:
        model = KnowledgeDocument
        fields = (
            "id", "title", "source", "source_type", "specialty", "topic",
            "document_type", "status", "case", "created_at", "chunk_count",
        )

    def get_chunk_count(self, obj):
        return obj.chunks.count()
