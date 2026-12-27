from rest_framework.permissions import BasePermission
from access import is_company_admin
class IsCompanyAdmin(BasePermission):
    def has_object_permission(self,request,view,obj):
        company=getattr(obj,"company",obj)
        return request.user.is_superuser or is_company_admin(request.user,company.pk)
