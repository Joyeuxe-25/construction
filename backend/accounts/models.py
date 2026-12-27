from django.contrib.auth.models import AbstractUser,BaseUserManager
from django.db import models

class UserManager(BaseUserManager):
    use_in_migrations=True
    def _create_user(self,email,password,**extra):
        if not email: raise ValueError("Email is required")
        user=self.model(email=self.normalize_email(email).lower(),**extra)
        user.set_password(password);user.save(using=self._db);return user
    def create_user(self,email,password=None,**extra):
        extra.setdefault("is_staff",False);extra.setdefault("is_superuser",False);return self._create_user(email,password,**extra)
    def create_superuser(self,email,password=None,**extra):
        extra.setdefault("is_staff",True);extra.setdefault("is_superuser",True);extra.setdefault("is_active",True)
        if not extra["is_staff"] or not extra["is_superuser"]: raise ValueError("Superuser must be staff and superuser")
        return self._create_user(email,password,**extra)

class User(AbstractUser):
    username=None
    email=models.EmailField(unique=True)
    phone_number=models.CharField(max_length=32,blank=True)
    profile_picture=models.ImageField(upload_to="profiles/%Y/%m/",blank=True,null=True)
    USERNAME_FIELD="email";REQUIRED_FIELDS=[]
    objects=UserManager()
    def __str__(self): return self.email
