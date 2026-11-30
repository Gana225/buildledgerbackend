from billing.permissions import SubscriptionPermission
from calendar import monthrange
from datetime import date

from django.db.models import Q
from django.utils import timezone
from django.utils.dateparse import parse_date

from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from sites.models import Site
from mesthiri.models import (
    Mesthiri, MesthiriAssignment, MesthiriEntry,
)
from .models import (
    Labour, LabourAssignment, LabourEntry, DailySiteWork,
)


class SiteAttendanceRegisterView(APIView):
    """Read-only monthly attendance data for one site."""

    permission_classes = [SubscriptionPermission]

    def get(self, request, site_id):
        try:
            site = Site.objects.get(id=site_id, user=request.user)
        except Site.DoesNotExist:
            raise NotFound("Site not found.")

        try:
            year = int(request.query_params.get("year", timezone.localdate().year))
            month = int(request.query_params.get("month", timezone.localdate().month))
            if year < 2000 or year > 2100 or month < 1 or month > 12:
                raise ValueError
        except (TypeError, ValueError):
            raise ValidationError({"month": "Provide a valid month (1-12) and year."})

        first_day = date(year, month, 1)
        last_day = date(year, month, monthrange(year, month)[1])
        today = timezone.localdate()
        date_values = [
            date(year, month, day)
            for day in range(1, last_day.day + 1)
        ]

        work_map = {
            item.date: item.work_description
            for item in DailySiteWork.objects.filter(
                site=site, date__range=(first_day, last_day)
            )
        }

        def build_people(person_model, assignment_model, entry_model,
                         person_fk, kind):
            assignment_rows = list(
                assignment_model.objects.filter(
                    site=site,
                    start_date__lte=last_day,
                ).filter(
                    Q(end_date__isnull=True) | Q(end_date__gte=first_day)
                ).select_related(person_fk).order_by(person_fk + "__name")
            )
            entry_rows = list(
                entry_model.objects.filter(
                    site=site, date__range=(first_day, last_day)
                ).select_related(person_fk)
            )

            people_by_id = {}
            assignments_by_id = {}
            entries_by_person_date = {}

            for assignment in assignment_rows:
                person = getattr(assignment, person_fk)
                if person.user_id != request.user.id:
                    continue
                people_by_id[person.id] = person
                assignments_by_id.setdefault(person.id, []).append(
                    (assignment.start_date, assignment.end_date)
                )

            for entry in entry_rows:
                person = getattr(entry, person_fk)
                if person.user_id != request.user.id:
                    continue
                people_by_id[person.id] = person
                entries_by_person_date[(person.id, entry.date)] = entry

            rows = []
            present_count = absent_count = 0
            earned_total = 0

            for person in sorted(people_by_id.values(), key=lambda p: p.name.casefold()):
                cells = {}
                for current_date in date_values:
                    entry = entries_by_person_date.get((person.id, current_date))
                    assigned = any(
                        start <= current_date and (end is None or end >= current_date)
                        for start, end in assignments_by_id.get(person.id, [])
                    )
                    if entry is not None:
                        status = "PRESENT"
                        wage = str(entry.wage)
                        present_count += 1
                        earned_total += entry.wage
                    elif assigned and current_date <= today:
                        status = "ABSENT"
                        wage = None
                        absent_count += 1
                    else:
                        status = None
                        wage = None
                    cells[current_date.isoformat()] = {
                        "status": status,
                        "earnings": wage,
                        "entry_id": entry.id if entry else None,
                        "assigned": assigned,
                        "absence_applicable": assigned and current_date <= today,
                    }

                rows.append({
                    "id": person.id,
                    "name": person.name,
                    "attendance": cells,
                })

            return {
                "workers": rows,
                "summary": {
                    "workers": len(rows),
                    "present": present_count,
                    "absent": absent_count,
                    "earnings": str(earned_total),
                },
            }

        labour_data = build_people(
            Labour, LabourAssignment, LabourEntry, "labour", "labour"
        )
        mesthiri_data = build_people(
            Mesthiri, MesthiriAssignment, MesthiriEntry, "mesthiri", "mesthiri"
        )

        return Response({
            "site": {
                "id": site.id,
                "code": site.code,
                "name": site.name,
            },
            "month": month,
            "year": year,
            "dates": [
                {
                    "date": current_date.isoformat(),
                    "day": current_date.day,
                    "day_name": current_date.strftime("%a"),
                    "work_description": work_map.get(current_date, ""),
                    "is_today": current_date == today,
                }
                for current_date in date_values
            ],
            "labour": labour_data,
            "mesthiri": mesthiri_data,
        })
