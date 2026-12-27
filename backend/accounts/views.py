from rest_framework import generics,permissions,status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes,force_str
from django.utils.http import urlsafe_base64_encode,urlsafe_base64_decode
from django.core.mail import send_mail
from drf_spectacular.utils import extend_schema,OpenApiTypes
from .models import User
from .serializers import UserSerializer,RegistrationSerializer,PasswordChangeSerializer,PasswordResetRequestSerializer,PasswordResetConfirmSerializer

class LoginView(TokenObtainPairView):
    def post(self,request,*args,**kwargs):
        response=super().post(request,*args,**kwargs)
        if response.status_code==200: response.data["user"]=UserSerializer(User.objects.get(email=request.data.get("email",""))).data
        return response
class RegisterView(generics.CreateAPIView):
    queryset=User.objects.all();serializer_class=RegistrationSerializer;permission_classes=[permissions.AllowAny]
class MeView(generics.RetrieveUpdateAPIView):
    serializer_class=UserSerializer;http_method_names=["get","patch","put","head","options"]
    def get_object(self): return self.request.user
class PasswordChangeView(APIView):
    @extend_schema(request=PasswordChangeSerializer,responses={204:None,400:OpenApiTypes.OBJECT})
    def post(self,request):
        serializer=PasswordChangeSerializer(data=request.data);serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["old_password"]): return Response({"old_password":["Current password is incorrect."]},status=400)
        request.user.set_password(serializer.validated_data["new_password"]);request.user.save(update_fields=["password"]);return Response(status=204)
class LogoutView(APIView):
    @extend_schema(request=OpenApiTypes.OBJECT,responses={204:None,400:OpenApiTypes.OBJECT})
    def post(self,request):
        try: RefreshToken(request.data["refresh"]).blacklist()
        except (KeyError,TokenError): return Response({"detail":"A valid refresh token is required."},status=status.HTTP_400_BAD_REQUEST)
        return Response(status=204)
class PasswordResetRequestView(APIView):
    permission_classes=[permissions.AllowAny]
    @extend_schema(request=PasswordResetRequestSerializer,responses={200:OpenApiTypes.OBJECT})
    def post(self,request):
        data=PasswordResetRequestSerializer(data=request.data);data.is_valid(raise_exception=True)
        user=User.objects.filter(email__iexact=data.validated_data["email"],is_active=True).first()
        if user:
            uid=urlsafe_base64_encode(force_bytes(user.pk));token=default_token_generator.make_token(user)
            send_mail("Smart Construction password reset",f"Use uid={uid} and token={token} with the password reset confirmation API.",None,[user.email],fail_silently=False)
        return Response({"detail":"If an active account exists, password reset instructions have been sent."})
class PasswordResetConfirmView(APIView):
    permission_classes=[permissions.AllowAny]
    @extend_schema(request=PasswordResetConfirmSerializer,responses={204:None,400:OpenApiTypes.OBJECT})
    def post(self,request):
        data=PasswordResetConfirmSerializer(data=request.data);data.is_valid(raise_exception=True)
        try:user=User.objects.get(pk=force_str(urlsafe_base64_decode(data.validated_data["uid"])),is_active=True)
        except (ValueError,TypeError,OverflowError,User.DoesNotExist):return Response({"detail":"Invalid or expired reset token."},status=400)
        if not default_token_generator.check_token(user,data.validated_data["token"]):return Response({"detail":"Invalid or expired reset token."},status=400)
        user.set_password(data.validated_data["new_password"]);user.save(update_fields=["password"]);return Response(status=204)
