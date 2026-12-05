import hashlib
import shutil
import tempfile
from datetime import timedelta
from io import BytesIO

from django.core import mail
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from pypdf import PdfReader

from accounts.models import Membership, User
from core.testing import make_landlord, make_tenancy
from documents import demo, services, signing
from documents.models import Document, SignatureParty, SignatureRequest
from documents.signals import signature_request_completed
from tenancies.models import Guarantor, Tenancy

PDF = b"%PDF-1.4\n% Lettings test document\n1 0 obj << /Type /Catalog >> endobj\ntrailer << >>\n%%EOF\n"
Kind = Document.Kind


def pdf_upload(name="lease.pdf", content=PDF):
    return SimpleUploadedFile(name, content, content_type="application/pdf")


class TempMediaMixin:
    """Store uploads in a throwaway directory (never the project's media folder); fast password hashing."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._media_root = tempfile.mkdtemp(prefix="lettings-test-media-")
        cls._media_override = override_settings(
            MEDIA_ROOT=cls._media_root, PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
        )
        cls._media_override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._media_override.disable()
        shutil.rmtree(cls._media_root, ignore_errors=True)
        super().tearDownClass()


class DocumentsTestCase(TempMediaMixin, TestCase):
    def setUp(self):
        self.owner, self.org = make_landlord()
        self.owner.first_name, self.owner.last_name = "Máire", "Landlord"
        self.owner.save()
        today = timezone.localdate()
        self.start, self.end = today - timedelta(days=60), today + timedelta(days=200)
        self.joint = make_tenancy(self.org, tenants=2, start=self.start, end=self.end, property_name="14 College Road")
        self.a, self.b = list(self.joint.members.select_related("tenant").order_by("id"))
        self._rename(self.a, "Aoife", "Byrne", "aoife@example.com")
        self._rename(self.b, "Cian", "O'Brien", "cian@example.com")
        self.individual = make_tenancy(
            self.org,
            tenants=1,
            start=self.start,
            end=self.end,
            kind=Tenancy.Kind.INDIVIDUAL,
            property_name="22 Castle View",
        )
        self.c = self.individual.members.select_related("tenant").get()
        self._rename(self.c, "Sinéad", "Lynch", "sinead@example.com")
        self.user_a = self._tenant_user(self.a, "aoife@example.com")
        self.user_b = self._tenant_user(self.b, "cian@example.com")
        self.user_c = self._tenant_user(self.c, "sinead@example.com")

        self.other_owner, self.other_org = make_landlord(email="other@example.com", org_name="Other Lets")
        self.other_tenancy = make_tenancy(
            self.other_org, tenants=1, start=self.start, end=self.end, property_name="9 Elsewhere Avenue"
        )
        self.d = self.other_tenancy.members.select_related("tenant").get()
        self.user_d = self._tenant_user(self.d, "dara@example.com")
        mail.outbox.clear()

    def _rename(self, member, first, last, email):
        tenant = member.tenant
        tenant.first_name, tenant.last_name, tenant.email = first, last, email
        tenant.save()

    def _tenant_user(self, member, email):
        user = User.objects.create_user(email=email, password="tenant-pass-123")
        member.tenant.user = user
        member.tenant.save(update_fields=["user"])
        return user

    def upload(self, **kwargs):
        defaults = {"organisation": self.org, "file": pdf_upload(), "title": "Lease", "uploaded_by": self.owner}
        defaults.update(kwargs)
        return services.upload_document(**defaults)

    def agreement(self, tenancy=None, content=PDF):
        tenancy = tenancy or self.joint
        return self.upload(
            file=pdf_upload(content=content), title="Tenancy agreement", kind=Kind.TENANCY_AGREEMENT, tenancy=tenancy
        )

    def send_for_signing(self, tenancy=None, **kwargs):
        tenancy = tenancy or self.joint
        defaults = {
            "tenancy": tenancy,
            "document": self.agreement(tenancy),
            "created_by": self.owner,
            "landlord_name": "Máire Landlord",
            "landlord_email": self.owner.email,
        }
        defaults.update(kwargs)
        return signing.create_signature_request(**defaults)


class DocumentModelTests(DocumentsTestCase):
    def test_fingerprint_size_and_random_storage_name(self):
        document = self.upload(file=pdf_upload("Aoife lease FINAL.pdf"))
        self.assertEqual(document.sha256, hashlib.sha256(PDF).hexdigest())
        self.assertEqual(document.size, len(PDF))
        self.assertEqual(document.original_filename, "Aoife lease FINAL.pdf")
        self.assertTrue(document.file.name.startswith(f"documents/{timezone.now():%Y/%m}/"))
        self.assertNotIn("Aoife", document.file.name)
        self.assertEqual(document.download_filename, "lease.pdf")
        self.assertTrue(services.verify_integrity(document))

    def test_tampering_with_the_stored_file_is_detected(self):
        document = self.upload()
        with open(document.file.path, "wb") as handle:
            handle.write(PDF + b"changed")
        self.assertFalse(services.verify_integrity(document))

    def test_unsafe_or_broken_uploads_are_refused(self):
        for upload in (
            SimpleUploadedFile("evil.html", b"<script>alert(1)</script>", content_type="text/html"),
            SimpleUploadedFile("tool.exe", b"MZ...", content_type="application/octet-stream"),
            SimpleUploadedFile("fake.pdf", b"<html>not a pdf</html>", content_type="application/pdf"),
            SimpleUploadedFile("empty.pdf", b"", content_type="application/pdf"),
        ):
            with self.subTest(upload=upload.name), self.assertRaises(ValidationError):
                self.upload(file=upload)

    def test_scope_is_filled_in_and_checked(self):
        document = self.upload(member=self.a)
        self.assertEqual((document.tenancy, document.property), (self.joint, self.joint.property))
        with self.assertRaises(ValueError):
            self.upload(member=self.a, tenancy=self.individual)
        with self.assertRaises(ValueError):
            self.upload(property=self.other_tenancy.property)
        with self.assertRaises(ValueError):
            self.upload(tenancy=self.other_tenancy)


class TenantAccessTests(DocumentsTestCase):
    def setUp(self):
        super().setUp()
        self.private = self.upload(title="Landlord notes", tenancy=self.joint, visible_to_tenants=False)
        self.for_a = self.upload(title="Receipt for Aoife", kind=Kind.RECEIPT, member=self.a, visible_to_tenants=True)
        self.for_joint = self.upload(
            title="Joint inventory", kind=Kind.INVENTORY, tenancy=self.joint, visible_to_tenants=True
        )
        self.for_house = self.upload(
            title="House rules", kind=Kind.HOUSE_RULES, property=self.joint.property, visible_to_tenants=True
        )
        self.for_everyone = self.upload(title="Complaints procedure", visible_to_tenants=True)
        self.other_org_doc = services.upload_document(
            organisation=self.other_org, file=pdf_upload(), title="Other org", visible_to_tenants=True
        )

    def test_documents_for_member(self):
        titles = lambda member: set(services.documents_for_member(member).values_list("title", flat=True))  # noqa: E731
        self.assertEqual(
            titles(self.a), {"Receipt for Aoife", "Joint inventory", "House rules", "Complaints procedure"}
        )
        self.assertEqual(titles(self.b), {"Joint inventory", "House rules", "Complaints procedure"})
        self.assertEqual(titles(self.c), {"Complaints procedure"})
        self.assertEqual(titles(self.d), {"Other org"})

    def test_download_access_matrix(self):
        cases = [
            (self.owner, self.private, 200),
            (self.owner, self.other_org_doc, 404),
            (self.other_owner, self.for_joint, 404),
            (self.other_owner, self.other_org_doc, 200),
            (self.user_a, self.private, 404),
            (self.user_a, self.for_a, 200),
            (self.user_b, self.for_a, 404),
            (self.user_b, self.for_joint, 200),
            (self.user_c, self.for_joint, 404),
            (self.user_c, self.for_house, 404),
            (self.user_c, self.for_everyone, 200),
            (self.user_d, self.for_everyone, 404),
        ]
        for user, document, expected in cases:
            with self.subTest(user=user.email, document=document.title):
                self.client.force_login(user)
                response = self.client.get(reverse("documents:download", args=[document.pk]))
                self.assertEqual(response.status_code, expected)
                if expected == 200:
                    self.assertEqual(b"".join(response.streaming_content), PDF)

    def test_download_headers(self):
        self.client.force_login(self.user_a)
        response = self.client.get(reverse("documents:download", args=[self.for_a.pk]))
        self.assertTrue(response["Content-Disposition"].startswith("attachment;"))
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertIn("no-store", response["Cache-Control"])
        response = self.client.get(reverse("documents:download", args=[self.for_a.pk]), {"inline": "1"})
        self.assertTrue(response["Content-Disposition"].startswith("inline;"))

    def test_anonymous_users_are_sent_to_log_in(self):
        response = self.client.get(reverse("documents:download", args=[self.for_everyone.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])

    def test_helper_functions_agree(self):
        self.assertTrue(services.tenant_can_download(self.user_a, self.for_a))
        self.assertFalse(services.tenant_can_download(self.user_b, self.for_a))
        self.assertTrue(services.member_can_view_document(self.c, self.for_everyone))
        self.assertFalse(services.member_can_view_document(self.c, self.private))
        self.assertFalse(services.user_can_download(self.other_owner, self.private, self.other_org))
        self.assertTrue(services.user_can_download(self.owner, self.private, self.org))


class LibraryViewTests(DocumentsTestCase):
    def test_home_lists_only_this_organisation(self):
        self.upload(title="Our lease")
        services.upload_document(organisation=self.other_org, file=pdf_upload(), title="Their lease")
        self.client.force_login(self.owner)
        response = self.client.get(reverse("documents:home"))
        self.assertContains(response, "Our lease")
        self.assertNotContains(response, "Their lease")
        response = self.client.get(reverse("documents:home"), {"kind": Kind.BER_CERTIFICATE})
        self.assertNotContains(response, "Our lease")

    def test_empty_library(self):
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(reverse("documents:home")), "No documents yet")

    def test_upload_view_creates_a_scoped_document(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("documents:upload"),
            {
                "file": pdf_upload(),
                "title": "Aoife's receipt",
                "kind": Kind.RECEIPT,
                "member": self.a.pk,
                "visible_to_tenants": "on",
            },
        )
        document = Document.objects.get(title="Aoife's receipt")
        self.assertRedirects(response, reverse("documents:detail", args=[document.pk]))
        self.assertEqual(
            (document.member, document.tenancy, document.property), (self.a, self.joint, self.joint.property)
        )
        self.assertTrue(document.visible_to_tenants)
        self.assertEqual(document.uploaded_by, self.owner)

    def test_upload_view_rejects_bad_files_and_other_organisations(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("documents:upload"),
            {"file": SimpleUploadedFile("x.exe", b"MZ"), "kind": Kind.OTHER},
        )
        self.assertIn("file", response.context["form"].errors)
        response = self.client.post(
            reverse("documents:upload"),
            {"file": pdf_upload(), "kind": Kind.OTHER, "tenancy": self.other_tenancy.pk},
        )
        self.assertIn("tenancy", response.context["form"].errors)
        self.assertFalse(Document.objects.filter(organisation=self.org).exists())

    def test_detail_edit_and_delete(self):
        document = self.upload(title="Old title", tenancy=self.joint)
        self.client.force_login(self.other_owner)
        self.assertEqual(self.client.get(reverse("documents:detail", args=[document.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("documents:delete", args=[document.pk])).status_code, 404)
        self.client.force_login(self.owner)
        response = self.client.get(reverse("documents:detail", args=[document.pk]))
        self.assertContains(response, document.sha256)
        self.client.post(
            reverse("documents:detail", args=[document.pk]),
            {"title": "New title", "kind": Kind.NOTICE, "visible_to_tenants": "on"},
        )
        document.refresh_from_db()
        self.assertEqual((document.title, document.kind, document.visible_to_tenants), ("New title", Kind.NOTICE, True))
        response = self.client.post(reverse("documents:delete", args=[document.pk]))
        self.assertRedirects(response, reverse("documents:home"))
        self.assertFalse(Document.objects.filter(pk=document.pk).exists())

    def test_documents_out_for_signing_cannot_be_deleted(self):
        sig = self.send_for_signing(email=False)
        self.client.force_login(self.owner)
        self.client.post(reverse("documents:delete", args=[sig.document.pk]))
        self.assertTrue(Document.objects.filter(pk=sig.document.pk).exists())

    def test_viewer_is_read_only(self):
        viewer = User.objects.create_user(email="viewer@example.com", password="viewer-pass-123")
        Membership.objects.create(organisation=self.org, user=viewer, role=Membership.Role.VIEWER)
        document = self.upload()
        self.client.force_login(viewer)
        self.assertEqual(self.client.get(reverse("documents:detail", args=[document.pk])).status_code, 200)
        self.assertEqual(self.client.post(reverse("documents:delete", args=[document.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("documents:upload"), {"file": pdf_upload()}).status_code, 403)

    def test_tenants_cannot_open_landlord_pages(self):
        self.client.force_login(self.user_a)
        response = self.client.get(reverse("documents:home"))
        self.assertRedirects(response, reverse("portal:home"), fetch_redirect_response=False)
        response = self.client.get(reverse("documents:signature_create", args=[self.joint.pk]))
        self.assertRedirects(response, reverse("portal:home"), fetch_redirect_response=False)


class SigningServiceTests(DocumentsTestCase):
    def test_request_includes_every_tenant_and_the_landlord_and_emails_links(self):
        sig = self.send_for_signing()
        parties = list(sig.parties.all())
        self.assertEqual(
            [(p.name, p.role) for p in parties],
            [
                ("Aoife Byrne", "tenant"),
                ("Cian O'Brien", "tenant"),
                ("Máire Landlord", "landlord"),
            ],
        )
        self.assertEqual(sig.status, SignatureRequest.Status.SENT)
        self.assertEqual(sig.document_sha256, hashlib.sha256(PDF).hexdigest())
        self.assertEqual(
            sorted(m.to[0] for m in mail.outbox), ["aoife@example.com", "cian@example.com", "owner@example.com"]
        )
        aoife = parties[0]
        email = next(m for m in mail.outbox if m.to == ["aoife@example.com"])
        self.assertIn(reverse("documents:sign", args=[aoife.token]), email.body)
        aoife.refresh_from_db()
        self.assertEqual(aoife.sent_count, 1)
        self.assertEqual(len({p.token for p in parties}), 3)

    def test_guarantors_can_be_included(self):
        Guarantor.objects.create(tenant=self.a.tenant, name="Mary Byrne", email="mary@example.com")
        sig = self.send_for_signing(include_guarantors=True, email=False)
        guarantor = sig.parties.get(role=SignatureParty.Role.GUARANTOR)
        self.assertEqual((guarantor.name, guarantor.member), ("Mary Byrne", None))
        self.assertIn("Aoife Byrne", guarantor.description)

    def test_request_rules(self):
        with self.assertRaises(ValueError):  # document from another tenancy
            signing.create_signature_request(tenancy=self.individual, document=self.agreement(self.joint))
        sig = self.send_for_signing(email=False)
        with self.assertRaises(ValueError):  # already out for signing
            signing.create_signature_request(tenancy=self.joint, document=sig.document)

    def test_name_must_match_and_consent_is_required(self):
        sig = self.send_for_signing(email=False)
        party = sig.parties.get(name="Aoife Byrne")
        with self.assertRaises(signing.SigningError):
            signing.sign(party, typed_name="Cian O'Brien", consent=True, ip_address="198.51.100.7")
        with self.assertRaises(signing.SigningError):
            signing.sign(party, typed_name="Aoife Byrne", consent=False)
        party.refresh_from_db()
        self.assertEqual(party.status, SignatureParty.Status.PENDING)
        self.assertEqual((party.signed_name, party.ip_address, party.signed_at), ("", None, None))

    def test_signing_stores_evidence(self):
        sig = self.send_for_signing(email=False)
        party = sig.parties.get(name="Cian O'Brien")
        signing.sign(
            party,
            typed_name="  cian o’brien ",
            consent=True,
            ip_address="198.51.100.7",
            user_agent="Mozilla/5.0 Test",
            forwarded_for="203.0.113.9",
        )
        party.refresh_from_db()
        self.assertEqual(party.status, SignatureParty.Status.SIGNED)
        self.assertEqual(party.signed_name, "cian o’brien")
        self.assertEqual(party.ip_address, "198.51.100.7")
        self.assertEqual(party.forwarded_for, "203.0.113.9")
        self.assertEqual(party.user_agent, "Mozilla/5.0 Test")
        self.assertEqual(party.consent_text, signing.CONSENT_TEXT)
        self.assertEqual(party.document_sha256, sig.document_sha256)
        self.assertIsNotNone(party.signed_at)
        sig.refresh_from_db()
        self.assertEqual(sig.status, SignatureRequest.Status.PARTIALLY_SIGNED)
        with self.assertRaises(signing.SigningError):
            signing.sign(party, typed_name="Cian O'Brien", consent=True)

    def test_accents_and_case_are_ignored(self):
        self.assertTrue(signing.names_match("SINEAD lynch", "Sinéad Lynch"))
        self.assertFalse(signing.names_match("Sinead", "Sinéad Lynch"))
        self.assertFalse(signing.names_match("", ""))

    def test_completion_when_everyone_has_signed(self):
        received = []

        def on_completed(sender, signature_request, **kwargs):
            received.append(signature_request.pk)

        signature_request_completed.connect(on_completed)
        self.addCleanup(signature_request_completed.disconnect, on_completed)
        sig = self.send_for_signing()
        mail.outbox.clear()
        for party in sig.parties.all():
            signing.sign(party, typed_name=party.name, consent=True, ip_address="198.51.100.1")
        sig.refresh_from_db()
        self.joint.refresh_from_db()
        self.assertEqual(sig.status, SignatureRequest.Status.COMPLETED)
        self.assertIsNotNone(sig.completed_at)
        self.assertEqual(self.joint.signed_on, timezone.localdate(sig.completed_at))
        self.assertEqual(received, [sig.pk])
        certificate = sig.certificate
        self.assertEqual(certificate.kind, Kind.SIGNATURE_CERTIFICATE)
        self.assertEqual(certificate.tenancy, self.joint)
        with certificate.file.open("rb") as handle:
            self.assertTrue(handle.read().startswith(b"%PDF"))
        sig.document.refresh_from_db()
        self.assertTrue(sig.document.visible_to_tenants)
        self.assertIn(certificate, services.documents_for_member(self.a))
        self.assertNotIn(certificate, services.documents_for_member(self.c))
        self.assertEqual(
            sorted(m.to[0] for m in mail.outbox), ["aoife@example.com", "cian@example.com", "owner@example.com"]
        )
        self.assertTrue(all(m.attachments and m.attachments[0][0] == "signing-certificate.pdf" for m in mail.outbox))
        self.assertIn(sig.document_sha256, mail.outbox[0].body)

    def test_signing_is_refused_if_the_file_changed(self):
        sig = self.send_for_signing(email=False)
        with open(sig.document.file.path, "wb") as handle:
            handle.write(PDF.replace(b"test document", b"edited  document"))
        party = sig.parties.first()
        with self.assertRaisesMessage(signing.SigningError, "changed"):
            signing.sign(party, typed_name=party.name, consent=True)
        party.refresh_from_db()
        self.assertEqual(party.status, SignatureParty.Status.PENDING)
        self.assertFalse(signing.document_matches(sig))

    def test_cancelled_requests_cannot_be_signed(self):
        sig = signing.cancel(self.send_for_signing(email=False))
        party = sig.parties.first()
        with self.assertRaises(signing.SigningError):
            signing.sign(party, typed_name=party.name, consent=True)
        with self.assertRaises(signing.SigningError):
            signing.resend(party)

    def test_decline_notifies_the_landlord(self):
        sig = self.send_for_signing(email=False)
        party = sig.parties.get(name="Aoife Byrne")
        signing.decline(party, reason="My room is wrong in clause 2.", ip_address="198.51.100.2")
        party.refresh_from_db()
        self.assertEqual(party.status, SignatureParty.Status.DECLINED)
        self.assertEqual(mail.outbox[-1].to, ["owner@example.com"])
        self.assertIn("clause 2", mail.outbox[-1].body)
        with self.assertRaises(signing.SigningError):
            signing.sign(party, typed_name=party.name, consent=True)

    def test_resend(self):
        sig = self.send_for_signing(email=False)
        party = sig.parties.get(name="Aoife Byrne")
        signing.resend(party)
        party.refresh_from_db()
        self.assertEqual(party.sent_count, 1)
        self.a.tenant.email = ""
        self.a.tenant.save()
        party.email = ""
        party.save()
        with self.assertRaises(signing.SigningError):
            signing.resend(party)

    def test_draft_requests_are_sent_later(self):
        sig = self.send_for_signing(send=False)
        self.assertEqual(sig.status, SignatureRequest.Status.DRAFT)
        party = sig.parties.first()
        with self.assertRaises(signing.SigningError):
            signing.sign(party, typed_name=party.name, consent=True)
        sig = signing.send_request(sig, email=False)
        self.assertEqual(sig.status, SignatureRequest.Status.SENT)
        self.assertEqual(mail.outbox, [])

    def test_deleting_a_tenancy_removes_its_documents_and_requests(self):
        sig = self.send_for_signing(email=False)
        for party in sig.parties.all():
            signing.sign(party, typed_name=party.name, consent=True)
        self.joint.charges.all().delete()
        self.joint.delete()
        self.assertFalse(SignatureRequest.objects.filter(pk=sig.pk).exists())
        self.assertFalse(Document.objects.filter(tenancy_id=sig.tenancy_id).exists())


class SignPageTests(DocumentsTestCase):
    def setUp(self):
        super().setUp()
        self.sig = self.send_for_signing(email=False)
        self.party = self.sig.parties.get(name="Aoife Byrne")
        self.url = reverse("documents:sign", args=[self.party.token])

    def test_page_shows_the_document_and_records_first_view(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Tenancy agreement")
        self.assertContains(response, signing.CONSENT_TEXT)
        self.assertContains(response, reverse("documents:sign_document", args=[self.party.token]))
        self.assertContains(response, 'name="robots" content="noindex')
        self.party.refresh_from_db()
        self.assertIsNotNone(self.party.viewed_at)

    def test_unknown_token_is_404(self):
        self.assertEqual(self.client.get(reverse("documents:sign", args=["not-a-real-token"])).status_code, 404)

    def test_wrong_name_is_rejected_and_nothing_is_stored(self):
        response = self.client.post(self.url, {"action": "sign", "full_name": "Somebody Else", "consent": "on"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "doesn&#x27;t match")
        self.party.refresh_from_db()
        self.assertEqual(self.party.status, SignatureParty.Status.PENDING)

    def test_signing_through_the_page_records_evidence(self):
        response = self.client.post(
            self.url,
            {"action": "sign", "full_name": "aoife byrne", "consent": "on"},
            HTTP_USER_AGENT="Mozilla/5.0 (iPhone)",
        )
        self.assertRedirects(response, self.url)
        self.party.refresh_from_db()
        self.assertEqual(self.party.status, SignatureParty.Status.SIGNED)
        self.assertEqual(self.party.ip_address, "127.0.0.1")
        self.assertEqual(self.party.user_agent, "Mozilla/5.0 (iPhone)")
        self.assertContains(self.client.get(self.url), "You signed this document")

    def test_consent_box_is_required(self):
        self.client.post(self.url, {"action": "sign", "full_name": "Aoife Byrne"})
        self.party.refresh_from_db()
        self.assertEqual(self.party.status, SignatureParty.Status.PENDING)

    def test_decline_through_the_page(self):
        response = self.client.post(self.url, {"action": "decline", "reason": "Wrong dates"})
        self.assertRedirects(response, self.url)
        self.party.refresh_from_db()
        self.assertEqual(self.party.status, SignatureParty.Status.DECLINED)

    def test_document_link_is_token_checked(self):
        response = self.client.get(reverse("documents:sign_document", args=[self.party.token]), {"inline": "1"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Disposition"].startswith("inline;"))
        self.assertEqual(response["X-Frame-Options"], "SAMEORIGIN")
        self.assertEqual(b"".join(response.streaming_content), PDF)
        signing.cancel(self.sig)
        self.assertEqual(self.client.get(reverse("documents:sign_document", args=[self.party.token])).status_code, 404)
        self.assertContains(self.client.get(self.url), "cancelled")

    def test_changed_file_blocks_the_page(self):
        with open(self.sig.document.file.path, "ab") as handle:
            handle.write(b"% appended")
        response = self.client.get(self.url)
        self.assertContains(response, "has changed since it was sent")
        self.assertNotContains(response, "Sign the document")
        self.assertEqual(self.client.get(reverse("documents:sign_document", args=[self.party.token])).status_code, 404)

    def test_certificate_link_only_once_complete(self):
        certificate_url = reverse("documents:sign_certificate", args=[self.party.token])
        self.assertEqual(self.client.get(certificate_url).status_code, 404)
        for party in self.sig.parties.all():
            signing.sign(party, typed_name=party.name, consent=True)
        response = self.client.get(certificate_url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF"))


class SignatureViewTests(DocumentsTestCase):
    def test_create_page_and_other_organisation(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("documents:signature_create", args=[self.joint.pk]))
        self.assertContains(response, "Aoife Byrne")
        self.assertEqual(
            self.client.get(reverse("documents:signature_create", args=[self.other_tenancy.pk])).status_code, 404
        )

    def test_create_with_an_upload_sends_links(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("documents:signature_create", args=[self.joint.pk]),
            {
                "file": pdf_upload(),
                "title": "Lease 2026/27",
                "landlord_name": "Máire Landlord",
                "landlord_email": "owner@example.com",
                "message": "Sign by Friday please",
                "send_email": "on",
            },
        )
        sig = SignatureRequest.objects.get(tenancy=self.joint)
        self.assertRedirects(response, reverse("documents:signature_detail", args=[sig.pk]))
        self.assertEqual(sig.document.kind, Kind.TENANCY_AGREEMENT)
        self.assertEqual(sig.document.tenancy, self.joint)
        self.assertFalse(sig.document.visible_to_tenants)
        self.assertEqual(len(mail.outbox), 3)
        self.assertIn("Sign by Friday please", mail.outbox[0].body)

    def test_create_needs_a_document(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("documents:signature_create", args=[self.joint.pk]), {"landlord_name": "Máire Landlord"}
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(SignatureRequest.objects.exists())

    def test_detail_resend_cancel_and_certificate(self):
        sig = self.send_for_signing(email=False)
        party = sig.parties.get(name="Aoife Byrne")
        self.client.force_login(self.other_owner)
        for url in (
            reverse("documents:signature_detail", args=[sig.pk]),
            reverse("documents:certificate", args=[sig.pk]),
            reverse("documents:certificate_pdf", args=[sig.pk]),
        ):
            self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(reverse("documents:signature_cancel", args=[sig.pk])).status_code, 404)

        self.client.force_login(self.owner)
        response = self.client.get(reverse("documents:signature_detail", args=[sig.pk]))
        self.assertContains(response, "http://testserver" + party.sign_path)
        self.client.post(reverse("documents:signature_resend", args=[sig.pk, party.pk]))
        self.assertEqual(mail.outbox[-1].to, ["aoife@example.com"])
        self.assertEqual(self.client.get(reverse("documents:certificate_pdf", args=[sig.pk])).status_code, 404)
        self.assertContains(self.client.get(reverse("documents:certificate", args=[sig.pk])), "Not everyone has signed")
        self.client.post(reverse("documents:signature_cancel", args=[sig.pk]))
        sig.refresh_from_db()
        self.assertEqual(sig.status, SignatureRequest.Status.CANCELLED)

    def test_certificate_after_completion(self):
        sig = self.send_for_signing(email=False)
        for party in sig.parties.all():
            signing.sign(party, typed_name=party.name, consent=True, ip_address="198.51.100.20")
        self.client.force_login(self.owner)
        response = self.client.get(reverse("documents:certificate", args=[sig.pk]))
        self.assertContains(response, "198.51.100.20")
        self.assertContains(response, sig.document_sha256)
        response = self.client.get(reverse("documents:certificate_pdf", args=[sig.pk]))
        self.assertEqual(response["Content-Type"], "application/pdf")
        content = b"".join(response.streaming_content)
        self.assertTrue(content.startswith(b"%PDF"))
        text = " ".join(page.extract_text() for page in PdfReader(BytesIO(content)).pages)
        text = " ".join(text.split())
        for expected in (sig.document_sha256, "Aoife Byrne", "Cian O'Brien", "Máire Landlord", "198.51.100.20"):
            self.assertIn(expected, text)

    def test_start_redirects_to_the_chosen_tenancy(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("documents:signature_start"), {"tenancy": self.joint.pk})
        self.assertRedirects(response, reverse("documents:signature_create", args=[self.joint.pk]))
        response = self.client.get(reverse("documents:signature_start"), {"tenancy": self.other_tenancy.pk})
        self.assertRedirects(response, reverse("documents:home"))


class PortalHelperTests(DocumentsTestCase):
    def test_pending_signatures_for_member(self):
        Guarantor.objects.create(tenant=self.a.tenant, name="Mary Byrne", email="mary@example.com")
        sig = self.send_for_signing(include_guarantors=True, email=False)
        pending = services.pending_signatures_for_member(self.a)
        self.assertEqual([p.name for p in pending], ["Aoife Byrne"])
        self.assertEqual(pending[0].sign_url, reverse("documents:sign", args=[pending[0].token]))
        self.assertEqual(services.pending_signatures_for_member(self.c), [])
        signing.sign(pending[0], typed_name="Aoife Byrne", consent=True)
        self.assertEqual(services.pending_signatures_for_member(self.a), [])
        self.assertEqual(len(services.pending_signatures_for_member(self.b)), 1)
        signing.cancel(sig)
        self.assertEqual(services.pending_signatures_for_member(self.b), [])

    def test_signatures_in_progress(self):
        sig = self.send_for_signing(email=False)
        signing.sign(sig.parties.first(), typed_name="Aoife Byrne", consent=True)
        row = services.signatures_in_progress(self.org).get()
        self.assertEqual((row.signed_total, row.party_total), (1, 3))
        self.assertFalse(services.signatures_in_progress(self.other_org).exists())


class DemoTests(TempMediaMixin, TestCase):
    def test_seed_is_idempotent(self):
        owner, org = make_landlord()
        owner.first_name, owner.last_name = "Máire", "Landlord"
        owner.save()
        today = timezone.localdate()
        joint = make_tenancy(
            org,
            tenants=2,
            start=today - timedelta(days=90),
            end=today + timedelta(days=180),
            property_name="14 College Road",
        )
        individual = make_tenancy(
            org,
            tenants=1,
            start=today - timedelta(days=90),
            end=today + timedelta(days=180),
            kind=Tenancy.Kind.INDIVIDUAL,
            property_name="22 Castle View",
        )
        first = demo.seed(org)
        self.assertEqual(first, {"documents": 4, "signature_requests": 2})
        self.assertEqual(demo.seed(org), {"documents": 0, "signature_requests": 0})
        completed = SignatureRequest.objects.get(tenancy=joint)
        self.assertEqual(completed.status, SignatureRequest.Status.COMPLETED)
        self.assertIsNotNone(completed.certificate)
        joint.refresh_from_db()
        self.assertIsNotNone(joint.signed_on)
        pending = SignatureRequest.objects.get(tenancy=individual)
        self.assertEqual(pending.status, SignatureRequest.Status.SENT)
        self.assertTrue(
            Document.objects.filter(organisation=org, kind=Kind.HOUSE_RULES, visible_to_tenants=True).exists()
        )
        for document in Document.objects.filter(organisation=org):
            self.assertTrue(services.verify_integrity(document), document.title)
        self.assertEqual(mail.outbox, [])
