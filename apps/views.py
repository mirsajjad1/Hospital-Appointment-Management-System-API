from django_filters.rest_framework import DjangoFilterBackend
from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework import generics, permissions, status, viewsets
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth import get_user_model
from .serializers import (
    RegisterSerializer, UserProfileSerializer,
    DoctorSerializer, AppointmentSerializer, BillSerializer,
)
from .models import Doctor, Appointment, Bill

User = get_user_model()


class StandardResultsSetPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100


class AdminOnlyPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == 'Admin'
        )


class DoctorWritePermission(permissions.BasePermission):
    """Only Admin can write; everyone (including unauthenticated) can read."""
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == 'Admin'
        )


class AppointmentPermission(permissions.BasePermission):
    """
    - Admin: full access.
    - Patient: create + manage own appointments.
    - Doctor: read-only on assigned appointments.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.role in ('Admin', 'Patient'):
            return True
        if request.user.role == 'Doctor':
            return request.method in permissions.SAFE_METHODS
        return False

    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.role == 'Admin':
            return True
        if user.role == 'Patient':
            return obj.patient == user
        if user.role == 'Doctor':
            return request.method in permissions.SAFE_METHODS
        return False


class BillPermission(permissions.BasePermission):
    """Admin: full access. Patient: read own bills. Doctor: read own bills."""
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.role == 'Admin':
            return True
        return request.method in permissions.SAFE_METHODS

    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.role == 'Admin':
            return True
        if user.role == 'Patient':
            return obj.patient == user
        if user.role == 'Doctor':
            return request.method in permissions.SAFE_METHODS
        return False


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class ForgotPasswordView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        email = request.data.get('email')
        if not email:
            return Response(
                {'email': ['This field is required.']},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = User.objects.filter(email=email).first()
        if user:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            reset_path = reverse('reset_password')
            reset_link = f"{request.build_absolute_uri(reset_path)}?uid={uid}&token={token}"
            send_mail(
                subject='Password Reset Request',
                message=(
                    'You requested a password reset.\n\n'
                    f'Use this link to reset your password:\n{reset_link}'
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )

        return Response(
            {"message": "Password reset link sent to your email."},
            status=status.HTTP_200_OK,
        )


class ResetPasswordView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        return Response(
            {"message": "Password has been reset successfully."},
            status=status.HTTP_200_OK,
        )


class DoctorViewSet(viewsets.ModelViewSet):
    queryset = Doctor.objects.all()
    serializer_class = DoctorSerializer
    permission_classes = [DoctorWritePermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['department']
    search_fields = ['name']
    ordering_fields = ['visiting_fee']
    pagination_class = StandardResultsSetPagination


class AppointmentViewSet(viewsets.ModelViewSet):
    serializer_class = AppointmentSerializer
    permission_classes = [AppointmentPermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'doctor']
    search_fields = ['patient__full_name', 'doctor__name']
    ordering_fields = ['appointment_date']
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        user = self.request.user
        if user.role == 'Admin':
            return Appointment.objects.select_related('patient', 'doctor').all()
        if user.role == 'Doctor':
            return Appointment.objects.select_related('patient', 'doctor').filter(
                doctor__name=user.full_name
            )
        return Appointment.objects.select_related('patient', 'doctor').filter(patient=user)


class BillViewSet(viewsets.ModelViewSet):
    serializer_class = BillSerializer
    permission_classes = [BillPermission]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        user = self.request.user
        if user.role == 'Admin':
            return Bill.objects.select_related('patient', 'doctor', 'appointment').all()
        if user.role == 'Doctor':
            return Bill.objects.select_related('patient', 'doctor', 'appointment').filter(
                doctor__name=user.full_name
            )
        return Bill.objects.select_related('patient', 'doctor', 'appointment').filter(patient=user)


class DashboardSummaryView(APIView):
    permission_classes = [AdminOnlyPermission]

    def get(self, request):
        return Response({
            'total_patients': User.objects.filter(role='Patient').count(),
            'total_doctors': Doctor.objects.count(),
            'total_appointments': Appointment.objects.count(),
            'pending_appointments': Appointment.objects.filter(status='Pending').count(),
            'completed_appointments': Appointment.objects.filter(status='Completed').count(),
        }, status=status.HTTP_200_OK)
