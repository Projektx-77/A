from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from glawnoe.models import Security, Dealer, Salesperson

class Command(BaseCommand):
    help = 'Create test users with different roles'

    def handle(self, *args, **options):
        # Create Admin user
        if not User.objects.filter(username='admin').exists():
            admin_user = User.objects.create_superuser(
                username='admin',
                email='admin@example.com',
                password='admin123'
            )
            Security.objects.create(user=admin_user, role='admin')
            self.stdout.write(self.style.SUCCESS('Admin user created: admin/admin123'))
        else:
            self.stdout.write(self.style.WARNING('Admin user already exists'))

        # Create Dealer user
        if not User.objects.filter(username='dealer').exists():
            dealer_user = User.objects.create_user(
                username='dealer',
                email='dealer@example.com',
                password='dealer123'
            )
            dealer = Dealer.objects.create(
                user=dealer_user,
                name='Тестовый Дилер',
                city='Ашхабад',
                phone='99312345678',
                percentage=11.5
            )
            Security.objects.create(user=dealer_user, role='dealer')
            self.stdout.write(self.style.SUCCESS('Dealer user created: dealer/dealer123'))
        else:
            self.stdout.write(self.style.WARNING('Dealer user already exists'))

        # Create Salesperson user
        if not User.objects.filter(username='salesperson').exists():
            salesperson_user = User.objects.create_user(
                username='salesperson',
                email='salesperson@example.com',
                password='salesperson123'
            )
            # Get the dealer we just created
            dealer = Dealer.objects.get(user__username='dealer')
            salesperson = Salesperson.objects.create(
                user=salesperson_user,
                dealer=dealer,
                name='Тестовый Торговый',
                phone='99387654321'
            )
            Security.objects.create(user=salesperson_user, role='salesperson')
            self.stdout.write(self.style.SUCCESS('Salesperson user created: salesperson/salesperson123'))
        else:
            self.stdout.write(self.style.WARNING('Salesperson user already exists'))

        self.stdout.write(self.style.SUCCESS('Test users created successfully!'))