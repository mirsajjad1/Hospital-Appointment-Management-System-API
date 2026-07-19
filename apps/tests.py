from django.core import mail
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import User


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    DEFAULT_FROM_EMAIL='no-reply@test.local',
)
class ForgotPasswordViewTests(APITestCase):
    def setUp(self):
        self.forgot_password_url = reverse('forgot_password')
        self.user = User.objects.create_user(
            email='patient@example.com',
            password='testpass123',
            full_name='Patient One',
            phone_number=1000000001,
            address='Dhaka',
            role='Patient',
        )

    def test_forgot_password_sends_email_for_registered_user(self):
        response = self.client.post(
            self.forgot_password_url, {'email': self.user.email}, format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.user.email])
        self.assertIn('/api/reset-password/?uid=', mail.outbox[0].body)
        self.assertIn('&token=', mail.outbox[0].body)

    def test_forgot_password_does_not_send_email_for_unknown_user(self):
        response = self.client.post(
            self.forgot_password_url, {'email': 'missing@example.com'}, format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 0)

    def test_forgot_password_requires_email(self):
        response = self.client.post(self.forgot_password_url, {}, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', response.data)
