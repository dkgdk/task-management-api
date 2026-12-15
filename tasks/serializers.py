from rest_framework import serializers
from .models import Task

class TaskSerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source='owner.username')        # ModelSerializer = auto-built from a model
    class Meta:
        model = Task
        fields = ['id', 'title', 'description', 'completed', 'created_at','owner']

    def validate_title(self, value):
        if len(value) < 3:
            raise serializers.ValidationError("Title bahut chhota hai")
        return value

    def validate(self, data):
        if data.get('completed') and not data.get('title'):
            raise serializers.ValidationError("Completed task ka title hona chahiye")
        return data