from django.conf import settings
from rest_framework import serializers

from .models import Attribute, Event, Game, LabelRun, Period, Review


class PeriodSerializer(serializers.ModelSerializer):
    class Meta:
        model = Period
        fields = ['id', 'name', 'start', 'end']


class EventSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = ['date', 'kind', 'title', 'note', 'source_url']


class GameSerializer(serializers.ModelSerializer):
    periods = PeriodSerializer(many=True)
    events = EventSerializer(many=True)

    class Meta:
        model = Game
        fields = ['appid', 'name', 'released_on', 'periods', 'events']


class AttributeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attribute
        fields = ['code', 'name', 'definition']


class RunSerializer(serializers.ModelSerializer):
    attributes = serializers.SlugRelatedField(slug_field='code', many=True, read_only=True)
    label_count = serializers.IntegerField()

    class Meta:
        model = LabelRun
        fields = ['id', 'name', 'kind', 'model', 'prompt_version', 'note', 'created_at', 'attributes', 'label_count']


class ReviewSerializer(serializers.ModelSerializer):
    """원문은 SHOW_REVIEW_TEXT=1로 켰을 때만 넣고, 보통은 글자 수만 준다"""
    edited = serializers.SerializerMethodField()
    text_length = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = ['review_id', 'language', 'recommended', 'created_at', 'edited', 'playtime_hours', 'votes_up', 'text_length']

    def get_edited(self, review):
        return review.updated_at != review.created_at

    def get_text_length(self, review):
        return len(review.text.strip())

    def to_representation(self, review):
        data = super().to_representation(review)
        if settings.SHOW_REVIEW_TEXT:
            data['text'] = review.text
        return data
