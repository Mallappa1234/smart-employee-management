
from functools import wraps
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.contrib import messages
from .models import EmployeeAccount


def role_required(*allowed_roles):
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            try:
                account = EmployeeAccount.objects.get(
                    user=request.user
                )
            except EmployeeAccount.DoesNotExist:
                messages.error(
                    request,
                    'No employee profile is linked to this account. Ask an administrator to link it.'
                )
                return redirect('employee_login')

            if account.role not in allowed_roles:
                messages.error(
                    request,
                    'You do not have permission to access this page.'
                )
                return redirect('role_home')

            return view_func(request, *args, **kwargs)

        return wrapper
    return decorator
