import os
import sys
from getpass import getpass

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from education.models import StaffProfile, Tenant


class Command(BaseCommand):
    help = "Create an operator for a service or assign an existing operator to it."

    def add_arguments(self, parser):
        parser.add_argument("tenant")
        parser.add_argument("username")
        parser.add_argument("--assign-existing", action="store_true", help="Assign an existing active staff account.")

    @transaction.atomic
    def handle(self, *args, **options):
        tenant = Tenant.objects.filter(slug=options["tenant"]).first()
        if tenant is None:
            raise CommandError("Set up the tenant first.")
        users = get_user_model().objects
        if options["assign_existing"]:
            user = users.filter(username=options["username"], is_active=True, is_staff=True).first()
            if user is None:
                raise CommandError("An active staff account with that username is required.")
            StaffProfile.objects.get_or_create(user=user, tenant=tenant)
            self.stdout.write(self.style.SUCCESS(f"{user.username} 계정을 {tenant.slug} 서비스에 배정했습니다."))
            return
        group = Group.objects.filter(name="교육 운영자").first()
        if group is None:
            raise CommandError("Set up the operator group first.")
        if users.filter(username=options["username"]).exists():
            raise CommandError("A user with that username already exists.")

        user = users.model(username=options["username"], is_staff=True)
        password = os.getenv("CLASSBOARD_OPERATOR_PASSWORD")
        if not password:
            if not sys.stdin.isatty():
                raise CommandError("Set CLASSBOARD_OPERATOR_PASSWORD through the job's secret configuration.")
            password = getpass("Password: ")
            if password != getpass("Password again: "):
                raise CommandError("Passwords did not match.")
        try:
            user.full_clean(exclude=["password"])
            validate_password(password, user)
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from error
        user.set_password(password)
        user.save()
        user.groups.add(group)
        StaffProfile.objects.create(user=user, tenant=tenant)
        self.stdout.write(self.style.SUCCESS(f"{tenant.slug} 기관의 운영자 계정을 만들었습니다."))
