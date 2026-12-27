from django.db.models import Q
from companies.models import Company,CompanyMembership
from sites.models import SiteAssignment

def active_memberships(user):return CompanyMembership.objects.filter(user=user,status="ACTIVE",company__status="ACTIVE")
def company_ids(user):return Company.objects.filter(status="ACTIVE").values_list("id",flat=True) if user.is_superuser else active_memberships(user).values_list("company_id",flat=True)
def assigned_site_ids(user):return SiteAssignment.objects.filter(user=user,status="ACTIVE",company__status="ACTIVE",construction_site__status__in=["PLANNED","ACTIVE","ON_HOLD"]).values_list("construction_site_id",flat=True)
def is_company_admin(user,company_id):return user.is_superuser or active_memberships(user).filter(company_id=company_id,role="COMPANY_ADMIN").exists()
def can_manage_site(user,site,roles=None):
    qs=SiteAssignment.objects.filter(user=user,construction_site=site,status="ACTIVE")
    if roles:qs=qs.filter(site_role__in=roles)
    return qs.exists() or is_company_admin(user,site.company_id)
def scoped_sites(user):
    qs=__import__("sites.models",fromlist=["ConstructionSite"]).ConstructionSite.objects.filter(company_id__in=company_ids(user),company__status="ACTIVE")
    if not user.is_superuser:
        admin_companies=active_memberships(user).filter(role="COMPANY_ADMIN").values("company_id")
        qs=qs.filter(Q(id__in=assigned_site_ids(user))|Q(company_id__in=admin_companies))
    return qs.distinct()

def scoped_sites_for_roles(user,roles):
    """Active sites a user administers or is assigned to with one of the requested roles."""
    from sites.models import ConstructionSite
    if user.is_superuser:return ConstructionSite.objects.filter(company__status="ACTIVE")
    admins=active_memberships(user).filter(role="COMPANY_ADMIN").values("company_id")
    assignments=SiteAssignment.objects.filter(user=user,status="ACTIVE",site_role__in=roles,company__status="ACTIVE",construction_site__status__in=["PLANNED","ACTIVE","ON_HOLD"]).values("construction_site_id")
    return ConstructionSite.objects.filter(company__status="ACTIVE",status__in=["PLANNED","ACTIVE","ON_HOLD"]).filter(Q(company_id__in=admins)|Q(pk__in=assignments)).distinct()
