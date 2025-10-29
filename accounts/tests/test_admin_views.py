import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.db.utils import ProgrammingError
from django.test import TestCase
from django.urls import reverse

from common.exceptions import E_CONFLICT, E_VALIDATION


User = get_user_model()


class AdminDoctorViewTests(TestCase):
    def setUp(self):
        super().setUp()
        self.admin = User.objects.create_user(
            username="admin@example.com",
            email="admin@example.com",
            password="StrongPass123!",
            role=User.Roles.ADMIN,
        )
        self.client.force_login(self.admin)
        self._doctor = SimpleNamespace(
            id=7,
            name="Old Name",
            email="old@example.com",
            phone="111",
            gender="Male",
            role="Patient",
            specialty=None,
            specialty_id=None,
        )
        self._doctor.pk = self._doctor.id
        self._doctor.save = MagicMock()
        self._doctor.refresh_from_db = MagicMock()

    def test_admin_doctor_list_returns_serialized_records(self):
        # simulate a doctor and specialty
        specialty = SimpleNamespace(id=3, name="Orthodontics", description="Braces", fee=150.0)
        doctor = SimpleNamespace(
            id=1,
            name="Dr Example",
            email="doc@example.com",
            phone="12345",
            gender="Male",
            role="Doctor",
            specialty=specialty,
        )
        # MagicMock伪装创建数据库，其实是用假的管理器顶替真数据库
        # 对应语句：DoctorMA.objects
        mock_manager = MagicMock()
        # 构造假的对象，没有调用任何orm
        mock_select = MagicMock()
        # 当有人调用 .order_by(...)，就假装查完库，把 [doctor] 给它
        mock_select.order_by.return_value = [doctor]
        """
        doctors = DoctorMA.objects.select_related("specialty").order_by("id")
        意思：ORM 在查医生时，顺便把 specialty（医生的专科）一起查出来，避免之后每条记录再查一次数据库
        """
        mock_manager.select_related.return_value = mock_select

        # 指定伪装的对象，这里是DoctorMA
        """
        reverse("admin-doctor-list")	根据路由名称找到对应的 URL
        self.client.get(...)	让 Django 的测试客户端去访问那个 API
        """
        with patch("accounts.views.DoctorMA.objects", mock_manager):
            response = self.client.get(reverse("admin-doctor-list"))

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["meta"]["count"], 1)
        self.assertEqual(payload["data"][0]["email"], "doc@example.com")
        self.assertEqual(payload["data"][0]["specialty"]["name"], "Orthodontics")

    def test_admin_doctor_list_handles_missing_legacy_tables(self):
        self.client.force_login(self.admin)
        error = ProgrammingError('relation "doctor" does not exist')
        error.pgcode = "42P01"

        mock_manager = MagicMock()
        mock_select = MagicMock()
        mock_select.order_by.side_effect = error
        mock_manager.select_related.return_value = mock_select

        with patch("accounts.views.DoctorMA.objects", mock_manager):
            response = self.client.get(reverse("admin-doctor-list"))

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["data"], [])
        self.assertIn("warning", payload["meta"])

    def _patch_chain(self, exists=False):
        manager = MagicMock()
        queryset = MagicMock()
        queryset.get.return_value = self._doctor
        manager.select_related.return_value = queryset

        filter_qs = MagicMock()
        exclude_qs = MagicMock()
        exclude_qs.exists.return_value = exists
        filter_qs.exclude.return_value = exclude_qs
        manager.filter.return_value = filter_qs
        return manager, queryset

    def test_admin_doctor_detail_updates_fields(self):
        manager, queryset = self._patch_chain(exists=False)
        specialty = SimpleNamespace(id=5, name="Surgery")
        with patch("accounts.views.DoctorMA.objects", manager), patch(
            "accounts.views.SpecialtyMA.objects"
        ) as mock_specialty:
            mock_specialty.get.return_value = specialty
            response = self.client.patch(
                reverse("admin-doctor-detail", args=[self._doctor.id]),
                data=json.dumps(
                    {
                        "name": "Updated Name",
                        "email": "updated@example.com",
                        "phone": "999",
                        "role": "Doctor",
                        "gender": "Female",
                        "specialtyId": specialty.id,
                    }
                ),
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 200)
        self._doctor.save.assert_called_once()
        payload = response.json()["data"]
        self.assertEqual(payload["name"], "Updated Name")
        self.assertEqual(payload["gender"], "Female")
        self.assertEqual(payload["specialty"]["id"], specialty.id)

    def test_admin_doctor_detail_rejects_duplicate_email(self):
        manager, _ = self._patch_chain(exists=True)
        with patch("accounts.views.DoctorMA.objects", manager):
            response = self.client.patch(
                reverse("admin-doctor-detail", args=[self._doctor.id]),
                data=json.dumps({"email": "duplicate@example.com"}),
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 409)
        payload = response.json()
        self.assertEqual(payload["error"]["code"], E_CONFLICT)


class AdminPatientViewTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin@example.com",
            email="admin@example.com",
            password="StrongPass123!",
            role=User.Roles.ADMIN,
        )
        self.client.force_login(self.admin)

    def test_admin_patient_list_returns_serialized_records(self):
        patient = SimpleNamespace(
            id=10,
            name="Pat Example",
            email="pat@example.com",
            phone="123456789",
            gender="Female",
            date_of_birth="1990-01-01",
            role="Patient",
        )
        mock_manager = MagicMock()
        mock_manager.order_by.return_value = [patient]

        with patch("accounts.views.PatientMA.objects", mock_manager):
            response = self.client.get(reverse("admin-patient-list"))

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["meta"]["count"], 1)
        self.assertEqual(payload["data"][0]["email"], "pat@example.com")
        self.assertEqual(payload["data"][0]["gender"], "Female")

    def test_admin_patient_list_handles_missing_legacy_tables(self):
        error = ProgrammingError('relation "patient" does not exist')
        error.pgcode = "42P01"

        mock_manager = MagicMock()
        mock_manager.order_by.side_effect = error

        with patch("accounts.views.PatientMA.objects", mock_manager):
            response = self.client.get(reverse("admin-patient-list"))

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["data"], [])
        self.assertIn("warning", payload["meta"])


class DoctorMeViewTests(TestCase):
    def setUp(self):
        self.doctor_user = User.objects.create_user(
            username="doctor@example.com",
            email="doctor@example.com",
            password="StrongPass123!",
            role=User.Roles.DOCTOR,
        )
        self.client.force_login(self.doctor_user)

    def test_doctor_me_returns_profile_information(self):
        doctor = SimpleNamespace(
            id=9,
            name="Dr Dentist",
            email="doctor@example.com",
            gender="Male",
            specialty_id=10,
            phone="555",
            save=MagicMock(),
        )
        with patch("accounts.views.DoctorMA.objects") as mock_manager:
            mock_manager.get.return_value = doctor
            response = self.client.get(reverse("doctor-me"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["email"], "doctor@example.com")

    def test_doctor_me_updates_name_phone_and_specialty(self):
        doctor = SimpleNamespace(
            id=9,
            name="Dr Dentist",
            email="doctor@example.com",
            gender="Male",
            specialty=None,
            specialty_id=None,
            phone="555",
            save=MagicMock(),
        )
        doctor.refresh_from_db = MagicMock()

        specialty = SimpleNamespace(id=3, name="Pediatrics")

        with patch("accounts.views.DoctorMA.objects") as mock_manager, patch(
            "accounts.views.SpecialtyMA.objects"
        ) as mock_specialty:
            mock_manager.get.return_value = doctor
            mock_specialty.get.return_value = specialty
            response = self.client.patch(
                reverse("doctor-me"),
                data=json.dumps({"name": "New Name", "phone": "777", "specialtyId": specialty.id}),
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["name"], "New Name")
        doctor.save.assert_called_once()

    def test_doctor_me_rejects_invalid_payload(self):
        with patch("accounts.views.DoctorMA.objects") as mock_manager:
            mock_manager.get.return_value = SimpleNamespace(
                id=9, name="Dr", email="doctor@example.com", save=MagicMock()
            )
            response = self.client.patch(
                reverse("doctor-me"),
                data="[]",
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], E_VALIDATION)


class AdminUserViewTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin@example.com",
            email="admin@example.com",
            password="StrongPass123!",
            role=User.Roles.ADMIN,
            is_staff=True,
        )
        self.client.force_login(self.admin)

    def test_admin_user_list_includes_users(self):
        response = self.client.get(reverse("admin-user-list"))
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertIn("data", body)
        self.assertGreaterEqual(body["meta"]["count"], 1)

    def test_admin_user_detail_updates_role_and_email(self):
        target = User.objects.create_user(
            username="target@example.com",
            email="target@example.com",
            password="StrongPass123!",
            role=User.Roles.PATIENT,
            first_name="Target",
        )

        response = self.client.patch(
            reverse("admin-user-detail", args=[target.id]),
            data=json.dumps(
                {
                    "email": "updated@example.com",
                    "role": User.Roles.DOCTOR,
                    "is_staff": True,
                    "is_active": False,
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        target.refresh_from_db()
        self.assertEqual(target.email, "updated@example.com")
        self.assertEqual(target.role, User.Roles.DOCTOR)
        self.assertTrue(target.is_staff)
        self.assertFalse(target.is_active)

    def test_admin_user_detail_validates_role(self):
        target = User.objects.create_user(
            username="another@example.com",
            email="another@example.com",
            password="StrongPass123!",
        )
        response = self.client.patch(
            reverse("admin-user-detail", args=[target.id]),
            data=json.dumps({"role": "Invalid"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], E_VALIDATION)

    def test_admin_user_detail_returns_conflict_on_duplicate_email(self):
        User.objects.create_user(
            username="existing@example.com",
            email="existing@example.com",
            password="StrongPass123!",
        )
        target = User.objects.create_user(
            username="target2@example.com",
            email="target2@example.com",
            password="StrongPass123!",
        )
        response = self.client.patch(
            reverse("admin-user-detail", args=[target.id]),
            data=json.dumps({"email": "existing@example.com"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"]["code"], E_CONFLICT)
