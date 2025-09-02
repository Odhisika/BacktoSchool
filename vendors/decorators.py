from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.urls import reverse

def vendor_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            messages.info(request, "Please log in as a vendor to continue.")
            return redirect(f"{reverse('login')}?next={request.path}")
        if not user.is_vendor:
            messages.error(request, "Vendor access only.")
            return redirect("home")
        if not hasattr(user, 'store'):
            messages.error(request, "Store not found. Please contact support.")
            return redirect("home")
        return view_func(request, *args, **kwargs)
    return _wrapped