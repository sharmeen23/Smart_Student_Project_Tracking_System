from django import forms
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import AdminUserCreationForm

from .emails import send_account_credentials_email
from .models import Invitation, User


class UserAddForm(AdminUserCreationForm):
    send_credentials_email = forms.BooleanField(
        required=False,
        initial=True,
        label='Email login credentials to the user',
        help_text='Sends the email, password, role and login link to the new user.',
    )

    class Meta:
        model = User
        fields = ('email', 'first_name', 'last_name', 'role', 'enrollment_number', 'department')


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ('email',)
    list_display = ('email', 'first_name', 'last_name', 'role', 'enrollment_number', 'is_active')
    list_filter = ('role', 'is_active', 'department')
    search_fields = ('email', 'first_name', 'last_name', 'enrollment_number')
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal Info', {'fields': ('first_name', 'last_name', 'role', 'enrollment_number', 'department', 'phone')}),
        ('Permissions', {'fields': ('is_active', 'is_verified', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login',)}),
    )
    add_form = UserAddForm
    add_fieldsets = (
        (
            None,
            {
                'classes': ('wide',),
                'fields': (
                    'email', 'first_name', 'last_name', 'role', 'enrollment_number', 'department',
                    'password1', 'password2', 'send_credentials_email',
                ),
            },
        ),
    )

    def save_model(self, request, obj, form, change):
        if not change:
            obj.is_verified = True
        super().save_model(request, obj, form, change)
        raw_password = form.cleaned_data.get('password1') if not change else None
        if not change and raw_password and form.cleaned_data.get('send_credentials_email'):
            if send_account_credentials_email(obj, raw_password):
                self.message_user(request, f'Login credentials emailed to {obj.email}.', messages.SUCCESS)
            else:
                self.message_user(
                    request,
                    f'User created, but the credentials email to {obj.email} could not be sent. '
                    'Check EMAIL_HOST_USER / EMAIL_HOST_PASSWORD in backend/.env and the server log.',
                    messages.ERROR,
                )


@admin.register(Invitation)
class InvitationAdmin(admin.ModelAdmin):
    list_display = ('email', 'role', 'enrollment_number', 'expires_at', 'used_at', 'is_revoked')
    list_filter = ('role', 'is_revoked')
    search_fields = ('email', 'enrollment_number')
