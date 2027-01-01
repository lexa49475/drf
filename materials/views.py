from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import generics, serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from materials.models import Course, Lesson, Subscription
from materials.paginators import StandardResultsSetPagination
from materials.permissions import IsModerator, IsOwner, is_moderator
from materials.serializers import CourseSerializer, LessonSerializer
from materials.tasks import send_course_update_email


class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.order_by("id")
    serializer_class = CourseSerializer
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        if self.action == "list" and not is_moderator(self.request.user):
            return self.queryset.filter(owner=self.request.user)
        return self.queryset

    def get_permissions(self):
        if self.action == "create":
            permission_classes = [IsAuthenticated, ~IsModerator]
        elif self.action == "destroy":
            permission_classes = [IsAuthenticated, ~IsModerator, IsOwner]
        elif self.action in ("retrieve", "update", "partial_update"):
            permission_classes = [IsAuthenticated, IsModerator | IsOwner]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def perform_update(self, serializer):
        updated_at = serializer.instance.updated_at
        course = serializer.save()
        if timezone.now() - updated_at > timedelta(hours=4):
            send_course_update_email.delay(course.id)


class LessonListCreateAPIView(generics.ListCreateAPIView):
    queryset = Lesson.objects.order_by("id")
    serializer_class = LessonSerializer
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        if self.request.method in ("GET", "HEAD") and not is_moderator(
            self.request.user
        ):
            return self.queryset.filter(owner=self.request.user)
        return self.queryset

    def get_permissions(self):
        if self.request.method == "POST":
            permission_classes = [IsAuthenticated, ~IsModerator]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class LessonRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer

    def get_permissions(self):
        if self.request.method == "DELETE":
            permission_classes = [IsAuthenticated, ~IsModerator, IsOwner]
        else:
            permission_classes = [IsAuthenticated, IsModerator | IsOwner]
        return [permission() for permission in permission_classes]

    def perform_update(self, serializer):
        lesson = serializer.save()
        course = lesson.course

        if timezone.now() - course.updated_at > timedelta(hours=4):
            send_course_update_email.delay(course.id)

        course.updated_at = timezone.now()
        course.save(update_fields=["updated_at"])


class SubscriptionAPIView(APIView):
    @extend_schema(
        summary="Переключить подписку на курс",
        description=(
            "Создаёт подписку, если её нет, или удаляет, " "если она уже есть."
        ),
        request=inline_serializer(
            name="SubscriptionRequest",
            fields={"course_id": serializers.IntegerField()},
        ),
        responses={
            200: inline_serializer(
                name="SubscriptionResponse",
                fields={"message": serializers.CharField()},
            ),
            401: OpenApiResponse(description="Требуется авторизация"),
            404: OpenApiResponse(description="Курс не найден"),
        },
    )
    def post(self, request, *args, **kwargs):
        course_id = request.data.get("course_id")
        course = get_object_or_404(Course, id=course_id)

        subscription = Subscription.objects.filter(user=request.user, course=course)

        if subscription.exists():
            subscription.delete()
            message = "подписка удалена"
        else:
            Subscription.objects.create(
                user=request.user,
                course=course,
            )
            message = "подписка добавлена"

        return Response({"message": message})
