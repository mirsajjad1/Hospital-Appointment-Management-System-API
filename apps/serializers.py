from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Doctor, Appointment, Bill

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['email', 'password', 'full_name', 'phone_number', 'address']

    def create(self, validated_data):
        validated_data['role'] = 'Patient'
        return User.objects.create_user(**validated_data)


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'full_name', 'phone_number', 'address', 'role']
        read_only_fields = ['email', 'role']


class DoctorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Doctor
        fields = ['id', 'name', 'department', 'specialization', 'visiting_fee']


class AppointmentSerializer(serializers.ModelSerializer):
    patient = serializers.PrimaryKeyRelatedField(read_only=True)
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    doctor_name = serializers.CharField(source='doctor.name', read_only=True)

    class Meta:
        model = Appointment
        fields = [
            'id', 'patient', 'patient_name', 'doctor', 'doctor_name',
            'appointment_date', 'appointment_time', 'status',
        ]

    def create(self, validated_data):
        validated_data['patient'] = self.context['request'].user
        return super().create(validated_data)


class BillSerializer(serializers.ModelSerializer):
    total_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = Bill
        fields = [
            'id', 'patient', 'doctor', 'appointment',
            'consultation_fee', 'discount', 'total_amount',
        ]

    def validate(self, attrs):
        consultation_fee = attrs.get('consultation_fee', 0)
        discount = attrs.get('discount', 0)
        if discount > consultation_fee:
            raise serializers.ValidationError(
                {'discount': 'Discount cannot be greater than consultation fee.'}
            )
        return attrs

    def create(self, validated_data):
        validated_data['total_amount'] = (
            validated_data['consultation_fee'] - validated_data.get('discount', 0)
        )
        return super().create(validated_data)

    def update(self, instance, validated_data):
        instance.consultation_fee = validated_data.get('consultation_fee', instance.consultation_fee)
        instance.discount = validated_data.get('discount', instance.discount)
        instance.total_amount = instance.consultation_fee - instance.discount
        instance.patient = validated_data.get('patient', instance.patient)
        instance.doctor = validated_data.get('doctor', instance.doctor)
        instance.appointment = validated_data.get('appointment', instance.appointment)
        instance.save()
        return instance
