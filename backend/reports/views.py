import csv
import io
import tempfile
from datetime import date,datetime
from django.db.models import Count,F,Q
from django.http import FileResponse,StreamingHttpResponse
from django.utils import timezone
from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape,letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
from xml.sax.saxutils import escape
from rest_framework import permissions,serializers
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema,OpenApiTypes,OpenApiParameter
from access import scoped_sites,active_memberships
from sites.models import ConstructionSite
from attendance.models import Attendance
from workers.models import Worker
from inventory.models import Inventory,InventoryTransaction
from progress.models import ConstructionProgress
from issues.models import Issue
from inspections.models import Inspection

class DashboardView(APIView):
    permission_classes=[permissions.IsAuthenticated]
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request):
        sites=scoped_sites(request.user)
        try:
            company_id=request.query_params.get("company");site_id=request.query_params.get("site")
            if company_id:sites=sites.filter(company_id=int(company_id))
            if site_id:sites=sites.filter(pk=int(site_id))
        except (TypeError,ValueError):return Response({"detail":"Company and site filters must be integer IDs."},status=400)
        site_ids=sites.values("id");attendance=Attendance.objects.filter(construction_site_id__in=site_ids);inv=Inventory.objects.filter(site_id__in=site_ids);issues=Issue.objects.filter(construction_site_id__in=site_ids);insp=Inspection.objects.filter(construction_site_id__in=site_ids);updates=ConstructionProgress.objects.filter(construction_site_id__in=site_ids)
        roles=set(active_memberships(request.user).values_list("role",flat=True))
        roles.update(request.user.site_assignments.filter(status="ACTIVE").values_list("site_role",flat=True))
        worker_only=bool(roles) and roles=={"WORKER"}
        if worker_only:
            attendance=attendance.filter(worker__account=request.user)
            inv=inv.none();issues=issues.none();insp=insp.none();updates=updates.none()
            worker_count=Worker.objects.filter(assigned_site_id__in=site_ids,account=request.user,employment_status="ACTIVE").count()
        else:
            worker_count=Worker.objects.filter(assigned_site_id__in=site_ids,employment_status="ACTIVE").count()
        return Response({"accessible_sites":sites.count(),"active_sites":sites.filter(status="ACTIVE").count(),"workers":worker_count,"attendance":{"records":attendance.count(),"present_or_late":attendance.filter(status__in=["PRESENT","LATE"]).count(),"percentage":round(attendance.filter(status__in=["PRESENT","LATE"]).count()*100/attendance.count(),2) if attendance.exists() else 0},"low_stock_materials":list(inv.filter(current_quantity__lt=F("minimum_stock_level")).values("id","material__name","site__site_name","current_quantity","minimum_stock_level")),"open_issues":issues.filter(status__in=["OPEN","IN_PROGRESS"]).count(),"inspections":{"total":insp.count(),"requested":insp.filter(inspection_status="REQUESTED").count(),"changes_required":insp.filter(inspection_status="CHANGES_REQUIRED").count()},"progress":{"updates":updates.count(),"average_latest_percentage":self.latest_average(updates)}})
    @staticmethod
    def latest_average(qs):
        latest=[]
        for site_id in qs.values_list("construction_site_id",flat=True).distinct():
            for stage in qs.filter(construction_site_id=site_id).values_list("stage",flat=True).distinct():
                row=qs.filter(construction_site_id=site_id,stage=stage).order_by("-update_date","-id").first()
                if row:latest.append(float(row.completion_percentage))
        return round(sum(latest)/len(latest),2) if latest else 0

class ReportExportView(APIView):
    permission_classes=[permissions.IsAuthenticated]
    @extend_schema(parameters=[OpenApiParameter("format",OpenApiTypes.STR,OpenApiParameter.QUERY,description="Download format: csv, xlsx, or pdf."),OpenApiParameter("company",OpenApiTypes.INT,OpenApiParameter.QUERY),OpenApiParameter("site",OpenApiTypes.INT,OpenApiParameter.QUERY),OpenApiParameter("start_date",OpenApiTypes.DATE,OpenApiParameter.QUERY),OpenApiParameter("end_date",OpenApiTypes.DATE,OpenApiParameter.QUERY),OpenApiParameter("status",OpenApiTypes.STR,OpenApiParameter.QUERY),OpenApiParameter("worker",OpenApiTypes.INT,OpenApiParameter.QUERY)],responses={(200,"text/csv"):OpenApiTypes.BINARY,(200,"application/pdf"):OpenApiTypes.BINARY,(200,"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"):OpenApiTypes.BINARY,400:OpenApiTypes.OBJECT,404:OpenApiTypes.OBJECT})
    def get(self,request,report_type):
        allowed={"attendance","inventory","consumption","progress","issues","inspections","sites"}
        if report_type not in allowed:return Response({"detail":"Unsupported report type."},status=404)
        if not request.user.is_superuser:
            roles=set(active_memberships(request.user).values_list("role",flat=True))
            roles.update(request.user.site_assignments.filter(status="ACTIVE").values_list("site_role",flat=True))
            report_roles={"attendance":{"COMPANY_ADMIN","CIVIL_ENGINEER","SITE_ENGINEER","SITE_SUPERVISOR"},"inventory":{"COMPANY_ADMIN","CIVIL_ENGINEER","SITE_ENGINEER","SITE_SUPERVISOR","STOREKEEPER"},"consumption":{"COMPANY_ADMIN","CIVIL_ENGINEER","SITE_ENGINEER","SITE_SUPERVISOR","STOREKEEPER"},"progress":{"COMPANY_ADMIN","CIVIL_ENGINEER","SITE_ENGINEER","SITE_SUPERVISOR"},"issues":{"COMPANY_ADMIN","CIVIL_ENGINEER","SITE_ENGINEER","SITE_SUPERVISOR"},"inspections":{"COMPANY_ADMIN","CIVIL_ENGINEER","SITE_ENGINEER","INSPECTOR"},"sites":{"COMPANY_ADMIN","CIVIL_ENGINEER","SITE_ENGINEER"}}
            if not roles.intersection(report_roles[report_type]):return Response({"detail":"Your role cannot export this report."},status=403)
        fmt=request.query_params.get("format","csv").lower()
        if fmt not in {"csv","xlsx","pdf"}:return Response({"format":["Choose csv, xlsx, or pdf."]},status=400)
        try:dataset=self.dataset(request,report_type)
        except (ValueError,TypeError):return Response({"detail":"Invalid report filter."},status=400)
        generated=timezone.localtime().strftime("%Y-%m-%d %H:%M %Z");stamp=timezone.localdate().isoformat();filename=f"smart-construction-{report_type}-{stamp}.{fmt}"
        if fmt=="csv":
            response=StreamingHttpResponse(self.csv_rows(dataset,generated),content_type="text/csv; charset=utf-8")
            response["Content-Disposition"]=f'attachment; filename="{filename}"';return response
        if fmt=="xlsx":return self.xlsx_response(dataset,generated,filename)
        return self.pdf_response(dataset,generated,filename)

    def dataset(self,request,kind):
        sites=scoped_sites(request.user).select_related("company")
        company=request.query_params.get("company");site=request.query_params.get("site")
        if company:sites=sites.filter(company_id=company)
        if site:sites=sites.filter(pk=site)
        date_start=request.query_params.get("start_date");date_end=request.query_params.get("end_date")
        if date_start:date.fromisoformat(date_start)
        if date_end:date.fromisoformat(date_end)
        ids=sites.values("id");status_filter=request.query_params.get("status");worker=request.query_params.get("worker")
        site_labels=", ".join(sites.values_list("site_name",flat=True)[:10]) or "All authorized sites"
        companies=", ".join(sites.values_list("company__company_name",flat=True).distinct()[:10]) or "Authorized companies"
        metadata=[("Report",kind.replace("_"," ").title()),("Generated at",timezone.localtime().isoformat()),("Companies",companies),("Construction sites",site_labels)]
        if kind=="attendance":
            qs=Attendance.objects.filter(construction_site_id__in=ids).select_related("worker","company","construction_site").order_by("attendance_date","id");headers=["Worker","Company","Site","Date","Check in","Check out","Status","Notes"]
            if worker:qs=qs.filter(worker_id=worker)
            if status_filter:qs=qs.filter(status=status_filter)
            if date_start:qs=qs.filter(attendance_date__gte=date_start)
            if date_end:qs=qs.filter(attendance_date__lte=date_end)
            rows=((f"{r.worker.first_name} {r.worker.last_name}",r.company.company_name,r.construction_site.site_name,r.attendance_date,r.check_in_time,r.check_out_time,r.status,r.notes) for r in qs.iterator())
        elif kind=="inventory":
            qs=Inventory.objects.filter(site_id__in=ids).select_related("material","site","company").order_by("site__site_name","material__name");headers=["Material","Company","Site","Current quantity","Minimum level","Unit","Status"]
            if status_filter=="LOW_STOCK":qs=qs.filter(current_quantity__lt=F("minimum_stock_level"))
            elif status_filter=="IN_STOCK":qs=qs.filter(current_quantity__gte=F("minimum_stock_level"))
            rows=((r.material.name,r.company.company_name,r.site.site_name,r.current_quantity,r.minimum_stock_level,r.material.unit_of_measurement,"LOW_STOCK" if r.current_quantity<r.minimum_stock_level else "IN_STOCK") for r in qs.iterator())
        elif kind=="consumption":
            qs=InventoryTransaction.objects.filter(inventory__site_id__in=ids).select_related("inventory__material","inventory__site","inventory__company").order_by("transaction_date","id");headers=["Material","Company","Site","Transaction","Quantity","Date","Recorded by","Notes"]
            if status_filter:qs=qs.filter(transaction_type=status_filter)
            if date_start:qs=qs.filter(transaction_date__date__gte=date_start)
            if date_end:qs=qs.filter(transaction_date__date__lte=date_end)
            rows=((r.inventory.material.name,r.inventory.company.company_name,r.inventory.site.site_name,r.transaction_type,r.quantity,r.transaction_date,r.recorded_by.email,r.notes) for r in qs.iterator())
        elif kind=="progress":
            qs=ConstructionProgress.objects.filter(construction_site_id__in=ids).select_related("construction_site","construction_site__company","updated_by").order_by("update_date","id");headers=["Company","Site","Stage","Completion %","Update date","Updated by","Description","Notes"]
            if date_start:qs=qs.filter(update_date__gte=date_start)
            if date_end:qs=qs.filter(update_date__lte=date_end)
            rows=((r.construction_site.company.company_name,r.construction_site.site_name,r.stage,r.completion_percentage,r.update_date,r.updated_by.email,r.description,r.notes) for r in qs.iterator())
        elif kind=="issues":
            qs=Issue.objects.filter(construction_site_id__in=ids).select_related("company","construction_site","reported_by").order_by("reported_at","id");headers=["Company","Site","Title","Category","Priority","Status","Reported by","Reported at","Resolution"]
            if status_filter:qs=qs.filter(status=status_filter)
            if date_start:qs=qs.filter(reported_at__date__gte=date_start)
            if date_end:qs=qs.filter(reported_at__date__lte=date_end)
            rows=((r.company.company_name,r.construction_site.site_name,r.title,r.category,r.priority,r.status,r.reported_by.email,r.reported_at,r.resolution_notes) for r in qs.iterator())
        elif kind=="inspections":
            qs=Inspection.objects.filter(construction_site_id__in=ids).select_related("company","construction_site","requested_by","inspector").order_by("requested_date","id");headers=["Company","Site","Type","Status","Requested date","Scheduled date","Requested by","Inspector","Findings","Comments"]
            if status_filter:qs=qs.filter(inspection_status=status_filter)
            if date_start:qs=qs.filter(requested_date__gte=date_start)
            if date_end:qs=qs.filter(requested_date__lte=date_end)
            rows=((r.company.company_name,r.construction_site.site_name,r.inspection_type,r.inspection_status,r.requested_date,r.scheduled_date,r.requested_by.email,r.inspector.email if r.inspector else "",r.findings,r.comments) for r in qs.iterator())
        else:
            qs=sites.annotate(worker_count=Count("workers",filter=Q(workers__employment_status="ACTIVE"),distinct=True),issue_count=Count("issues",filter=Q(issues__status__in=["OPEN","IN_PROGRESS"]),distinct=True),progress_update_count=Count("progress_updates",distinct=True)).order_by("site_name","pk");headers=["Company","Site","Project code","District","Status","Workers","Open issues","Progress updates","Start date","Expected completion"]
            if status_filter:qs=qs.filter(status=status_filter)
            if date_start:qs=qs.filter(start_date__gte=date_start)
            if date_end:qs=qs.filter(start_date__lte=date_end)
            rows=((r.company.company_name,r.site_name,r.project_code,r.district,r.status,r.worker_count,r.issue_count,r.progress_update_count,r.start_date,r.expected_completion_date) for r in qs.iterator())
        return {"headers":headers,"rows":rows,"metadata":metadata}

    @staticmethod
    def spreadsheet_cell(value):
        if isinstance(value,str) and value.startswith(("=","+","-","@","\t","\r")):return "'"+value
        return value
    @staticmethod
    def csv_rows(dataset,generated):
        buffer=io.StringIO();writer=csv.writer(buffer)
        for pair in dataset["metadata"]:writer.writerow([ReportExportView.spreadsheet_cell(v) for v in pair])
        writer.writerow([]);writer.writerow(dataset["headers"]);yield buffer.getvalue();buffer.seek(0);buffer.truncate(0)
        for row in dataset["rows"]:
            writer.writerow([ReportExportView.spreadsheet_cell(str(value)) if value is not None else "" for value in row]);yield buffer.getvalue();buffer.seek(0);buffer.truncate(0)
    @staticmethod
    def xlsx_response(dataset,generated,filename):
        workbook=Workbook(write_only=True);sheet=workbook.create_sheet("Report")
        for row in dataset["metadata"]:sheet.append([ReportExportView.spreadsheet_cell(v) for v in row])
        sheet.append([]);sheet.append(dataset["headers"])
        for row in dataset["rows"]:sheet.append([ReportExportView.spreadsheet_cell(str(v)) if isinstance(v,(date,datetime)) else ReportExportView.spreadsheet_cell(v) for v in row])
        output=tempfile.SpooledTemporaryFile(max_size=2*1024*1024,mode="w+b");workbook.save(output);output.seek(0)
        return FileResponse(output,as_attachment=True,filename=filename,content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    @staticmethod
    def pdf_response(dataset,generated,filename):
        output=tempfile.SpooledTemporaryFile(max_size=2*1024*1024,mode="w+b");doc=SimpleDocTemplate(output,pagesize=landscape(letter),title=dataset["metadata"][0][1]);styles=getSampleStyleSheet();story=[Paragraph("Smart Construction Report",styles["Title"])]
        for label,value in dataset["metadata"]:story.append(Paragraph(f"<b>{escape(str(label))}:</b> {escape(str(value))}",styles["BodyText"]))
        story.append(Spacer(1,12));table_data=[dataset["headers"]]
        for row in dataset["rows"]:table_data.append([Paragraph(escape(str(v)) if v is not None else "",styles["BodyText"]) for v in row])
        if len(table_data)==1:table_data.append(["No records found"]+[""]*(len(dataset["headers"])-1))
        table=Table(table_data,repeatRows=1);table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#172B4D")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.25,colors.grey),("FONTSIZE",(0,0),(-1,-1),7),("VALIGN",(0,0),(-1,-1),"TOP"),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F5F6F8")])]))
        story.append(table);doc.build(story);output.seek(0);return FileResponse(output,as_attachment=True,filename=filename,content_type="application/pdf")
