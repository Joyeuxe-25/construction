from rest_framework import serializers
from .models import Attendance
class AttendanceSerializer(serializers.ModelSerializer):
    class Meta:model=Attendance;fields="__all__";read_only_fields=("id","recorded_by","created_at","updated_at")
    def validate(self,data):
        worker=data.get("worker",getattr(self.instance,"worker",None));site=data.get("construction_site",getattr(self.instance,"construction_site",None));company=data.get("company",getattr(self.instance,"company",None))
        if worker.company_id!=company.id or worker.assigned_site_id!=site.id:raise serializers.ValidationError("Worker must be assigned to this company and site.")
        ci=data.get("check_in_time",getattr(self.instance,"check_in_time",None));co=data.get("check_out_time",getattr(self.instance,"check_out_time",None))
        if ci and co and co<ci:raise serializers.ValidationError({"check_out_time":"Must be at or after check-in."})
        return data
