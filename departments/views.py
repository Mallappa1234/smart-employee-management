from django.shortcuts import render
from .models import Department

def department(request):
    departments = Department.objects.all().order_by('name')
    return render(request, 'departments/department_list.html',
                  {'departments': departments})
