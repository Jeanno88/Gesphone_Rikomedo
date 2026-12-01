import csv
import io
import json
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from accounts.models import User
from .models import AuditLog


class AuditTests(TestCase):
    password = 'Violet!River7392'

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(username='audit_admin', role=User.Role.ADMINISTRATEUR, password=cls.password)
        cls.seller = User.objects.create_user(username='audit_seller', role=User.Role.VENDEUR, password=cls.password)

    def setUp(self):
        self.client.force_login(self.admin)
        AuditLog.objects.all().delete()  # Test database only.

    def event(self, action, **kwargs):
        return AuditLog.objects.get(action=action, **kwargs)

    def seed(self, **kwargs):
        return AuditLog.objects.create(**({'action':'update','module':'Utilisateurs','actor_username':'fixture','description':'Événement test'} | kwargs))

    def data(self, **kwargs):
        return dict(username=self.seller.username, first_name='Jean', last_name='Test', email='', phone='', role=User.Role.VENDEUR) | kwargs

    def status(self, action):
        return reverse('accounts:user_status', args=[self.seller.pk, action])

    def reset(self):
        return self.client.post(reverse('accounts:user_password_reset', args=[self.seller.pk]), {'new_password1':'New!Forest7392','new_password2':'New!Forest7392'})

    def rows(self, response):
        self.assertEqual(response.status_code, 200)
        return list(csv.reader(io.StringIO(response.content.decode('utf-8-sig')), delimiter=';'))

    def test_01_login(self):
        self.assertTrue(Client().login(username=self.seller.username, password=self.password))
        e = self.event('login'); self.assertEqual(e.actor_id, self.seller.pk); self.assertEqual(e.status,'success')

    def test_02_failed_login(self):
        self.assertFalse(Client().login(username=self.seller.username, password='wrong-secret'))
        e = self.event('login_failed'); self.assertEqual(e.actor_username,self.seller.username); self.assertEqual(e.status,'failure'); self.assertNotIn('wrong-secret',str(e.__dict__))

    def test_03_logout(self):
        self.assertEqual(self.client.post(reverse('accounts:logout')).status_code,302)
        self.assertEqual(self.event('logout').actor_id,self.admin.pk)

    def test_04_create(self):
        response = self.client.post(reverse('accounts:user_create'),self.data(username='audit_new',is_active='on',password1=self.password,password2=self.password))
        self.assertEqual(response.status_code,302)
        e=self.event('create'); self.assertEqual(e.target_id,str(User.objects.get(username='audit_new').pk)); self.assertEqual(e.actor_id,self.admin.pk)

    def test_05_update(self):
        self.assertEqual(self.client.post(reverse('accounts:user_edit',args=[self.seller.pk]),self.data()).status_code,302)
        e=self.event('update'); self.assertEqual(e.target_id,str(self.seller.pk)); self.assertIn('first_name',e.description)

    def test_06_role(self):
        self.assertEqual(self.client.post(reverse('accounts:user_edit',args=[self.seller.pk]),self.data(role=User.Role.GESTIONNAIRE)).status_code,302)
        e=self.event('role'); self.assertEqual(e.old_values,{'role':'VEN'}); self.assertEqual(e.new_values,{'role':'GEST'})

    def test_07_activate(self):
        self.seller.is_active=False; self.seller.save(update_fields=['is_active'])
        self.assertEqual(self.client.post(self.status('activate')).status_code,302)
        e=self.event('activate'); self.assertEqual(e.old_values,{'is_active':False}); self.assertEqual(e.new_values,{'is_active':True})

    def test_08_deactivate(self):
        self.assertEqual(self.client.post(self.status('deactivate')).status_code,302)
        e=self.event('deactivate'); self.assertEqual(e.old_values,{'is_active':True}); self.assertEqual(e.new_values,{'is_active':False})

    def test_09_reset(self):
        self.assertEqual(self.reset().status_code,302)
        self.assertEqual(self.event('password').target_id,str(self.seller.pk))
        self.seller.refresh_from_db(); self.assertTrue(self.seller.check_password('New!Forest7392'))

    def test_10_no_secrets(self):
        self.assertEqual(self.reset().status_code,302)
        self.seller.refresh_from_db()
        e=self.event('password'); payload=json.dumps(list(AuditLog.objects.values()),default=str)
        for secret in (self.password,'New!Forest7392',self.seller.password): self.assertNotIn(secret,payload)
        self.assertEqual(e.old_values,{}); self.assertEqual(e.new_values,{})

    def test_11_denied_logged(self):
        self.client.force_login(self.seller)
        self.assertEqual(self.client.get(reverse('audit:list')).status_code,403)
        e=self.event('access_denied'); self.assertEqual(e.actor_id,self.seller.pk); self.assertEqual(e.status,'denied')

    def test_12_admin(self):
        self.assertEqual(self.client.get(reverse('audit:list')).status_code,200)

    def test_13_other_roles(self):
        e=self.seed()
        for role in (User.Role.VENDEUR,User.Role.GESTIONNAIRE,User.Role.GESTIONNAIRE_STOCK):
            with self.subTest(role=role):
                u=User.objects.create_user(username='other_'+role,role=role); self.client.force_login(u)
                for url in (reverse('audit:list'),reverse('audit:detail',args=[e.pk]),reverse('audit:export')): self.assertEqual(self.client.get(url).status_code,403)

    def test_14_detail(self):
        e=self.seed(target_label='CibleUnique'); r=self.client.get(reverse('audit:detail',args=[e.pk])); self.assertContains(r,'CibleUnique'); self.assertEqual(r.context['event'].pk,e.pk)

    def test_15_search(self):
        e=self.seed(target_label='UniqueAlpha'); self.seed(target_label='Beta')
        r=self.client.get(reverse('audit:list'),{'q':'uniquealpha'}); self.assertEqual(list(r.context['page_obj']),[e])

    def test_16_filters(self):
        e=self.seed(action='login',actor_username='alpha',status='success'); self.seed(action='login',actor_username='beta'); self.seed(action='update',actor_username='alpha'); self.seed(action='login',actor_username='alpha',status='failure')
        today=timezone.localdate().isoformat()
        r=self.client.get(reverse('audit:list'),{'action':'login','actor':'alpha','status':'success','start':today,'end':today}); self.assertEqual(list(r.context['page_obj']),[e])

    def test_17_pagination(self):
        events=[self.seed(target_label='PageTest') for _ in range(23)]; self.seed(target_label='Other')
        for page, count in ((1,10),(2,10),(3,3)):
            r=self.client.get(reverse('audit:list'),{'q':'PageTest','page':page}); p=r.context['page_obj']; self.assertEqual(p.number,page); self.assertEqual(len(p.object_list),count); self.assertEqual(p.paginator.count,23); self.assertIn('q=PageTest',r.context['query'])
            self.assertEqual(list(p),list(reversed(events))[(page-1)*10:page*10])

    def test_18_export_filters(self):
        for _ in range(12): self.seed(actor_username='alpha',action='login')
        self.seed(actor_username='beta',action='login')
        rows=self.rows(self.client.get(reverse('audit:export'),{'actor':'alpha','page':2})); self.assertEqual(len(rows),13); self.assertTrue(all(r[1]=='alpha' for r in rows[1:]))

    def test_19_export_logged(self):
        self.rows(self.client.get(reverse('audit:export'))); self.assertEqual(self.event('export').actor_id,self.admin.pk)

    def test_20_csv_injection(self):
        for value in ('=1+1','+1','-1','@SUM(1)','\ttext','  =1+1'): self.seed(description=value)
        rows=self.rows(self.client.get(reverse('audit:export'))); self.assertEqual(len(rows),7); self.assertTrue(all(r[-1].startswith("'") for r in rows[1:]))
