from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import (
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from requests.exceptions import RequestException
from rest_framework import generics, status, viewsets
from rest_framework.filters import OrderingFilter
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from users.models import Payment
from users.serializers import (
    PaymentCreateSerializer,
    PaymentSerializer,
    UserSerializer,
)
from users.services import (
    create_checkout_session,
    create_price,
    create_product,
    retrieve_checkout_session,
)

User = get_user_model()


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer

    def get_permissions(self):
        if self.action == "create":
            return [AllowAny()]
        return [IsAuthenticated()]


@extend_schema_view(
    post=extend_schema(
        request=PaymentCreateSerializer,
        responses={
            201: PaymentSerializer,
            400: OpenApiResponse(description="Ошибка Stripe или неверные данные"),
            401: OpenApiResponse(description="Требуется авторизация"),
        },
    )
)
class PaymentListCreateAPIView(generics.ListCreateAPIView):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ["paid_course", "paid_lesson", "payment_method"]
    ordering_fields = ["payment_date"]
    ordering = ["payment_date"]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return PaymentCreateSerializer
        return PaymentSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        course = serializer.validated_data["paid_course"]
        amount = serializer.validated_data["amount"]

        try:
            product = create_product(course.title)
            price = create_price(amount, product["id"])
            session = create_checkout_session(price["id"])
        except RequestException:
            return Response(
                {"error": "Ошибка при обращении к Stripe"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        payment = Payment.objects.create(
            user=request.user,
            paid_course=course,
            amount=amount,
            payment_method="card",
            stripe_product_id=product["id"],
            stripe_price_id=price["id"],
            stripe_session_id=session["id"],
            payment_link=session["url"],
        )

        return Response(
            PaymentSerializer(payment).data,
            status=status.HTTP_201_CREATED,
        )


class PaymentStatusAPIView(APIView):
    @extend_schema(
        summary="Проверить статус платежа",
        responses={
            200: PaymentSerializer,
            400: OpenApiResponse(description="Не удалось получить статус в Stripe"),
            401: OpenApiResponse(description="Требуется авторизация"),
            404: OpenApiResponse(description="Платёж не найден"),
        },
    )
    def get(self, request, pk):
        payment = get_object_or_404(
            Payment,
            pk=pk,
            user=request.user,
        )

        if not payment.stripe_session_id:
            return Response(
                {"error": "У платежа нет Stripe-сессии"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            session = retrieve_checkout_session(payment.stripe_session_id)
        except RequestException:
            return Response(
                {"error": "Ошибка при обращении к Stripe"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if session.get("payment_status") == "paid":
            payment.status = "paid"
        elif session.get("status") == "expired":
            payment.status = "canceled"

        payment.save(update_fields=["status"])

        return Response(PaymentSerializer(payment).data)
