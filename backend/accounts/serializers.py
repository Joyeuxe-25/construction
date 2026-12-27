from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from .models import User

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model=User;fields=("id","email","first_name","last_name","phone_number","profile_picture","is_active","date_joined","last_login");read_only_fields=("id","is_active","date_joined","last_login")

class RegistrationSerializer(serializers.ModelSerializer):
    password=serializers.CharField(write_only=True,validators=[validate_password])
    class Meta:
        model=User;fields=("id","email","first_name","last_name","phone_number","password");read_only_fields=("id",)
    def create(self,validated_data):
        password=validated_data.pop("password");return User.objects.create_user(password=password,**validated_data)

class PasswordChangeSerializer(serializers.Serializer):
    old_password=serializers.CharField(write_only=True);new_password=serializers.CharField(write_only=True,validators=[validate_password])
class PasswordResetRequestSerializer(serializers.Serializer):email=serializers.EmailField()
class PasswordResetConfirmSerializer(serializers.Serializer):uid=serializers.CharField();token=serializers.CharField();new_password=serializers.CharField(write_only=True,validators=[validate_password])
