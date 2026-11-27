"""Serializers for Checkout flow."""
from rest_framework import serializers


class CheckoutAddressSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    phone = serializers.CharField(max_length=20)
    email = serializers.EmailField(required=False, allow_blank=True)
    line1 = serializers.CharField(max_length=255)
    line2 = serializers.CharField(max_length=255, required=False, allow_blank=True)
    landmark = serializers.CharField(max_length=255, required=False, allow_blank=True)
    city = serializers.CharField(max_length=100)
    state = serializers.CharField(max_length=100)
    pincode = serializers.CharField(max_length=10)
    is_cod = serializers.BooleanField(default=False)


class CheckoutStartSerializer(serializers.Serializer):
    shipping_address = CheckoutAddressSerializer()
    utm_source = serializers.CharField(max_length=128, required=False, allow_blank=True)
    utm_medium = serializers.CharField(max_length=128, required=False, allow_blank=True)
    utm_campaign = serializers.CharField(max_length=128, required=False, allow_blank=True)


class CheckoutPaySerializer(serializers.Serializer):
    order_id = serializers.UUIDField()


class CheckoutCodOtpSerializer(serializers.Serializer):
    order_id = serializers.UUIDField()
    otp = serializers.CharField(max_length=6, min_length=6)

